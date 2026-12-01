package com.codemaster.cybersync;

import static org.junit.Assert.*;
import java.util.HashSet;
import java.util.Set;
import org.junit.Test;

public class MoovLabSimulatorTest {
    @Test public void syntheticScenarioShowsValueCreationInVulnerableModel() {
        MoovLabSimulator.DemoResult result = MoovLabSimulator.runSyntheticScenario();
        assertTrue(result.vulnerableDemoCreatedValue);
    }

    @Test public void secureModelRejectsTransferAboveAuthoritativeBalance() {
        assertFalse(MoovLabSimulator.secureTransfer(1000L, 1500L));
    }

    @Test public void secureModelAllowsTransferWithinAuthoritativeBalance() {
        assertTrue(MoovLabSimulator.secureTransfer(1000L, 500L));
    }

    @Test public void duplicateTransactionIdentifierIsRejected() {
        Set<String> ids = new HashSet<>();
        assertTrue(MoovLabSimulator.isFirstPresentation(ids, "TX-1"));
        assertFalse(MoovLabSimulator.isFirstPresentation(ids, "TX-1"));
    }

    @Test public void scenarioReportsSecureRejectionAndReplayProtection() {
        MoovLabSimulator.DemoResult result = MoovLabSimulator.runSyntheticScenario();
        assertTrue(result.securePathRejectedUnauthorizedTransfer);
        assertTrue(result.replayWasRejected);
        assertTrue(result.report.contains("AUCUN RÉSEAU"));
        assertTrue(result.report.contains("ne prouve aucune vulnérabilité de Moov Money"));
    }
}
