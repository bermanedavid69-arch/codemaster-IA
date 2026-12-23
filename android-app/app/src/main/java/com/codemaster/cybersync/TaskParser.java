package com.codemaster.cybersync;

import java.text.Normalizer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Transforme une phrase en tâche. Aucune dépendance Android : testable seul. */
final class TaskParser {
    enum Type { SEARCH, SITE, OPEN_APP, SETTINGS, DIAL, SMS, ALARM, TIMER, HELP, PHONE_SETUP }

    static final class Task {
        final Type type;
        final String arg;
        final String extra;
        final int a, b;

        Task(Type type, String arg, String extra, int a, int b) {
            this.type = type; this.arg = arg; this.extra = extra; this.a = a; this.b = b;
        }

        String describe() {
            switch (type) {
                case SEARCH: return "Rechercher sur le web : " + arg;
                case SITE: return "Ouvrir le site : " + arg;
                case OPEN_APP: return "Ouvrir l'application : " + arg;
                case SETTINGS: return "Ouvrir les paramètres : " + arg;
                case DIAL: return "Préparer l'appel ou le code : " + arg + "\n(c'est toi qui appuies sur Appeler)";
                case SMS: return "Préparer un SMS pour " + arg + " : " + extra + "\n(c'est toi qui appuies sur Envoyer)";
                case ALARM: return "Créer une alarme à " + a + " h " + (b < 10 ? "0" : "") + b;
                case TIMER: return "Lancer un minuteur de " + (a % 60 == 0 ? (a / 60) + " min" : a + " s");
                case PHONE_SETUP: return "Configurer le contrôle du téléphone (ADB via Termux)";
                default: return "Aide des tâches";
            }
        }
    }

    static final String HELP_TEXT =
            "Tâches disponibles :\n"
            + "• activer le contrôle du téléphone\n"
            + "• ouvre WhatsApp\n"
            + "• cherche météo N'Djamena\n"
            + "• ouvre le site github.com\n"
            + "• appelle 66000000\n"
            + "• compose *123#\n"
            + "• sms à 66000000 : j'arrive\n"
            + "• réveil à 6h30\n"
            + "• minuteur 10 minutes\n"
            + "• paramètres wifi (ou bluetooth, stockage, applications, batterie)";

    private static final String NUMBER = "([+*#]?[0-9*#][0-9 .*#-]*)";

    /** Minuscules sans accents, de même longueur que le texte d'origine. */
    static String fold(String s) {
        StringBuilder out = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '’') c = '\'';
            char base = Normalizer.normalize(String.valueOf(c), Normalizer.Form.NFD).charAt(0);
            out.append(Character.toLowerCase(base));
        }
        return out.toString();
    }

    private static Matcher match(String regex, String text) {
        Matcher m = Pattern.compile(regex).matcher(text);
        return m.matches() ? m : null;
    }

    private static final Pattern POLITE_START = Pattern.compile(
            "^(?:(?:bonjour|bonsoir|salut|hello|codemaster|stp|svp|s'il (?:te|vous) plait|est-ce que|tu peux|peux[- ]tu|pouvez[- ]vous)\\b[ ,!.]*)+");
    private static final Pattern POLITE_END = Pattern.compile(
            "[ ,]+(?:stp|svp|s'il (?:te|vous) plait|merci)$");

    /** Retire les salutations et formules de politesse autour d'une commande. */
    private static String stripPolite(String raw) {
        Matcher start = POLITE_START.matcher(fold(raw));
        if (start.find()) raw = raw.substring(start.end());
        // Le texte d'un SMS (après « : ») n'est jamais modifié.
        if (raw.indexOf(':') < 0) {
            Matcher end = POLITE_END.matcher(fold(raw));
            if (end.find()) raw = raw.substring(0, end.start());
        }
        return raw.trim();
    }

    static Task parse(String input) {
        if (input == null) return null;
        String raw = Normalizer.normalize(input, Normalizer.Form.NFC).trim().replaceAll("[ .!?]+$", "");
        raw = stripPolite(raw);
        if (raw.isEmpty() || raw.indexOf('\n') >= 0) return null;
        String t = fold(raw);
        Matcher m;

        if (match("(aide )?taches?|aide des taches", t) != null) return new Task(Type.HELP, "", "", 0, 0);

        if (match("(?:active|activer|configure|configurer) (?:le )?controle (?:du |de mon )?telephone", t) != null) {
            return new Task(Type.PHONE_SETUP, "", "", 0, 0);
        }

        if ((m = match("(?:ouvre |ouvrir |va dans )?(?:les )?(?:parametres|reglages)(?: (?:du |de la |des |de l')?(wifi|wi-fi|bluetooth|stockage|applications|batterie))?", t)) != null) {
            String which = m.group(1) == null ? "généraux" : m.group(1).replace("-", "");
            return new Task(Type.SETTINGS, which, "", 0, 0);
        }
        if ((m = match("(?:envoie |ecris )?(?:un )?sms (?:a |au )?" + NUMBER + "\\s*:\\s*(.+)", t)) != null) {
            String number = raw.substring(m.start(1), m.end(1)).replaceAll("[ .-]", "");
            return new Task(Type.SMS, number, raw.substring(m.start(2)), 0, 0);
        }
        if ((m = match("(?:appelle|appeler|compose|composer)(?: le| au)? " + NUMBER, t)) != null) {
            return new Task(Type.DIAL, m.group(1).replaceAll("[ .-]", ""), "", 0, 0);
        }
        if ((m = match("(?:(?:mets |mettre |cree |regle )?(?:un |une |le )?)?(?:reveil|alarme)(?: a| pour)? (\\d{1,2}) ?(?:h|:|heures?) ?(\\d{2})?(?: demain)?(?: matin)?", t)) != null) {
            int h = Integer.parseInt(m.group(1));
            int min = m.group(2) == null ? 0 : Integer.parseInt(m.group(2));
            if (h > 23 || min > 59) return null;
            return new Task(Type.ALARM, "", "", h, min);
        }
        if ((m = match("(?:(?:mets |lance |cree )?(?:un |le )?)?(?:minuteur|minuterie|chrono)(?: de| pour)? (\\d{1,4}) ?(secondes?|sec|s|minutes?|min|mn|heures?|h)", t)) != null) {
            String unit = m.group(2);
            int factor = unit.startsWith("s") ? 1 : unit.startsWith("h") ? 3600 : 60;
            int seconds = Integer.parseInt(m.group(1)) * factor;
            if (seconds < 1 || seconds > 86400) return null;
            return new Task(Type.TIMER, "", "", seconds, 0);
        }
        if ((m = match("(?:ouvre|ouvrir|va sur)(?: le site(?: web)?)? ((?:https?://)?[a-z0-9-]+(?:\\.[a-z0-9-]+)*\\.[a-z]{2,}(?:/\\S*)?)", t)) != null) {
            String url = raw.substring(m.start(1), m.end(1));
            if (!fold(url).startsWith("http")) url = "https://" + url;
            return new Task(Type.SITE, url, "", 0, 0);
        }
        if ((m = match("(?:cherche|chercher|recherche|rechercher|fais une recherche sur)(?: moi)?(?: sur (?:chrome|google|internet|le web))? (.+?)(?: sur (?:chrome|google|internet|le web))?", t)) != null) {
            return new Task(Type.SEARCH, raw.substring(m.start(1), m.end(1)), "", 0, 0);
        }
        if ((m = match("(?:ouvre|ouvrir|lance|lancer|demarre|demarrer)(?: l'application| l'appli)? (.+)", t)) != null) {
            String name = raw.substring(m.start(1));
            if (name.split("\\s+").length > 4) return null;
            return new Task(Type.OPEN_APP, name, "", 0, 0);
        }
        return null;
    }

    /** Une réponse de l'IA propose une tâche avec une ligne « TACHE: ... ». */
    static Task fromReply(String reply) {
        for (String line : reply.split("\n")) {
            String l = line.trim();
            if (fold(l).startsWith("tache:")) return parse(l.substring(6));
        }
        return null;
    }
}
