import csv
import io
import shutil
import subprocess
import sys


MAX_PROCESSES = 120


def list_processes():
    if sys.platform != "win32":
        raise RuntimeError("L'inventaire des processus est disponible uniquement sous Windows.")
    executable = shutil.which("tasklist")
    if not executable:
        raise RuntimeError("tasklist.exe est introuvable.")
    result = subprocess.run(
        [executable, "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=12,
        shell=False,
        check=False
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "tasklist a échoué.")[:2000])
    processes = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) < 5:
            continue
        name, pid_text, session_name, session_id, memory = row[:5]
        try:
            pid = int(pid_text.replace(",", ""))
        except ValueError:
            continue
        processes.append({
            "name": name[:180],
            "pid": pid,
            "session": session_name[:80],
            "memory": memory[:40]
        })
        if len(processes) >= MAX_PROCESSES:
            break
    return {
        "status": "ok",
        "count_returned": len(processes),
        "truncated": len(processes) >= MAX_PROCESSES,
        "processes": processes
    }
