package com.codemaster.cybersync;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.UUID;

public final class ConversationTrainer {
    private final File datasetFile;

    public ConversationTrainer(Context context) {
        File directory = new File(context.getFilesDir(), "training-candidates");
        if (!directory.exists() && !directory.mkdirs()) {
            throw new IllegalStateException("Impossible de créer le dossier des exemples");
        }
        datasetFile = new File(directory, "conversation-candidates.jsonl");
    }

    public synchronized int save(String userText, String assistantText, String correctedAnswer,
                                 String domain, boolean confirmedGood, boolean privacyReviewed) throws Exception {
        if (userText == null || userText.trim().isEmpty()) throw new IllegalArgumentException("Message utilisateur manquant");
        if (assistantText == null || assistantText.trim().isEmpty()) throw new IllegalArgumentException("Réponse CodeMaster manquante");
        String answer = correctedAnswer == null ? "" : correctedAnswer.trim();
        if (!privacyReviewed) throw new IllegalArgumentException("Confirme que l’exemple est fictif/anonymisé et sans secret");
        if (!confirmedGood && answer.isEmpty()) {
            throw new IllegalArgumentException("Ajoute une réponse corrigée avant l'enregistrement");
        }
        if (containsSensitiveMarker(userText) || containsSensitiveMarker(assistantText) || containsSensitiveMarker(answer)) {
            throw new IllegalArgumentException("Contenu potentiellement sensible : retire les secrets et données personnelles");
        }

        JSONObject example = new JSONObject();
        example.put("id", "cm_" + UUID.randomUUID().toString().replace("-", ""));
        JSONArray messages = new JSONArray();
        messages.put(new JSONObject().put("role", "user").put("content", userText.trim()));
        messages.put(new JSONObject().put("role", "assistant").put("content", answer.isEmpty() ? assistantText.trim() : answer));
        example.put("messages", messages);
        JSONObject metadata = new JSONObject();
        metadata.put("domain", domain == null || domain.trim().isEmpty() ? "general" : domain.trim());
        metadata.put("source", "android_user_review");
        metadata.put("status", "candidate");
        metadata.put("human_confirmed", true);
        metadata.put("answer_type", answer.isEmpty() ? "user_confirmed" : "user_corrected");
        metadata.put("created_at", new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).format(new Date()));
        metadata.put("sensitive_data_reviewed", true);
        example.put("metadata", metadata);

        try (FileOutputStream output = new FileOutputStream(datasetFile, true)) {
            output.write((example.toString() + "\n").getBytes(StandardCharsets.UTF_8));
            output.getFD().sync();
        }
        return count();
    }

    public synchronized int count() throws Exception {
        if (!datasetFile.isFile()) return 0;
        try (java.io.BufferedReader reader = new java.io.BufferedReader(
                new java.io.InputStreamReader(new java.io.FileInputStream(datasetFile), StandardCharsets.UTF_8))) {
            int lines = 0;
            while (reader.readLine() != null) lines++;
            return lines;
        }
    }

    public File getDatasetFile() {
        return datasetFile;
    }

    private boolean containsSensitiveMarker(String value) {
        if (value == null) return false;
        String text = value.toLowerCase(Locale.ROOT);
        String[] markers = {"password", "mot de passe", "pin:", "otp:", "access_token", "refresh_token",
                "api_key", "secret=", "bearer ", "client_secret", "private_key"};
        for (String marker : markers) {
            if (text.contains(marker)) return true;
        }
        return false;
    }
}
