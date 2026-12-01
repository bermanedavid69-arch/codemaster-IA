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
        if (containsAny(value, "transaction réussie", "transaction reussie",
                "opération réussie", "operation reussie", "effectuée avec succès",
                "effectuee avec succes", "transaction successful", "payment successful",
                "successfully completed", "transaction completed")) {
            return "success_confirmation_observed";
        }
        if (containsAny(value, "échec de la transaction", "echec de la transaction",
                "transaction échouée", "transaction echouee", "transaction failed",
                "opération refusée", "operation refusee", "insufficient funds",
                "solde insuffisant", "transaction annulée", "transaction annulee")) {
            return "failure_or_rejection_observed";
        }
        if (containsAny(value, "ussd", "moov", "solde", "transfert",
                "transaction", "confirmer", "annuler", "montant", "menu")) {
            return "ussd_screen_observed";
        }
        return "phone_ui_observed";
    }

    private static boolean containsAny(String value, String... terms) {
        for (String term : terms) {
            if (value.contains(term)) return true;
        }
        return false;
    }
}
