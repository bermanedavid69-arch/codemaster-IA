package com.codemaster.cybersync;

import android.content.Context;
import android.content.SharedPreferences;

final class MoovUssdSession {
    static final long MAX_DURATION_MS = 10 * 60 * 1000L;
    private static final String PREFS = "moov_ussd_observation";
    private static final String ACTIVE = "active";
    private static final String STARTED = "started_at";
    private static final String COUNT = "event_count";
    private static final String LAST_CLASS = "last_classification";
    private static final String LAST_TIME = "last_event_at";
    private static final String LAST_RECORDED = "last_recorded_at";

    private MoovUssdSession() {}

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static void start(Context context) {
        prefs(context).edit()
                .putBoolean(ACTIVE, true)
                .putLong(STARTED, System.currentTimeMillis())
                .putInt(COUNT, 0)
                .putString(LAST_CLASS, "Aucun écran observé")
                .putLong(LAST_TIME, 0L)
                .putLong(LAST_RECORDED, 0L)
                .apply();
    }

    static void stop(Context context) {
        prefs(context).edit().putBoolean(ACTIVE, false).apply();
    }

    static boolean isActive(Context context) {
        SharedPreferences p = prefs(context);
        boolean active = p.getBoolean(ACTIVE, false);
        long started = p.getLong(STARTED, 0L);
        if (active && (started <= 0L || System.currentTimeMillis() - started >= MAX_DURATION_MS)) {
            stop(context);
            return false;
        }
        return active;
    }

    static boolean shouldRecord(Context context, long now) {
        long previous = prefs(context).getLong(LAST_RECORDED, 0L);
        return now - previous >= 2000L;
    }

    static void record(Context context, String classification, long now) {
        SharedPreferences p = prefs(context);
        p.edit()
                .putInt(COUNT, p.getInt(COUNT, 0) + 1)
                .putString(LAST_CLASS, classification)
                .putLong(LAST_TIME, now)
                .putLong(LAST_RECORDED, now)
                .apply();
    }

    static int count(Context context) {
        return prefs(context).getInt(COUNT, 0);
    }

    static String lastClassification(Context context) {
        return prefs(context).getString(LAST_CLASS, "Aucun écran observé");
    }

    static long lastEventAt(Context context) {
        return prefs(context).getLong(LAST_TIME, 0L);
    }
}
