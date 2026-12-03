package com.codemaster.cybersync;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.util.Log;
import androidx.annotation.NonNull;
import androidx.core.app.NotificationCompat;
import androidx.work.Data;
import androidx.work.ForegroundInfo;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Cherche la dernière Release GitHub, télécharge le modèle (reprise après coupure), vérifie le SHA-256, puis :
 * première installation -> activation directe ; sinon -> version « en attente » que l'utilisateur valide ou refuse
 * (ou activation automatique si le fichier de contrôle le demande explicitement).
 */
public final class ModelSyncWorker extends Worker {
    private static final String CHANNEL = "codemaster_model_sync";
    private static final String CHANNEL_NEWS = "codemaster_model_news";
    private static final int MAX_ATTEMPTS = 8;

    public ModelSyncWorker(@NonNull Context context, @NonNull WorkerParameters params) { super(context, params); }

    @NonNull @Override public Result doWork() {
        Context context = getApplicationContext();
        try {
            String token = new TokenVault(context).read();
            if (token == null || token.isEmpty()) {
                return Result.failure(new Data.Builder().putString("error", "Connexion GitHub requise").build());
            }
            Policy policy = Policy.load(context);
            promoteForeground("Recherche d'une nouvelle version du modèle…");
            String api = "https://api.github.com/repos/" + BuildConfig.GITHUB_OWNER + "/" + BuildConfig.GITHUB_REPO + "/releases/latest";
            JSONObject release = new JSONObject(readUrl(api, token, "application/vnd.github+json"));
            JSONArray assets = release.getJSONArray("assets");
            JSONObject manifestAsset = findAsset(assets, "codemaster-mobile-manifest.json");
            if (manifestAsset == null) {
                return Result.failure(new Data.Builder().putString("error", "Manifeste absent de la dernière Release").build());
            }
            JSONObject manifest = new JSONObject(readUrl(manifestAsset.getString("url"), token, "application/octet-stream"));
            String version = manifest.getString("model_version");
            String filename = manifest.getString("model_asset");
            String expectedHash = manifest.getString("sha256").toLowerCase();
            if (!ModelStore.validVersion(version)) throw new SecurityException("Version de modèle invalide");
            if (!ModelStore.validAsset(filename)) throw new SecurityException("Nom de fichier GGUF invalide");
            if (!expectedHash.matches("[0-9a-f]{64}")) throw new SecurityException("Empreinte SHA-256 invalide");
            JSONObject modelAsset = findAsset(assets, filename);
            if (modelAsset == null) {
                return Result.failure(new Data.Builder().putString("error", "Fichier GGUF absent de la Release").build());
            }

            String activeVersion = ModelStore.pointerVersion(context, ModelStore.ACTIVE);
            String pendingVersion = ModelStore.pointerVersion(context, ModelStore.PENDING);
            if (version.equals(activeVersion) || version.equals(pendingVersion)) {
                return Result.success(new Data.Builder().putString("status", "Modèle déjà à jour").build());
            }
            if (ModelStore.refused(context).contains(version)) {
                return Result.success(new Data.Builder().putString("status", "Version " + version + " refusée précédemment").build());
            }
            File targetDir = new File(ModelStore.root(context), version);
            File model = new File(targetDir, filename);
            if (model.isFile()) {
                return Result.success(new Data.Builder().putString("status", "Version " + version + " déjà installée (retour possible dans Réglages)").build());
            }
            if (!targetDir.exists() && !targetDir.mkdirs()) throw new IllegalStateException("Impossible de créer le dossier du modèle");

            File partial = new File(targetDir, filename + ".part");
            promoteForeground("Téléchargement du modèle " + version + "…");
            download(modelAsset.getString("url"), token, partial, modelAsset.optLong("size", -1));
            String actualHash = sha256(partial);
            if (!actualHash.equals(expectedHash)) {
                partial.delete();
                throw new SecurityException("SHA-256 incorrect : modèle rejeté");
            }
            if (!partial.renameTo(model)) throw new IllegalStateException("Échec de finalisation du téléchargement");

            JSONObject meta = new JSONObject();
            meta.put("model_version", version);
            meta.put("model_asset", filename);
            meta.put("sha256", actualHash);
            meta.put("base_model", manifest.optString("base_model"));
            meta.put("specialization", manifest.optString("specialization", "cybersecurity"));
            meta.put("release_tag", release.optString("tag_name"));
            meta.put("installed_at", System.currentTimeMillis());
            ModelStore.saveMeta(targetDir, meta);

            String status;
            if (activeVersion.isEmpty()) {
                ModelStore.activate(context, version);
                status = "Modèle " + version + " téléchargé, vérifié et activé";
            } else if (Policy.ACTIVATION_AUTO.equals(policy.activation)) {
                ModelStore.activate(context, version);
                status = "Modèle " + version + " activé automatiquement (l'ancien reste en sauvegarde)";
            } else {
                ModelStore.setPending(context, version);
                if (!pendingVersion.isEmpty() && !pendingVersion.equals(version)) ModelStore.remove(context, pendingVersion);
                status = "Nouveau modèle " + version + " prêt : à valider dans Réglages";
                announce(context, version);
            }
            ModelStore.prune(context, policy.keepVersions);
            return Result.success(new Data.Builder().putString("status", status).build());
        } catch (Exception e) {
            Log.e("CodeMasterSync", "Échec de synchronisation du modèle", e);
            Data error = new Data.Builder().putString("error", e.getClass().getSimpleName() + ": " + String.valueOf(e.getMessage())).build();
            if (e instanceof SecurityException || getRunAttemptCount() >= MAX_ATTEMPTS) return Result.failure(error);
            return Result.retry();
        }
    }

    private JSONObject findAsset(JSONArray assets, String name) {
        for (int i = 0; i < assets.length(); i++) {
            JSONObject asset = assets.optJSONObject(i);
            if (asset != null && name.equals(asset.optString("name"))) return asset;
        }
        return null;
    }

    /** Ouvre une URL en suivant les redirections à la main : le jeton GitHub n'est JAMAIS envoyé à un autre hôte. */
    private HttpURLConnection open(String url, String token, String accept, long rangeStart) throws IOException {
        String current = url;
        boolean sendAuth = true;
        for (int hop = 0; hop < 6; hop++) {
            HttpURLConnection c = (HttpURLConnection) new URL(current).openConnection();
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(30000);
            c.setReadTimeout(120000);
            if (sendAuth) {
                c.setRequestProperty("Authorization", "Bearer " + token);
                c.setRequestProperty("X-GitHub-Api-Version", "2022-11-28");
            }
            c.setRequestProperty("Accept", accept);
            if (rangeStart > 0) c.setRequestProperty("Range", "bytes=" + rangeStart + "-");
            int code = c.getResponseCode();
            if (code == 301 || code == 302 || code == 303 || code == 307 || code == 308) {
                String location = c.getHeaderField("Location");
                c.disconnect();
                if (location == null) throw new IOException("Redirection sans destination");
                URL next = new URL(new URL(current), location);
                if (!"https".equals(next.getProtocol())) throw new SecurityException("Redirection non HTTPS refusée");
                if (!next.getHost().equalsIgnoreCase(new URL(current).getHost())) sendAuth = false;
                current = next.toString();
                continue;
            }
            return c;
        }
        throw new IOException("Trop de redirections");
    }

    private String readUrl(String url, String token, String accept) throws Exception {
        HttpURLConnection c = open(url, token, accept, 0);
        try {
            int code = c.getResponseCode();
            if (code < 200 || code >= 300) throw new IOException("GitHub HTTP " + code);
            try (InputStream in = c.getInputStream()) {
                java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
                byte[] buffer = new byte[8192];
                int n;
                while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
                return out.toString("UTF-8");
            }
        } finally {
            c.disconnect();
        }
    }

    /** Téléchargement avec reprise : un fichier .part interrompu est poursuivi, pas recommencé. */
    private void download(String url, String token, File dest, long expectedSize) throws Exception {
        long existing = dest.isFile() ? dest.length() : 0;
        if (expectedSize > 0 && existing > expectedSize) { dest.delete(); existing = 0; }
        if (expectedSize > 0 && existing == expectedSize) return;
        HttpURLConnection c = open(url, token, "application/octet-stream", existing);
        int code = c.getResponseCode();
        if (code == 416) {
            c.disconnect();
            dest.delete();
            c = open(url, token, "application/octet-stream", 0);
            code = c.getResponseCode();
        }
        boolean append;
        if (code == 206) append = true;
        else if (code == 200) append = false;
        else {
            c.disconnect();
            throw new IOException("Téléchargement HTTP " + code);
        }
        try (InputStream in = new BufferedInputStream(c.getInputStream()); FileOutputStream out = new FileOutputStream(dest, append)) {
            byte[] buffer = new byte[1024 * 256];
            int n;
            while ((n = in.read(buffer)) != -1) {
                if (isStopped()) throw new InterruptedException("Tâche interrompue : le téléchargement reprendra");
                out.write(buffer, 0, n);
            }
            out.getFD().sync();
        } finally {
            c.disconnect();
        }
        if (expectedSize > 0 && dest.length() != expectedSize) {
            throw new IOException("Téléchargement incomplet (" + dest.length() + " / " + expectedSize + " octets)");
        }
    }

    private String sha256(File file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new BufferedInputStream(new java.io.FileInputStream(file))) {
            byte[] b = new byte[1024 * 128];
            int n;
            while ((n = in.read(b)) != -1) digest.update(b, 0, n);
        }
        StringBuilder s = new StringBuilder();
        for (byte b : digest.digest()) s.append(String.format("%02x", b));
        return s.toString();
    }

    /** Android 12+ refuse parfois de passer en premier plan depuis l'arrière-plan : on continue sans notification. */
    private void promoteForeground(String message) {
        try {
            setForegroundAsync(foreground(message)).get();
        } catch (Exception e) {
            Log.w("CodeMasterSync", "Premier plan indisponible, poursuite en arrière-plan", e);
        }
    }

    private ForegroundInfo foreground(String message) {
        Context context = getApplicationContext();
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(CHANNEL, "Synchronisation CodeMaster", NotificationManager.IMPORTANCE_LOW));
        }
        Notification n = new NotificationCompat.Builder(context, CHANNEL)
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentTitle("CodeMaster Cyber")
                .setContentText(message)
                .setOngoing(true)
                .build();
        if (Build.VERSION.SDK_INT >= 29) {
            return new ForegroundInfo(42, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        }
        return new ForegroundInfo(42, n);
    }

    private void announce(Context context, String version) {
        try {
            NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
            if (Build.VERSION.SDK_INT >= 26) {
                manager.createNotificationChannel(new NotificationChannel(CHANNEL_NEWS, "Nouvelles versions du modèle", NotificationManager.IMPORTANCE_DEFAULT));
            }
            Intent open = new Intent(context, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pending = PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
            Notification n = new NotificationCompat.Builder(context, CHANNEL_NEWS)
                    .setSmallIcon(android.R.drawable.stat_sys_download_done)
                    .setContentTitle("Nouveau modèle CodeMaster prêt")
                    .setContentText("Version " + version + " : ouvre Réglages pour l'activer ou la refuser.")
                    .setContentIntent(pending)
                    .setAutoCancel(true)
                    .build();
            manager.notify(43, n);
        } catch (Exception e) {
            Log.w("CodeMasterSync", "Notification impossible", e);
        }
    }
}
