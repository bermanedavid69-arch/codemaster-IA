package com.codemaster.cybersync;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;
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
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private static final int BG = Color.parseColor("#0E0E10");
    private static final int SURFACE = Color.parseColor("#1B1B1F");
    private static final int BUBBLE_USER = Color.parseColor("#2B2B31");
    private static final int TEXT = Color.parseColor("#ECECEF");
    private static final int MUTED = Color.parseColor("#8C8C96");
    private static final int CODE_BG = Color.parseColor("#26262C");
    private static final int ERROR = Color.parseColor("#FF8A80");

    private static final String PERIODIC = "codemaster_automatic_model_sync";
    private static final String HISTORY = "history";
    private static final int PICK_MODEL = 4207;

    private LinearLayout chatPage, messagesBox, emptyState;
    private ScrollView chatScroll, settingsPage;
    private EditText input, clientId, code, serverUrl, localUrl, apiKey;
    private Spinner modeSpinner;
    private TextView status, subtitle, sendButton, modelInfo, currentAssistantView;
    private ModelVersionsView versionsView;
    private PolicyView policyView;
    private BehaviorView behaviorView;
    private TokenVault vault;
    private String conversationId;
    private volatile boolean generating;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final StringBuilder streamBuffer = new StringBuilder();
    private boolean renderPending;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        vault = new TokenVault(this);
        conversationId = getPreferences(0).getString("conversation_id", UUID.randomUUID().toString());
        buildUi();
        restoreHistory();
        refreshSubtitle();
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

    @Override protected void onResume() {
        super.onResume();
        if (subtitle != null && !generating) refreshSubtitle();
        if (versionsView != null && settingsPage != null && settingsPage.getVisibility() == View.VISIBLE) {
            versionsView.refresh();
        }
    }

    // ------------------------------------------------------------------ outils d'interface

    private int dp(float value) { return (int)(value * getResources().getDisplayMetrics().density); }

    private GradientDrawable rounded(int color, float radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radiusDp));
        return d;
    }

    private TextView label(String value, int sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextSize(sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(null, Typeface.BOLD);
        return t;
    }

    private EditText field(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setHintTextColor(MUTED);
        e.setTextColor(TEXT);
        e.setSingleLine(true);
        e.setBackground(rounded(SURFACE, 12));
        e.setPadding(dp(14), dp(12), dp(14), dp(12));
        return e;
    }

    private Button flatButton(String text) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(TEXT);
        b.setMinHeight(dp(48));
        b.setBackground(rounded(SURFACE, 12));
        return b;
    }

    private LinearLayout.LayoutParams params(int width, int height, int topDp) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(width, height);
        p.topMargin = dp(topDp);
        return p;
    }

    private void tell(String message) {
        status.setText(message);
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    private void hideKeyboard() {
        InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
        if (imm != null && getCurrentFocus() != null) imm.hideSoftInputFromWindow(getCurrentFocus().getWindowToken(), 0);
    }

    private void buildUi() {
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        View decor = getWindow().getDecorView();
        decor.setSystemUiVisibility(decor.getSystemUiVisibility()
                & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR & ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(BG);
        buildChatPage();
        buildSettingsPage();
        frame.addView(chatPage, new FrameLayout.LayoutParams(-1, -1));
        frame.addView(settingsPage, new FrameLayout.LayoutParams(-1, -1));
        settingsPage.setVisibility(View.GONE);
        setContentView(frame);
    }

    // ------------------------------------------------------------------ page de discussion

    private void buildChatPage() {
        chatPage = new LinearLayout(this);
        chatPage.setOrientation(LinearLayout.VERTICAL);
        chatPage.setBackgroundColor(BG);

        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setPadding(dp(14), dp(8), dp(8), dp(8));
        LinearLayout titles = new LinearLayout(this);
        titles.setOrientation(LinearLayout.VERTICAL);
        TextView appTitle = label("CodeMaster", 18, TEXT, true);
        appTitle.setSingleLine(true);
        titles.addView(appTitle);
        subtitle = label("", 11, MUTED, false);
        subtitle.setSingleLine(true);
        subtitle.setEllipsize(TextUtils.TruncateAt.END);
        titles.addView(subtitle);
        top.addView(titles, new LinearLayout.LayoutParams(0, -2, 1f));
        TextView newChat = label("Nouveau", 13, TEXT, false);
        newChat.setPadding(dp(10), dp(7), dp(10), dp(7));
        newChat.setBackground(rounded(SURFACE, 16));
        newChat.setOnClickListener(v -> newConversation());
        top.addView(newChat, new LinearLayout.LayoutParams(-2, -2));
        TextView settings = label("Réglages", 13, TEXT, false);
        settings.setPadding(dp(10), dp(7), dp(10), dp(7));
        settings.setBackground(rounded(SURFACE, 16));
        settings.setOnClickListener(v -> showSettings());
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-2, -2);
        sp.leftMargin = dp(6);
        top.addView(settings, sp);
        chatPage.addView(top, new LinearLayout.LayoutParams(-1, -2));

        chatScroll = new ScrollView(this);
        chatScroll.setFillViewport(true);
        messagesBox = new LinearLayout(this);
        messagesBox.setOrientation(LinearLayout.VERTICAL);
        messagesBox.setPadding(dp(14), dp(6), dp(14), dp(14));
        chatScroll.addView(messagesBox, new ScrollView.LayoutParams(-1, -2));
        chatPage.addView(chatScroll, new LinearLayout.LayoutParams(-1, 0, 1f));

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.BOTTOM);
        bar.setPadding(dp(12), dp(8), dp(12), dp(12));
        input = new EditText(this);
        input.setHint("Pose ta question…");
        input.setHintTextColor(MUTED);
        input.setTextColor(TEXT);
        input.setTextSize(16);
        input.setMinLines(1);
        input.setMaxLines(5);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        input.setBackground(rounded(SURFACE, 24));
        input.setPadding(dp(18), dp(12), dp(18), dp(12));
        bar.addView(input, new LinearLayout.LayoutParams(0, -2, 1f));
        sendButton = new TextView(this);
        sendButton.setText("\u2191");
        sendButton.setTextSize(22);
        sendButton.setTypeface(null, Typeface.BOLD);
        sendButton.setTextColor(BG);
        sendButton.setGravity(Gravity.CENTER);
        GradientDrawable circle = new GradientDrawable();
        circle.setShape(GradientDrawable.OVAL);
        circle.setColor(Color.WHITE);
        sendButton.setBackground(circle);
        sendButton.setOnClickListener(v -> {
            if (generating) LocalEngine.stop();
            else sendMessage();
        });
        LinearLayout.LayoutParams sendParams = new LinearLayout.LayoutParams(dp(46), dp(46));
        sendParams.leftMargin = dp(8);
        bar.addView(sendButton, sendParams);
        chatPage.addView(bar, new LinearLayout.LayoutParams(-1, -2));
    }

    private void showSettings() {
        hideKeyboard();
        refreshModelInfo();
        policyView.refresh();
        chatPage.setVisibility(View.GONE);
        settingsPage.setVisibility(View.VISIBLE);
    }

    private void showChat() {
        hideKeyboard();
        settingsPage.setVisibility(View.GONE);
        chatPage.setVisibility(View.VISIBLE);
        refreshSubtitle();
    }

    @Override public void onBackPressed() {
        if (settingsPage.getVisibility() == View.VISIBLE) showChat();
        else super.onBackPressed();
    }

    private void refreshSubtitle() {
        File model = LocalEngine.activeModel(this);
        String pending = ModelStore.pointerVersion(this, ModelStore.PENDING);
        if (!pending.isEmpty()) {
            subtitle.setText("Nouveau modèle prêt · ouvre Réglages");
        } else {
            subtitle.setText(model != null
                    ? "Hors ligne · " + model.getParentFile().getName()
                    : "Aucun modèle · ouvre Réglages");
        }
    }

    private void refreshModelInfo() {
        modelInfo.setText(localModelStatus());
        versionsView.refresh();
    }

    /** Appelé quand une version est activée, refusée ou supprimée : le moteur recharge le bon fichier au prochain message. */
    private void onModelChanged() {
        new Thread(LocalEngine::release).start();
        refreshSubtitle();
        modelInfo.setText(localModelStatus());
    }

    /** Appelé quand le fichier de contrôle change : la planification des mises à jour suit ses réglages. */
    private void onPolicyChanged() {
        try {
            if (vault.read() != null) scheduleAutomaticSync();
        } catch (Exception ignored) { }
        status.setText("Fichier de contrôle appliqué. Les sujets bloqués agissent dès le prochain message ; créativité et style aussi.");
    }

    private String localModelStatus() {
        File model = LocalEngine.activeModel(this);
        if (model != null) {
            return "Modèle local actif : " + model.getParentFile().getName() + " (fonctionne sans Internet).";
        }
        return "Aucun modèle local. Importe un fichier .gguf ou synchronise-le via GitHub.";
    }

    private boolean localUsable(String local) {
        return LocalEngine.hasActiveModel(this) || local.startsWith("http://localhost:") || local.startsWith("https://");
    }

    // ------------------------------------------------------------------ messages

    private void showEmptyState() {
        if (emptyState != null) return;
        emptyState = new LinearLayout(this);
        emptyState.setOrientation(LinearLayout.VERTICAL);
        emptyState.setGravity(Gravity.CENTER_HORIZONTAL);
        emptyState.setPadding(0, dp(70), 0, 0);
        TextView title = label("Comment puis-je t'aider ?", 24, TEXT, true);
        title.setGravity(Gravity.CENTER);
        emptyState.addView(title, new LinearLayout.LayoutParams(-1, -2));
        TextView hint = label("Cybersécurité, programmation, questions du quotidien.", 14, MUTED, false);
        hint.setGravity(Gravity.CENTER);
        emptyState.addView(hint, params(-1, -2, 6));
        String[] ideas = {"Explique une injection SQL", "Écris un script Python", "Comment sécuriser mon Wi-Fi ?"};
        for (String idea : ideas) {
            TextView chip = label(idea, 15, TEXT, false);
            chip.setPadding(dp(18), dp(12), dp(18), dp(12));
            chip.setBackground(rounded(SURFACE, 18));
            chip.setOnClickListener(v -> {
                input.setText(idea);
                input.setSelection(idea.length());
            });
            LinearLayout.LayoutParams cp = params(-2, -2, 14);
            emptyState.addView(chip, cp);
        }
        messagesBox.addView(emptyState, new LinearLayout.LayoutParams(-1, -2));
    }

    private void removeEmptyState() {
        if (emptyState != null) {
            messagesBox.removeView(emptyState);
            emptyState = null;
        }
    }

    private void addUserBubble(String content) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.END);
        TextView bubble = new TextView(this);
        bubble.setText(content);
        bubble.setTextColor(TEXT);
        bubble.setTextSize(16);
        bubble.setPadding(dp(14), dp(10), dp(14), dp(10));
        bubble.setBackground(rounded(BUBBLE_USER, 18));
        bubble.setMaxWidth((int) (getResources().getDisplayMetrics().widthPixels * 0.85f));
        bubble.setTextIsSelectable(true);
        row.addView(bubble, new LinearLayout.LayoutParams(-2, -2));
        messagesBox.addView(row, params(-1, -2, 12));
    }

    private TextView addAssistantView(String content) {
        TextView t = new TextView(this);
        t.setTextColor(TEXT);
        t.setTextSize(16);
        t.setLineSpacing(0f, 1.15f);
        t.setPadding(dp(4), dp(8), dp(4), dp(2));
        t.setTextIsSelectable(true);
        t.setText(MarkdownLite.render(content, CODE_BG));
        messagesBox.addView(t, params(-1, -2, 10));
        return t;
    }

    private void addCopyFooter(String content) {
        TextView copy = label("Copier", 12, MUTED, false);
        copy.setPadding(dp(4), dp(4), dp(12), dp(8));
        copy.setOnClickListener(v -> {
            ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (clipboard != null) {
                clipboard.setPrimaryClip(ClipData.newPlainText("CodeMaster", content));
                Toast.makeText(this, "Réponse copiée", Toast.LENGTH_SHORT).show();
            }
        });
        messagesBox.addView(copy, new LinearLayout.LayoutParams(-2, -2));
    }

    private void scrollToBottom() {
        chatScroll.post(() -> chatScroll.fullScroll(View.FOCUS_DOWN));
    }

    private void restoreHistory() {
        messagesBox.removeAllViews();
        emptyState = null;
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            if (history.length() == 0) {
                showEmptyState();
                return;
            }
            for (int i = 0; i < history.length(); i++) {
                JSONObject item = history.getJSONObject(i);
                String content = item.optString("content");
                if (item.optString("role").equals("user")) {
                    addUserBubble(content);
                } else {
                    addAssistantView(content);
                    addCopyFooter(content);
                }
            }
            scrollToBottom();
        } catch (Exception ignored) {
            showEmptyState();
        }
    }

    private void persistMessage(String role, String content) {
        try {
            JSONArray history = new JSONArray(getPreferences(0).getString(HISTORY, "[]"));
            JSONObject item = new JSONObject();
            item.put("role", role);
            item.put("content", content);
            history.put(item);
            while (history.length() > 100) {
                JSONArray trimmed = new JSONArray();
                for (int i = history.length() - 99; i < history.length(); i++) trimmed.put(history.get(i));
                history = trimmed;
            }
            getPreferences(0).edit().putString(HISTORY, history.toString()).apply();
        } catch (Exception e) {
            status.setText("Impossible d'enregistrer l'historique : " + e.getMessage());
        }
    }

    private void newConversation() {
        if (generating) {
            Toast.makeText(this, "Attends la fin de la réponse ou touche ■.", Toast.LENGTH_SHORT).show();
            return;
        }
        conversationId = UUID.randomUUID().toString();
        getPreferences(0).edit().remove(HISTORY).putString("conversation_id", conversationId).apply();
        restoreHistory();
        new Thread(LocalEngine::newConversation).start();
    }

    private void setGenerating(boolean value) {
        generating = value;
        sendButton.setText(value ? "\u25A0" : "\u2191");
    }

    private void scheduleRender() {
        if (renderPending) return;
        renderPending = true;
        ui.postDelayed(() -> {
            renderPending = false;
            String partial;
            synchronized (streamBuffer) { partial = streamBuffer.toString(); }
            if (currentAssistantView != null && !partial.isEmpty()) {
                currentAssistantView.setText(MarkdownLite.render(partial, CODE_BG));
                scrollToBottom();
            }
        }, 120);
    }

    /** Un sujet interdit a été détecté dans le message : le modèle ne le voit jamais, seule la réponse de refus s'affiche. */
    private void showBlocked(Policy policy, String reason) {
        String text = policy.refusalMessage;
        addAssistantView(text);
        persistMessage("assistant", text);
        addCopyFooter(text);
        subtitle.setText("Sujet bloqué : " + reason);
        scrollToBottom();
    }

    private void sendMessage() {
        if (generating) return;
        final String message = input.getText().toString().trim();
        if (message.isEmpty()) return;
        final String remote = serverUrl.getText().toString().trim().replaceAll("/+$", "");
        final String local = localUrl.getText().toString().trim().replaceAll("/+$", "");
        final int mode = modeSpinner.getSelectedItemPosition();
        final boolean remoteOk = remote.startsWith("https://");
        if (mode == 1 && !remoteOk) {
            tell("Configure une URL HTTPS dans Réglages pour le moteur distant.");
            return;
        }
        if (mode == 2 && !localUsable(local)) {
            tell("Aucun modèle : ouvre Réglages et importe un fichier .gguf.");
            return;
        }
        if (mode == 0 && !remoteOk && !localUsable(local)) {
            tell("Configure une URL HTTPS distante, ou importe un modèle .gguf dans Réglages.");
            return;
        }
        final String key = apiKey.getText().toString().trim();
        final Policy policy = Policy.load(this);
        final String inputBlock = TopicFilter.blockedBy(policy, message, true);
        hideKeyboard();
        input.setText("");
        removeEmptyState();
        addUserBubble(message);
        persistMessage("user", message);
        if (inputBlock != null) {
            showBlocked(policy, inputBlock);
            return;
        }
        synchronized (streamBuffer) { streamBuffer.setLength(0); }
        currentAssistantView = addAssistantView("\u2026");
        scrollToBottom();
        setGenerating(true);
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
                    reply = callLocal(local, message, policy);
                    responseMode = localLabel();
                } else {
                    try {
                        JSONObject result = callRemote(remote, key, message);
                        reply = result.optString("reply", "Le moteur distant n'a pas renvoyé de réponse.");
                        responseMode = "distant";
                        conversationId = result.optString("conversation_id", conversationId);
                    } catch (Exception remoteError) {
                        reply = callLocal(local, message, policy);
                        responseMode = localLabel() + " (secours après erreur distante)";
                    }
                }
                if (TopicFilter.blockedBy(policy, reply, false) != null) reply = policy.refusalMessage;
                getPreferences(0).edit().putString("conversation_id", conversationId).apply();
                final String finalReply = reply;
                final String finalMode = responseMode;
                runOnUiThread(() -> finishReply(finalReply, finalMode));
            } catch (Exception e) {
                final String problem = String.valueOf(e.getMessage());
                runOnUiThread(() -> failReply(problem));
            }
        }).start();
    }

    private void finishReply(String reply, String mode) {
        if (currentAssistantView != null) currentAssistantView.setText(MarkdownLite.render(reply, CODE_BG));
        persistMessage("assistant", reply);
        addCopyFooter(reply);
        currentAssistantView = null;
        subtitle.setText("Moteur " + mode);
        setGenerating(false);
        scrollToBottom();
    }

    private void failReply(String problem) {
        if (currentAssistantView != null) {
            currentAssistantView.setTextColor(ERROR);
            currentAssistantView.setText("⚠ " + problem);
        }
        currentAssistantView = null;
        status.setText("Aucun moteur disponible : " + problem);
        setGenerating(false);
        scrollToBottom();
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

    /** Réponse du modèle intégré, surveillée : au premier mot interdit la génération est stoppée et remplacée par le refus. */
    private String callEmbedded(String message, Policy policy) throws Exception {
        final boolean[] violated = {false};
        final Behavior behavior = Behavior.load(this);

        final ActionAgent.Model model = text -> {
            final StringBuilder acc = new StringBuilder();
            return LocalEngine.chat(
                    this,
                    text,
                    behavior.maxReplyTokens,
                    behavior.temperature,
                    behavior.prompt,
                    (piece, count) -> {
                        acc.append(piece);
                        String snapshot = null;

                        synchronized (streamBuffer) {
                            streamBuffer.append(piece);
                            if (count % 3 == 0) {
                                snapshot = streamBuffer.toString();
                            }
                        }

                        if (snapshot != null &&
                                TopicFilter.blockedBy(policy, snapshot, false) != null) {
                            violated[0] = true;
                            LocalEngine.stop();
                        }

                        // Ligne ACTION terminée : on arrête la génération (le modèle ne doit pas inventer le résultat).
                        if (ActionParser.complete(acc)) {
                            LocalEngine.interrupt();
                        }

                        if (!violated[0]) {
                            ui.post(this::scheduleRender);
                        }
                    });
        };

        final ActionAgent.Outcome outcome = ActionAgent.run(this, behavior, message, model, line -> {
            synchronized (streamBuffer) {
                streamBuffer.append(line);
            }
            ui.post(this::scheduleRender);
        });

        if (violated[0] ||
                TopicFilter.blockedBy(policy, outcome.modelText, false) != null) {

            // On efface aussi le contexte du modèle : il ne garde pas en mémoire le passage interdit.
            new Thread(LocalEngine::newConversation).start();

            return policy.refusalMessage;
        }

        return outcome.display.isEmpty()
                ? "Réponse vide du modèle."
                : outcome.display;
    }

    private String callLocal(String endpoint, String message, Policy policy) throws Exception {
        if (LocalEngine.hasActiveModel(this)) return callEmbedded(message, policy);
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

    // ------------------------------------------------------------------ réglages

    private void buildSettingsPage() {
        settingsPage = new ScrollView(this);
        settingsPage.setBackgroundColor(BG);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(24));

        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView back = label("\u2039 Retour", 16, TEXT, false);
        back.setPadding(dp(12), dp(8), dp(16), dp(8));
        back.setBackground(rounded(SURFACE, 18));
        back.setOnClickListener(v -> showChat());
        header.addView(back, new LinearLayout.LayoutParams(-2, -2));
        TextView title = label("Réglages", 20, TEXT, true);
        title.setPadding(dp(16), 0, 0, 0);
        header.addView(title, new LinearLayout.LayoutParams(-2, -2));
        root.addView(header, new LinearLayout.LayoutParams(-1, -2));

        root.addView(label("Modèle local", 13, MUTED, true), params(-2, -2, 22));
        modelInfo = label("", 14, TEXT, false);
        root.addView(modelInfo, params(-1, -2, 6));
        Button importModel = flatButton("Importer un modèle (.gguf) depuis le téléphone");
        importModel.setOnClickListener(v -> {
            Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType("*/*");
            startActivityForResult(pick, PICK_MODEL);
        });
        root.addView(importModel, params(-1, -2, 8));
        root.addView(label("Versions installées (conservées selon le fichier de contrôle)", 13, MUTED, true), params(-2, -2, 16));
        versionsView = new ModelVersionsView(this, this::onModelChanged);
        root.addView(versionsView, params(-1, -2, 4));

        root.addView(label("Comportement et permissions de l'IA (comportement.txt)", 13, MUTED, true), params(-2, -2, 22));
        behaviorView = new BehaviorView(this);
        root.addView(behaviorView, params(-1, -2, 6));

        root.addView(label("Sujets filtrés, mises à jour et journal (policy.json)", 13, MUTED, true), params(-2, -2, 22));
        policyView = new PolicyView(this, this::onPolicyChanged);
        root.addView(policyView, params(-1, -2, 6));

        root.addView(label("Moteur", 13, MUTED, true), params(-2, -2, 22));
        modeSpinner = new Spinner(this);
        String[] modes = {"Hybride : distant puis local", "Moteur distant CodeMaster", "Moteur local (intégré, hors ligne)"};
        ArrayAdapter<String> modeAdapter = new ArrayAdapter<String>(this, android.R.layout.simple_spinner_item, modes) {
            @Override public View getView(int position, View convertView, ViewGroup parent) {
                TextView v = (TextView) super.getView(position, convertView, parent);
                v.setTextColor(TEXT);
                return v;
            }
            @Override public View getDropDownView(int position, View convertView, ViewGroup parent) {
                TextView v = (TextView) super.getDropDownView(position, convertView, parent);
                v.setTextColor(TEXT);
                v.setBackgroundColor(SURFACE);
                v.setPadding(dp(16), dp(12), dp(16), dp(12));
                return v;
            }
        };
        modeAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        modeSpinner.setAdapter(modeAdapter);
        modeSpinner.setSelection(getPreferences(0).getInt("engine_mode", 2));
        modeSpinner.setBackground(rounded(SURFACE, 12));
        modeSpinner.setPadding(dp(8), dp(8), dp(8), dp(8));
        root.addView(modeSpinner, params(-1, -2, 8));

        serverUrl = field("URL HTTPS du moteur distant (facultatif)");
        serverUrl.setText(getPreferences(0).getString("server_url", ""));
        root.addView(serverUrl, params(-1, -2, 8));
        localUrl = field("Moteur llama.cpp externe (http://localhost:8080)");
        localUrl.setText(getPreferences(0).getString("local_url", "http://localhost:8080"));
        root.addView(localUrl, params(-1, -2, 8));
        apiKey = field("Clé API du moteur (si configurée)");
        apiKey.setInputType(129);
        root.addView(apiKey, params(-1, -2, 8));
        Button saveServer = flatButton("Enregistrer");
        saveServer.setOnClickListener(v -> saveEngineSettings());
        root.addView(saveServer, params(-1, -2, 8));

        root.addView(label("Mises à jour du modèle (GitHub)", 13, MUTED, true), params(-2, -2, 22));
        clientId = field("Client ID public de l'application OAuth GitHub");
        clientId.setText(getPreferences(0).getString("github_client_id", ""));
        root.addView(clientId, params(-1, -2, 8));
        Button saveClientId = flatButton("Enregistrer le Client ID GitHub");
        saveClientId.setOnClickListener(v -> {
            String value = clientId.getText().toString().trim();
            if (value.isEmpty()) status.setText("Le Client ID public GitHub est requis.");
            else {
                getPreferences(0).edit().putString("github_client_id", value).apply();
                status.setText("Client ID GitHub enregistré.");
            }
        });
        root.addView(saveClientId, params(-1, -2, 8));
        Button connect = flatButton("Connecter GitHub pour les mises à jour du modèle");
        connect.setOnClickListener(v -> startDeviceFlow());
        root.addView(connect, params(-1, -2, 8));
        code = field("Code de validation GitHub");
        root.addView(code, params(-1, -2, 8));
        Button sync = flatButton("Chercher une nouvelle version du modèle");
        sync.setOnClickListener(v -> enqueueSync());
        root.addView(sync, params(-1, -2, 8));
        Button logout = flatButton("Déconnecter GitHub");
        logout.setOnClickListener(v -> { vault.clear(); status.setText("Session GitHub supprimée."); });
        root.addView(logout, params(-1, -2, 8));

        status = label("Initialisation…", 13, MUTED, false);
        root.addView(status, params(-1, -2, 18));
        settingsPage.addView(root, new ScrollView.LayoutParams(-1, -2));
    }

    private void saveEngineSettings() {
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
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (behaviorView != null && behaviorView.handleResult(requestCode, resultCode, data)) {
            return;
        }

        if (policyView != null && policyView.handleResult(requestCode, resultCode, data)) return;
        if (requestCode == PICK_MODEL && resultCode == RESULT_OK && data != null && data.getData() != null) {
            importModel(data.getData());
        }
    }

    /** Copie un fichier .gguf choisi par l'utilisateur dans le stockage privé de l'appli et l'active (l'ancien reste en sauvegarde). */
    private void importModel(Uri uri) {
        status.setText("Import du modèle en cours… (ne ferme pas l'application)");
        new Thread(() -> {
            File partial = null;
            try {
                long free = getFilesDir().getUsableSpace();
                if (free < 1_300_000_000L) throw new Exception("Espace libre insuffisant (" + (free / 1_000_000) + " Mo). Il faut environ 1,3 Go.");
                String version = "manual-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date());
                File dir = new File(ModelStore.root(this), version);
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
                JSONObject meta = new JSONObject();
                meta.put("model_version", version);
                meta.put("model_asset", "model.gguf");
                meta.put("sha256", hex.toString());
                meta.put("specialization", "import manuel");
                meta.put("installed_at", System.currentTimeMillis());
                ModelStore.saveMeta(dir, meta);
                ModelStore.activate(this, version);
                ModelStore.prune(this, Policy.load(this).keepVersions);
                final long total = copied / 1_000_000;
                runOnUiThread(() -> {
                    onModelChanged();
                    versionsView.refresh();
                    tell("Modèle importé (" + total + " Mo) et activé. Reviens au chat : le premier message est plus lent, le temps de charger le modèle.");
                });
            } catch (Exception e) {
                if (partial != null) partial.delete();
                final String message = String.valueOf(e.getMessage());
                runOnUiThread(() -> tell("Import impossible : " + message));
            }
        }).start();
    }

    // ------------------------------------------------------------------ synchronisation GitHub

    /** Planifie (ou annule) la vérification automatique selon le fichier de contrôle. */
    private void scheduleAutomaticSync() {
        Policy policy = Policy.load(this);
        WorkManager manager = WorkManager.getInstance(getApplicationContext());
        if (!policy.autoCheck) {
            manager.cancelUniqueWork(PERIODIC);
            return;
        }
        Constraints constraints = new Constraints.Builder()
                .setRequiredNetworkType(policy.unmeteredOnly ? NetworkType.UNMETERED : NetworkType.CONNECTED)
                .build();
        PeriodicWorkRequest request = new PeriodicWorkRequest.Builder(ModelSyncWorker.class, policy.checkEveryHours, TimeUnit.HOURS)
                .setConstraints(constraints)
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.MINUTES)
                .build();
        manager.enqueueUniquePeriodicWork(PERIODIC, ExistingPeriodicWorkPolicy.UPDATE, request);
    }

    private void enqueueSync() {
        try {
            OneTimeWorkRequest request = new OneTimeWorkRequest.Builder(ModelSyncWorker.class)
                    .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                    .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS).build();
            WorkManager.getInstance(getApplicationContext()).enqueue(request);
            status.setText("Recherche planifiée. Elle reprendra après le retour du réseau (le téléchargement reprend là où il s'est arrêté).");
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
