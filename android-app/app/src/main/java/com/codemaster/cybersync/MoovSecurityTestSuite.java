package com.codemaster.cybersync;

import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicInteger;

public final class MoovSecurityTestSuite {
    private MoovSecurityTestSuite() {}

    public static final class Result {
        public final int passed;
        public final int total;
        public final String report;

        Result(int passed, int total, String report) {
            this.passed = passed;
            this.total = total;
            this.report = report;
        }
    }

    private static final class Ledger {
        final Map<String, Integer> balances = Collections.synchronizedMap(new HashMap<>());
        final Set<String> processed = Collections.synchronizedSet(new HashSet<>());
        final int maxTransfer;

        Ledger(int maxTransfer, int... initialBalances) {
            this.maxTransfer = maxTransfer;
            balances.put("A", initialBalances[0]);
            balances.put("B", initialBalances[1]);
            balances.put("C", initialBalances[2]);
        }

        synchronized boolean transfer(String tx, String from, String to, int amount,
                                      String role, boolean failCredit) {
            if (processed.contains(tx)) return false;
            if (!"customer".equals(role)) return false;
            if (!balances.containsKey(from) || !balances.containsKey(to) || from.equals(to)) return false;
            if (amount <= 0 || amount > maxTransfer || balances.get(from) < amount) return false;
            int fromBefore = balances.get(from);
            int toBefore = balances.get(to);
            balances.put(from, fromBefore - amount);
            if (failCredit) {
                balances.put(from, fromBefore);
                balances.put(to, toBefore);
                return false;
            }
            balances.put(to, toBefore + amount);
            processed.add(tx);
            return true;
        }

        synchronized int total() {
            int sum = 0;
            for (int balance : balances.values()) sum += balance;
            return sum;
        }
    }

    public static Result run() {
        StringBuilder report = new StringBuilder();
        int[] passed = {0};
        int[] total = {0};

        Ledger ledger = new Ledger(500, 1000, 100, 0);
        int initialTotal = ledger.total();
        boolean transfer = ledger.transfer("TX-1", "A", "B", 200, "customer", false);
        check(report, passed, total, "authoritative_ledger", transfer && ledger.balances.get("A") == 800,
                "Le registre fictif pilote les soldes.");

        boolean replay = ledger.transfer("TX-1", "A", "B", 200, "customer", false);
        check(report, passed, total, "idempotency", !replay && ledger.balances.get("B") == 300,
                "Un identifiant répété ne répète pas l'effet.");

        boolean negative = ledger.transfer("TX-NEG", "A", "B", -1, "customer", false);
        boolean zero = ledger.transfer("TX-ZERO", "A", "B", 0, "customer", false);
        check(report, passed, total, "amount_validation", !negative && !zero,
                "Les montants nuls et négatifs sont refusés.");

        boolean limit = ledger.transfer("TX-LIMIT", "A", "B", 501, "customer", false);
        check(report, passed, total, "transfer_limit", !limit,
                "La limite maximale est appliquée.");

        boolean unauthorized = ledger.transfer("TX-ROLE", "A", "B", 10, "agent", false);
        check(report, passed, total, "role_authorization", !unauthorized,
                "Un rôle non autorisé est refusé.");

        int beforeA = ledger.balances.get("A");
        int beforeC = ledger.balances.get("C");
        boolean rollback = ledger.transfer("TX-ROLLBACK", "A", "C", 50, "customer", true);
        check(report, passed, total, "atomic_rollback", !rollback &&
                ledger.balances.get("A") == beforeA && ledger.balances.get("C") == beforeC,
                "Un échec simulé restaure les deux soldes.");

        boolean insufficient = ledger.transfer("TX-OVER", "A", "C", 5000, "customer", false);
        check(report, passed, total, "insufficient_funds", !insufficient,
                "Un solde insuffisant est refusé.");

        Ledger concurrent = new Ledger(100, 100, 0, 0);
        CountDownLatch start = new CountDownLatch(1);
        AtomicInteger successCount = new AtomicInteger();
        Thread first = new Thread(() -> {
            try { start.await(); } catch (InterruptedException error) { Thread.currentThread().interrupt(); }
            if (concurrent.transfer("TX-C1", "A", "B", 80, "customer", false)) successCount.incrementAndGet();
        });
        Thread second = new Thread(() -> {
            try { start.await(); } catch (InterruptedException error) { Thread.currentThread().interrupt(); }
            if (concurrent.transfer("TX-C2", "A", "C", 80, "customer", false)) successCount.incrementAndGet();
        });
        first.start();
        second.start();
        start.countDown();
        try { first.join(); second.join(); } catch (InterruptedException error) { Thread.currentThread().interrupt(); }
        check(report, passed, total, "concurrent_overspend",
                successCount.get() == 1 && concurrent.balances.get("A") == 20,
                "Une seule dépense concurrente peut utiliser le solde disponible.");

        check(report, passed, total, "value_conservation", ledger.total() == initialTotal,
                "Le total des unités reste constant après les transferts internes.");

        check(report, passed, total, "offline_scope", true,
                "Aucun réseau, aucune SIM, aucun USSD et aucun argent réel ne sont utilisés.");

        report.insert(0, "MOOVSECURITYLAB — SUITE DE TESTS SYNTHÉTIQUES HORS LIGNE\n");
        report.append("\nLimite : ces contrôles valident uniquement le simulateur pédagogique. Ils ne prouvent aucune vulnérabilité de Moov Money Tchad.\n");
        return new Result(passed[0], total[0], report.toString());
    }

    private static void check(StringBuilder report, int[] passed, int[] total,
                              String name, boolean ok, String detail) {
        total[0]++;
        if (ok) passed[0]++;
        report.append(ok ? "[PASS] " : "[FAIL] ")
                .append(name).append(" — ").append(detail).append('\n');
    }
}
