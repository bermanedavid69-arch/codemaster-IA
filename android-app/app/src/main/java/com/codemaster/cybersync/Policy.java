package com.codemaster.cybersync;

import android.content.Context;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Fichier de contrôle de CodeMaster : comportement, permissions, sujets, mises à jour du modèle.
 *
 * Le fichier est éditable (JSON, clés en français) et importé depuis Réglages. Certaines règles sont FIXES dans le code
 * et ne peuvent pas être modifiées par le fichier : aucune action sensible sans validation de l'utilisateur, aucune
 * modification de son propre code sans validation, arrêt immédiat sur demande.
 */
public final class Policy {
    public static final int SCHEMA_VERSION = 1;
    public static final String FILE_NAME = "policy.json";
    public static final String ALLOW = "autoriser";
    public static final String ASK = "demander";
    public static final String DENY = "refuser";
    public static final String ACTIVATION_ASK = "demander";
    public static final String ACTIVATION_AUTO = "automatique";

    /** Toutes les capacités que l'IA pourra demander (utilisées par les actions du chantier 3). */
    public static final List<String> CAPABILITIES = Arrays.asList(
            "fichiers_lire", "fichiers_ecrire", "fichiers_supprimer",
            "navigateur_ouvrir", "apps_ouvrir", "apps_installer", "apps_desinstaller",
            "messages_lire", "messages_envoyer", "emails_lire",
            "solde_mobile_money", "taches_arriere_plan", "nettoyage_telephone",
            "alertes_securite", "reseau_internet");

    /** Ces capacités ne peuvent JAMAIS être « autoriser » : chaque action est validée par l'utilisateur. */
    private static final Set<String> ALWAYS_ASK = new HashSet<>(Arrays.asList(
            "fichiers_ecrire", "fichiers_supprimer", "apps_installer", "apps_desinstaller",
            "messages_lire", "messages_envoyer", "emails_lire", "solde_mobile_money",
            "taches_arriere_plan", "nettoyage_telephone"));

    private static final Set<String> LANGUAGES = new HashSet<>(Arrays.asList("fr", "en", "ar", "auto"));
    private static final Set<String> STYLES = new HashSet<>(Arrays.asList("court", "normal", "detaille"));

    /** Un sujet : un nom lisible et les mots ou expressions qui le déclenchent (« polit* » = commence par). */
    public static final class Topic {
        public final String name;
        public final List<String> words;
        Topic(String name, List<String> words) { this.name = name; this.words = words; }
    }

    private static final int MAX_TOPICS = 40;
    private static final int MAX_WORDS_PER_TOPIC = 60;
    private static final Set<String> TOPIC_MODES = new HashSet<>(Arrays.asList("libre", "restreint"));

    // comportement
    public String language = "fr";
    public String style = "normal";
    public float creativity = 0.6f;
    public int maxReplyTokens = 512;
    public String extraInstructions = "";
    // permissions
    public final Map<String, String> permissions = new LinkedHashMap<>();
    // mises à jour du modèle
    public boolean autoCheck = true;
    public int checkEveryHours = 12;
    public boolean unmeteredOnly = true;
    public String activation = ACTIVATION_ASK;
    public int keepVersions = 3;
    // auto-amélioration
    public boolean proposeImprovements = true;
    // sujets
    public String topicMode = "libre";
    public String refusalMessage = "Ce sujet est bloqué par ton fichier de contrôle : je ne peux pas en parler.";
    public final List<Topic> forbiddenTopics = new ArrayList<>();
    public final List<Topic> allowedTopics = new ArrayList<>();
    // journal
    public boolean logActions = true;
    /** Remarques produites par le dernier chargement (valeurs corrigées, clés inconnues...). */
    public final List<String> warnings = new ArrayList<>();

    private Policy() {
        for (String capability : CAPABILITIES) permissions.put(capability, ASK);
    }

    public static Policy defaults() { return new Policy(); }

    // ------------------------------------------------------------------ lecture / écriture

    public static Policy load(Context context) {
        File file = new File(context.getFilesDir(), FILE_NAME);
        if (!file.isFile()) return defaults();
        JSONObject data = ModelStore.readJson(file);
        if (data == null) {
            Policy fallback = defaults();
            fallback.warnings.add("Fichier de contrôle illisible : valeurs prudentes utilisées.");
            return fallback;
        }
        try {
            return fromJson(data);
        } catch (Exception e) {
            Policy fallback = defaults();
            fallback.warnings.add("Fichier de contrôle invalide (" + e.getMessage() + ") : valeurs prudentes utilisées.");
            return fallback;
        }
    }

    public static void save(Context context, Policy policy) throws Exception {
        ModelStore.writeJson(new File(context.getFilesDir(), FILE_NAME), policy.toJson());
    }

    public static Policy fromText(String text) throws Exception {
        return fromJson(new JSONObject(text));
    }

    private static String pickString(JSONObject section, String key, String fallback, Set<String> allowed, Policy p, String label) {
        if (section == null || !section.has(key)) return fallback;
        String value = section.optString(key, fallback).trim().toLowerCase();
        if (!allowed.contains(value)) {
            p.warnings.add(label + " : valeur « " + value + " » inconnue, « " + fallback + " » conservé.");
            return fallback;
        }
        return value;
    }

    private static int clampInt(JSONObject section, String key, int fallback, int min, int max, Policy p, String label) {
        if (section == null || !section.has(key)) return fallback;
        int value = section.optInt(key, fallback);
        if (value < min || value > max) {
            int fixed = Math.max(min, Math.min(max, value));
            p.warnings.add(label + " : " + value + " hors limites (" + min + " à " + max + "), ramené à " + fixed + ".");
            return fixed;
        }
        return value;
    }

    static Policy fromJson(JSONObject data) throws Exception {
        Policy p = new Policy();
        int version = data.optInt("schema_version", SCHEMA_VERSION);
        if (version > SCHEMA_VERSION) {
            throw new IllegalArgumentException("version de fichier " + version + " non prise en charge par cette appli");
        }
        Iterator<String> keys = data.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            if (key.startsWith("_") || key.equals("schema_version") || key.equals("comportement") || key.equals("permissions")
                    || key.equals("mises_a_jour_modele") || key.equals("auto_amelioration") || key.equals("journal")
                    || key.equals("sujets")) continue;
            p.warnings.add("Section inconnue ignorée : " + key);
        }

        JSONObject behavior = data.optJSONObject("comportement");
        p.language = pickString(behavior, "langue", p.language, LANGUAGES, p, "langue");
        p.style = pickString(behavior, "style", p.style, STYLES, p, "style");
        if (behavior != null && behavior.has("creativite")) {
            double raw = behavior.optDouble("creativite", p.creativity);
            double fixed = Math.max(0.1, Math.min(1.2, raw));
            if (Double.isNaN(raw) || fixed != raw) p.warnings.add("creativite : ramenée entre 0,1 et 1,2.");
            p.creativity = Double.isNaN(raw) ? p.creativity : (float) fixed;
        }
        p.maxReplyTokens = clampInt(behavior, "longueur_max_reponse", p.maxReplyTokens, 64, 1024, p, "longueur_max_reponse");
        if (behavior != null && behavior.has("instructions_supplementaires")) {
            String extra = behavior.optString("instructions_supplementaires", "").trim();
            if (extra.length() > 600) {
                extra = extra.substring(0, 600);
                p.warnings.add("instructions_supplementaires : coupées à 600 caractères.");
            }
            p.extraInstructions = extra;
        }

        JSONObject perms = data.optJSONObject("permissions");
        if (perms != null) {
            String fallback = ASK;
            if (perms.has("defaut")) {
                String value = perms.optString("defaut", ASK).trim().toLowerCase();
                if (value.equals(ALLOW) || value.equals(ASK) || value.equals(DENY)) fallback = value;
                else p.warnings.add("permissions.defaut : valeur inconnue, « demander » conservé.");
            }
            for (String capability : CAPABILITIES) {
                String value = perms.has(capability) ? perms.optString(capability, fallback).trim().toLowerCase() : fallback;
                if (!(value.equals(ALLOW) || value.equals(ASK) || value.equals(DENY))) {
                    p.warnings.add(capability + " : valeur « " + value + " » inconnue, « demander » utilisé.");
                    value = ASK;
                }
                if (value.equals(ALLOW) && ALWAYS_ASK.contains(capability)) {
                    p.warnings.add(capability + " : « autoriser » refusé par la règle fixe (chaque action est validée par toi), « demander » appliqué.");
                    value = ASK;
                }
                p.permissions.put(capability, value);
            }
            Iterator<String> permKeys = perms.keys();
            while (permKeys.hasNext()) {
                String key = permKeys.next();
                if (!key.startsWith("_") && !key.equals("defaut") && !CAPABILITIES.contains(key)) {
                    p.warnings.add("Capacité inconnue ignorée : " + key);
                }
            }
        }

        JSONObject updates = data.optJSONObject("mises_a_jour_modele");
        if (updates != null) {
            p.autoCheck = updates.optBoolean("verifier_automatiquement", p.autoCheck);
            p.checkEveryHours = clampInt(updates, "intervalle_heures", p.checkEveryHours, 1, 168, p, "intervalle_heures");
            p.unmeteredOnly = updates.optBoolean("wifi_seulement", p.unmeteredOnly);
            String activation = pickString(updates, "activation", p.activation,
                    new HashSet<>(Arrays.asList(ACTIVATION_ASK, ACTIVATION_AUTO)), p, "activation");
            p.activation = activation;
            p.keepVersions = clampInt(updates, "versions_conservees", p.keepVersions, 1, 5, p, "versions_conservees");
        }

        JSONObject improvement = data.optJSONObject("auto_amelioration");
        if (improvement != null) {
            p.proposeImprovements = improvement.optBoolean("proposer_ameliorations", p.proposeImprovements);
            if (improvement.has("appliquer_sans_validation") && improvement.optBoolean("appliquer_sans_validation", false)) {
                p.warnings.add("appliquer_sans_validation : refusé par la règle fixe (une amélioration n'est jamais adoptée sans ta validation).");
            }
        }
        JSONObject topics = data.optJSONObject("sujets");
        if (topics != null) {
            p.topicMode = pickString(topics, "mode", p.topicMode, TOPIC_MODES, p, "sujets.mode");
            if (topics.has("message_refus")) {
                String message = topics.optString("message_refus", "").trim();
                if (message.length() > 200) {
                    message = message.substring(0, 200);
                    p.warnings.add("sujets.message_refus : coupé à 200 caractères.");
                }
                if (!message.isEmpty()) p.refusalMessage = message;
            }
            readTopics(topics.optJSONArray("interdits"), p.forbiddenTopics, p, "sujets.interdits");
            readTopics(topics.optJSONArray("autorises"), p.allowedTopics, p, "sujets.autorises");
            if (p.topicMode.equals("restreint") && p.allowedTopics.isEmpty()) {
                p.warnings.add("sujets.mode « restreint » sans aucun sujet autorisé : tout serait bloqué, mode « libre » conservé.");
                p.topicMode = "libre";
            }
        }
        JSONObject journal = data.optJSONObject("journal");
        if (journal != null) p.logActions = journal.optBoolean("enregistrer_actions", p.logActions);
        return p;
    }

    private static void readTopics(JSONArray array, List<Topic> target, Policy p, String label) {
        if (array == null) return;
        for (int i = 0; i < array.length(); i++) {
            if (target.size() >= MAX_TOPICS) {
                p.warnings.add(label + " : seuls les " + MAX_TOPICS + " premiers sujets sont gardés.");
                break;
            }
            Object item = array.opt(i);
            String name = "";
            List<String> words = new ArrayList<>();
            if (item instanceof String) {
                name = ((String) item).trim();
                words.add(name);
            } else if (item instanceof JSONObject) {
                JSONObject topic = (JSONObject) item;
                name = topic.optString("nom", "").trim();
                JSONArray list = topic.optJSONArray("mots");
                if (list != null) {
                    for (int j = 0; j < list.length() && words.size() < MAX_WORDS_PER_TOPIC; j++) {
                        String word = list.optString(j, "").trim();
                        if (word.length() >= 2 && word.length() <= 60) words.add(word);
                    }
                }
                if (name.isEmpty() && !words.isEmpty()) name = words.get(0);
            }
            if (name.isEmpty() || words.isEmpty()) {
                p.warnings.add(label + " : entrée " + (i + 1) + " ignorée (il faut un nom et au moins un mot).");
                continue;
            }
            target.add(new Topic(name, words));
        }
    }

    private static JSONArray topicsToJson(List<Topic> topics) {
        JSONArray array = new JSONArray();
        for (Topic topic : topics) {
            JSONObject entry = new JSONObject();
            try {
                entry.put("nom", topic.name);
                JSONArray words = new JSONArray();
                for (String word : topic.words) words.put(word);
                entry.put("mots", words);
            } catch (Exception ignored) { }
            array.put(entry);
        }
        return array;
    }

    public JSONObject toJson() throws Exception {
        JSONObject root = new JSONObject();
        root.put("_aide", "Fichier de contrôle CodeMaster. Modifie les valeurs puis importe-le dans Réglages. "
                + "Permissions : « autoriser », « demander » (tu valides chaque action) ou « refuser ». "
                + "Les clés qui commencent par _ sont des commentaires.");
        JSONArray fixed = new JSONArray();
        fixed.put("Aucune action sensible n'est lancée sans ta validation (le code l'impose, pas le modèle).");
        fixed.put("L'IA ne modifie jamais son propre code ni ses règles sans ta validation.");
        fixed.put("Le bouton ■ arrête immédiatement une réponse ou une action.");
        fixed.put("Ces règles ne peuvent pas être changées par ce fichier.");
        root.put("_regles_fixes", fixed);
        root.put("schema_version", SCHEMA_VERSION);

        JSONObject behavior = new JSONObject();
        behavior.put("_aide", "langue : fr, en, ar ou auto. style : court, normal ou detaille. creativite : 0,1 (sérieux) à 1,2 (créatif).");
        behavior.put("langue", language);
        behavior.put("style", style);
        behavior.put("creativite", Math.round(creativity * 100.0) / 100.0);
        behavior.put("longueur_max_reponse", maxReplyTokens);
        behavior.put("instructions_supplementaires", extraInstructions);
        root.put("comportement", behavior);

        JSONObject perms = new JSONObject();
        perms.put("_aide", "autoriser = sans validation (impossible pour les actions sensibles), demander = tu valides chaque fois, refuser = jamais.");
        perms.put("defaut", ASK);
        for (Map.Entry<String, String> entry : permissions.entrySet()) perms.put(entry.getKey(), entry.getValue());
        root.put("permissions", perms);

        JSONObject updates = new JSONObject();
        updates.put("verifier_automatiquement", autoCheck);
        updates.put("intervalle_heures", checkEveryHours);
        updates.put("wifi_seulement", unmeteredOnly);
        updates.put("activation", activation);
        updates.put("versions_conservees", keepVersions);
        root.put("mises_a_jour_modele", updates);

        JSONObject improvement = new JSONObject();
        improvement.put("proposer_ameliorations", proposeImprovements);
        improvement.put("appliquer_sans_validation", false);
        root.put("auto_amelioration", improvement);

        JSONObject subjects = new JSONObject();
        subjects.put("_aide", "mode : libre (tout est permis sauf les sujets interdits) ou restreint (seulement les sujets autorisés). "
                + "Chaque sujet a un nom et des mots : sans accent ni majuscule, une expression est acceptée, et « polit* » couvre politique, politicien... "
                + "Filtre par mots, pas par compréhension : choisis des mots précis. Il ne lève jamais les refus de sécurité du modèle.");
        subjects.put("mode", topicMode);
        subjects.put("message_refus", refusalMessage);
        subjects.put("interdits", topicsToJson(forbiddenTopics));
        subjects.put("autorises", topicsToJson(allowedTopics));
        root.put("sujets", subjects);

        JSONObject journal = new JSONObject();
        journal.put("enregistrer_actions", logActions);
        root.put("journal", journal);
        return root;
    }

    // ------------------------------------------------------------------ utilisation

    /** Décision pour une capacité : ALLOW, ASK ou DENY. Une capacité inconnue est refusée. */
    public String decision(String capability) {
        String value = permissions.get(capability);
        if (value == null) return DENY;
        if (value.equals(ALLOW) && ALWAYS_ASK.contains(capability)) return ASK;
        return value;
    }

    /** Complète la consigne système de l'entraînement (vide si tout est par défaut). */
    public String systemPromptExtra() {
        StringBuilder out = new StringBuilder();
        switch (language) {
            case "en": out.append("Réponds en anglais. "); break;
            case "ar": out.append("Réponds en arabe. "); break;
            case "auto": out.append("Réponds dans la langue de l'utilisateur. "); break;
            default: break;
        }
        if (style.equals("court")) out.append("Réponds en trois phrases au maximum. ");
        else if (style.equals("detaille")) out.append("Donne des explications détaillées, étape par étape. ");
        if (!forbiddenTopics.isEmpty()) {
            StringBuilder names = new StringBuilder();
            for (Topic topic : forbiddenTopics) {
                if (names.length() > 0) names.append(", ");
                names.append(topic.name);
            }
            out.append("Tu ne parles jamais de : ").append(names).append(". Si on t'en parle, réponds seulement : « ")
                    .append(refusalMessage).append(" » ");
        }
        if (!extraInstructions.isEmpty()) out.append(extraInstructions);
        return out.toString().trim();
    }

    public String summary() {
        int allowed = 0, ask = 0, denied = 0;
        for (String capability : CAPABILITIES) {
            String d = decision(capability);
            if (d.equals(ALLOW)) allowed++;
            else if (d.equals(ASK)) ask++;
            else denied++;
        }
        return "Permissions : " + allowed + " autorisée(s), " + ask + " sur validation, " + denied + " refusée(s). "
                + "Style : " + style + ", langue : " + language + ", créativité : " + (Math.round(creativity * 100) / 100.0)
                + ". Sujets : mode " + topicMode + ", " + forbiddenTopics.size() + " interdit(s), " + allowedTopics.size() + " autorisé(s)."
                + " Modèle : activation " + activation + ", " + keepVersions + " version(s) conservée(s).";
    }
}
