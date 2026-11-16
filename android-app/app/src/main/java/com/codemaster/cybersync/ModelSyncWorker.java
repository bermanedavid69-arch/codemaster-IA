package com.codemaster.cybersync;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;
import androidx.annotation.NonNull;
import androidx.core.app.NotificationCompat;
import androidx.work.Data;
import androidx.work.ForegroundInfo;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.nio.file.AtomicMoveNotSupportedException;
import android.util.Log;

public final class ModelSyncWorker extends Worker {
    private static final String CHANNEL = "codemaster_model_sync";
    public ModelSyncWorker(@NonNull Context context, @NonNull WorkerParameters params) { super(context, params); }

    @NonNull @Override public Result doWork() {
        try {
            String token = new TokenVault(getApplicationContext()).read();
            if (token == null || token.isEmpty()) return Result.failure(new Data.Builder().putString("error", "Connexion GitHub requise").build());
            setForegroundAsync(foreground("Recherche d'une nouvelle version du modèle…")).get();
            String api = "https://api.github.com/repos/" + BuildConfig.GITHUB_OWNER + "/" + BuildConfig.GITHUB_REPO + "/releases/latest";
            JSONObject release = new JSONObject(readUrl(api, token));
            JSONArray assets = release.getJSONArray("assets");
            JSONObject manifestAsset = findAsset(assets, "codemaster-mobile-manifest.json");
            if (manifestAsset == null) return Result.failure(new Data.Builder().putString("error", "Manifeste absent de la dernière Release").build());
            JSONObject manifest = new JSONObject(readAsset(manifestAsset, token));
            String version = manifest.getString("model_version");
            String filename = manifest.getString("model_asset");
            String expectedHash = manifest.getString("sha256").toLowerCase();
            if (!version.matches("[A-Za-z0-9._-]{1,80}")) throw new SecurityException("Version de modèle invalide");
            if (!filename.matches("[A-Za-z0-9._-]{1,160}\\.gguf")) throw new SecurityException("Nom de fichier GGUF invalide");
            if (!expectedHash.matches("[0-9a-f]{64}")) throw new SecurityException("Empreinte SHA-256 invalide");
            JSONObject modelAsset = findAsset(assets, filename);
            if (modelAsset == null) return Result.failure(new Data.Builder().putString("error", "Fichier GGUF absent de la Release").build());

            File root = new File(getApplicationContext().getFilesDir(), "models");
            File targetDir = new File(root, version);
            File active = new File(root, "active_model.json");
            if (active.exists()) {
                JSONObject current = new JSONObject(readFile(active));
                if (version.equals(current.optString("model_version")) && new File(targetDir, filename).isFile())
                    return Result.success(new Data.Builder().putString("status", "Modèle déjà à jour").build());
            }
            if (!targetDir.exists() && !targetDir.mkdirs()) throw new IllegalStateException("Impossible de créer le dossier modèle");
            File partial = new File(targetDir, filename + ".part");
            File model = new File(targetDir, filename);
            setForegroundAsync(foreground("Téléchargement du modèle " + version + "…")).get();
            download(modelAsset.getString("url"), token, partial);
            String actualHash = sha256(partial);
            if (!actualHash.equals(expectedHash)) {
                partial.delete();
                throw new SecurityException("SHA-256 incorrect : modèle rejeté");
            }
            if (model.exists() && !model.delete()) throw new IllegalStateException("Impossible de remplacer l'ancien fichier temporaire");
            if (!partial.renameTo(model)) throw new IllegalStateException("Échec de finalisation du téléchargement");
            JSONObject activeData = new JSONObject();
            activeData.put("model_version", version);
            activeData.put("model_asset", filename);
            activeData.put("sha256", actualHash);
            activeData.put("base_model", manifest.optString("base_model"));
            activeData.put("specialization", manifest.optString("specialization", "cybersecurity"));
            activeData.put("release_tag", release.optString("tag_name"));
            File temp = new File(root, "active_model.json.tmp");
            try (FileOutputStream out = new FileOutputStream(temp)) { out.write(activeData.toString(2).getBytes("UTF-8")); out.getFD().sync(); }
            File old = new File(root, "active_model.json");
            try {
                Files.move(temp.toPath(), old.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException unsupported) {
                Files.move(temp.toPath(), old.toPath(), StandardCopyOption.REPLACE_EXISTING);
            }
            return Result.success(new Data.Builder().putString("status", "Modèle " + version + " téléchargé, vérifié et activé").build());
        } catch (Exception e) {
            Log.e("CodeMasterSync", "Échec de synchronisation du modèle", e);
            Data error = new Data.Builder().putString("error", e.getClass().getSimpleName() + ": " + String.valueOf(e.getMessage())).build();
            if (e instanceof SecurityException || getRunAttemptCount() >= 4) return Result.failure(error);
            return Result.retry();
        }
    }

    private JSONObject findAsset(JSONArray assets, String name) throws Exception {
        for (int i=0;i<assets.length();i++) { JSONObject a=assets.getJSONObject(i); if(name.equals(a.optString("name"))) return a; }
        return null;
    }
    private String readAsset(JSONObject asset, String token) throws Exception {
        return readUrl(asset.getString("url"), token, "application/octet-stream");
    }
    private String readUrl(String url, String token) throws Exception { return readUrl(url, token, "application/vnd.github+json"); }
    private String readUrl(String url, String token, String accept) throws Exception {
        HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();
        c.setConnectTimeout(20000); c.setReadTimeout(60000); c.setRequestProperty("Authorization","Bearer "+token);
        c.setRequestProperty("Accept",accept); c.setRequestProperty("X-GitHub-Api-Version","2022-11-28");
        int code=c.getResponseCode();
        if(code<200||code>=300) throw new java.io.IOException("GitHub HTTP "+code);
        try(InputStream in=c.getInputStream()){ return streamText(in); }
        finally { c.disconnect(); }
    }
    private void download(String url,String token,File dest) throws Exception {
        HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();
        c.setConnectTimeout(30000); c.setReadTimeout(120000); c.setRequestProperty("Authorization","Bearer "+token);
        c.setRequestProperty("Accept","application/octet-stream"); c.setRequestProperty("X-GitHub-Api-Version","2022-11-28");
        int code=c.getResponseCode(); if(code<200||code>=300) throw new java.io.IOException("Téléchargement HTTP "+code);
        try(InputStream in=new BufferedInputStream(c.getInputStream()); FileOutputStream out=new FileOutputStream(dest)){
            byte[] buffer=new byte[1024*256]; int n; while((n=in.read(buffer))!=-1){ if(isStopped()) throw new InterruptedException("Tâche interrompue"); out.write(buffer,0,n); }
            out.getFD().sync();
        } finally { c.disconnect(); }
    }
    private String sha256(File file) throws Exception {
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new BufferedInputStream(new java.io.FileInputStream(file))){ byte[] b=new byte[1024*128]; int n; while((n=in.read(b))!=-1) digest.update(b,0,n); }
        StringBuilder s=new StringBuilder(); for(byte b:digest.digest()) s.append(String.format("%02x",b)); return s.toString();
    }
    private String streamText(InputStream in) throws Exception { java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream(); byte[] b=new byte[8192]; int n; while((n=in.read(b))!=-1) out.write(b,0,n); return out.toString("UTF-8"); }
    private String readFile(File f) throws Exception { return new String(java.nio.file.Files.readAllBytes(f.toPath()), java.nio.charset.StandardCharsets.UTF_8); }
    private ForegroundInfo foreground(String message) {
        NotificationManager manager=(NotificationManager)getApplicationContext().getSystemService(Context.NOTIFICATION_SERVICE);
        if(Build.VERSION.SDK_INT>=26) manager.createNotificationChannel(new NotificationChannel(CHANNEL,"Synchronisation CodeMaster",NotificationManager.IMPORTANCE_LOW));
        Notification n=new NotificationCompat.Builder(getApplicationContext(),CHANNEL).setSmallIcon(android.R.drawable.stat_sys_download).setContentTitle("CodeMaster Cyber").setContentText(message).setOngoing(true).build();
        if (Build.VERSION.SDK_INT >= 29) return new ForegroundInfo(42, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        return new ForegroundInfo(42,n);
    }
}
