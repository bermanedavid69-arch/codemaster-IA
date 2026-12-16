package com.codemaster.cybersync;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Logique pure (sans Android) : repère la ligne « ACTION termux: ... » dans la réponse du modèle, classe la commande
 * (paquets, réseau, enchaînement) et calcule la décision la plus stricte d'après comportement.txt.
 *
 * Le classement se fait par mots (premier mot de chaque commande) : c'est une aide, pas une analyse complète du shell.
 */
final class ActionParser {
    static final class Action {
        final String target;   // termux | vmos | telephone
        final String command;
        final int start;       // position de la ligne ACTION dans la réponse

        Action(String target, String command, int start) {
            this.target = target;
            this.command = command;
            this.start = start;
        }
    }

    static final class Verdict {
        final String decision;    // Behavior.ALLOW | ASK | DENY
        final String capability;  // capacité qui impose la décision (vide si tout est autorisé)
        final List<String> checked;

        Verdict(String decision, String capability, List<String> checked) {
            this.decision = decision;
            this.capability = capability;
            this.checked = checked;
        }
    }

    private static final Pattern ACTION = Pattern.compile(
            "^[ \\t>*\\-]*ACTION[ \\t]+(termux|vmos|t[ée]l[ée]phone)[ \\t]*:[ \\t]*(.+?)[ \\t]*$",
            Pattern.MULTILINE | Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

    private static final Set<String> WRAPPERS = new HashSet<>(Arrays.asList(
            "sudo", "nohup", "time", "command", "env", "exec", "nice"));
    private static final Set<String> PACKAGE_TOOLS = new HashSet<>(Arrays.asList(
            "pkg", "apt", "apt-get", "pip", "pip3", "dpkg", "npm"));
    private static final Set<String> NETWORK_TOOLS = new HashSet<>(Arrays.asList(
            "curl", "wget", "ping", "ssh", "scp", "sftp", "git", "nc", "ncat", "nmap", "ftp", "rsync", "telnet",
            "dig", "nslookup", "traceroute", "aria2c", "yt-dlp", "pkg", "apt", "apt-get", "pip", "pip3", "npm"));

    private ActionParser() { }

    // ------------------------------------------------------------------ repérage de l'action

    static Action find(String reply) {
        if (reply == null) return null;
        Matcher m = ACTION.matcher(reply);
        while (m.find()) {
            String command = clean(m.group(2));
            if (command.isEmpty() || isPlaceholder(command)) continue;
            return new Action(normalizeTarget(m.group(1)), command, m.start());
        }
        return null;
    }

    /** Vrai quand une ligne ACTION est terminée par un retour à la ligne : le modèle peut être arrêté sans rien perdre. */
    static boolean complete(CharSequence text) {
        if (text == null) return false;
        Matcher m = ACTION.matcher(text);
        while (m.find()) {
            String command = clean(m.group(2));
            if (command.isEmpty() || isPlaceholder(command)) continue;
            return m.end() < text.length();
        }
        return false;
    }

    static String textBefore(String reply, Action action) {
        return reply.substring(0, Math.max(0, Math.min(reply.length(), action.start))).trim();
    }

    private static String normalizeTarget(String raw) {
        String t = raw.toLowerCase(Locale.ROOT);
        if (t.equals("termux") || t.equals("vmos")) return t;
        return "telephone";
    }

    private static String clean(String raw) {
        String s = raw.trim();
        if (s.length() >= 2 && s.startsWith("`") && s.endsWith("`") && s.indexOf('`', 1) == s.length() - 1) {
            s = s.substring(1, s.length() - 1).trim();
        }
        return s;
    }

    private static boolean isPlaceholder(String command) {
        return command.startsWith("<") && command.endsWith(">");
    }

    // ------------------------------------------------------------------ classement de la commande

    private static final class Scan {
        final List<String> segments = new ArrayList<>();
        boolean chained;
    }

    private static void flush(Scan scan, StringBuilder current) {
        String segment = current.toString().trim();
        if (!segment.isEmpty()) scan.segments.add(segment);
        current.setLength(0);
    }

    private static Scan scan(String command) {
        Scan scan = new Scan();
        StringBuilder current = new StringBuilder();
        boolean single = false;
        boolean dbl = false;
        int n = command.length();
        for (int i = 0; i < n; i++) {
            char c = command.charAt(i);
            char next = i + 1 < n ? command.charAt(i + 1) : '\0';
            if (single) {
                current.append(c);
                if (c == '\'') single = false;
                continue;
            }
            if (c == '\\') {
                current.append(c);
                if (i + 1 < n) {
                    current.append(next);
                    i++;
                }
                continue;
            }
            if (dbl) {
                current.append(c);
                if (c == '"') dbl = false;
                else if (c == '`' || (c == '$' && next == '(')) scan.chained = true;
                continue;
            }
            if (c == '\'') {
                single = true;
                current.append(c);
            } else if (c == '"') {
                dbl = true;
                current.append(c);
            } else if (c == '`' || (c == '$' && next == '(')) {
                scan.chained = true;
                current.append(c);
            } else if (c == ';' || c == '|' || c == '\n') {
                scan.chained = true;
                flush(scan, current);
            } else if (c == '&') {
                char prev = i > 0 ? command.charAt(i - 1) : ' ';
                if (prev == '>' || prev == '<' || next == '>') {
                    current.append(c);          // redirection : 2>&1, &>fichier
                } else {
                    scan.chained = true;        // && ou & (tâche de fond)
                    flush(scan, current);
                }
            } else {
                current.append(c);
            }
        }
        flush(scan, current);
        return scan;
    }

    /** Vrai si la commande en contient plusieurs : ; && || | & retour à la ligne, $( ) ou accents graves. */
    static boolean chained(String command) { return scan(command).chained; }

    static String firstWord(String segment) {
        for (String token : segment.trim().split("\\s+")) {
            if (token.isEmpty()) continue;
            if (token.matches("[A-Za-z_][A-Za-z0-9_]*=.*")) continue;
            String base = token.substring(token.lastIndexOf('/') + 1).toLowerCase(Locale.ROOT)
                    .replace("'", "").replace("\"", "").replaceAll("^[({]+", "");
            if (base.isEmpty() || base.startsWith("-") || WRAPPERS.contains(base)) continue;
            return base;
        }
        return "";
    }

    static boolean usesPackages(String command) {
        for (String segment : scan(command).segments) {
            if (PACKAGE_TOOLS.contains(firstWord(segment))) return true;
        }
        return false;
    }

    static boolean usesNetwork(String command) {
        for (String segment : scan(command).segments) {
            if (NETWORK_TOOLS.contains(firstWord(segment))) return true;
        }
        return false;
    }

    // ------------------------------------------------------------------ décision

    private static int rank(String decision) {
        if (Behavior.DENY.equals(decision)) return 2;
        if (Behavior.ASK.equals(decision)) return 1;
        return 0;
    }

    /** La décision la plus stricte parmi les permissions concernées par cette action. */
    static Verdict evaluate(Behavior behavior, Action action) {
        List<String> caps = new ArrayList<>();
        switch (action.target) {
            case "termux":
                caps.add("termux_executer");
                if (usesPackages(action.command)) caps.add("termux_paquets");
                if (usesNetwork(action.command)) caps.add("reseau_internet");
                break;
            case "vmos":
                caps.add("vmos_adb");
                break;
            case "telephone":
                caps.add("telephone_adb");
                break;
            default:
                return new Verdict(Behavior.DENY, "inconnu", caps);
        }
        if (chained(action.command)) caps.add("commandes_enchainees");
        String worst = Behavior.ALLOW;
        String why = "";
        for (String cap : caps) {
            String d = behavior.decision(cap);
            if (rank(d) > rank(worst)) {
                worst = d;
                why = cap;
            }
        }
        return new Verdict(worst, why, caps);
    }

    // ------------------------------------------------------------------ ADB

    static boolean validAddress(String address) {
        return address != null && address.matches("[A-Za-z0-9._\\-]{1,100}(:[0-9]{1,5})?");
    }

    /** Script lancé dans Termux pour une commande ADB visant une adresse précise (jamais « adb » sans cible). */
    static String adbScript(String address, String command) {
        String args = command.trim().replaceFirst("(?i)^adb\\s+", "");
        return "adb connect " + address + " >/dev/null 2>&1; adb -s " + address + " " + args;
    }

    // ------------------------------------------------------------------ résultat

    static String truncate(String text, int max) {
        if (text == null) return "";
        if (max <= 0 || text.length() <= max) return text;
        int head = Math.max(1, max * 6 / 10);
        int tail = Math.max(1, max - head);
        int omitted = text.length() - head - tail;
        return text.substring(0, head) + "\n[… " + omitted + " caractères omis …]\n" + text.substring(text.length() - tail);
    }

    static String formatResult(int exitCode, String stdout, String stderr, String error, int maxChars) {
        StringBuilder b = new StringBuilder();
        if (error != null && !error.isEmpty()) {
            b.append("ERREUR : ").append(error);
        } else {
            b.append("code de sortie ").append(exitCode);
            if (exitCode == 124) b.append(" (délai dépassé)");
        }
        String out = stdout == null ? "" : stdout.trim();
        String err = stderr == null ? "" : stderr.trim();
        if (!out.isEmpty()) b.append('\n').append(out);
        if (!err.isEmpty()) b.append("\n[stderr]\n").append(err);
        return truncate(b.toString(), maxChars);
    }
}
