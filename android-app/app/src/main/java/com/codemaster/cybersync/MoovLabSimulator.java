package com.codemaster.cybersync;

import java.util.HashSet;
import java.util.Set;

/**
 * Deterministic, offline-only teaching simulator.
 * It has no network, SIM, USSD, payment-provider, or real-account integration.
 */
final class MoovLabSimulator {
    private static final long INITIAL_SENDER = 1000L;
    private static final long INITIAL_RECIPIENT = 200L;

    static final class DemoResult {
        final String report;
        final boolean vulnerableDemoCreatedValue;
        final boolean securePathRejectedUnauthorizedTransfer;
        final boolean replayWasRejected;

        DemoResult(String report, boolean created, boolean rejected, boolean replayRejected) {
            this.report = report;
            this.vulnerableDemoCreatedValue = created;
            this.securePathRejectedUnauthorizedTransfer = rejected;
            this.replayWasRejected = replayRejected;
        }
    }

    private MoovLabSimulator() {}

    static DemoResult runSyntheticScenario() {
        StringBuilder report = new StringBuilder();
        report.append("SCÉNARIO SYNTHÉTIQUE — AUCUN RÉSEAU / AUCUNE SIM / AUCUN ARGENT RÉEL\n\n");
        report.append("Comptes fictifs : TEST-A = 1 000 unités ; TEST-B = 200 unités.\n");
        report.append("1) Démonstration pédagogique du défaut de conception\n");
        report.append("Le scénario suppose un serveur fictif qui fait confiance à un solde déclaré par le client au lieu de recalculer les fonds depuis son registre autoritatif.\n");
        long displayedBalanceTamperedInDemo = 5000L;
        long requestedTransferInDemo = 1500L;
        long unsafeSenderAfter = displayedBalanceTamperedInDemo - requestedTransferInDemo;
        long unsafeRecipientAfter = INITIAL_RECIPIENT + requestedTransferInDemo;
        long unsafeTotalAfter = unsafeSenderAfter + unsafeRecipientAfter;
        long initialTotal = INITIAL_SENDER + INITIAL_RECIPIENT;
        boolean valueCreated = unsafeTotalAfter > initialTotal;
        report.append("Observation simulée : l'interface affiche 5 000 unités alors que le registre de référence contient 1 000.\n");
        report.append("Dans le modèle vulnérable fictif, un transfert de 1 500 est accepté à tort.\n");
        report.append("Total avant : ").append(initialTotal).append(" ; total après : ").append(unsafeTotalAfter).append(".\n");
        report.append("Résultat : ").append(valueCreated ? "CRÉATION DE VALEUR FICTIVE DÉTECTÉE." : "Aucune création de valeur détectée.").append("\n\n");

        report.append("2) Même scénario avec les contrôles corrigés\n");
        report.append("Le serveur utilise uniquement le registre autoritatif et vérifie les fonds disponibles avant tout débit atomique.\n");
        boolean secureRejected = requestedTransferInDemo > INITIAL_SENDER;
        report.append("Transfert de 1 500 unités : ").append(secureRejected ? "REJETÉ — fonds insuffisants." : "accepté.").append("\n");
        report.append("Le solde de TEST-A reste ").append(INITIAL_SENDER).append(" et celui de TEST-B reste ").append(INITIAL_RECIPIENT).append(".\n\n");

        report.append("3) Contrôle anti-rejeu\n");
        Set<String> processed = new HashSet<>();
        boolean first = processed.add("SYNTHETIC-TX-001");
        boolean replayRejected = !processed.add("SYNTHETIC-TX-001");
        report.append("Première présentation : ").append(first ? "reconnue comme nouvelle." : "rejetée.").append("\n");
        report.append("Deuxième présentation du même identifiant : ").append(replayRejected ? "rejetée comme doublon." : "acceptée à tort.").append("\n\n");

        report.append("4) Protections recommandées\n");
        report.append("• Le solde faisant autorité doit être calculé côté serveur, jamais depuis une valeur fournie par l'application.\n");
        report.append("• Chaque transfert doit être une écriture atomique dans un registre comptable (ledger).\n");
        report.append("• Vérifier le solde disponible et les limites côté serveur avant validation.\n");
        report.append("• Appliquer une clé d'idempotence unique et persistante à chaque transaction.\n");
        report.append("• Journaliser les décisions, corréler débit et crédit et déclencher des alertes d'anomalies.\n");
        report.append("• Exiger une authentification et une autorisation côté serveur pour chaque opération.\n");
        report.append("• Réconcilier régulièrement les soldes et les mouvements comptables.\n\n");

        report.append("Limite : cette démonstration illustre une classe de défaut de conception dans un modèle inventé. Elle ne prouve aucune vulnérabilité de Moov Money et ne décrit aucune procédure d'accès à son système.");
        return new DemoResult(report.toString(), valueCreated, secureRejected, replayRejected);
    }

    static boolean secureTransfer(long senderBalance, long amount) {
        return amount > 0 && amount <= senderBalance;
    }

    static boolean isFirstPresentation(Set<String> processedIds, String transactionId) {
        return transactionId != null && !transactionId.isEmpty() && processedIds.add(transactionId);
    }
}
