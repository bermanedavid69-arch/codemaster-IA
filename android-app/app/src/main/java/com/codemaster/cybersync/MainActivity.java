package com.codemaster.cybersync;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CheckBox;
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
    private Spinner modeSpinner, trainingQuality, trainingDomain;
    private EditText trainingCorrection;
    private CheckBox trainingPrivacyReview;
    private ConversationTrainer conversationTrainer;
    private TextView status, transcript;
    private ScrollView chatScroll;
    private TokenVault vault;
    private String conversationId;
    private static final String PERIODIC = "codemaster_automatic_model_sync";
    private static final String PREFS = "codemaster_chat";
    private static final String HISTORY = "history";

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        vault = new TokenVault(this);
        conversationTrainer = new ConversationTrainer(this);
        conversationId = getPreferences(0).getString("conversation_id", UUID.randomUUID().toString());
        buildUi();
        restoreHistory();
        status.setText("Mode hybride prêt. Le moteur local llama.cpp est intégré à l’APK ; télécharge une version GGUF pour discuter hors ligne.");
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
        modeSpinner = new Spinner(this);
        String[] modes = {"Hybride : distant puis moteur intégré", "Moteur distant CodeMaster", "Moteur local hors ligne"};
        ArrayAdapter<String> modeAdapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, modes);
        modeAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        modeSpinner.setAdapter(modeAdapter);
        modeSpinner.setSelection(getPreferences(0).getInt("engine_mode", 0));
        connection.addView(modeSpinner);
        apiKey = new EditText(this);
        apiKey.setSingleLine(true);
        apiKey.setHint("Clé API du moteur (si configurée)");
        apiKey.setInputType(129);
        connection.addView(apiKey);
        Button saveServer = button("Enregistrer le serveur");
        saveServer.setOnClickListener(v -> {
            String endpoint = serverUrl.getText().toString().trim().replaceAll("/+$", "");
            int selectedMode = modeSpinner.getSelectedItemPosition();
            if ((selectedMode == 1 && !endpoint.startsWith("https://"))
                    || (selectedMode == 0 && !endpoint.isEmpty() && !endpoint.startsWith("https://"))) {
                status.setText("Le mode distant nécessite une adresse HTTPS. En mode hybride, tu peux laisser le serveur vide pour utiliser directement le moteur local.");
                return;
            }
            getPreferences(0).edit()
                    .putString("server_url", endpoint)
                    .putInt("engine_mode", selectedMode)
                    .apply();
            status.setText("Configuration enregistrée. Le mode local utilise le moteur intégré.");
        });
        connection.addView(saveServer);
        Button loadLocal = button("Charger le modèle local hors ligne");
        loadLocal.setOnClickListener(v -> loadLocalModel());
        connection.addView(loadLocal);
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

        root.addView(text("Mode apprentissage — tu peux corriger CodeMaster", 18, true));
        root.addView(text("Rien n'est envoyé automatiquement à l'entraînement. Chaque exemple reste privé sur le téléphone jusqu'à ton export et ta validation.", 12, false));
        trainingQuality = new Spinner(this);
        String[] qualityOptions = {"Je confirme que la réponse est correcte", "La réponse doit être corrigée"};
        ArrayAdapter<String> qualityAdapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, qualityOptions);
        qualityAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        trainingQuality.setAdapter(qualityAdapter);
        root.addView(trainingQuality);
        trainingDomain = new Spinner(this);
        String[] domainOptions = {"mobile_money_security", "cybersecurity_defensive", "android", "programming", "general"};
        ArrayAdapter<String> domainAdapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, domainOptions);
        domainAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        trainingDomain.setAdapter(domainAdapter);
        root.addView(trainingDomain);
        trainingCorrection = new EditText(this);
        trainingCorrection.setHint("Correction ou réponse idéale (obligatoire si la réponse est incorrecte)");
        trainingCorrection.setMinLines(2);
        trainingCorrection.setMaxLines(5);
        root.addView(trainingCorrection);
        trainingPrivacyReview = new CheckBox(this);
        trainingPrivacyReview.setText("Je confirme que l'exemple est fictif/anonymisé et ne contient aucun numéro, compte, PIN, OTP, jeton ou donnée client réelle.");
        root.addView(trainingPrivacyReview);
        Button saveExample = button("Enregistrer cet échange comme exemple");
        saveExample.setOnClickListener(v -> saveTrainingExample());
        root.addView(saveExample);
        Button shareExamples = button("Exporter les exemples validés");
        shareExamples.setOnClickListener(v -> shareTrainingExamples());
        root.addView(shareExamples);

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

    private void saveTrainingExample() {
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            if (history.length() < 2) {
                status.setText("Il faut d'abord avoir un échange complet avec CodeMaster.");
                return;
            }
            JSONObject lastItem = history.getJSONObject(history.length() - 1);
            JSONObject previousItem = history.getJSONObject(history.length() - 2);
            if (!"assistant".equals(lastItem.optString("role")) || !"user".equals(previousItem.optString("role"))) {
                status.setText("Attends une réponse de CodeMaster avant d'enregistrer cet échange.");
                return;
            }
            String lastUser = previousItem.optString("content");
            String lastAssistant = lastItem.optString("content");
            boolean confirmedGood = trainingQuality.getSelectedItemPosition() == 0;
            String correction = trainingCorrection.getText().toString();
            int count = conversationTrainer.save(lastUser, lastAssistant, correction,
                    String.valueOf(trainingDomain.getSelectedItem()), confirmedGood, trainingPrivacyReview.isChecked());
            trainingCorrection.setText("");
            trainingPrivacyReview.setChecked(false);
            status.setText("Exemple enregistré en privé sur le téléphone. Total : " + count
                    + ". Il reste candidat et ne modifie pas les poids du modèle.");
        } catch (Exception e) {
            status.setText("Exemple non enregistré : " + e.getMessage());
        }
    }

    private void shareTrainingExamples() {
        try {
            java.io.File file = conversationTrainer.getDatasetFile();
            if (!file.isFile() || file.length() == 0) {
                status.setText("Aucun exemple à exporter.");
                return;
            }
            if (file.length() > 200000) {
                status.setText("Corpus trop volumineux pour un partage direct. Exporte-le depuis le dossier privé de l'application.");
                return;
            }
            StringBuilder content = new StringBuilder();
            try (java.io.BufferedReader reader = new java.io.BufferedReader(
                    new java.io.InputStreamReader(new java.io.FileInputStream(file), StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) content.append(line).append("\n");
            }
            Intent share = new Intent(Intent.ACTION_SEND);
            share.setType("text/plain");
            share.putExtra(Intent.EXTRA_SUBJECT, "CodeMaster — exemples de conversation candidats");
            share.putExtra(Intent.EXTRA_TEXT, content.toString());
            startActivity(Intent.createChooser(share, "Exporter les exemples pour revue"));
            status.setText("Vérifie encore l'absence de données confidentielles avant tout envoi.");
        } catch (Exception e) {
            status.setText("Export impossible : " + e.getMessage());
        }
    }

    private void sendMessage() {
        String message = messageInput.getText().toString().trim();
        if (message.isEmpty()) return;
        String remote = serverUrl.getText().toString().trim().replaceAll("/+$", "");
        int mode = modeSpinner.getSelectedItemPosition();
        if ((mode == 1 && !remote.startsWith("https://"))
                || (mode == 0 && !remote.isEmpty() && !remote.startsWith("https://"))) {
            status.setText("Le mode distant nécessite une URL HTTPS. En mode hybride, laisse le serveur vide pour utiliser le moteur local.");
            return;
        }
        String key = apiKey.getText().toString().trim();
        messageInput.setText("");
        appendMessage("user", message);
        status.setText("CodeMaster prépare une réponse…");
        new Thread(() -> {
            try {
                String reply;
                String responseMode;
                if (mode == 1) {
                    JSONObject result = callRemote(remote, key, message);
                    reply = result.optString("reply", "Le moteur distant n'a pas renvoyé de réponse.");
                    responseMode = "distant";
                    conversationId = result.optString("conversation_id", conversationId);
                } else if (mode == 2) {
                    reply = callLocal(message);
                    responseMode = "local";
                } else {
                    try {
                        JSONObject result = callRemote(remote, key, message);
                        reply = result.optString("reply", "Le moteur distant n'a pas renvoyé de réponse.");
                        responseMode = "distant";
                        conversationId = result.optString("conversation_id", conversationId);
                    } catch (Exception remoteError) {
                        reply = callLocal(message);
                        responseMode = "local (secours après erreur distante)";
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

    private JSONObject callRemote(String endpoint, String key, String message) throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("message", message);
        payload.put("conversation_id", conversationId);
        return postJson(endpoint + "/chat", payload, key);
    }

    private String callLocal(String message) throws Exception {
        java.io.File root = new java.io.File(getFilesDir(), "models");
        java.io.File active = new java.io.File(root, "active_model.json");
        if (!active.isFile()) {
            throw new Exception("Aucun modèle GGUF n'est installé. Connecte GitHub puis télécharge le modèle, ou attends la publication du premier modèle mobile.");
        }
        JSONObject metadata = new JSONObject(new String(java.nio.file.Files.readAllBytes(active.toPath()), StandardCharsets.UTF_8));
        String version = metadata.getString("model_version");
        String filename = metadata.getString("model_asset");
        if (!version.matches("[A-Za-z0-9._-]{1,80}") || !filename.matches("[A-Za-z0-9._-]{1,160}\\.gguf")) {
            throw new SecurityException("Métadonnées du modèle local invalides.");
        }
        java.io.File modelFile = new java.io.File(new java.io.File(root, version), filename);
        if (!modelFile.isFile() || modelFile.length() < 1024 * 1024) {
            throw new Exception("Fichier GGUF absent ou incomplet. Relance le téléchargement du modèle.");
        }
        LocalLlamaEngine.loadModel(modelFile.getAbsolutePath(), 4, 2048);

        String systemPrompt = "Tu es CodeMaster AI, un assistant conversationnel utile, rigoureux et fluent en français et en anglais. Tu aides en programmation, cybersécurité défensive et autorisée, apprentissage et questions générales. Explique clairement, demande une précision si nécessaire, distingue les faits des hypothèses et n'invente jamais des résultats d'actions. Pour les actions sur des appareils, comptes ou services, demande une autorisation explicite avant toute exécution. En cybersécurité, privilégie l'audit autorisé, la prévention, la détection et la remédiation.";
        StringBuilder prompt = new StringBuilder();
        prompt.append("<|im_start|>system\n").append(systemPrompt).append("<|im_end|>\n");
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            int first = Math.max(0, history.length() - 12);
            for (int i = first; i < history.length(); i++) {
                JSONObject item = history.getJSONObject(i);
                String role = item.optString("role", "");
                if (!"user".equals(role) && !"assistant".equals(role)) continue;
                String content = item.optString("content", "");
                if (content.isEmpty()) continue;
                prompt.append("<|im_start|>").append(role).append("\n")
                        .append(content).append("<|im_end|>\n");
            }
        } catch (Exception historyError) {
            prompt.append("<|im_start|>user\n").append(message).append("<|im_end|>\n");
        }
        prompt.append("<|im_start|>assistant\n");
        return LocalLlamaEngine.complete(prompt.toString(), 384);
    }

    private void loadLocalModel() {
        if (!LocalLlamaEngine.isAvailable()) {
            status.setText("Moteur natif indisponible : " + LocalLlamaEngine.availabilityError());
            return;
        }
        status.setText("Chargement du modèle local…");
        new Thread(() -> {
            try {
                String result = callLocal("Réponds uniquement : CodeMaster est prêt.");
                runOnUiThread(() -> status.setText("Modèle chargé et moteur opérationnel. Test local : " + result));
            } catch (Exception e) {
                runOnUiThread(() -> status.setText("Chargement local impossible : " + e.getMessage()));
            }
        }).start();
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
