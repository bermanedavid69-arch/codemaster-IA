package com.codemaster.cybersync;

import android.content.Context;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.nio.charset.StandardCharsets;

final class MoovAuditLog {
    private static final String FILE_NAME = "moov_audit_log.jsonl";

    private MoovAuditLog() {}

    static synchronized void append(Context context, JSONObject event) throws Exception {
        File file = new File(context.getFilesDir(), FILE_NAME);
        try (FileWriter writer = new FileWriter(file, StandardCharsets.UTF_8, true)) {
            writer.write(event.toString());
            writer.write("\n");
            writer.flush();
        }
    }

    static synchronized int count(Context context) {
        File file = new File(context.getFilesDir(), FILE_NAME);
        if (!file.isFile()) return 0;
        int lines = 0;
        try (BufferedReader reader = new BufferedReader(new FileReader(file, StandardCharsets.UTF_8))) {
            while (reader.readLine() != null) lines++;
        } catch (Exception ignored) {
            return 0;
        }
        return lines;
    }
}
