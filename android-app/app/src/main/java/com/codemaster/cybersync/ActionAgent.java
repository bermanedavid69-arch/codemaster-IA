package com.codemaster.cybersync;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import com.codemaster.cybersync.engine.LocalEngine;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Boucle « objectif \u2192 actions » : le modèle écrit une ligne « ACTION termux: ... », l'appli vérifie les permissions de
 * comportement.txt, exécute la commande dans Termux (ou, via adb, dans VMOS), renvoie le résultat au modèle, et
 * recommence jusqu'à ce que le modèle n'écrive plus d'action (OBJECTIF ATTEINT) ou que « etapes_max » soit atteint.
 *
 * Les permissions sont appliquées ICI, par le code : le modèle ne peut pas les contourner en les ignorant.
 * Cette classe bloque le fil appelant (elle est utilisée depuis le fil de génération de MainActivity).
 */
final class ActionAgent {
    interface Model { String ask(String message) throws Exception; }

    interface Progress { void line(String text); }

    static final class Outcome {
        /** Tout ce que l'utilisateur voit : texte du modèle, actions, résultats. */
        String display = "";
        /** Seulement ce que le modèle a écrit (pour le filtre de sujets). */
        String modelText = "";
    }

    private static final class Executed {
        final String forModel;
        final String status;

        Executed(String forModel, String status) {
            this.forModel = forModel;
            this.status = status;
        }
    }

    private static final int DISPLAY_RESULT_CHARS = 800;
    private static final long JOURNAL_MAX_BYTES = 200_000;

    private ActionAgent() { }

    // ------------------------------------------------------------------ boucle

    static Outcome run(Activity activity, Behavior behavior, String userMessage, Model model, Progress progress) throws Exception {
        LocalEngine.clearStop();
        StringBuilder display = new StringBuilder();
        StringBuilder modelText = new StringBuilder();
        // Commande du téléphone tapée par l'utilisateur : exécutée sans passer par le modèle.
        TaskParser.Task direct = TaskParser.parse(userMessage);
        if (direct != null) {
            String result = phoneTask(activity, direct, true);
            if (result != null) {
                Outcome out = new Outcome();
                out.display = result;
                return out;
            }
        }
        String message = userMessage;
        int steps = 0;
        while (true) {
            String reply;
            try {
                reply = model.ask(message);
            } catch (Exception e) {
                if (steps == 0) throw e;
                display.append("\n\n\u26A0 Le moteur s'est arrêté : ").append(e.getMessage());
                break;
            }
            ActionParser.Action action = ActionParser.find(reply);
            String before = action == null ? reply.trim() : ActionParser.textBefore(reply, action);
            if (!before.isEmpty()) {
                if (display.length() > 0) display.append("\n\n");
                display.append(before);
                modelText.append(before).append('\n');
            }
            // Tâche du téléphone proposée par le modèle (ligne « TACHE: ... ») : toujours confirmée.
            if (action == null && !LocalEngine.isStopRequested()) {
                TaskParser.Task proposed = TaskParser.fromReply(reply);
                if (proposed != null && proposed.type != TaskParser.Type.HELP) {
                    display.append("\n\n").append(phoneTask(activity, proposed, false));
                }
            }
            if (action == null || LocalEngine.isStopRequested()) break;
            if (behavior.maxSteps > 0 && steps >= behavior.maxSteps) {
                display.append("\n\n\u26A0 Limite de ").append(behavior.maxSteps)
                        .append(" actions atteinte (etapes_max dans comportement.txt).");
                break;
            }
            steps++;
            String header = "\u25B6 " + action.target + " : " + action.command;
            display.append("\n\n").append(header);
            progress.line("\n\n" + header + "\n");
            Executed done = execute(activity, behavior, action);
            progress.line(done.status + "\n");
            display.append("\n```\n").append(ActionParser.truncate(done.forModel, DISPLAY_RESULT_CHARS)).append("\n```");
            message = "RÉSULTAT " + action.target + " :\n" + done.forModel
                    + "\n\nContinue vers l'objectif. Si c'est terminé, écris OBJECTIF ATTEINT suivi d'un résumé.";
        }
        Outcome out = new Outcome();
        out.display = display.toString().trim();
        out.modelText = modelText.toString();
        return out;
    }

    // ------------------------------------------------------------------ exécution d'une action

    private static String label(String target) {
        switch (target) {
            case "termux": return "Termux";
            case "vmos": return "VMOS";
            default: return "ton téléphone";
        }
    }

    private static Executed refused(String why) {
        return new Executed("REFUSÉ : " + why, "\u2716 refusé");
    }

    private static Executed execute(Activity activity, Behavior behavior, ActionParser.Action action) {
        ActionParser.Verdict verdict = ActionParser.evaluate(behavior, action);
        if (verdict.decision.equals(Behavior.DENY)) {
            journal(activity, action, "refusé (" + verdict.capability + ")", "");
            return refused("la permission « " + verdict.capability + " » est sur « refuser » dans comportement.txt.");
        }
        if (verdict.decision.equals(Behavior.ASK) && !confirm(activity, action, verdict.capability)) {
            journal(activity, action, "refusé par l'utilisateur (" + verdict.capability + ")", "");
            return refused("l'utilisateur a refusé (permission « " + verdict.capability + " » = demander).");
        }
        String how = verdict.decision.equals(Behavior.ASK) ? "validé" : "autorisé";
        return runNow(activity, behavior, action, how);
    }

    private static Executed runNow(Context context, Behavior behavior, ActionParser.Action action, String how) {
        String script;
        if (action.target.equals("termux")) {
            script = action.command;
        } else {
            boolean vmos = action.target.equals("vmos");
            String address = vmos ? behavior.vmosAddress : behavior.phoneAddress;
            if (!ActionParser.validAddress(address)) {
                String key = vmos ? "vmos_adresse" : "telephone_adresse";
                journal(context, action, "impossible (" + key + " absente)", "");
                return refused("« " + key + " » n'est pas défini dans [parametres] de comportement.txt.");
            }
            script = ActionParser.adbScript(address, action.command);
        }
        TermuxBridge.Result r = TermuxBridge.run(context, script, behavior.commandTimeoutSeconds);
        String text = ActionParser.formatResult(r.exitCode, r.stdout, r.stderr, r.error, behavior.outputMaxChars);
        String status;
        if (r.error != null) status = "\u2716 " + r.error;
        else status = (r.exitCode == 0 ? "\u2714" : "\u2716") + " code " + r.exitCode;
        journal(context, action, how, r.error != null ? "erreur" : "code " + r.exitCode);
        return new Executed(text, status);
    }

    /** Test lancé par l'utilisateur depuis Réglages (sans passer par les permissions). */
    static String test(Context context, String target) {
        Behavior behavior = Behavior.load(context);
        ActionParser.Action action = target.equals("vmos")
                ? new ActionParser.Action("vmos", "shell getprop ro.product.model", 0)
                : new ActionParser.Action("termux", "echo \"Termux répond\"; uname -m", 0);
        return runNow(context, behavior, action, "test").forModel;
    }

    // ------------------------------------------------------------------ tâches du téléphone

    /** Renvoie le texte à afficher, ou null si l'utilisateur préfère envoyer sa phrase à l'IA. */
    private static String phoneTask(Activity activity, TaskParser.Task task, boolean typed) {
        if (task.type == TaskParser.Type.HELP) return TaskParser.HELP_TEXT;
        final CountDownLatch latch = new CountDownLatch(1);
        final int[] answer = {0};
        final AlertDialog[] shown = {null};
        activity.runOnUiThread(() -> {
            if (activity.isFinishing()) {
                latch.countDown();
                return;
            }
            AlertDialog.Builder dialog = new AlertDialog.Builder(activity)
                    .setTitle(typed ? "Lancer cette tâche ?" : "L'IA propose une tâche")
                    .setMessage(task.describe())
                    .setPositiveButton("Exécuter", (d, w) -> {
                        answer[0] = 1;
                        latch.countDown();
                    })
                    .setNegativeButton("Annuler", (d, w) -> latch.countDown())
                    .setOnCancelListener(d -> latch.countDown());
            if (typed) {
                dialog.setNeutralButton("Demander à l'IA", (d, w) -> {
                    answer[0] = 2;
                    latch.countDown();
                });
            }
            shown[0] = dialog.show();
        });
        try {
            while (!latch.await(250, TimeUnit.MILLISECONDS)) {
                if (LocalEngine.isStopRequested()) {
                    activity.runOnUiThread(() -> {
                        if (shown[0] != null) shown[0].dismiss();
                    });
                    return "Tâche annulée.";
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return "Tâche annulée.";
        }
        if (answer[0] == 2) return null;
        if (answer[0] != 1) return "Tâche annulée.";
        String result = new TaskRunner(activity).run(task);
        journal(activity, new ActionParser.Action("tache", task.describe(), 0), "validé", result);
        return result;
    }

    // ------------------------------------------------------------------ confirmation « demander »

    private static boolean confirm(Activity activity, ActionParser.Action action, String capability) {
        final CountDownLatch latch = new CountDownLatch(1);
        final boolean[] answer = {false};
        final AlertDialog[] shown = {null};
        activity.runOnUiThread(() -> {
            if (activity.isFinishing()) {
                latch.countDown();
                return;
            }
            shown[0] = new AlertDialog.Builder(activity)
                    .setTitle("L'IA veut agir sur " + label(action.target))
                    .setMessage(action.command + "\n\nPermission « " + capability + " » = demander")
                    .setPositiveButton("Autoriser", (d, w) -> {
                        answer[0] = true;
                        latch.countDown();
                    })
                    .setNegativeButton("Refuser", (d, w) -> latch.countDown())
                    .setOnCancelListener(d -> latch.countDown())
                    .show();
        });
        try {
            while (!latch.await(250, TimeUnit.MILLISECONDS)) {
                if (LocalEngine.isStopRequested()) {
                    activity.runOnUiThread(() -> {
                        if (shown[0] != null) shown[0].dismiss();
                    });
                    return false;
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
        return answer[0];
    }

    // ------------------------------------------------------------------ journal

    private static synchronized void journal(Context context, ActionParser.Action action, String decision, String detail) {
        try {
            if (!Policy.load(context).logActions) return;
            File file = new File(context.getFilesDir(), "journal.txt");
            if (file.length() > JOURNAL_MAX_BYTES) {
                File old = new File(context.getFilesDir(), "journal.old.txt");
                old.delete();
                file.renameTo(old);
            }
            String command = action.command.replace('\n', ' ');
            if (command.length() > 300) command = command.substring(0, 300) + "…";
            String line = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date())
                    + " | " + action.target + " | " + decision + (detail.isEmpty() ? "" : " | " + detail)
                    + " | " + command + "\n";
            try (FileOutputStream out = new FileOutputStream(file, true)) {
                out.write(line.getBytes(StandardCharsets.UTF_8));
            }
        } catch (Exception ignored) {
            // le journal ne doit jamais bloquer une action
        }
    }

    /** Fin du journal des actions (pour l'écran Réglages). */
    static String journalTail(Context context, int maxChars) {
        try {
            File file = new File(context.getFilesDir(), "journal.txt");
            if (!file.isFile()) return "";
            String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
            return text.length() <= maxChars ? text : "…" + text.substring(text.length() - maxChars);
        } catch (Exception e) {
            return "";
        }
    }
}
