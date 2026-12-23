package com.codemaster.cybersync;

import android.app.Activity;
import android.app.AlertDialog;
import android.text.InputType;
import android.widget.EditText;
import android.widget.LinearLayout;

/** Assistant « activer le contrôle du téléphone » : associe ADB via Termux puis écrit comportement.txt. */
final class PhoneSetup {
    private PhoneSetup() { }

    private static final String PROFILE = String.join("\n",
            "# Profil « contrôle du téléphone » : modifiable dans Réglages.",
            "[comportement]",
            "Tu es CodeMaster, l'assistant de mon téléphone. Tu réponds en français, simplement.",
            "Pour agir, écris une seule ligne, puis rien d'autre :",
            "ACTION telephone: shell <commande>",
            "ACTION termux: <commande>",
            "Exemples : ACTION telephone: shell dumpsys battery",
            "ACTION telephone: shell pm list packages -3",
            "ACTION telephone: shell df -h /data",
            "Attends le résultat avant de continuer. Quand c'est fini, écris OBJECTIF ATTEINT et un résumé.",
            "Si le résultat contient ERREUR ou REFUSÉ, dis que l'action a échoué.",
            "Tu n'inventes jamais le résultat d'une commande.",
            "",
            "[parametres]",
            "temperature = 0.2",
            "etapes_max = 8",
            "telephone_adresse = %s",
            "",
            "[permissions]",
            "defaut = demander",
            "telephone_adb = demander",
            "termux_executer = demander",
            "termux_paquets = demander",
            "reseau_internet = demander",
            "commandes_enchainees = demander",
            "vmos_adb = refuser",
            "");

    static void show(Activity activity) {
        if (activity.isFinishing()) return;
        if (!TermuxBridge.installed(activity)) {
            message(activity, "Installe d'abord Termux (F-Droid ou GitHub).");
            return;
        }
        if (!TermuxBridge.permitted(activity)) {
            activity.requestPermissions(new String[]{TermuxBridge.PERMISSION}, 7001);
            message(activity, "Autorise Termux, puis retape « activer le contrôle du téléphone ».");
            return;
        }
        LinearLayout form = new LinearLayout(activity);
        form.setOrientation(LinearLayout.VERTICAL);
        EditText pairPort = field(activity, form, "Port d'association (vide si déjà associé)");
        EditText code = field(activity, form, "Code d'association à 6 chiffres");
        EditText port = field(activity, form, "Port de l'écran « Débogage sans fil »");
        new AlertDialog.Builder(activity)
                .setTitle("Contrôle du téléphone")
                .setMessage("En écran partagé, ouvre Options développeur > Débogage sans fil > Associer avec un code. "
                        + "Wi-Fi obligatoire. Ton comportement.txt actuel sera sauvegardé puis remplacé.")
                .setView(form)
                .setPositiveButton("Activer", (d, w) -> connect(activity, text(pairPort), text(code), text(port)))
                .setNegativeButton("Annuler", null)
                .show();
    }

    private static EditText field(Activity activity, LinearLayout form, String hint) {
        EditText e = new EditText(activity);
        e.setHint(hint);
        e.setInputType(InputType.TYPE_CLASS_NUMBER);
        form.addView(e);
        return e;
    }

    private static String text(EditText e) { return e.getText().toString().trim(); }

    private static void connect(Activity activity, String pairPort, String code, String port) {
        boolean pair = !pairPort.isEmpty();
        if (!port.matches("\\d{1,5}") || (pair && (!pairPort.matches("\\d{1,5}") || !code.matches("\\d{6}")))) {
            message(activity, "Ports ou code invalides. Rien n'a été changé.");
            return;
        }
        String address = "127.0.0.1:" + port;
        String script = "command -v adb >/dev/null || pkg install -y android-tools >/dev/null 2>&1; "
                + (pair ? "adb pair 127.0.0.1:" + pairPort + " " + code + "; " : "")
                + "adb connect " + address + "; adb -s " + address + " shell getprop ro.product.model";
        message(activity, "Connexion en cours… garde cette application ouverte.");
        new Thread(() -> {
            TermuxBridge.Result r = TermuxBridge.run(activity, script, 300);
            String outcome;
            if (r.error != null || r.exitCode != 0) {
                outcome = "Échec, comportement.txt inchangé.\n" + (r.error != null ? r.error : r.stdout + "\n" + r.stderr);
            } else {
                try {
                    Behavior.save(activity, String.format(PROFILE, address));
                    outcome = "Contrôle du téléphone activé. Touche « Nouveau » dans le chat.";
                } catch (Exception e) {
                    outcome = "Connexion réussie, mais enregistrement impossible : " + e.getMessage();
                }
            }
            String shown = outcome;
            activity.runOnUiThread(() -> message(activity, shown));
        }).start();
    }

    private static void message(Activity activity, String value) {
        if (activity.isFinishing() || activity.isDestroyed()) return;
        new AlertDialog.Builder(activity).setMessage(value).setPositiveButton("OK", null).show();
    }
}
