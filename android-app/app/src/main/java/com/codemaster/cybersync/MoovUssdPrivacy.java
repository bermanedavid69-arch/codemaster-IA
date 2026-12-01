package com.codemaster.cybersync;

import java.util.Locale;

final class MoovUssdPrivacy {
    private MoovUssdPrivacy() {}

    static boolean isAllowedPackage(String packageName) {
        if (packageName == null) return false;
        return packageName.equals("com.android.phone")
                || packageName.equals("com.samsung.android.dialer")
                || packageName.equals("com.samsung.android.app.telephonyui");
    }

    static String classifyText(String text) {
        if (text == null || text.trim().isEmpty()) return "phone_ui_observed";
        String value = text.toLowerCase(Locale.ROOT);
        if (value.matches("(?s).*\\b(pin|otp|password|mot de passe|code secret|code de validation)\\b.*")) {
            return "sensitive_prompt_redacted";
        }
        if (value.contains("ussd") || value.contains("moov") || value.contains("solde")
                || value.contains("transfert") || value.contains("transaction")
                || value.contains("confirmer") || value.contains("annuler")
                || value.contains("montant") || value.contains("menu")) {
            return "ussd_screen_observed";
        }
        return "phone_ui_observed";
    }
}
