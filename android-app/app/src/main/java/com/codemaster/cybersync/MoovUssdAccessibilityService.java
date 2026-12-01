package com.codemaster.cybersync;

import android.accessibilityservice.AccessibilityService;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import org.json.JSONObject;
import java.time.Instant;
import java.util.Locale;
import java.util.UUID;

public final class MoovUssdAccessibilityService extends AccessibilityService {
    private static final int MAX_NODES = 120;

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null || !MoovUssdSession.isActive(this)) return;
        CharSequence packageValue = event.getPackageName();
        String packageName = packageValue == null ? "" : packageValue.toString();
        if (!MoovUssdPrivacy.isAllowedPackage(packageName)) return;

        int type = event.getEventType();
        if (type != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED
                && type != AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED) return;

        StringBuilder visibleText = new StringBuilder();
        AccessibilityNodeInfo root = null;
        try {
            root = getRootInActiveWindow();
            if (root != null) collectText(root, visibleText, 0);
        } catch (Exception ignored) {
            // The observation remains metadata-only if Android denies window content.
        } finally {
            if (root != null) root.recycle();
        }

        if (visibleText.length() == 0 && event.getText() != null) {
            for (CharSequence item : event.getText()) {
                if (item != null) visibleText.append(item).append(' ');
            }
        }
        if (visibleText.length() == 0) return;

        String classification = MoovUssdPrivacy.classifyText(visibleText.toString());
        long now = System.currentTimeMillis();
        if (!MoovUssdSession.shouldRecord(this, now)) return;

        // Deliberately persist classification and timestamps only. Never persist screen text.
        MoovUssdSession.record(this, classification, now);
        try {
            JSONObject entry = new JSONObject();
            entry.put("event_id", UUID.randomUUID().toString());
            entry.put("timestamp_utc", Instant.ofEpochMilli(now).toString());
            entry.put("environment", "ussd_screen_observation");
            entry.put("category", classification);
            entry.put("source_package", packageName);
            entry.put("accessibility_event_type", type);
            entry.put("screen_text_saved", false);
            entry.put("sensitive_content_saved", false);
            entry.put("network_access", false);
            entry.put("financial_operation_executed", false);
            MoovAuditLog.append(this, entry);
        } catch (Exception ignored) {
            // No screen content is retained as a fallback.
        }
    }

    private void collectText(AccessibilityNodeInfo node, StringBuilder output, int depth) {
        if (node == null || depth > 20 || output.length() > 12000) return;
        CharSequence text = node.getText();
        CharSequence description = node.getContentDescription();
        if (text != null) output.append(text).append(' ');
        if (description != null) output.append(description).append(' ');
        int childCount = Math.min(node.getChildCount(), MAX_NODES);
        for (int i = 0; i < childCount && output.length() <= 12000; i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null) {
                collectText(child, output, depth + 1);
                child.recycle();
            }
        }
    }

    @Override
    public void onInterrupt() {
        // Observation stops when the user ends the session or the 10-minute limit expires.
    }
}
