package com.codemaster.cybersync;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Stockage des versions du modèle : un dossier par version, deux pointeurs (active / en attente de validation),
 * conservation des anciennes versions (sauvegardes) et liste des versions refusées.
 */
final class ModelStore {
    static final int KEEP_VERSIONS = 3;
    static final String ACTIVE = "active_model.json";
    static final String PENDING = "pending_model.json";
    static final String META = "meta.json";
    private static final String REFUSED = "refused.json";
    private static final long MIN_MODEL_BYTES = 50L * 1024 * 1024;

    static final class Version {
        String version = "";
        String asset = "";
        String specialization = "";
        long bytes;
        long installedAt;
        boolean active;
        boolean pending;
    }

    private ModelStore() { }

    static File root(Context context) {
        File root = new File(context.getFilesDir(), "models");
        if (!root.exists()) root.mkdirs();
        return root;
    }

    static boolean validVersion(String version) { return version != null && version.matches("[A-Za-z0-9._-]{1,80}"); }

    static boolean validAsset(String asset) { return asset != null && asset.matches("[A-Za-z0-9._-]{1,160}\\.gguf"); }

    static JSONObject readJson(File file) {
        try {
            return new JSONObject(new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8));
        } catch (Exception e) {
            return null;
        }
    }

    static void writeJson(File target, JSONObject data) throws Exception {
        File temp = new File(target.getParentFile(), target.getName() + ".tmp");
        try (FileOutputStream out = new FileOutputStream(temp)) {
            out.write(data.toString(2).getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
        try {
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (AtomicMoveNotSupportedException unsupported) {
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
        }
    }

    static String pointerVersion(Context context, String pointer) {
        JSONObject data = readJson(new File(root(context), pointer));
        return data == null ? "" : data.optString("model_version");
    }

    static List<Version> list(Context context) {
        String active = pointerVersion(context, ACTIVE);
        String pending = pointerVersion(context, PENDING);
        List<Version> out = new ArrayList<>();
        File[] dirs = root(context).listFiles();
        if (dirs == null) return out;
        for (File dir : dirs) {
            if (!dir.isDirectory() || !validVersion(dir.getName())) continue;
            File[] ggufs = dir.listFiles((d, name) -> validAsset(name));
            if (ggufs == null || ggufs.length == 0 || ggufs[0].length() < MIN_MODEL_BYTES) continue;
            Version v = new Version();
            v.version = dir.getName();
            v.asset = ggufs[0].getName();
            v.bytes = ggufs[0].length();
            JSONObject meta = readJson(new File(dir, META));
            v.installedAt = meta != null ? meta.optLong("installed_at", ggufs[0].lastModified()) : ggufs[0].lastModified();
            v.specialization = meta != null ? meta.optString("specialization", "") : "";
            v.active = v.version.equals(active);
            v.pending = v.version.equals(pending);
            out.add(v);
        }
        Collections.sort(out, (a, b) -> Long.compare(b.installedAt, a.installedAt));
        return out;
    }

    static void saveMeta(File dir, JSONObject meta) throws Exception {
        writeJson(new File(dir, META), meta);
    }

    private static JSONObject pointerData(Context context, String version) throws Exception {
        if (!validVersion(version)) throw new IllegalArgumentException("Version invalide");
        File dir = new File(root(context), version);
        File[] ggufs = dir.listFiles((d, name) -> validAsset(name));
        if (ggufs == null || ggufs.length == 0) throw new IllegalStateException("Fichier du modèle introuvable");
        JSONObject meta = readJson(new File(dir, META));
        JSONObject data = meta != null ? meta : new JSONObject();
        data.put("model_version", version);
        data.put("model_asset", ggufs[0].getName());
        return data;
    }

    /** Rend une version active (première installation, nouvelle version acceptée ou retour en arrière). */
    static void activate(Context context, String version) throws Exception {
        JSONObject data = pointerData(context, version);
        data.put("activated_at", System.currentTimeMillis());
        writeJson(new File(root(context), ACTIVE), data);
        if (version.equals(pointerVersion(context, PENDING))) new File(root(context), PENDING).delete();
    }

    /** Met une version en attente : elle est installée mais pas utilisée tant que l'utilisateur ne l'a pas acceptée. */
    static void setPending(Context context, String version) throws Exception {
        JSONObject data = pointerData(context, version);
        data.put("pending_since", System.currentTimeMillis());
        writeJson(new File(root(context), PENDING), data);
    }

    static Set<String> refused(Context context) {
        Set<String> out = new HashSet<>();
        try {
            File file = new File(root(context), REFUSED);
            if (!file.isFile()) return out;
            JSONArray array = new JSONArray(new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8));
            for (int i = 0; i < array.length(); i++) out.add(array.optString(i));
        } catch (Exception ignored) { }
        return out;
    }

    private static void addRefused(Context context, String version) throws Exception {
        Set<String> all = refused(context);
        all.add(version);
        JSONArray array = new JSONArray();
        for (String item : all) array.put(item);
        File target = new File(root(context), REFUSED);
        try (FileOutputStream out = new FileOutputStream(target)) {
            out.write(array.toString().getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
    }

    /** Supprime les fichiers d'une version, sauf si elle est active. */
    static void remove(Context context, String version) {
        if (!validVersion(version) || version.equals(pointerVersion(context, ACTIVE))) return;
        deleteRecursive(new File(root(context), version));
        if (version.equals(pointerVersion(context, PENDING))) new File(root(context), PENDING).delete();
    }

    /** Refuse une version : elle est supprimée et ne sera plus proposée automatiquement. */
    static void refuse(Context context, String version) throws Exception {
        if (!validVersion(version) || version.equals(pointerVersion(context, ACTIVE))) return;
        addRefused(context, version);
        remove(context, version);
    }

    /** Garde la version active, la version en attente et les plus récentes, jusqu'à {@code keep} versions au total. */
    static void prune(Context context, int keep) {
        int kept = 0;
        List<Version> all = list(context);
        for (Version v : all) if (v.active || v.pending) kept++;
        for (Version v : all) {
            if (v.active || v.pending) continue;
            if (kept < keep) kept++;
            else deleteRecursive(new File(root(context), v.version));
        }
    }

    static void deleteRecursive(File file) {
        File[] children = file.listFiles();
        if (children != null) for (File child : children) deleteRecursive(child);
        file.delete();
    }
}
