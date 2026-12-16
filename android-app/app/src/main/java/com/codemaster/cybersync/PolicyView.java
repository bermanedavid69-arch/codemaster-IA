package com.codemaster.cybersync;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/** Réglages « sujets filtrés, mises à jour et journal » : voir, exporter, importer ou réinitialiser policy.json. */
final class PolicyView extends LinearLayout {
    interface Listener { void onPolicyChanged(); }

    static final int REQUEST_EXPORT = 4208;
    static final int REQUEST_IMPORT = 4209;
    private static final int SURFACE = Color.parseColor("#1B1B1F");
    private static final int TEXT = Color.parseColor("#ECECEF");
    private static final int MUTED = Color.parseColor("#8C8C96");

    private final Activity activity;
    private final Listener listener;
    private final TextView summary;
    private final TextView details;

    PolicyView(Activity activity, Listener listener) {
        super(activity);
        this.activity = activity;
        this.listener = listener;
        setOrientation(VERTICAL);

        summary = new TextView(activity);
        summary.setTextColor(TEXT);
        summary.setTextSize(13);
        addView(summary, new LinearLayout.LayoutParams(-1, -2));

        details = new TextView(activity);
        details.setTextColor(MUTED);
        details.setTextSize(12);
        details.setTypeface(android.graphics.Typeface.MONOSPACE);
        details.setPadding(dp(12), dp(10), dp(12), dp(10));
        details.setBackground(rounded(SURFACE, 10));
        LinearLayout.LayoutParams dp = new LinearLayout.LayoutParams(-1, -2);
        dp.topMargin = dp(8);
        addView(details, dp);

        addButton("Exporter policy.json (sujets, mises à jour, journal)", v -> {
            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("application/json");
            intent.putExtra(Intent.EXTRA_TITLE, "codemaster-policy.json");
            activity.startActivityForResult(intent, REQUEST_EXPORT);
        });
        addButton("Importer un policy.json", v -> {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");
            activity.startActivityForResult(intent, REQUEST_IMPORT);
        });
        addButton("Réinitialiser (valeurs par défaut)", v -> new AlertDialog.Builder(activity)
                .setMessage("Revenir aux valeurs par défaut : aucun sujet filtré, mises à jour sur validation ? "
                        + "(Le comportement et les permissions de l'IA ne changent pas : ils sont dans comportement.txt.)")
                .setPositiveButton("Oui", (d, w) -> apply(Policy.defaults()))
                .setNegativeButton("Non", null)
                .show());
        refresh();
    }

    private int dp(float value) { return (int) (value * getResources().getDisplayMetrics().density); }

    private GradientDrawable rounded(int color, float radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radiusDp));
        return d;
    }

    private void addButton(String label, OnClickListener click) {
        Button b = new Button(activity);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextColor(TEXT);
        b.setMinHeight(dp(48));
        b.setBackground(rounded(SURFACE, 12));
        b.setOnClickListener(click);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.topMargin = dp(8);
        addView(b, p);
    }

    void refresh() {
        Policy policy = Policy.load(activity);
        summary.setText(policy.summary());
        StringBuilder text = new StringBuilder();
        text.append("sujets : mode ").append(policy.topicMode).append(", ")
                .append(policy.forbiddenTopics.size()).append(" interdit(s), ")
                .append(policy.allowedTopics.size()).append(" autorisé(s)\n");
        text.append("mises à jour du modèle : ")
                .append(policy.autoCheck ? "vérification toutes les " + policy.checkEveryHours + " h" : "manuelles")
                .append(", activation ").append(policy.activation).append('\n');
        text.append("journal des actions : ").append(policy.logActions ? "oui" : "non").append('\n');
        if (!policy.warnings.isEmpty()) {
            text.append('\n');
            for (String warning : policy.warnings) text.append("! ").append(warning).append('\n');
        }
        details.setText(text.toString().trim());
    }

    /** À appeler depuis Activity.onActivityResult ; renvoie true si le résultat concernait ce composant. */
    boolean handleResult(int request, int result, Intent data) {
        if (request != REQUEST_EXPORT && request != REQUEST_IMPORT) return false;
        if (result != Activity.RESULT_OK || data == null || data.getData() == null) return true;
        if (request == REQUEST_EXPORT) exportTo(data.getData());
        else importFrom(data.getData());
        return true;
    }

    private void exportTo(Uri uri) {
        try (OutputStream out = activity.getContentResolver().openOutputStream(uri, "wt")) {
            if (out == null) throw new Exception("fichier inaccessible");
            out.write(Policy.load(activity).toJson().toString(2).getBytes(StandardCharsets.UTF_8));
            Toast.makeText(activity, "Fichier de contrôle exporté.", Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Toast.makeText(activity, "Export impossible : " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void importFrom(Uri uri) {
        try (InputStream in = activity.getContentResolver().openInputStream(uri)) {
            if (in == null) throw new Exception("fichier illisible");
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int n;
            while ((n = in.read(buffer)) != -1) {
                bytes.write(buffer, 0, n);
                if (bytes.size() > 65536) throw new Exception("fichier trop gros pour un fichier de contrôle");
            }
            Policy imported = Policy.fromText(bytes.toString("UTF-8"));
            StringBuilder message = new StringBuilder(imported.summary());
            if (!imported.warnings.isEmpty()) {
                message.append("\n\nCorrections automatiques :");
                for (String warning : imported.warnings) message.append("\n\u2022 ").append(warning);
            }
            new AlertDialog.Builder(activity)
                    .setTitle("Appliquer ce fichier de contrôle ?")
                    .setMessage(message.toString())
                    .setPositiveButton("Appliquer", (d, w) -> apply(imported))
                    .setNegativeButton("Annuler", null)
                    .show();
        } catch (Exception e) {
            Toast.makeText(activity, "Fichier refusé : " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void apply(Policy policy) {
        try {
            Policy.save(activity, policy);
            refresh();
            listener.onPolicyChanged();
            Toast.makeText(activity, "Fichier de contrôle appliqué.", Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Toast.makeText(activity, "Enregistrement impossible : " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }
}
