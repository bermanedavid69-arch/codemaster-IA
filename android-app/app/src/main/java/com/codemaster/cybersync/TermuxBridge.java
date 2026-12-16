package com.codemaster.cybersync;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.os.Bundle;
import androidx.core.content.ContextCompat;
import com.codemaster.cybersync.engine.LocalEngine;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Pont vers Termux : lance « bash -c <script> » en arrière-plan via l'intent com.termux.RUN_COMMAND et attend le
 * résultat (stdout, stderr, code de sortie) renvoyé par Termux dans un PendingIntent.
 *
 * Prérequis côté téléphone (voir APPLIQUER.md) : Termux installé depuis F-Droid ou GitHub, la ligne
 * « allow-external-apps=true » dans ~/.termux/termux.properties, et la permission com.termux.permission.RUN_COMMAND
 * accordée à CodeMaster (bouton « Autoriser Termux » dans Réglages).
 *
 * Cette classe BLOQUE le fil appelant : ne jamais l'appeler depuis le fil principal.
 */
final class TermuxBridge {
    static final String TERMUX_PACKAGE = "com.termux";
    static final String PERMISSION = "com.termux.permission.RUN_COMMAND";
    private static final String PREFIX = "/data/data/com.termux/files/usr/bin/";
    private static final String HOME = "/data/data/com.termux/files/home";
    private static final String RESULT_ACTION = "com.codemaster.cybersync.TERMUX_RESULT";
    private static final AtomicInteger COUNTER = new AtomicInteger(1000);

    static final class Result {
        int exitCode = -1;
        String stdout = "";
        String stderr = "";
        String error;
    }

    private TermuxBridge() { }

    static boolean installed(Context context) {
        try {
            context.getPackageManager().getPackageInfo(TERMUX_PACKAGE, 0);
            return true;
        } catch (PackageManager.NameNotFoundException e) {
            return false;
        }
    }

    static boolean permitted(Context context) {
        return ContextCompat.checkSelfPermission(context, PERMISSION) == PackageManager.PERMISSION_GRANTED;
    }

    static Result run(Context context, String script, int timeoutSeconds) {
        final Context ctx = context.getApplicationContext();
        final Result result = new Result();
        if (!installed(ctx)) {
            result.error = "Termux n'est pas installé (version F-Droid ou GitHub, pas celle du Play Store).";
            return result;
        }
        if (!permitted(ctx)) {
            result.error = "CodeMaster n'a pas la permission d'exécuter des commandes Termux : Réglages \u2192 Autoriser Termux.";
            return result;
        }

        final String action = RESULT_ACTION + "." + COUNTER.incrementAndGet();
        final CountDownLatch latch = new CountDownLatch(1);
        BroadcastReceiver receiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent intent) {
                Bundle bundle = intent.getBundleExtra("result");
                if (bundle == null) {
                    result.error = "Termux a répondu sans résultat.";
                } else {
                    result.stdout = bundle.getString("stdout", "");
                    result.stderr = bundle.getString("stderr", "");
                    result.exitCode = bundle.containsKey("exitCode") ? bundle.getInt("exitCode") : -1;
                    int err = bundle.getInt("err", Activity.RESULT_OK);
                    if (err != Activity.RESULT_OK) {
                        String message = bundle.getString("errmsg", "");
                        result.error = (message == null || message.isEmpty() ? "erreur Termux" : message) + " (code " + err + ")";
                    }
                }
                latch.countDown();
            }
        };

        boolean registered = false;
        try {
            ContextCompat.registerReceiver(ctx, receiver, new IntentFilter(action), ContextCompat.RECEIVER_NOT_EXPORTED);
            registered = true;

            // Intent « explicite » (paquet défini) : obligatoire pour un PendingIntent modifiable (Android 14+).
            Intent callback = new Intent(action).setPackage(ctx.getPackageName());
            PendingIntent pending = PendingIntent.getBroadcast(ctx, COUNTER.incrementAndGet(), callback,
                    PendingIntent.FLAG_ONE_SHOT | PendingIntent.FLAG_MUTABLE);

            String path;
            String[] arguments;
            if (timeoutSeconds > 0) {
                path = PREFIX + "timeout";
                arguments = new String[]{"-k", "5", String.valueOf(timeoutSeconds), PREFIX + "bash", "-c", script};
            } else {
                path = PREFIX + "bash";
                arguments = new String[]{"-c", script};
            }

            Intent intent = new Intent("com.termux.RUN_COMMAND");
            intent.setClassName(TERMUX_PACKAGE, "com.termux.app.RunCommandService");
            intent.putExtra("com.termux.RUN_COMMAND_PATH", path);
            intent.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arguments);
            intent.putExtra("com.termux.RUN_COMMAND_WORKDIR", HOME);
            intent.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
            intent.putExtra("com.termux.RUN_COMMAND_PENDING_INTENT", pending);

            boolean started;
            try {
                started = ctx.startService(intent) != null;
            } catch (IllegalStateException background) {
                ContextCompat.startForegroundService(ctx, intent);
                started = true;
            }
            if (!started) {
                result.error = "Termux ne répond pas (service introuvable).";
                return result;
            }

            long deadline = timeoutSeconds > 0 ? System.currentTimeMillis() + (timeoutSeconds + 20L) * 1000L : Long.MAX_VALUE;
            boolean got = false;
            while (System.currentTimeMillis() < deadline) {
                if (latch.await(250, TimeUnit.MILLISECONDS)) {
                    got = true;
                    break;
                }
                if (LocalEngine.isStopRequested()) {
                    result.error = "Arrêté par toi (\u25A0).";
                    return result;
                }
            }
            if (!got) result.error = "Pas de réponse de Termux (délai dépassé).";
        } catch (SecurityException e) {
            result.error = "Android refuse l'accès à Termux (permission RUN_COMMAND ?) : " + e.getMessage();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            result.error = "Attente interrompue.";
        } catch (Exception e) {
            result.error = "Termux inaccessible : " + e.getMessage()
                    + " (si CodeMaster est en arrière-plan, garde-le ouvert pendant les actions).";
        } finally {
            if (registered) {
                try {
                    ctx.unregisterReceiver(receiver);
                } catch (Exception ignored) {
                    // déjà retiré
                }
            }
        }
        return result;
    }
}
