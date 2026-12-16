package com.codemaster.cybersync;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;

/** Réglages « Comportement et permissions de l'IA » : éditeur de comportement.txt (stockage privé de l'appli). */
final class BehaviorView extends LinearLayout {
    static final int REQUEST_EXPORT = 4210;
    static final int REQUEST_IMPORT = 4211;
    static final int REQUEST_TERMUX = 4212;
    private static final int SURFACE = Color.parseColor("#1B1B1F");
    private static final int TEXT = Color.parseColor("#ECECEF");
    private static final int MUTED = Color.parseColor("#8C8C96");
    private static final int WARNING = Color.parseColor("#FFCC80");

    private final Activity activity;
    private final TextView summary;
    private final TextView notice;
    private final EditText editor;

    BehaviorView(Activity activity) {
        super(activity);
        this.activity = activity;
        setOrientation(VERTICAL);

        summary = new TextView(activity);
        summary.setTextColor(TEXT);
        summary.setTextSize(13);
        addView(summary, new LinearLayout.LayoutParams(-1, -2));

        notice = new TextView(activity);
        notice.setTextColor(WARNING);
        notice.setTextSize(12);
        LinearLayout.LayoutParams noticeParams = new LinearLayout.LayoutParams(-1, -2);
        noticeParams.topMargin = dp(6);
        addView(notice, noticeParams);

        editor = new EditText(activity);
        editor.setTextColor(TEXT);
        editor.setHintTextColor(MUTED);
        editor.setTextSize(12);
        editor.setTypeface(Typeface.MONOSPACE);
        editor.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        editor.setGravity(Gravity.TOP | Gravity.START);
        editor.setMinLines(14);
        editor.setHorizontallyScrolling(false);
        editor.setPadding(dp(12), dp(10), dp(12), dp(10));
        editor.setBackground(rounded(SURFACE, 10));
        LinearLayout.LayoutParams editorParams = new LinearLayout.LayoutParams(-1, -2);
        editorParams.topMargin = dp(8);
        addView(editor, editorParams);

        addButton("Enregistrer comportement.txt", v -> save());
        addButton("Recharger le fichier enregistré", v -> {
            reload(true);
            Toast.makeText(activity, "Fichier rechargé.", Toast.LENGTH_SHORT).show();
        });
        addButton("Versions précédentes", v -> chooseBackup());
        addButton("Exporter comportement.txt", v -> {
            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("text/plain");
            intent.putExtra(Intent.EXTRA_TITLE, Behavior.FILE_NAME);
            activity.startActivityForResult(intent, REQUEST_EXPORT);
        });
        addButton("Importer un comportement.txt", v -> {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");
            activity.startActivityForResult(intent, REQUEST_IMPORT);
        });
        addButton("Autoriser Termux (exécuter des commandes)", v -> askTermuxPermission());
        addButton("Tester Termux", v -> runTest("termux"));
        addButton("Tester VMOS (adb)", v -> runTest("vmos"));
        addButton("Journal des actions de l'IA", v -> {
            String log = ActionAgent.journalTail(activity, 3000);
            showText("Journal des actions", log.isEmpty() ? "Aucune action enregistrée." : log);
        });
        reload(true);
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

    void refresh() { reload(true); }

    /** Met à jour le résumé et les remarques d'après le fichier enregistré ; recharge aussi l'éditeur si demandé. */
    private void reload(boolean resetEditor) {
        Behavior b = Behavior.load(activity);
        summary.setText(b.summary());
        StringBuilder warnings = new StringBuilder();
        for (String warning : b.warnings) warnings.append("! ").append(warning).append('\n');
        notice.setText(warnings.toString().trim());
        notice.setVisibility(warnings.length() == 0 ? View.GONE : View.VISIBLE);
        if (resetEditor) {
            String raw = Behavior.readRaw(activity);
            editor.setText(raw == null ? Behavior.DEFAULT_TEXT : raw);
        }
    }

    private void save() {
        try {
            Behavior.save(activity, editor.getText().toString());
            reload(false);
            Toast.makeText(activity, "Enregistré. Les permissions et paramètres s'appliquent tout de suite ; "
                    + "pour le texte envoyé à l'IA, touche « Nouveau » dans le chat.", Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Toast.makeText(activity, "Enregistrement impossible : " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    // ------------------------------------------------------------------ versions précédentes

    private void chooseBackup() {
        final List<File> backups = Behavior.backups(activity);
        if (backups.isEmpty()) {
            Toast.makeText(activity, "Aucune version précédente.", Toast.LENGTH_SHORT).show();
            return;
        }
        String[] labels = new String[backups.size()];
        for (int i = 0; i < labels.length; i++) {
            labels[i] = backups.get(i).getName().replace("comportement-", "").replace(".txt", "");
        }
        new AlertDialog.Builder(activity)
                .setTitle("Charger une version précédente")
                .setItems(labels, (d, which) -> {
                    try {
                        String text = new String(Files.readAllBytes(backups.get(which).toPath()), StandardCharsets.UTF_8);
                        editor.setText(text);
                        Toast.makeText(activity, "Version chargée dans l'éditeur : touche Enregistrer pour l'appliquer.",
                                Toast.LENGTH_LONG).show();
                    } catch (Exception e) {
                        Toast.makeText(activity, "Lecture impossible : " + e.getMessage(), Toast.LENGTH_LONG).show();
                    }
                })
                .setNegativeButton("Annuler", null)
                .show();
    }

    // ------------------------------------------------------------------ import / export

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
            String raw = Behavior.readRaw(activity);
            out.write((raw == null ? Behavior.DEFAULT_TEXT : raw).getBytes(StandardCharsets.UTF_8));
            Toast.makeText(activity, "comportement.txt exporté.", Toast.LENGTH_LONG).show();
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
                if (bytes.size() > Behavior.MAX_FILE_BYTES) throw new Exception("fichier trop gros");
            }
            final String text = bytes.toString("UTF-8");
            Behavior imported = Behavior.parse(text);
            List<String> changes = imported.changesFrom(Behavior.load(activity));
            StringBuilder message = new StringBuilder(imported.summary());
            message.append("\n\nCe qui change :");
            if (changes.isEmpty()) message.append("\n\u2022 rien");
            for (String change : changes) message.append("\n\u2022 ").append(change);
            if (!imported.warnings.isEmpty()) {
                message.append("\n\nCorrections automatiques :");
                for (String warning : imported.warnings) message.append("\n\u2022 ").append(warning);
            }
            new AlertDialog.Builder(activity)
                    .setTitle("Appliquer ce comportement.txt ?")
                    .setMessage(message.toString())
                    .setPositiveButton("Appliquer", (d, w) -> {
                        try {
                            Behavior.save(activity, text);
                            reload(true);
                            Toast.makeText(activity, "comportement.txt appliqué.", Toast.LENGTH_LONG).show();
                        } catch (Exception e) {
                            Toast.makeText(activity, "Enregistrement impossible : " + e.getMessage(), Toast.LENGTH_LONG).show();
                        }
                    })
                    .setNegativeButton("Annuler", null)
                    .show();
        } catch (Exception e) {
            Toast.makeText(activity, "Fichier refusé : " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    // ------------------------------------------------------------------ Termux

    private void askTermuxPermission() {
        if (!TermuxBridge.installed(activity)) {
            showText("Termux", "Termux n'est pas installé. Installe-le depuis F-Droid ou GitHub (pas le Play Store).");
            return;
        }
        if (TermuxBridge.permitted(activity)) {
            showText("Termux", "La permission est déjà accordée.\n\nVérifie aussi que ~/.termux/termux.properties contient "
                    + "allow-external-apps=true, puis touche « Tester Termux ».");
            return;
        }
        activity.requestPermissions(new String[]{TermuxBridge.PERMISSION}, REQUEST_TERMUX);
    }

    /** À appeler depuis Activity.onRequestPermissionsResult ; renvoie true si le résultat concernait ce composant. */
    boolean handlePermissionResult(int request, int[] grantResults) {
        if (request != REQUEST_TERMUX) return false;
        boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
        Toast.makeText(activity, granted
                ? "Permission accordée. Ajoute allow-external-apps=true dans ~/.termux/termux.properties si ce n'est pas fait."
                : "Permission refusée : l'IA ne pourra pas utiliser Termux.", Toast.LENGTH_LONG).show();
        return true;
    }

    private void runTest(String target) {
        Toast.makeText(activity, "Test en cours…", Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            final String result = ActionAgent.test(activity, target);
            activity.runOnUiThread(() -> showText(target.equals("vmos") ? "Test VMOS" : "Test Termux", result));
        }).start();
    }

    private void showText(String title, String message) {
        new AlertDialog.Builder(activity).setTitle(title).setMessage(message).setPositiveButton("OK", null).show();
    }
}
