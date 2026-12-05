package com.codemaster.cybersync;

import java.text.Normalizer;
import java.util.List;
import java.util.Locale;

/**
 * Filtre de sujets appliqué par le CODE (pas par la bonne volonté du modèle) :
 *  - aux messages de l'utilisateur, avant que le modèle les voie ;
 *  - aux réponses du modèle, pendant qu'elles s'écrivent (la génération est stoppée au premier mot interdit).
 * C'est un filtre par mots : sans accent ni majuscule, expressions acceptées, « polit* » = commence par.
 */
final class TopicFilter {
    static final String OUTSIDE_ALLOWED = "hors des sujets autorisés";
    private static final int GLUE_WORDS = 4;

    private TopicFilter() { }

    /** Minuscules, sans accents ni ponctuation : ne reste que lettres et chiffres séparés par des espaces. */
    static String normalize(String text) {
        String lower = text.toLowerCase(Locale.ROOT);
        String decomposed = Normalizer.normalize(lower, Normalizer.Form.NFD).replaceAll("\\p{M}+", "");
        return decomposed.replaceAll("[^\\p{L}\\p{N}]+", " ").trim();
    }

    private static boolean matches(String normalizedText, String rawWord) {
        String word = rawWord.trim();
        boolean prefix = word.endsWith("*");
        if (prefix) word = word.substring(0, word.length() - 1);
        String normalizedWord = normalize(word);
        if (normalizedWord.isEmpty()) return false;
        String haystack = " " + normalizedText + " ";
        return prefix ? haystack.contains(" " + normalizedWord) : haystack.contains(" " + normalizedWord + " ");
    }

    private static String firstMatch(String normalizedText, List<Policy.Topic> topics) {
        for (Policy.Topic topic : topics) {
            for (String word : topic.words) {
                if (matches(normalizedText, word)) return topic.name;
            }
        }
        return null;
    }

    /**
     * Renvoie le nom du sujet qui bloque le texte, ou null s'il est permis.
     * @param userMessage vrai pour un message de l'utilisateur (le mode restreint s'applique), faux pour une réponse du modèle
     */
    static String blockedBy(Policy policy, String text, boolean userMessage) {
        if (text == null || text.trim().isEmpty()) return null;
        String normalized = normalize(text);
        String forbidden = firstMatch(normalized, policy.forbiddenTopics);
        if (forbidden != null) return forbidden;
        if (userMessage && policy.topicMode.equals("restreint")) {
            int words = normalized.isEmpty() ? 0 : normalized.split(" ").length;
            if (words < GLUE_WORDS) return null; // « bonjour », « merci », « continue » passent toujours
            if (firstMatch(normalized, policy.allowedTopics) == null) return OUTSIDE_ALLOWED;
        }
        return null;
    }
}
