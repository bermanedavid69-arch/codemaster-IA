package com.codemaster.cybersync;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Date;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * comportement.txt : seule source du comportement et des permissions de l'IA.
 *
 * Le fichier vit dans le stockage privé de l'appli (filesDir/comportement.txt), il est modifiable à tout moment
 * depuis Réglages. Trois blocs :
 *  - [comportement] : texte libre envoyé au modèle comme consigne système (seule partie que le modèle lit) ;
 *  - [parametres]   : température, longueur, nombre d'actions, délais, adresses ADB... (appliqués par l'appli) ;
 *  - [permissions]  : autoriser | demander | refuser pour chaque capacité (appliquées par l'appli, jamais par le modèle).
 *
 * Aucune permission n'est fixée dans le code : une valeur absente prend la valeur de « defaut », une valeur illisible
 * vaut « demander », une capacité inconnue du fichier est ignorée.
 */
public final class Behavior {
    public static final String FILE_NAME = "comportement.txt";
    public static final String BACKUP_DIR = "comportement_sauvegardes";
    public static final int MAX_FILE_BYTES = 65536;
    public static final int MAX_PROMPT_CHARS = 2000;
    public static final int KEEP_BACKUPS = 5;

    public static final String ALLOW = "autoriser";
    public static final String ASK = "demander";
    public static final String DENY = "refuser";

    /** Capacités que le code sait vérifier. Toute autre clé du bloc [permissions] est ignorée avec un avertissement. */
    public static final List<String> CAPABILITIES = Arrays.asList(
            "termux_executer", "termux_paquets", "vmos_adb", "telephone_adb", "reseau_internet", "commandes_enchainees");

    private static final Set<String> SECTIONS = new HashSet<>(Arrays.asList("comportement", "parametres", "permissions"));

    public static final String DEFAULT_TEXT = String.join("\n",
            "# comportement.txt : tout est modifiable. Une ligne qui commence par # est un commentaire.",
            "# Le texte de [comportement] est la seule partie que le modèle lit (2000 caractères maximum).",
            "# Il est pris en compte à la prochaine conversation (bouton « Nouveau » dans le chat).",
            "# Les blocs [parametres] et [permissions] sont appliqués par l'appli, tout de suite.",
            "",
            "[comportement]",
            "Tu es CodeMaster, l'assistant de mon téléphone. Tu réponds en français, simplement.",
            "Tu travailles uniquement dans Termux et dans VMOS.",
            "Pour agir, écris une seule ligne, puis rien d'autre :",
            "ACTION termux: <commande>",
            "ACTION vmos: <commande adb>",
            "Exemples : ACTION termux: ls -la    /    ACTION vmos: shell pm list packages",
            "Je te renvoie le résultat, puis tu continues jusqu'à atteindre l'objectif.",
            "Quand c'est fini, écris OBJECTIF ATTEINT suivi d'un résumé.",
            "Tu n'inventes jamais le résultat d'une commande.",
            "",
            "[parametres]",
            "temperature = 0.6",
            "longueur_reponse = 512",
            "# nombre maximum d'actions par objectif, 0 = illimité",
            "etapes_max = 30",
            "# durée maximale d'une commande en secondes, 0 = illimité",
            "delai_commande_s = 120",
            "# adresse ADB de VMOS, à relever dans VMOS (exemple : 127.0.0.1:5555)",
            "vmos_adresse =",
            "# adresse ADB sans fil du téléphone, seulement si tu utilises telephone_adb",
            "telephone_adresse =",
            "# taille maximale d'un résultat de commande renvoyé à l'IA (caractères)",
            "sortie_max_caracteres = 1500",
            "",
            "[permissions]",
            "# valeurs : autoriser | demander | refuser",
            "defaut = demander",
            "termux_executer = autoriser",
            "termux_paquets = autoriser",
            "vmos_adb = autoriser",
            "telephone_adb = demander",
            "reseau_internet = autoriser",
            "commandes_enchainees = autoriser",
            "");

    // ---- [comportement]
    public String prompt = "";
    // ---- [parametres]
    public float temperature = 0.6f;
    public int maxReplyTokens = 512;
    public int maxSteps = 30;
    public int commandTimeoutSeconds = 120;
    public int outputMaxChars = 1500;
    public String vmosAddress = "";
    public String phoneAddress = "";
    // ---- [permissions]
    public String defaultDecision = ASK;
    public final Map<String, String> permissions = new LinkedHashMap<>();
    /** Remarques du dernier chargement (valeurs corrigées, clés inconnues...). */
    public final List<String> warnings = new ArrayList<>();

    private Behavior() { }

    // ------------------------------------------------------------------ lecture

    public static Behavior parse(String text) {
        Behavior b = new Behavior();
        String normalized = (text == null ? "" : text).replace("\r\n", "\n").replace('\r', '\n');
        if (normalized.startsWith("\uFEFF")) normalized = normalized.substring(1);
        String section = "";
        boolean promptSection = false;
        StringBuilder prompt = new StringBuilder();
        for (String raw : normalized.split("\n", -1)) {
            String line = raw.trim();
            if (line.startsWith("#")) continue;
            if (line.startsWith("[") && line.endsWith("]") && line.length() > 2) {
                section = line.substring(1, line.length() - 1).trim().toLowerCase(Locale.ROOT);
                if (section.equals("comportement")) promptSection = true;
                else if (!SECTIONS.contains(section)) b.warnings.add("Bloc inconnu ignoré : [" + section + "]");
                continue;
            }
            if (section.equals("comportement")) {
                prompt.append(raw.replaceAll("\\s+$", "")).append('\n');
            } else if (section.equals("parametres")) {
                readParameter(b, line);
            } else if (section.equals("permissions")) {
                readPermission(b, line);
            } else if (!line.isEmpty() && section.isEmpty()) {
                b.warnings.add("Ligne hors bloc ignorée : « " + shorten(line) + " »");
            }
            // les lignes d'un bloc inconnu sont ignorées : le bloc a déjà été signalé
        }
        String text2 = prompt.toString().trim();
        if (text2.length() > MAX_PROMPT_CHARS) {
            text2 = text2.substring(0, MAX_PROMPT_CHARS);
            b.warnings.add("[comportement] : texte coupé à " + MAX_PROMPT_CHARS + " caractères.");
        }
        if (!promptSection) b.warnings.add("Bloc [comportement] absent : l'IA tourne sans consigne.");
        else if (text2.isEmpty()) b.warnings.add("Le bloc [comportement] est vide : l'IA tourne sans consigne.");
        b.prompt = text2;
        if (!b.vmosAddress.isEmpty() && !ActionParser.validAddress(b.vmosAddress)) {
            b.warnings.add("vmos_adresse : « " + shorten(b.vmosAddress) + " » n'est pas une adresse valide (exemple : 127.0.0.1:5555).");
        }
        if (!b.phoneAddress.isEmpty() && !ActionParser.validAddress(b.phoneAddress)) {
            b.warnings.add("telephone_adresse : « " + shorten(b.phoneAddress) + " » n'est pas une adresse valide.");
        }
        return b;
    }

    private static String shorten(String s) { return s.length() > 40 ? s.substring(0, 40) + "…" : s; }

    private static void readParameter(Behavior b, String line) {
        if (line.isEmpty()) return;
        int eq = line.indexOf('=');
        if (eq <= 0) {
            b.warnings.add("Ligne ignorée dans [parametres] : « " + shorten(line) + " »");
            return;
        }
        String key = line.substring(0, eq).trim().toLowerCase(Locale.ROOT);
        String value = line.substring(eq + 1).trim();
        switch (key) {
            case "temperature": {
                double t;
                try {
                    t = Double.parseDouble(value.replace(',', '.'));
                } catch (NumberFormatException e) {
                    t = Double.NaN;
                }
                if (Double.isNaN(t)) {
                    b.warnings.add("temperature : valeur « " + shorten(value) + " » illisible, " + b.temperature + " conservé.");
                    break;
                }
                double fixed = Math.max(0.1, Math.min(1.2, t));
                if (fixed != t) b.warnings.add("temperature : ramenée entre 0,1 et 1,2.");
                b.temperature = (float) fixed;
                break;
            }
            case "longueur_reponse":
                b.maxReplyTokens = intValue(b, key, value, b.maxReplyTokens, 64, 1024);
                break;
            case "etapes_max":
                b.maxSteps = intValue(b, key, value, b.maxSteps, 0, 1000);
                break;
            case "delai_commande_s":
                b.commandTimeoutSeconds = intValue(b, key, value, b.commandTimeoutSeconds, 0, 3600);
                break;
            case "sortie_max_caracteres":
                b.outputMaxChars = intValue(b, key, value, b.outputMaxChars, 200, 6000);
                break;
            case "vmos_adresse":
                b.vmosAddress = value;
                break;
            case "telephone_adresse":
                b.phoneAddress = value;
                break;
            default:
                b.warnings.add("Paramètre inconnu ignoré : " + key);
        }
    }

    private static int intValue(Behavior b, String key, String value, int fallback, int min, int max) {
        int n;
        try {
            n = Integer.parseInt(value.trim());
        } catch (NumberFormatException e) {
            b.warnings.add(key + " : valeur « " + shorten(value) + " » illisible, " + fallback + " conservé.");
            return fallback;
        }
        if (n < min || n > max) {
            int fixed = Math.max(min, Math.min(max, n));
            b.warnings.add(key + " : " + n + " hors limites (" + min + " à " + max + "), ramené à " + fixed + ".");
            return fixed;
        }
        return n;
    }

    private static String normalizeDecision(String value) {
        String v = value.trim().toLowerCase(Locale.ROOT);
        if (v.equals(ALLOW) || v.equals(ASK) || v.equals(DENY)) return v;
        return null;
    }

    private static void readPermission(Behavior b, String line) {
        if (line.isEmpty()) return;
        int eq = line.indexOf('=');
        if (eq <= 0) {
            b.warnings.add("Ligne ignorée dans [permissions] : « " + shorten(line) + " »");
            return;
        }
        String key = line.substring(0, eq).trim().toLowerCase(Locale.ROOT);
        String value = line.substring(eq + 1).trim();
        String decision = normalizeDecision(value);
        if (key.equals("defaut")) {
            if (decision == null) b.warnings.add("defaut : valeur « " + shorten(value) + " » inconnue, « demander » conservé.");
            else b.defaultDecision = decision;
            return;
        }
        if (!CAPABILITIES.contains(key)) {
            b.warnings.add("Permission inconnue ignorée : " + key);
            return;
        }
        if (decision == null) {
            b.warnings.add(key + " : valeur « " + shorten(value) + " » inconnue, « demander » utilisé.");
            decision = ASK;
        }
        b.permissions.put(key, decision);
    }

    /** Décision pour une capacité : ALLOW, ASK ou DENY. Une capacité inconnue est refusée. */
    public String decision(String capability) {
        if (!CAPABILITIES.contains(capability)) return DENY;
        String value = permissions.get(capability);
        return value != null ? value : defaultDecision;
    }

    public String summary() {
        int allow = 0, ask = 0, deny = 0;
        for (String c : CAPABILITIES) {
            String d = decision(c);
            if (d.equals(ALLOW)) allow++;
            else if (d.equals(ASK)) ask++;
            else deny++;
        }
        return "Permissions : " + allow + " autorisée(s), " + ask + " sur validation, " + deny + " refusée(s). "
                + "Actions max par objectif : " + (maxSteps == 0 ? "illimité" : String.valueOf(maxSteps)) + ". "
                + "Texte envoyé à l'IA : " + prompt.length() + " caractères.";
    }

    /** Ce qui change entre l'ancien fichier et celui-ci (pour la confirmation d'un import). */
    public List<String> changesFrom(Behavior old) {
        List<String> out = new ArrayList<>();
        for (String c : CAPABILITIES) {
            if (!decision(c).equals(old.decision(c))) out.add(c + " : " + old.decision(c) + " \u2192 " + decision(c));
        }
        if (!prompt.equals(old.prompt)) out.add("texte de [comportement] modifié (" + old.prompt.length() + " \u2192 " + prompt.length() + " caractères)");
        if (maxSteps != old.maxSteps) out.add("etapes_max : " + old.maxSteps + " \u2192 " + maxSteps);
        if (commandTimeoutSeconds != old.commandTimeoutSeconds) out.add("delai_commande_s : " + old.commandTimeoutSeconds + " \u2192 " + commandTimeoutSeconds);
        if (Math.abs(temperature - old.temperature) > 0.001f) out.add("temperature : " + old.temperature + " \u2192 " + temperature);
        if (maxReplyTokens != old.maxReplyTokens) out.add("longueur_reponse : " + old.maxReplyTokens + " \u2192 " + maxReplyTokens);
        if (!vmosAddress.equals(old.vmosAddress)) out.add("vmos_adresse modifiée");
        if (!phoneAddress.equals(old.phoneAddress)) out.add("telephone_adresse modifiée");
        return out;
    }

    // ------------------------------------------------------------------ fichier

    public static File file(Context context) { return new File(context.getFilesDir(), FILE_NAME); }

    /** Texte du fichier ; le crée avec le modèle par défaut s'il n'existe pas ; null s'il est illisible. */
    public static String readRaw(Context context) {
        File f = file(context);
        try {
            if (!f.isFile()) {
                writeAtomic(f, DEFAULT_TEXT.getBytes(StandardCharsets.UTF_8));
                return DEFAULT_TEXT;
            }
            if (f.length() > MAX_FILE_BYTES) return null;
            return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
        } catch (Exception e) {
            return null;
        }
    }

    /** Charge le fichier. S'il est illisible : consigne par défaut et toutes les permissions sur « demander ». */
    public static Behavior load(Context context) {
        String text = readRaw(context);
        if (text == null) {
            Behavior fallback = new Behavior();
            fallback.prompt = parse(DEFAULT_TEXT).prompt;
            fallback.warnings.add("comportement.txt illisible : consigne par défaut, tout sur « demander ».");
            return fallback;
        }
        return parse(text);
    }

    /** Enregistre le texte (sauvegarde l'ancienne version, garde les {@value #KEEP_BACKUPS} dernières). */
    public static void save(Context context, String text) throws Exception {
        String clean = text.replace("\r\n", "\n").replace('\r', '\n');
        byte[] bytes = clean.getBytes(StandardCharsets.UTF_8);
        if (bytes.length > MAX_FILE_BYTES) {
            throw new IllegalArgumentException("fichier trop gros (" + (MAX_FILE_BYTES / 1024) + " Ko maximum)");
        }
        File target = file(context);
        backupCurrent(context, target, clean);
        writeAtomic(target, bytes);
    }

    /** Anciennes versions, la plus récente d'abord. */
    public static List<File> backups(Context context) {
        File dir = new File(context.getFilesDir(), BACKUP_DIR);
        File[] files = dir.listFiles((d, name) -> name.startsWith("comportement-") && name.endsWith(".txt"));
        List<File> out = new ArrayList<>();
        if (files == null) return out;
        out.addAll(Arrays.asList(files));
        Collections.sort(out, (a, c) -> c.getName().compareTo(a.getName()));
        return out;
    }

    private static void backupCurrent(Context context, File target, String newText) {
        try {
            if (!target.isFile()) return;
            String old = new String(Files.readAllBytes(target.toPath()), StandardCharsets.UTF_8);
            if (old.equals(newText)) return;
            File dir = new File(context.getFilesDir(), BACKUP_DIR);
            if (!dir.isDirectory() && !dir.mkdirs()) return;
            String stamp = new SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.US).format(new Date());
            Files.write(new File(dir, "comportement-" + stamp + ".txt").toPath(), old.getBytes(StandardCharsets.UTF_8));
            List<File> all = backups(context);
            for (int i = KEEP_BACKUPS; i < all.size(); i++) all.get(i).delete();
        } catch (Exception ignored) {
            // la sauvegarde est un confort : son échec ne doit pas empêcher d'enregistrer
        }
    }

    private static void writeAtomic(File target, byte[] bytes) throws Exception {
        File temp = new File(target.getParentFile(), target.getName() + ".tmp");
        try (FileOutputStream out = new FileOutputStream(temp)) {
            out.write(bytes);
            out.getFD().sync();
        }
        try {
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (AtomicMoveNotSupportedException unsupported) {
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
        }
    }
}
