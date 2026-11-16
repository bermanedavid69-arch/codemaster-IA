#!/usr/bin/env python3
"""Safe Android build diagnostics and bounded recovery for CodeMaster Cyber.

Only repairs a missing android:exported attribute on a launcher activity.
All other source changes are deliberately left untouched and reported.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def classify_failure(output: str) -> str:
    text = output.lower()
    transient = (
        "could not resolve", "unknownhostexception", "connection reset",
        "connection timed out", "read timed out", "502 bad gateway",
        "503 service unavailable", "429 too many requests",
        "gradle build daemon disappeared", "daemon disappeared unexpectedly",
        "unable to establish a connection", "remote host terminated",
        "temporary failure in name resolution",
    )
    if any(marker in text for marker in transient):
        return "transient"
    if "sdk location not found" in text or "failed to find target" in text or "no space left on device" in text:
        return "environment"
    if "unsupported class file major version" in text or "requires java" in text:
        return "java"
    if "error:" in text or "failed" in text or "exception" in text:
        return "source_or_dependency"
    return "unknown"


def run_command(command: list[str], cwd: Path, timeout: int = 1800) -> tuple[int, str]:
    try:
        result = subprocess.run(
            command, cwd=str(cwd), text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=timeout, check=False,
            env=os.environ.copy(),
        )
        return result.returncode, result.stdout
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", errors="replace")
        return 124, str(out) + "\nBUILD_TIMEOUT: délai maximal dépassé."


def java_major(java: str) -> tuple[int | None, str]:
    code, output = run_command([java, "-version"], Path.cwd(), timeout=20)
    match = re.search(r'version "([0-9]+)(?:\\.([0-9]+))?', output)
    if not match:
        match = re.search(r"openjdk ([0-9]+)", output.lower())
    return (int(match.group(1)) if match else None), output


def find_android_sdk() -> Path | None:
    candidates = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        str(Path.home() / "Android" / "Sdk"),
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk") if os.environ.get("LOCALAPPDATA") else None,
        "/opt/android-sdk",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_dir():
            return Path(candidate).resolve()
    return None


def safe_manifest_repair(manifest: Path, report_dir: Path) -> str:
    if not manifest.is_file():
        return "ERREUR: AndroidManifest.xml introuvable."
    try:
        tree = ET.parse(manifest)
        root = tree.getroot()
    except ET.ParseError as exc:
        return f"ERREUR: manifeste XML invalide: {exc}"
    changed = False
    for activity in root.iter("activity"):
        is_launcher = False
        for intent in activity.findall("intent-filter"):
            actions = [node.get(ANDROID_NS + "name") for node in intent.findall("action")]
            categories = [node.get(ANDROID_NS + "name") for node in intent.findall("category")]
            if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in categories:
                is_launcher = True
                break
        if is_launcher and activity.get(ANDROID_NS + "exported") is None:
            activity.set(ANDROID_NS + "exported", "true")
            changed = True
    if not changed:
        return "OK: attribut android:exported déjà présent pour chaque activité launcher."
    backup_dir = report_dir / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / ("AndroidManifest.xml." + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".bak")
    shutil.copy2(manifest, backup)
    tree.write(manifest, encoding="utf-8", xml_declaration=True)
    ET.parse(manifest)
    return f"CORRECTION SÛRE: android:exported ajouté; sauvegarde: {backup}"


def collect_device_diagnostics(report_dir: Path) -> dict:
    adb = shutil.which("adb")
    if not adb:
        return {"status": "adb_missing", "detail": "ADB absent de PATH; aucun diagnostic appareil exécuté."}
    code, devices_output = run_command([adb, "devices"], Path.cwd(), timeout=20)
    devices = [
        line.split()[0] for line in devices_output.splitlines()[1:]
        if len(line.split()) >= 2 and line.split()[1] == "device"
    ]
    if code != 0 or not devices:
        return {"status": "no_authorized_device", "detail": devices_output.strip()}
    device = devices[0]
    run_command([adb, "-s", device, "logcat", "-c"], Path.cwd(), timeout=20)
    launch_code, launch_output = run_command(
        [adb, "-s", device, "shell", "monkey", "-p", "com.codemaster.cybersync", "1"],
        Path.cwd(), timeout=30,
    )
    time.sleep(6)
    log_code, log_output = run_command(
        [adb, "-s", device, "logcat", "-d", "-v", "time", "-t", "1500"],
        Path.cwd(), timeout=30,
    )
    log_path = report_dir / "android-device-logcat.txt"
    log_path.write_text(log_output, encoding="utf-8", errors="replace")
    fatal = "FATAL EXCEPTION" in log_output or "Process: com.codemaster.cybersync" in log_output
    return {
        "status": "crash_detected" if fatal else ("launched" if launch_code == 0 and log_code == 0 else "launch_failed"),
        "device": device,
        "launch_output": launch_output[-2000:],
        "logcat": str(log_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--report-dir", type=Path, default=None)
    parser.add_argument("--device-diagnostics", action="store_true", help="Relance l'application déjà installée via ADB et capture logcat; n'installe rien.")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        cases = {
            "network": classify_failure("Could not resolve host"),
            "source": classify_failure("MainActivity.java: error: cannot find symbol"),
            "sdk": classify_failure("SDK location not found"),
            "daemon": classify_failure("Gradle build daemon disappeared unexpectedly"),
        }
        expected = {"network": "transient", "source": "source_or_dependency", "sdk": "environment", "daemon": "transient"}
        for name, actual in cases.items():
            print(f"{name}: {actual}")
        return 0 if cases == expected else 1

    project = args.project.resolve()
    app_dir = project / "app"
    report_dir = (args.report_dir or project / "build" / "diagnostics").resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    attempts_limit = max(1, min(args.attempts, 5))
    findings: list[str] = []
    report: dict = {
        "project": str(project),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "attempts_limit": attempts_limit,
        "attempts": [],
        "findings": findings,
    }

    if not (project / "settings.gradle").is_file() or not (app_dir / "build.gradle").is_file():
        findings.append("Projet Gradle incomplet: settings.gradle ou app/build.gradle absent.")
        report["result"] = "preflight_failed"
        (report_dir / "android-diagnostic.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(findings[-1])
        return 2

    java = shutil.which("java")
    if not java:
        findings.append("Java introuvable dans PATH.")
    else:
        major, java_output = java_major(java)
        report["java"] = java_output
        if major is None or major < 17:
            findings.append(f"Java 17+ requis pour AGP 8.7.3; version détectée: {major}.")
    sdk = find_android_sdk()
    if sdk is None:
        findings.append("Android SDK introuvable: définir ANDROID_HOME ou ANDROID_SDK_ROOT.")
    else:
        report["android_sdk"] = str(sdk)
        os.environ.setdefault("ANDROID_HOME", str(sdk))
        os.environ.setdefault("ANDROID_SDK_ROOT", str(sdk))
        if not (sdk / "platforms" / "android-35").is_dir():
            findings.append("Plateforme Android 35 absente du SDK.")
        if not (sdk / "build-tools" / "35.0.0").is_dir():
            findings.append("Build Tools 35.0.0 absents du SDK.")

    root_build = (project / "build.gradle").read_text(encoding="utf-8", errors="replace")
    app_build = (app_dir / "build.gradle").read_text(encoding="utf-8", errors="replace")
    if "8.7.3" not in root_build:
        findings.append("Version AGP inattendue: vérifier la compatibilité avec Gradle 8.9 et Java 17.")
    if "buildConfig true" not in app_build and "buildConfigField" in app_build:
        findings.append("buildConfigField est utilisé sans buildFeatures.buildConfig true.")
    manifest = app_dir / "src" / "main" / "AndroidManifest.xml"
    repair = safe_manifest_repair(manifest, report_dir)
    findings.append(repair)
    network_config = app_dir / "src" / "main" / "res" / "xml" / "network_security_config.xml"
    if manifest.is_file() and "network_security_config" in manifest.read_text(encoding="utf-8", errors="replace") and not network_config.is_file():
        findings.append("Configuration réseau référencée mais absente.")

    if any(item.startswith("ERREUR:") or item.startswith("Java 17+") or item.startswith("Java introuvable") or item.startswith("Android SDK introuvable") or "Plateforme Android 35 absente" in item or "Build Tools 35.0.0 absents" in item for item in findings):
        report["result"] = "preflight_failed"
        (report_dir / "android-diagnostic.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        for item in findings:
            print(item)
        return 2

    gradle = project / "gradlew"
    if os.name == "nt":
        gradle = project / "gradlew.bat"
    gradle_on_path = shutil.which("gradle")
    if not gradle.is_file() and not gradle_on_path:
        findings.append("Gradle introuvable: fournir gradlew ou installer Gradle 8.9 dans PATH.")
        report["result"] = "preflight_failed"
        (report_dir / "android-diagnostic.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(findings[-1])
        return 2
    command = [str(gradle)] if gradle.is_file() else [gradle_on_path]
    command += ["--no-daemon", "--stacktrace", "--warning-mode", "all", "-p", str(project), "assembleDebug"]

    success = False
    for attempt in range(1, attempts_limit + 1):
        print(f"Compilation Android: tentative {attempt}/{attempts_limit}")
        code, output = run_command(command, project, timeout=2400)
        log_path = report_dir / f"android-build-attempt-{attempt}.log"
        log_path.write_text(output, encoding="utf-8", errors="replace")
        classification = classify_failure(output)
        report["attempts"].append({
            "attempt": attempt, "exit_code": code,
            "classification": classification, "log": str(log_path),
        })
        if code == 0:
            apk = app_dir / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
            if apk.is_file() and apk.stat().st_size > 100_000:
                report["apk"] = str(apk)
                report["apk_size_bytes"] = apk.stat().st_size
                success = True
                break
            findings.append("Gradle a terminé sans erreur mais l'APK attendu est absent ou anormalement petit.")
            break
        if classification != "transient" or attempt == attempts_limit:
            findings.append(f"Compilation arrêtée: {classification}. Voir {log_path}")
            break
        if "daemon" in output.lower() or "lock" in output.lower():
            stop = command[:1] + ["--stop"]
            run_command(stop, project, timeout=60)
        time.sleep(3 * attempt)

    if success and args.device_diagnostics:
        report["device_diagnostics"] = collect_device_diagnostics(report_dir)
    report["result"] = "success" if success else "build_failed"
    report["finished_at"] = datetime.now(timezone.utc).isoformat()
    report_path = report_dir / "android-diagnostic.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Rapport: {report_path}")
    if success:
        print(f"APK vérifié: {report['apk']} ({report['apk_size_bytes']} octets)")
        return 0
    for item in findings:
        print(item)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
