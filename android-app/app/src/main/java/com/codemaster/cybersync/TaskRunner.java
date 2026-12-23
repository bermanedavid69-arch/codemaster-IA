package com.codemaster.cybersync;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.provider.AlarmClock;
import android.provider.Settings;

/** Exécute une tâche sur le téléphone, via les applications Android installées. */
final class TaskRunner {
    private final Activity activity;

    TaskRunner(Activity activity) { this.activity = activity; }

    String run(TaskParser.Task task) {
        try {
            switch (task.type) {
                case SEARCH:
                    openWeb("https://www.google.com/search?q=" + Uri.encode(task.arg));
                    return "Recherche lancée : " + task.arg;
                case SITE:
                    openWeb(task.arg);
                    return "Site ouvert : " + task.arg;
                case OPEN_APP:
                    return openApp(task.arg);
                case SETTINGS:
                    activity.startActivity(new Intent(settingsAction(task.arg)));
                    return "Paramètres ouverts : " + task.arg;
                case DIAL:
                    activity.startActivity(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Uri.encode(task.arg))));
                    return "Numéro préparé : " + task.arg;
                case SMS:
                    Intent sms = new Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + Uri.encode(task.arg)));
                    sms.putExtra("sms_body", task.extra);
                    activity.startActivity(sms);
                    return "SMS préparé pour " + task.arg;
                case ALARM:
                    activity.startActivity(new Intent(AlarmClock.ACTION_SET_ALARM)
                            .putExtra(AlarmClock.EXTRA_HOUR, task.a)
                            .putExtra(AlarmClock.EXTRA_MINUTES, task.b)
                            .putExtra(AlarmClock.EXTRA_MESSAGE, "CodeMaster"));
                    return "Demande d'alarme envoyée à l'horloge.";
                case TIMER:
                    activity.startActivity(new Intent(AlarmClock.ACTION_SET_TIMER)
                            .putExtra(AlarmClock.EXTRA_LENGTH, task.a)
                            .putExtra(AlarmClock.EXTRA_MESSAGE, "CodeMaster"));
                    return "Demande de minuteur envoyée à l'horloge.";
                case PHONE_SETUP:
                    activity.runOnUiThread(() -> PhoneSetup.show(activity));
                    return "Assistant de contrôle du téléphone ouvert.";
                default:
                    return TaskParser.HELP_TEXT;
            }
        } catch (ActivityNotFoundException e) {
            return "Aucune application du téléphone ne peut faire cette tâche.";
        } catch (Exception e) {
            return "La tâche a échoué : " + e.getMessage();
        }
    }

    private void openWeb(String url) {
        Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        try {
            activity.startActivity(new Intent(intent).setPackage("com.android.chrome"));
        } catch (ActivityNotFoundException e) {
            activity.startActivity(intent);
        }
    }

    private String settingsAction(String which) {
        switch (which) {
            case "wifi": return Settings.ACTION_WIFI_SETTINGS;
            case "bluetooth": return Settings.ACTION_BLUETOOTH_SETTINGS;
            case "stockage": return Settings.ACTION_INTERNAL_STORAGE_SETTINGS;
            case "applications": return Settings.ACTION_APPLICATION_SETTINGS;
            case "batterie": return Intent.ACTION_POWER_USAGE_SUMMARY;
            default: return Settings.ACTION_SETTINGS;
        }
    }

    private String openApp(String name) {
        PackageManager pm = activity.getPackageManager();
        Intent launchers = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        String wanted = TaskParser.fold(name);
        ResolveInfo best = null;
        int bestScore = 0;
        for (ResolveInfo info : pm.queryIntentActivities(launchers, 0)) {
            String label = TaskParser.fold(info.loadLabel(pm).toString());
            int score = label.equals(wanted) ? 3 : label.startsWith(wanted) ? 2 : label.contains(wanted) ? 1 : 0;
            if (score > bestScore) { bestScore = score; best = info; }
        }
        if (best == null) return "Application introuvable : " + name;
        Intent intent = new Intent(launchers)
                .setClassName(best.activityInfo.packageName, best.activityInfo.name)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        activity.startActivity(intent);
        return "Application ouverte : " + best.loadLabel(pm);
    }
}
