package com.codemaster.cybersync;

import android.graphics.Typeface;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.BackgroundColorSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.text.style.TypefaceSpan;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Rendu Markdown minimal : blocs de code ```, `code`, **gras**, titres # et listes - . */
final class MarkdownLite {
    private static final Pattern INLINE = Pattern.compile("\\*\\*(.+?)\\*\\*|`([^`\\n]+)`");

    private MarkdownLite() { }

    static CharSequence render(String raw, int codeBackground) {
        SpannableStringBuilder out = new SpannableStringBuilder();
        String[] parts = raw.split("```", -1);
        for (int i = 0; i < parts.length; i++) {
            String part = parts[i];
            if (i % 2 == 0) {
                appendText(out, part, codeBackground);
                continue;
            }
            String code = part;
            int newline = part.indexOf('\n');
            if (newline >= 0 && part.substring(0, newline).trim().matches("[A-Za-z0-9_+#.-]*")) {
                code = part.substring(newline + 1);
            }
            while (code.endsWith("\n")) code = code.substring(0, code.length() - 1);
            if (out.length() > 0 && out.charAt(out.length() - 1) != '\n') out.append('\n');
            int start = out.length();
            out.append(code.isEmpty() ? " " : code);
            int end = out.length();
            out.setSpan(new TypefaceSpan("monospace"), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            out.setSpan(new BackgroundColorSpan(codeBackground), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            out.setSpan(new RelativeSizeSpan(0.88f), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            out.append('\n');
        }
        while (out.length() > 0 && out.charAt(out.length() - 1) == '\n') out.delete(out.length() - 1, out.length());
        return out;
    }

    private static void appendText(SpannableStringBuilder out, String text, int codeBackground) {
        String[] lines = text.split("\n", -1);
        for (int i = 0; i < lines.length; i++) {
            String line = lines[i];
            boolean heading = false;
            int hashes = 0;
            while (hashes < line.length() && line.charAt(hashes) == '#') hashes++;
            if (hashes > 0 && hashes <= 4 && line.length() > hashes && line.charAt(hashes) == ' ') {
                heading = true;
                line = line.substring(hashes + 1);
            } else if (line.startsWith("- ") || line.startsWith("* ")) {
                line = "\u2022 " + line.substring(2);
            }
            int lineStart = out.length();
            appendInline(out, line, codeBackground);
            if (heading && out.length() > lineStart) {
                out.setSpan(new StyleSpan(Typeface.BOLD), lineStart, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                out.setSpan(new RelativeSizeSpan(1.12f), lineStart, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            if (i < lines.length - 1) out.append('\n');
        }
    }

    private static void appendInline(SpannableStringBuilder out, String line, int codeBackground) {
        Matcher matcher = INLINE.matcher(line);
        int last = 0;
        while (matcher.find()) {
            out.append(line, last, matcher.start());
            int start = out.length();
            if (matcher.group(1) != null) {
                out.append(matcher.group(1));
                out.setSpan(new StyleSpan(Typeface.BOLD), start, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            } else {
                out.append(matcher.group(2));
                out.setSpan(new TypefaceSpan("monospace"), start, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                out.setSpan(new BackgroundColorSpan(codeBackground), start, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            last = matcher.end();
        }
        out.append(line, last, line.length());
    }
}
