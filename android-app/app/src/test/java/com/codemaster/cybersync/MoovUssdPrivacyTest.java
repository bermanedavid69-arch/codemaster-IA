package com.codemaster.cybersync;

import static org.junit.Assert.*;
import org.junit.Test;

public class MoovUssdPrivacyTest {
    @Test public void acceptsOnlyKnownPhoneUiPackages() {
        assertTrue(MoovUssdPrivacy.isAllowedPackage("com.android.phone"));
        assertTrue(MoovUssdPrivacy.isAllowedPackage("com.samsung.android.dialer"));
        assertFalse(MoovUssdPrivacy.isAllowedPackage("com.whatsapp"));
        assertFalse(MoovUssdPrivacy.isAllowedPackage(null));
    }

    @Test public void sensitivePromptsAreClassifiedWithoutSavingText() {
        assertEquals("sensitive_prompt_redacted",
                MoovUssdPrivacy.classifyText("Veuillez saisir votre PIN"));
        assertEquals("sensitive_prompt_redacted",
                MoovUssdPrivacy.classifyText("Enter OTP"));
    }

    @Test public void transactionConfirmationIsRecognized() {
        assertEquals("success_confirmation_observed",
                MoovUssdPrivacy.classifyText("Votre transaction est effectuée avec succès"));
    }

    @Test public void transactionFailureIsRecognized() {
        assertEquals("failure_or_rejection_observed",
                MoovUssdPrivacy.classifyText("Solde insuffisant"));
    }

    @Test public void ussdScreensAreClassified() {
        assertEquals("ussd_screen_observed",
                MoovUssdPrivacy.classifyText("Moov Money - Votre solde"));
    }

    @Test public void unrelatedPhoneScreensAreNotMislabelledAsUssd() {
        assertEquals("phone_ui_observed",
                MoovUssdPrivacy.classifyText("Appel en cours"));
    }
}
