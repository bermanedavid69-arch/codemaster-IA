package com.codemaster.cybersync;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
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
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private EditText clientId, code, serverUrl, apiKey, messageInput;
    private TextView status, transcript;
    private ScrollView chatScroll;
    private TokenVault vault;
    private TaskRunner tasks;
    private String conversationId;
    private static final String PERIODIC = "codemaster_automatic_model_sync";
    private static final String PREFS = "codemaster_chat";
    private static final String HISTORY = "history";

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        vault = new TokenVault(this);
        tasks = new TaskRunner(this);
        conversationId = getPreferences(0).getString("conversation_id", UUID.randomUUID().toString());
        buildUi();
        restoreHistory();
        scheduleAutomaticSync();
        status.setText("Prêt. Écris « tâches » pour voir les commandes (sans serveur). Le chat demande une URL HTTPS du moteur.");
        try { if (vault.read() != null) status.append("\nGitHub est connecté : les mises à jour du modèle sont automatiques."); } catch(Exception ignored) {}
    }

    private int dp(float value) { return (int)(value * getResources().getDisplayMetrics().density); }

    private TextView text(String value, int size, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value); t.setTextSize(size);
        if (bold) t.setTypeface(null, Typeface.BOLD);
        t.setPadding(0, dp(6), 0, dp(6));
        return t;
    }

    private Button button(String label) {
        Button b = new Button(this); b.setText(label); return b;
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(12));

        TextView title = text("CodeMaster Cyber", 25, true);
        root.addView(title);
        root.addView(text("Assistant de conversation spécialisé en cybersécurité, programmation et assistance générale.", 14, false));

        LinearLayout connection = new LinearLayout(this);
        connection.setOrientation(LinearLayout.VERTICAL);
        serverUrl = new EditText(this);
        serverUrl.setSingleLine(true);
        serverUrl.setHint("URL HTTPS du moteur (ex. https://mon-serveur.example)");
        serverUrl.setText(getPreferences(0).getString("server_url", ""));
        connection.addView(serverUrl);
        apiKey = new EditText(this);
        apiKey.setSingleLine(true);
        apiKey.setHint("Clé API du moteur (si configurée)");
        apiKey.setInputType(129);
        connection.addView(apiKey);
        Button saveServer = button("Enregistrer le serveur");
        saveServer.setOnClickListener(v -> {
            String endpoint = serverUrl.getText().toString().trim();
            if (!endpoint.startsWith("https://")) {
                status.setText("Sécurité : indique une adresse HTTPS valide.");
                return;
            }
            getPreferences(0).edit().putString("server_url", endpoint.replaceAll("/+$", "")).apply();
            status.setText("Adresse du moteur enregistrée.");
        });
        connection.addView(saveServer);
        root.addView(connection);

        transcript = text("", 15, false);
        transcript.setTextIsSelectable(true);
        chatScroll = new ScrollView(this);
        chatScroll.setFillViewport(true);
        chatScroll.addView(transcript, new ScrollView.LayoutParams(-1, -2));
        LinearLayout.LayoutParams chatParams = new LinearLayout.LayoutParams(-1, 0, 1f);
        chatParams.topMargin = dp(8);
        root.addView(chatScroll, chatParams);

        LinearLayout composer = new LinearLayout(this);
        composer.setOrientation(LinearLayout.HORIZONTAL);
        messageInput = new EditText(this);
        messageInput.setHint("Écris ton message…");
        messageInput.setMinLines(1);
        messageInput.setMaxLines(4);
        composer.addView(messageInput, new LinearLayout.LayoutParams(0, -2, 1f));
        Button send = button("Envoyer");
        send.setOnClickListener(v -> onSend());
        composer.addView(send);
        root.addView(composer);

        clientId = new EditText(this);
        clientId.setSingleLine(true);
        clientId.setHint("Client ID public de l'application OAuth GitHub");
        clientId.setText(getPreferences(0).getString("github_client_id", ""));
        root.addView(clientId);
        Button saveClientId = button("Enregistrer le Client ID GitHub");
        saveClientId.setOnClickListener(v -> {
            String value = clientId.getText().toString().trim();
            if (value.isEmpty()) status.setText("Le Client ID public GitHub est requis.");
            else {
                getPreferences(0).edit().putString("github_client_id", value).apply();
                status.setText("Client ID GitHub enregistré.");
            }
        });
        root.addView(saveClientId);
        Button connect = button("Connecter GitHub pour les mises à jour du modèle");
        connect.setOnClickListener(v -> startDeviceFlow());
        root.addView(connect);
        code = new EditText(this);
        code.setSingleLine(true);
        code.setHint("Code de validation GitHub");
        root.addView(code);
        Button sync = button("Télécharger le dernier modèle");
        sync.setOnClickListener(v -> enqueueSync());
        root.addView(sync);
        Button logout = button("Déconnecter GitHub");
        logout.setOnClickListener(v -> { vault.clear(); status.setText("Session GitHub supprimée."); });
        root.addView(logout);

        status = text("Initialisation…", 12, false);
        root.addView(status);
        setContentView(root, new ViewGroup.LayoutParams(-1, -1));
    }

    private void restoreHistory() {
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            StringBuilder view = new StringBuilder();
            for (int i = 0; i < history.length(); i++) {
                JSONObject item = history.getJSONObject(i);
                view.append(item.optString("role").equals("user") ? "VOUS\n" : "CODEMASTER\n");
                view.append(item.optString("content")).append("\n\n");
            }
            transcript.setText(view.toString());
        } catch (Exception ignored) { transcript.setText(""); }
    }

    private void appendMessage(String role, String content) {
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            JSONObject item = new JSONObject();
            item.put("role", role); item.put("content", content);
            history.put(item);
            while (history.length() > 100) {
                JSONArray trimmed = new JSONArray();
                for (int i = history.length() - 99; i < history.length(); i++) trimmed.put(history.get(i));
                history = trimmed;
            }
            getPreferences(0).edit().putString(HISTORY, history.toString()).apply();
            restoreHistory();
            chatScroll.post(() -> chatScroll.fullScroll(View.FOCUS_DOWN));
        } catch (Exception e) { status.setText("Impossible d'enregistrer l'historique : " + e.getMessage()); }
    }

    /** Une commande reconnue est proposée ; sinon le message part à l'IA. */
    private void onSend() {
        String message = messageInput.getText().toString().trim();
        if (message.isEmpty()) return;
        TaskParser.Task task = TaskParser.parse(message);
        if (task == null) { sendMessage(message); return; }
        if (task.type == TaskParser.Type.HELP) {
            messageInput.setText("");
            appendMessage("user", message);
            appendMessage("assistant", TaskParser.HELP_TEXT);
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Lancer cette tâche ?")
                .setMessage(task.describe())
                .setPositiveButton("Exécuter", (d, w) -> {
                    messageInput.setText("");
                    appendMessage("user", message);
                    runTask(task);
                })
                .setNeutralButton("Envoyer à l'IA", (d, w) -> sendMessage(message))
                .setNegativeButton("Annuler", null)
                .show();
    }

    private void runTask(TaskParser.Task task) {
        String result = tasks.run(task);
        appendMessage("assistant", result);
        status.setText(result);
    }

    /** Une tâche proposée par l'IA n'est jamais lancée sans accord. */
    private void confirmProposedTask(TaskParser.Task task) {
        if (isFinishing() || isDestroyed()) return;
        new AlertDialog.Builder(this)
                .setTitle("L'IA propose une tâche")
                .setMessage(task.describe())
                .setPositiveButton("Exécuter", (d, w) -> runTask(task))
                .setNegativeButton("Refuser", null)
                .show();
    }

    private void sendMessage(String message) {
        String endpoint = serverUrl.getText().toString().trim().replaceAll("/+$", "");
        if (!endpoint.startsWith("https://")) {
            status.setText("Configure d'abord une URL HTTPS vers le moteur CodeMaster.");
            return;
        }
        String key = apiKey.getText().toString().trim();
        messageInput.setText("");
        appendMessage("user", message);
        status.setText("CodeMaster réfléchit…");
        new Thread(() -> {
            HttpURLConnection connection = null;
            try {
                JSONObject payload = new JSONObject();
                payload.put("message", message);
                payload.put("conversation_id", conversationId);
                connection = (HttpURLConnection)new URL(endpoint + "/chat").openConnection();
                connection.setRequestMethod("POST");
                connection.setDoOutput(true);
                connection.setConnectTimeout(20000);
                connection.setReadTimeout(180000);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                connection.setRequestProperty("Accept", "application/json");
                if (!key.isEmpty()) connection.setRequestProperty("Authorization", "Bearer " + key);
                try (java.io.OutputStream out = connection.getOutputStream()) {
                    out.write(payload.toString().getBytes(StandardCharsets.UTF_8));
                }
                int responseCode = connection.getResponseCode();
                java.io.InputStream stream = responseCode >= 200 && responseCode < 300 ? connection.getInputStream() : connection.getErrorStream();
                String body;
                try (java.io.InputStream in = stream; java.io.ByteArrayOutputStream bytes = new java.io.ByteArrayOutputStream()) {
                    byte[] buffer = new byte[8192]; int count;
                    while ((count = in.read(buffer)) != -1) bytes.write(buffer, 0, count);
                    body = bytes.toString("UTF-8");
                }
                if (responseCode < 200 || responseCode >= 300) throw new Exception("HTTP " + responseCode + " : " + body);
                JSONObject result = new JSONObject(body);
                conversationId = result.optString("conversation_id", conversationId);
                getPreferences(0).edit().putString("conversation_id", conversationId).apply();
                String reply = result.optString("reply", "Le moteur n'a pas renvoyé de réponse.");
                String mode = result.optString("mode", "unknown");
                runOnUiThread(() -> {
                    appendMessage("assistant", reply);
                    status.setText("Réponse reçue · mode " + mode);
                    TaskParser.Task proposed = TaskParser.fromReply(reply);
                    if (proposed != null && proposed.type != TaskParser.Type.HELP) confirmProposedTask(proposed);
                });
            } catch (Exception e) {
                runOnUiThread(() -> status.setText("Connexion au moteur impossible : " + e.getMessage()));
            } finally { if (connection != null) connection.disconnect(); }
        }).start();
    }

    private void scheduleAutomaticSync() {
        Constraints constraints = new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
        PeriodicWorkRequest request = new PeriodicWorkRequest.Builder(ModelSyncWorker.class, 12, TimeUnit.HOURS)
                .setConstraints(constraints)
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.MINUTES)
                .build();
        WorkManager.getInstance(this).enqueueUniquePeriodicWork(PERIODIC, ExistingPeriodicWorkPolicy.KEEP, request);
    }

    private void enqueueSync() {
        OneTimeWorkRequest request = new OneTimeWorkRequest.Builder(ModelSyncWorker.class)
                .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS).build();
        WorkManager.getInstance(this).enqueue(request);
        status.setText("Synchronisation planifiée. Elle reprendra après le retour du réseau.");
    }

    private void startDeviceFlow() {
        String id = clientIdValue();
        if (id.isEmpty()) { status.setText("Le Client ID OAuth doit être renseigné dans l'application."); return; }
        status.setText("Demande d'autorisation GitHub…");
        new Thread(() -> {
            try {
                String body = "client_id=" + URLEncoder.encode(id, "UTF-8") + "&scope=repo";
                JSONObject device = post("https://github.com/login/device/code", body);
                String userCode = device.getString("user_code");
                String deviceCode = device.getString("device_code");
                String verify = device.getString("verification_uri");
                runOnUiThread(() -> { code.setText(userCode); status.setText("Ouvre " + verify + " et saisis ce code : " + userCode + "\nEn attente de validation…"); });
                long interval = device.optLong("interval", 5);
                long expires = System.currentTimeMillis() + device.optLong("expires_in", 900) * 1000L;
                while (System.currentTimeMillis() < expires) {
                    Thread.sleep(Math.max(5, interval) * 1000L);
                    JSONObject token = post("https://github.com/login/oauth/access_token",
                            "client_id=" + URLEncoder.encode(id, "UTF-8") + "&device_code=" + URLEncoder.encode(deviceCode, "UTF-8") + "&grant_type=urn:ietf:params:oauth:grant-type:device_code");
                    if (token.has("access_token")) {
                        vault.save(token.getString("access_token"));
                        runOnUiThread(() -> { status.setText("GitHub connecté. Première synchronisation…"); enqueueSync(); });
                        return;
                    }
                    String error = token.optString("error");
                    if ("slow_down".equals(error)) interval += 5;
                    else if ("access_denied".equals(error) || "expired_token".equals(error)) throw new Exception("Autorisation refusée ou expirée : " + error);
                }
                throw new Exception("Code GitHub expiré. Réessaie.");
            } catch (Exception e) { runOnUiThread(() -> status.setText("Connexion GitHub impossible : " + e.getMessage())); }
        }).start();
    }

    private String clientIdValue() {
        return clientId == null ? getPreferences(0).getString("github_client_id", "") : clientId.getText().toString().trim();
    }

    private JSONObject post(String endpoint, String body) throws Exception {
        HttpURLConnection c = (HttpURLConnection)new URL(endpoint).openConnection();
        c.setRequestMethod("POST"); c.setDoOutput(true); c.setConnectTimeout(20000); c.setReadTimeout(30000);
        c.setRequestProperty("Accept", "application/json");
        c.setRequestProperty("Content-Type", "application/x-www-form-urlencoded");
        try (java.io.OutputStream out = c.getOutputStream()) { out.write(body.getBytes(StandardCharsets.UTF_8)); }
        int responseCode = c.getResponseCode();
        java.io.InputStream in = responseCode >= 200 && responseCode < 300 ? c.getInputStream() : c.getErrorStream();
        try (java.io.InputStream stream = in; java.io.ByteArrayOutputStream bytes = new java.io.ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096]; int count;
            while ((count = stream.read(buffer)) != -1) bytes.write(buffer, 0, count);
            return new JSONObject(bytes.toString("UTF-8"));
        } finally { c.disconnect(); }
    }
}
