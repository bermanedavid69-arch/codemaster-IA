package com.codemaster.cybersync;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.TextView;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import com.codemaster.cybersync.engine.LocalEngine;
import java.io.File;
import java.io.FileOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private EditText clientId, code, serverUrl, localUrl, apiKey, messageInput;
    private Spinner modeSpinner;
    private TextView status, transcript;
    private ScrollView chatScroll;
    private TokenVault vault;
    private String conversationId;
    private static final String PERIODIC = "codemaster_automatic_model_sync";
    private static final String PREFS = "codemaster_chat";
    private static final String HISTORY = "history";
    private static final int PICK_MODEL = 4207;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        vault = new TokenVault(this);
        conversationId = getPreferences(0).getString("conversation_id", UUID.randomUUID().toString());
        buildUi();
        restoreHistory();
        status.setText(localModelStatus());
        try {
            if (vault.read() != null) {
                try {
                    scheduleAutomaticSync();
                    status.append("\nGitHub est connecté : les mises à jour du modèle sont planifiées.");
                } catch (RuntimeException syncError) {
                    status.append("\nGitHub est connecté. Synchronisation automatique indisponible pour le moment.");
                }
            }
        } catch (Exception authError) {
            status.append("\nSession GitHub à renouveler.");
        }
    }

    private String localModelStatus() {
        File model = LocalEngine.activeModel(this);
        if (model != null) {
            return "Modèle local actif : " + model.getParentFile().getName() + " (fonctionne sans Internet).";
        }
        return "Aucun modèle local. Touche « Importer un modèle (.gguf) » ou synchronise-le via GitHub.";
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
        Button b = new Button(this); b.setText(label); b.setMinHeight(dp(48)); b.setAllCaps(false); return b;
    }

    private boolean localUsable(String local) {
        return LocalEngine.hasActiveModel(this) || local.startsWith("http://localhost:") || local.startsWith("https://");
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
        localUrl = new EditText(this);
        localUrl.setSingleLine(true);
        localUrl.setHint("Moteur local llama.cpp (http://localhost:8080)");
        localUrl.setText(getPreferences(0).getString("local_url", "http://localhost:8080"));
        connection.addView(localUrl);
        modeSpinner = new Spinner(this);
        String[] modes = {"Hybride : distant puis local", "Moteur distant CodeMaster", "Moteur local (intégré, hors ligne)"};
        ArrayAdapter<String> modeAdapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, modes);
        modeAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        modeSpinner.setAdapter(modeAdapter);
        modeSpinner.setSelection(getPreferences(0).getInt("engine_mode", 2));
        connection.addView(modeSpinner);
        apiKey = new EditText(this);
        apiKey.setSingleLine(true);
        apiKey.setHint("Clé API du moteur (si configurée)");
        apiKey.setInputType(129);
        connection.addView(apiKey);
        Button saveServer = button("Enregistrer le serveur");
        saveServer.setOnClickListener(v -> {
            String endpoint = serverUrl.getText().toString().trim().replaceAll("/+$", "");
            String local = localUrl.getText().toString().trim().replaceAll("/+$", "");
            int selectedMode = modeSpinner.getSelectedItemPosition();
            boolean remoteOk = endpoint.startsWith("https://");
            if (selectedMode == 1 && !remoteOk) {
                status.setText("Le mode distant nécessite une adresse HTTPS.");
                return;
            }
            if (selectedMode == 0 && !endpoint.isEmpty() && !remoteOk) {
                status.setText("L'adresse du moteur distant doit être en HTTPS (ou laissée vide).");
                return;
            }
            if (selectedMode != 1 && !local.isEmpty() && !(local.startsWith("http://localhost:") || local.startsWith("https://"))) {
                status.setText("Le moteur llama.cpp externe doit utiliser localhost en HTTP ou une URL HTTPS.");
                return;
            }
            getPreferences(0).edit()
                    .putString("server_url", endpoint)
                    .putString("local_url", local)
                    .putInt("engine_mode", selectedMode)
                    .apply();
            status.setText("Configuration enregistrée.");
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
        send.setOnClickListener(v -> sendMessage());
        composer.addView(send);
        root.addView(composer);

        Button newChat = button("Nouvelle conversation");
        newChat.setOnClickListener(v -> newConversation());
        root.addView(newChat);
        Button importModel = button("Importer un modèle (.gguf) depuis le téléphone");
        importModel.setOnClickListener(v -> {
            Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType("*/*");
            startActivityForResult(pick, PICK_MODEL);
        });
        root.addView(importModel);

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
        ScrollView page = new ScrollView(this);
        page.addView(root, new ScrollView.LayoutParams(-1, -2));
        setContentView(page, new ViewGroup.LayoutParams(-1, -1));
    }

    private void newConversation() {
        getPreferences(0).edit().remove(HISTORY).putString("conversation_id", UUID.randomUUID().toString()).apply();
        conversationId = UUID.randomUUID().toString();
        restoreHistory();
        status.setText("Nouvelle conversation.");
        new Thread(LocalEngine::newConversation).start();
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == PICK_MODEL && resultCode == RESULT_OK && data != null && data.getData() != null) {
            importModel(data.getData());
        }
    }

    /** Copie un fichier .gguf choisi par l'utilisateur dans le stockage privé de l'appli et l'active. */
    private void importModel(Uri uri) {
        status.setText("Import du modèle en cours… (ne ferme pas l'application)");
        new Thread(() -> {
            File partial = null;
            try {
                long free = getFilesDir().getUsableSpace();
                if (free < 1_300_000_000L) throw new Exception("Espace libre insuffisant (" + (free / 1_000_000) + " Mo). Il faut environ 1,3 Go.");
                String version = "manual-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date());
                File root = new File(getFilesDir(), "models");
                File dir = new File(root, version);
                if (!dir.mkdirs()) throw new Exception("Impossible de créer le dossier du modèle.");
                partial = new File(dir, "model.gguf.part");
                File model = new File(dir, "model.gguf");
                MessageDigest digest = MessageDigest.getInstance("SHA-256");
                long copied = 0;
                long lastShown = 0;
                try (java.io.InputStream in = getContentResolver().openInputStream(uri);
                     FileOutputStream out = new FileOutputStream(partial)) {
                    if (in == null) throw new Exception("Fichier illisible.");
                    byte[] buffer = new byte[1024 * 256];
                    int n;
                    while ((n = in.read(buffer)) != -1) {
                        if (copied == 0) {
                            if (n < 4 || buffer[0] != 'G' || buffer[1] != 'G' || buffer[2] != 'U' || buffer[3] != 'F')
                                throw new Exception("Ce fichier n'est pas un modèle GGUF.");
                        }
                        out.write(buffer, 0, n);
                        digest.update(buffer, 0, n);
                        copied += n;
                        if (copied - lastShown >= 50_000_000L) {
                            lastShown = copied;
                            final long shown = copied / 1_000_000;
                            runOnUiThread(() -> status.setText("Import du modèle : " + shown + " Mo copiés…"));
                        }
                    }
                    out.getFD().sync();
                }
                if (copied < 50L * 1024 * 1024) throw new Exception("Fichier trop petit pour être un modèle.");
                if (!partial.renameTo(model)) throw new Exception("Finalisation de l'import impossible.");
                StringBuilder hex = new StringBuilder();
                for (byte b : digest.digest()) hex.append(String.format("%02x", b));
                JSONObject active = new JSONObject();
                active.put("model_version", version);
                active.put("model_asset", "model.gguf");
                active.put("sha256", hex.toString());
                active.put("specialization", "import manuel");
                File temp = new File(root, "active_model.json.tmp");
                try (FileOutputStream out = new FileOutputStream(temp)) {
                    out.write(active.toString(2).getBytes(StandardCharsets.UTF_8));
                    out.getFD().sync();
                }
                File pointer = new File(root, "active_model.json");
                try {
                    Files.move(temp.toPath(), pointer.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
                } catch (AtomicMoveNotSupportedException unsupported) {
                    Files.move(temp.toPath(), pointer.toPath(), StandardCopyOption.REPLACE_EXISTING);
                }
                final long total = copied / 1_000_000;
                runOnUiThread(() -> status.setText("Modèle importé (" + total + " Mo) et activé. Choisis le mode « Moteur local (intégré) » puis écris un message. Le premier message est plus lent : le modèle se charge."));
            } catch (Exception e) {
                if (partial != null) partial.delete();
                final String message = e.getMessage();
                runOnUiThread(() -> status.setText("Import impossible : " + message));
            }
        }).start();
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

    private void sendMessage() {
        String message = messageInput.getText().toString().trim();
        if (message.isEmpty()) return;
        String remote = serverUrl.getText().toString().trim().replaceAll("/+$", "");
        String local = localUrl.getText().toString().trim().replaceAll("/+$", "");
        int mode = modeSpinner.getSelectedItemPosition();
        boolean remoteOk = remote.startsWith("https://");
        if (mode == 1 && !remoteOk) {
            status.setText("Configure une URL HTTPS pour le moteur distant.");
            return;
        }
        if (mode == 2 && !localUsable(local)) {
            status.setText("Aucun moteur local : importe un modèle .gguf, ou lance llama.cpp sur localhost:8080.");
            return;
        }
        if (mode == 0 && !remoteOk && !localUsable(local)) {
            status.setText("Configure une URL HTTPS distante, ou importe un modèle .gguf pour le mode local.");
            return;
        }
        String key = apiKey.getText().toString().trim();
        messageInput.setText("");
        appendMessage("user", message);
        status.setText(LocalEngine.hasActiveModel(this) && mode != 1
                ? "CodeMaster réfléchit… (le premier message charge le modèle, cela peut prendre une minute)"
                : "CodeMaster prépare une réponse…");
        new Thread(() -> {
            try {
                String reply;
                String responseMode;
                if (mode == 1) {
                    JSONObject result = callRemote(remote, key, message);
                    reply = result.optString("reply", "Le moteur distant n'a pas renvoyé de réponse.");
                    responseMode = "distant";
                    conversationId = result.optString("conversation_id", conversationId);
                } else if (mode == 2 || !remoteOk) {
                    reply = callLocal(local, message);
                    responseMode = localLabel();
                } else {
                    try {
                        JSONObject result = callRemote(remote, key, message);
                        reply = result.optString("reply", "Le moteur distant n'a pas renvoyé de réponse.");
                        responseMode = "distant";
                        conversationId = result.optString("conversation_id", conversationId);
                    } catch (Exception remoteError) {
                        reply = callLocal(local, message);
                        responseMode = localLabel() + " (secours après erreur distante)";
                    }
                }
                getPreferences(0).edit().putString("conversation_id", conversationId).apply();
                final String finalReply = reply;
                final String finalMode = responseMode;
                runOnUiThread(() -> {
                    appendMessage("assistant", finalReply);
                    status.setText("Réponse reçue · moteur " + finalMode);
                });
            } catch (Exception e) {
                runOnUiThread(() -> status.setText("Aucun moteur disponible : " + e.getMessage()));
            }
        }).start();
    }

    private String localLabel() {
        return LocalEngine.hasActiveModel(this) ? "local intégré" : "local llama.cpp";
    }

    private JSONObject callRemote(String endpoint, String key, String message) throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("message", message);
        payload.put("conversation_id", conversationId);
        return postJson(endpoint + "/chat", payload, key);
    }

    private String callEmbedded(String message) throws Exception {
        String reply = LocalEngine.chat(this, message, 512, (piece, count) -> {
            if (count % 8 == 0) runOnUiThread(() -> status.setText("Réponse en cours… " + count + " jetons"));
        });
        return reply.isEmpty() ? "Réponse vide du modèle." : reply;
    }

    private String callLocal(String endpoint, String message) throws Exception {
        if (LocalEngine.hasActiveModel(this)) return callEmbedded(message);
        JSONArray messages = new JSONArray();
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            int first = Math.max(0, history.length() - 24);
            for (int i = first; i < history.length(); i++) {
                JSONObject item = history.getJSONObject(i);
                JSONObject entry = new JSONObject();
                entry.put("role", item.optString("role", "user"));
                entry.put("content", item.optString("content", ""));
                messages.put(entry);
            }
        } catch (Exception ignored) {
            JSONObject entry = new JSONObject();
            entry.put("role", "user");
            entry.put("content", message);
            messages.put(entry);
        }
        JSONObject payload = new JSONObject();
        payload.put("model", "codemaster");
        payload.put("messages", messages);
        payload.put("stream", false);
        JSONObject result = postJson(endpoint + "/v1/chat/completions", payload, "");
        JSONArray choices = result.optJSONArray("choices");
        if (choices == null || choices.length() == 0) throw new Exception("Le moteur local n'a renvoyé aucun choix.");
        return choices.getJSONObject(0).getJSONObject("message").optString("content", "Réponse locale vide.");
    }

    private JSONObject postJson(String endpoint, JSONObject payload, String key) throws Exception {
        HttpURLConnection c = (HttpURLConnection)new URL(endpoint).openConnection();
        try {
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setConnectTimeout(12000);
            c.setReadTimeout(180000);
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            c.setRequestProperty("Accept", "application/json");
            if (key != null && !key.isEmpty()) c.setRequestProperty("Authorization", "Bearer " + key);
            try (java.io.OutputStream out = c.getOutputStream()) {
                out.write(payload.toString().getBytes(StandardCharsets.UTF_8));
            }
            int responseCode = c.getResponseCode();
            java.io.InputStream stream = responseCode >= 200 && responseCode < 300 ? c.getInputStream() : c.getErrorStream();
            String body;
            try (java.io.InputStream in = stream; java.io.ByteArrayOutputStream bytes = new java.io.ByteArrayOutputStream()) {
                byte[] buffer = new byte[8192];
                int count;
                while ((count = in.read(buffer)) != -1) bytes.write(buffer, 0, count);
                body = bytes.toString("UTF-8");
            }
            if (responseCode < 200 || responseCode >= 300) throw new Exception("HTTP " + responseCode + " : " + body);
            return new JSONObject(body);
        } finally {
            c.disconnect();
        }
    }

    private void scheduleAutomaticSync() {
        Constraints constraints = new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
        PeriodicWorkRequest request = new PeriodicWorkRequest.Builder(ModelSyncWorker.class, 12, TimeUnit.HOURS)
                .setConstraints(constraints)
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.MINUTES)
                .build();
        WorkManager.getInstance(getApplicationContext()).enqueueUniquePeriodicWork(PERIODIC, ExistingPeriodicWorkPolicy.KEEP, request);
    }

    private void enqueueSync() {
        try {
            OneTimeWorkRequest request = new OneTimeWorkRequest.Builder(ModelSyncWorker.class)
                    .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                    .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS).build();
            WorkManager.getInstance(getApplicationContext()).enqueue(request);
            status.setText("Synchronisation planifiée. Elle reprendra après le retour du réseau.");
        } catch (RuntimeException e) {
            status.setText("Synchronisation indisponible : " + e.getMessage());
        }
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
