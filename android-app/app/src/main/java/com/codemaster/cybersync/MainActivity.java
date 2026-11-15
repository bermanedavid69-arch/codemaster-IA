package com.codemaster.cybersync;

import android.app.Activity;
import android.os.Bundle;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private EditText clientId, code;
    private TextView status;
    private TokenVault vault;
    private static final String PERIODIC = "codemaster_automatic_model_sync";

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        vault = new TokenVault(this);
        buildUi();
        scheduleAutomaticSync();
        status.setText("Synchronisation automatique activée (Wi-Fi et données mobiles).\n" +
                "Connexion GitHub nécessaire pour accéder aux Releases privées.");
        try { if (vault.read() != null) status.append("\nCompte GitHub déjà connecté."); } catch(Exception ignored) {}
    }

    private void buildUi() {
        LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL); root.setPadding(36,36,36,36);
        TextView title=new TextView(this); title.setText("CodeMaster Cyber"); title.setTextSize(26); root.addView(title);
        TextView intro=new TextView(this); intro.setText("Assistant spécialisé en cybersécurité. Les modèles sont téléchargés en arrière-plan, contrôlés par SHA-256 puis activés automatiquement."); intro.setTextSize(16); root.addView(intro);
        clientId=new EditText(this); clientId.setHint("GitHub OAuth App Client ID"); root.addView(clientId);
        Button auth=new Button(this); auth.setText("Connecter GitHub"); root.addView(auth); auth.setOnClickListener(v->startDeviceFlow());
        code=new EditText(this); code.setHint("Code GitHub à saisir (si demandé)"); root.addView(code);
        Button sync=new Button(this); sync.setText("Synchroniser maintenant"); root.addView(sync); sync.setOnClickListener(v->enqueueSync());
        Button logout=new Button(this); logout.setText("Déconnecter GitHub"); root.addView(logout); logout.setOnClickListener(v->{vault.clear(); status.setText("Session GitHub supprimée.");});
        status=new TextView(this); status.setTextSize(14); root.addView(status);
        setContentView(root,new ViewGroup.LayoutParams(-1,-1));
    }

    private void scheduleAutomaticSync() {
        Constraints constraints=new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
        PeriodicWorkRequest request=new PeriodicWorkRequest.Builder(ModelSyncWorker.class,12,TimeUnit.HOURS)
                .setConstraints(constraints).setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL,30,TimeUnit.MINUTES).build();
        WorkManager.getInstance(this).enqueueUniquePeriodicWork(PERIODIC,ExistingPeriodicWorkPolicy.KEEP,request);
    }

    private void enqueueSync() {
        OneTimeWorkRequest request=new OneTimeWorkRequest.Builder(ModelSyncWorker.class)
                .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL,30,TimeUnit.SECONDS).build();
        WorkManager.getInstance(this).enqueue(request);
        status.setText("Synchronisation planifiée. Elle reprendra automatiquement après le retour du réseau.");
    }

    private void startDeviceFlow() {
        String id=clientId.getText().toString().trim();
        if(id.isEmpty()){status.setText("Saisis le Client ID de ton application OAuth GitHub.");return;}
        status.setText("Demande d'autorisation GitHub…");
        new Thread(()->{
            try {
                String body="client_id="+URLEncoder.encode(id,"UTF-8")+"&scope=repo";
                JSONObject device=post("https://github.com/login/device/code",body);
                String userCode=device.getString("user_code");
                String deviceCode=device.getString("device_code");
                String verify=device.getString("verification_uri");
                runOnUiThread(()->{code.setText(userCode);status.setText("Ouvre "+verify+" et saisis ce code : "+userCode+"\nEn attente de validation…");});
                long interval=device.optLong("interval",5);
                long expires=System.currentTimeMillis()+device.optLong("expires_in",900)*1000L;
                while(System.currentTimeMillis()<expires){
                    Thread.sleep(Math.max(5,interval)*1000L);
                    JSONObject token=post("https://github.com/login/oauth/access_token",
                            "client_id="+URLEncoder.encode(id,"UTF-8")+"&device_code="+URLEncoder.encode(deviceCode,"UTF-8")+"&grant_type=urn:ietf:params:oauth:grant-type:device_code");
                    if(token.has("access_token")){
                        vault.save(token.getString("access_token"));
                        runOnUiThread(()->{status.setText("GitHub connecté. Lancement de la première synchronisation…");enqueueSync();});
                        return;
                    }
                    String error=token.optString("error");
                    if("slow_down".equals(error)) interval+=5;
                    else if("access_denied".equals(error)||"expired_token".equals(error)) throw new Exception("Autorisation refusée ou expirée : "+error);
                }
                throw new Exception("Code de connexion expiré. Réessaie.");
            } catch(Exception e){runOnUiThread(()->status.setText("Connexion impossible : "+e.getMessage()));}
        }).start();
    }

    private JSONObject post(String endpoint,String body) throws Exception {
        HttpURLConnection c=(HttpURLConnection)new URL(endpoint).openConnection();
        c.setRequestMethod("POST"); c.setDoOutput(true); c.setConnectTimeout(20000); c.setReadTimeout(30000);
        c.setRequestProperty("Accept","application/json"); c.setRequestProperty("Content-Type","application/x-www-form-urlencoded");
        try(java.io.OutputStream out=c.getOutputStream()){out.write(body.getBytes(StandardCharsets.UTF_8));}
        int code=c.getResponseCode(); java.io.InputStream in=code>=200&&code<300?c.getInputStream():c.getErrorStream();
        try(in){return new JSONObject(new String(in.readAllBytes(),StandardCharsets.UTF_8));}
        finally{c.disconnect();}
    }
}
