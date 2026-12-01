package com.codemaster.cybersync;

import android.accessibilityservice.AccessibilityServiceInfo;
import android.app.Activity;
import android.content.ComponentName;
import android.content.Intent;
import android.os.Bundle;
import android.provider.Settings;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityManager;
import android.graphics.Typeface;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.ScrollView;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.regex.Pattern;
import org.json.JSONObject;

public final class MoovSecurityActivity extends Activity {
    private static final String[] CATEGORIES = {
            "Intégrité du solde",
            "Authentification",
            "Anti-rejeu",
            "Concurrence",
            "Gestion d'erreur",
            "Journalisation",
            "Autre observation"
    };
    private static final String[] SEVERITIES = {"Info", "Faible", "Moyenne", "Élevée", "Critique"};
    private static final Pattern LONG_DIGIT_SEQUENCE = Pattern.compile("\\d{6,}");
    private static final Pattern SECRET_WORDS = Pattern.compile(
            "(?i)\\b(pin|otp|mot de passe|password|code secret|jeton|token)\\b"
    );

    private TextView status;
    private TextView ussdStatus;
    private Spinner category;
    private Spinner severity;
    private EditText expected;
    private EditText observed;
    private TextView demoReport;
    private TextView suiteReport;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        buildUi();
    }

    @Override
    protected void onResume() {
        super.onResume();
        updateUssdStatus();
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density);
    }

    private TextView text(String value, int size, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        if (bold) view.setTypeface(null, Typeface.BOLD);
        view.setPadding(0, dp(5), 0, dp(5));
        return view;
    }

    private Button button(String value) {
        Button button = new Button(this);
        button.setText(value);
        button.setAllCaps(false);
        button.setMinHeight(dp(48));
        return button;
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(16));

        root.addView(text("MoovSecurityLab", 24, true));
        root.addView(text(
                "Observation USSD limitée : CodeMaster lit uniquement les écrans de l'application téléphonique pendant une session démarrée volontairement. " +
                "Aucun appui, aucune saisie, aucun déclenchement USSD et aucune validation financière automatiques.",
                14, false
        ));

        root.addView(text("Contrôle d'observation USSD", 18, true));
        Button accessibilitySettings = button("Activer CodeMaster dans les paramètres d'accessibilité");
        accessibilitySettings.setOnClickListener(view ->
                startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        root.addView(accessibilitySettings);

        Button startObservation = button("Démarrer une session d'observation (10 minutes)");
        startObservation.setOnClickListener(view -> startUssdObservation());
        root.addView(startObservation);

        Button stopObservation = button("ARRÊT D'URGENCE — terminer la session");
        stopObservation.setOnClickListener(view -> {
            MoovUssdSession.stop(this);
            updateUssdStatus();
            status.setText("Session arrêtée immédiatement. Aucune action téléphonique n'a été exécutée.");
        });
        root.addView(stopObservation);

        ussdStatus = text("", 13, true);
        root.addView(ussdStatus);
        root.addView(text(
                "Procédure : active le service ci-dessus, démarre une session ici, puis ouvre toi-même le menu USSD normal dans l'application Téléphone. " +
                "CodeMaster observe les écrans autorisés sans toucher aux boutons. Arrête la session dès la vérification terminée.",
                12, false
        ));

        Button runDemo = button("Lancer la démonstration synthétique hors ligne");
        runDemo.setOnClickListener(view -> runSyntheticDemo());
        root.addView(runDemo);
        demoReport = text("La démonstration compare deux modèles fictifs.", 13, false);
        demoReport.setTextIsSelectable(true);
        root.addView(demoReport);

        Button runSuite = button("Lancer la suite complète de tests synthétiques");
        runSuite.setOnClickListener(view -> runSecurityTestSuite());
        root.addView(runSuite);
        suiteReport = text("La suite vérifie les contrôles du registre fictif hors ligne.", 13, false);
        suiteReport.setTextIsSelectable(true);
        root.addView(suiteReport);

        root.addView(text(
                "Confidentialité : le texte USSD, les numéros, soldes, PIN et OTP ne sont jamais enregistrés. Seuls un horodatage, une catégorie d'écran et le nom du composant téléphonique sont conservés localement.",
                12, true
        ));

        root.addView(text("Catégorie de contrôle", 15, true));
        category = new Spinner(this);
        category.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, CATEGORIES));
        root.addView(category);

        root.addView(text("Niveau de gravité estimé", 15, true));
        severity = new Spinner(this);
        severity.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, SEVERITIES));
        root.addView(severity);

        root.addView(text("Résultat attendu (anonymisé)", 15, true));
        expected = new EditText(this);
        expected.setHint("Ex. : le solde de référence ne doit pas changer");
        expected.setMinLines(2);
        expected.setMaxLines(4);
        root.addView(expected);

        root.addView(text("Observation constatée (anonymisée)", 15, true));
        observed = new EditText(this);
        observed.setHint("Décris uniquement le comportement, sans donnée de compte ni secret");
        observed.setMinLines(3);
        observed.setMaxLines(6);
        root.addView(observed);

        Button save = button("Enregistrer l'observation locale");
        save.setOnClickListener(view -> saveObservation());
        root.addView(save);

        Button refresh = button("Actualiser le journal local");
        refresh.setOnClickListener(view -> {
            updateStatus();
            updateUssdStatus();
        });
        root.addView(refresh);

        status = text("", 13, false);
        root.addView(status);
        Button back = button("Retour à CodeMaster");
        back.setOnClickListener(view -> finish());
        root.addView(back);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(root, new ScrollView.LayoutParams(-1, -2));
        setContentView(scroll, new ViewGroup.LayoutParams(-1, -1));
        updateStatus();
        updateUssdStatus();
    }

    private boolean isObserverEnabled() {
        AccessibilityManager manager =
                (AccessibilityManager) getSystemService(ACCESSIBILITY_SERVICE);
        if (manager == null) return false;
        List<AccessibilityServiceInfo> enabled =
                manager.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK);
        String expectedId = new ComponentName(this, MoovUssdAccessibilityService.class).flattenToString();
        for (AccessibilityServiceInfo info : enabled) {
            if (info.getId() != null && info.getId().contains(MoovUssdAccessibilityService.class.getName())) {
                return true;
            }
        }
        return false;
    }

    private void startUssdObservation() {
        if (!isObserverEnabled()) {
            status.setText("Active d'abord « CodeMaster — observation USSD » dans les paramètres d'accessibilité, puis reviens ici.");
            startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            return;
        }
        MoovUssdSession.start(this);
        updateUssdStatus();
        status.setText("Observation activée pour 10 minutes maximum. Ouvre manuellement le menu USSD dans Téléphone.");
    }

    private void updateUssdStatus() {
        if (ussdStatus == null) return;
        boolean active = MoovUssdSession.isActive(this);
        String last = MoovUssdSession.lastClassification(this);
        ussdStatus.setText((active ? "SESSION ACTIVE" : "SESSION ARRÊTÉE")
                + " · événements observés : " + MoovUssdSession.count(this)
                + "\\nDernière catégorie : " + last
                + "\\nAucun texte d'écran enregistré · aucune action automatique.");
    }

    private void runSyntheticDemo() {
        MoovLabSimulator.DemoResult result = MoovLabSimulator.runSyntheticScenario();
        demoReport.setText(result.report);
        status.setText("Démonstration terminée. Création fictive détectée : " +
                result.vulnerableDemoCreatedValue +
                " · transfert excessif rejeté : " + result.securePathRejectedUnauthorizedTransfer +
                " · rejeu rejeté : " + result.replayWasRejected);
    }

    private void runSecurityTestSuite() {
        MoovSecurityTestSuite.Result result = MoovSecurityTestSuite.run();
        suiteReport.setText(result.report);
        status.setText("Suite terminée : " + result.passed + "/" + result.total +
                " contrôles réussis · hors ligne uniquement.");
    }

    private boolean containsSensitiveMaterial(String value) {
        return LONG_DIGIT_SEQUENCE.matcher(value).find() || SECRET_WORDS.matcher(value).find();
    }

    private void saveObservation() {
        String expectedText = expected.getText().toString().trim();
        String observedText = observed.getText().toString().trim();
        if (expectedText.isEmpty() || observedText.isEmpty()) {
            status.setText("Renseigne le résultat attendu et l'observation.");
            return;
        }
        if (containsSensitiveMaterial(expectedText) || containsSensitiveMaterial(observedText)) {
            status.setText("Enregistrement bloqué : retire tout numéro long, PIN, OTP, mot de passe, code secret ou jeton.");
            return;
        }

        try {
            JSONObject event = new JSONObject();
            event.put("event_id", UUID.randomUUID().toString());
            event.put("timestamp_utc", Instant.now().toString());
            event.put("environment", "manual_observation_only");
            event.put("category", CATEGORIES[category.getSelectedItemPosition()]);
            event.put("severity", SEVERITIES[severity.getSelectedItemPosition()]);
            event.put("expected", expectedText);
            event.put("observed", observedText);
            event.put("network_access", false);
            event.put("financial_operation_executed", false);
            MoovAuditLog.append(this, event);
            expected.setText("");
            observed.setText("");
            status.setText("Observation enregistrée localement. Aucune donnée n'a été envoyée.");
            updateStatus();
        } catch (Exception error) {
            status.setText("Échec de l'enregistrement local : " + error.getMessage());
        }
    }

    private void updateStatus() {
        if (status != null) {
            status.setText("Observations locales enregistrées : " + MoovAuditLog.count(this)
                    + "\\nFichier privé de l'application · aucun envoi réseau.");
        }
    }
}
