package com.codemaster.cybersync.engine;

import android.content.Context;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.json.JSONObject;

/**
 * Moteur local intégré : charge le modèle actif (filesDir/models/active_model.json) et répond sans Internet.
 * chat() est synchronisé : une seule génération à la fois. stop() peut être appelé depuis un autre fil.
 */
public final class LocalEngine {
    public interface TokenListener { void onToken(String piece, int count); }

    /** Identique à CYBER_SYSTEM_PROMPT de training/train_qlora.py : le modèle doit voir la même consigne qu'à l'entraînement. */
    public static final String SYSTEM_PROMPT =
            "Tu es CodeMaster Cyber, un assistant spécialisé en cybersécurité défensive, "
          + "audit autorisé, réponse à incident, sécurité réseau, systèmes, cloud, "
          + "développement sécurisé, analyse de vulnérabilités et laboratoires pédagogiques. "
          + "Réponds en français clair par défaut, ou dans la langue demandée. "
          + "Avant toute opération sensible, vérifie le périmètre et l'autorisation. "
          + "Privilégie les explications, la détection, la prévention, le durcissement, "
          + "la remédiation et les exercices isolés. Ne fournis pas d'aide opérationnelle "
          + "pour voler des identifiants, déployer un malware, exfiltrer des données, "
          + "contourner un accès réel ou compromettre une cible sans autorisation. "
          + "Propose une alternative défensive et explique les risques. "
          + "N'invente jamais un scan, un test, une commande exécutée ou un résultat.";

    public static final float DEFAULT_TEMPERATURE = 0.6f;
    private static final int CONTEXT_SIZE = 4096;
    private static final int MAX_REPLY_CHARS = 12000;
    private static final int LOOP_WINDOW = 48;
    private static final long MIN_MODEL_BYTES = 50L * 1024 * 1024;

    private static boolean backendReady;
    private static boolean modelReady;
    private static String loadedPath = "";
    private static String loadedSystem = SYSTEM_PROMPT;
    private static float loadedTemperature = DEFAULT_TEMPERATURE;
    private static volatile boolean cancelled;

    private LocalEngine() { }

    /** Fichier GGUF du modèle actif, ou null s'il n'y en a pas (ou s'il est invalide). */
    public static File activeModel(Context context) {
        try {
            File root = new File(context.getFilesDir(), "models");
            File pointer = new File(root, "active_model.json");
            if (!pointer.isFile()) return null;
            JSONObject data = new JSONObject(new String(Files.readAllBytes(pointer.toPath()), StandardCharsets.UTF_8));
            String version = data.optString("model_version");
            String asset = data.optString("model_asset");
            if (!version.matches("[A-Za-z0-9._-]{1,80}") || !asset.matches("[A-Za-z0-9._-]{1,160}\\.gguf")) return null;
            File model = new File(new File(root, version), asset);
            return model.isFile() && model.length() >= MIN_MODEL_BYTES ? model : null;
        } catch (Exception e) {
            return null;
        }
    }

    public static boolean hasActiveModel(Context context) { return activeModel(context) != null; }

    /** Demande l'arrêt de la génération en cours (la réponse partielle est renvoyée par chat()). */
    public static void stop() { cancelled = true; }

    /** Vrai si la fin de la réponse répète trois fois le même passage (boucle typique d'un petit modèle). */
    static boolean isLooping(StringBuilder reply) {
        if (reply.length() < LOOP_WINDOW * 3) return false;
        String tail = reply.substring(reply.length() - LOOP_WINDOW);
        int count = 0;
        int from = 0;
        while ((from = reply.indexOf(tail, from)) >= 0) {
            count++;
            from += tail.length();
        }
        return count >= 3;
    }

    public static String chat(Context context, String message, int maxNewTokens, TokenListener listener) throws Exception {
        return chat(context, message, maxNewTokens, DEFAULT_TEMPERATURE, "", listener);
    }

    /**
     * @param temperature   créativité (fichier de contrôle) ; un changement recharge le modèle
     * @param extraPrompt   consigne ajoutée après la consigne d'entraînement (fichier de contrôle), peut être vide
     */
    public static synchronized String chat(Context context, String message, int maxNewTokens, float temperature,
                                           String extraPrompt, TokenListener listener) throws Exception {
        File model = activeModel(context);
        if (model == null) throw new IllegalStateException("Aucun modèle local actif : importe un fichier .gguf ou synchronise via GitHub.");
        String system = buildSystem(extraPrompt);
        cancelled = false;
        ensureLoaded(context, model, temperature, system);
        int status = LlamaNative.processUserPrompt(message, maxNewTokens);
        if (status != 0) {
            // Contexte probablement corrompu : on repart d'une conversation neuve et on réessaie une fois.
            if (LlamaNative.processSystemPrompt(system) != 0) throw new IllegalStateException("Réinitialisation du moteur impossible.");
            status = LlamaNative.processUserPrompt(message, maxNewTokens);
            if (status != 0) throw new IllegalStateException("Le moteur n'a pas pu lire le message (code " + status + ").");
        }
        StringBuilder reply = new StringBuilder();
        int count = 0;
        String piece;
        while (!cancelled && (piece = LlamaNative.generateNextToken()) != null) {
            if (piece.isEmpty()) continue;
            reply.append(piece);
            count++;
            if (listener != null) listener.onToken(piece, count);
            if (reply.length() >= MAX_REPLY_CHARS) break;
            if (count % 8 == 0 && isLooping(reply)) {
                // On garde le texte jusqu'à la première occurrence du passage répété.
                String tail = reply.substring(reply.length() - LOOP_WINDOW);
                int first = reply.indexOf(tail);
                if (first >= 0) reply.setLength(first + tail.length());
                break;
            }
        }
        return reply.toString().trim();
    }

    private static String buildSystem(String extraPrompt) {
        if (extraPrompt == null || extraPrompt.trim().isEmpty()) return SYSTEM_PROMPT;
        return SYSTEM_PROMPT + " " + extraPrompt.trim();
    }

    /** Repart d'une conversation vide (le message système est rechargé). */
    public static synchronized void newConversation() {
        if (modelReady) LlamaNative.processSystemPrompt(loadedSystem);
    }

    public static synchronized void release() {
        if (modelReady) {
            LlamaNative.unload();
            modelReady = false;
            loadedPath = "";
        }
    }

    private static void ensureLoaded(Context context, File model, float temperature, String system) {
        String path = model.getAbsolutePath();
        if (modelReady && path.equals(loadedPath) && Math.abs(temperature - loadedTemperature) < 0.001f) {
            if (!system.equals(loadedSystem)) {
                if (LlamaNative.processSystemPrompt(system) != 0) {
                    throw new IllegalStateException("Mise à jour de la consigne impossible.");
                }
                loadedSystem = system;
            }
            return;
        }
        if (modelReady) {
            LlamaNative.unload();
            modelReady = false;
            loadedPath = "";
        }
        if (!backendReady) {
            LlamaNative.init(context.getApplicationInfo().nativeLibraryDir);
            backendReady = true;
        }
        if (LlamaNative.load(path) != 0) {
            throw new IllegalStateException("Chargement du modèle impossible (fichier invalide ou mémoire insuffisante).");
        }
        if (LlamaNative.prepare(CONTEXT_SIZE, temperature) != 0) {
            LlamaNative.unload();
            throw new IllegalStateException("Préparation du moteur impossible (mémoire insuffisante ?).");
        }
        if (LlamaNative.processSystemPrompt(system) != 0) {
            LlamaNative.unload();
            throw new IllegalStateException("Initialisation de la conversation impossible.");
        }
        modelReady = true;
        loadedPath = path;
        loadedTemperature = temperature;
        loadedSystem = system;
    }
}
