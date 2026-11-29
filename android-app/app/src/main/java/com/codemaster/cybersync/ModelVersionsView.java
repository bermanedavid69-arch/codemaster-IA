package com.codemaster.cybersync;

import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.text.DateFormat;
import java.util.Date;
import java.util.List;

/** Liste des versions du modèle : valider ou refuser une nouvelle version, revenir à une ancienne, supprimer. */
final class ModelVersionsView extends LinearLayout {
    interface Listener { void onModelChanged(); }

    private interface Task { void run() throws Exception; }

    private static final int SURFACE = Color.parseColor("#1B1B1F");
    private static final int PENDING_BG = Color.parseColor("#1F2A22");
    private static final int BUTTON_BG = Color.parseColor("#2B2B31");
    private static final int TEXT = Color.parseColor("#ECECEF");
    private static final int MUTED = Color.parseColor("#8C8C96");

    private final Listener listener;

    ModelVersionsView(Context context, Listener listener) {
        super(context);
        this.listener = listener;
        setOrientation(VERTICAL);
        refresh();
    }

    private int dp(float value) { return (int) (value * getResources().getDisplayMetrics().density); }

    private GradientDrawable rounded(int color, float radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radiusDp));
        return d;
    }

    private Button smallButton(String label) {
        Button b = new Button(getContext());
        b.setText(label);
        b.setAllCaps(false);
        b.setTextSize(13);
        b.setTextColor(TEXT);
        b.setMinHeight(dp(40));
        b.setMinimumHeight(dp(40));
        b.setBackground(rounded(BUTTON_BG, 10));
        return b;
    }

    void refresh() {
        removeAllViews();
        List<ModelStore.Version> versions = ModelStore.list(getContext());
        if (versions.isEmpty()) {
            TextView none = new TextView(getContext());
            none.setText("Aucune version installée.");
            none.setTextColor(MUTED);
            none.setTextSize(13);
            addView(none);
            return;
        }
        for (ModelStore.Version v : versions) addRow(v);
    }

    private void addRow(ModelStore.Version v) {
        Context context = getContext();
        LinearLayout card = new LinearLayout(context);
        card.setOrientation(VERTICAL);
        card.setPadding(dp(14), dp(12), dp(14), dp(12));
        card.setBackground(rounded(v.pending ? PENDING_BG : SURFACE, 12));

        TextView title = new TextView(context);
        String prefix = v.pending ? "Nouvelle version prête · " : (v.active ? "Version active · " : "Ancienne version · ");
        title.setText(prefix + v.version);
        title.setTextColor(TEXT);
        title.setTextSize(14);
        title.setTypeface(null, Typeface.BOLD);
        card.addView(title);

        TextView detail = new TextView(context);
        String date = DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(new Date(v.installedAt));
        String extra = v.specialization.isEmpty() ? "" : " · " + v.specialization;
        detail.setText((v.bytes / 1_000_000) + " Mo · installée le " + date + extra
                + (v.pending ? "\nTéléchargée et vérifiée. Elle n'est pas utilisée tant que tu ne l'actives pas." : ""));
        detail.setTextColor(MUTED);
        detail.setTextSize(12);
        card.addView(detail);

        if (!v.active) {
            LinearLayout buttons = new LinearLayout(context);
            buttons.setOrientation(HORIZONTAL);
            Button primary = smallButton(v.pending ? "Activer" : "Utiliser");
            primary.setOnClickListener(x -> runAsync(() -> ModelStore.activate(getContext(), v.version),
                    "Version " + v.version + " activée."));
            Button secondary = smallButton(v.pending ? "Refuser" : "Supprimer");
            secondary.setOnClickListener(x -> confirm(
                    (v.pending ? "Refuser et supprimer la version " : "Supprimer la version ") + v.version
                            + " ? Le fichier sera effacé du téléphone.",
                    () -> runAsync(() -> {
                        if (v.pending) ModelStore.refuse(getContext(), v.version);
                        else ModelStore.remove(getContext(), v.version);
                    }, "Version " + v.version + " supprimée.")));
            LinearLayout.LayoutParams first = new LinearLayout.LayoutParams(0, -2, 1f);
            LinearLayout.LayoutParams second = new LinearLayout.LayoutParams(0, -2, 1f);
            second.leftMargin = dp(8);
            buttons.addView(primary, first);
            buttons.addView(secondary, second);
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
            bp.topMargin = dp(10);
            card.addView(buttons, bp);
        }

        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-1, -2);
        cp.topMargin = dp(8);
        addView(card, cp);
    }

    private void confirm(String message, Runnable onYes) {
        new AlertDialog.Builder(getContext())
                .setMessage(message)
                .setPositiveButton("Oui", (dialog, which) -> onYes.run())
                .setNegativeButton("Non", null)
                .show();
    }

    private void runAsync(Task task, String done) {
        new Thread(() -> {
            final String[] problem = {null};
            try {
                task.run();
            } catch (Exception e) {
                problem[0] = String.valueOf(e.getMessage());
            }
            final String message = problem[0] == null ? done : "Impossible : " + problem[0];
            post(() -> {
                Toast.makeText(getContext(), message, Toast.LENGTH_LONG).show();
                refresh();
                listener.onModelChanged();
            });
        }).start();
    }
}
