package com.codemaster.bridge;

import android.app.Activity;
import android.app.KeyguardManager;
import android.os.Bundle;
import android.view.WindowManager;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private TextView status;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(
            WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
                | WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
        );

        status = new TextView(this);
        status.setText("CodeMaster demande à Android d'afficher son authentification sécurisée…");
        status.setTextSize(18);
        status.setPadding(32, 48, 32, 48);
        setContentView(status);

        KeyguardManager keyguard = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        if (keyguard == null || !keyguard.isKeyguardLocked()) {
            status.setText("Le téléphone est déjà déverrouillé.");
            finishAfterDelay();
            return;
        }

        keyguard.requestDismissKeyguard(this, new KeyguardManager.KeyguardDismissCallback() {
            @Override
            public void onDismissSucceeded() {
                runOnUiThread(() -> {
                    status.setText("Authentification réussie. Téléphone déverrouillé.");
                    finishAfterDelay();
                });
            }

            @Override
            public void onDismissCancelled() {
                runOnUiThread(() ->
                    status.setText("Authentification annulée. Le téléphone reste verrouillé.")
                );
            }

            @Override
            public void onDismissError() {
                runOnUiThread(() ->
                    status.setText("Android n'a pas pu présenter la demande. Déverrouille le téléphone manuellement.")
                );
            }
        });
    }

    private void finishAfterDelay() {
        status.postDelayed(this::finish, 900);
    }
}
