#!/usr/bin/env python3
"""Kaggle entry point for CodeMaster course library. No model training."""
from __future__ import annotations
import base64, os, shutil, subprocess, sys, zipfile
from pathlib import Path
REPO = "https://github.com/bermanedavid69-arch/codemaster-IA.git"
BRANCH = "feature/university-course-library"
WORK = Path("/kaggle/working")
CHECKOUT = WORK / "codemaster-course-library"
OUTPUT = WORK / "Cours_CodeMaster_Kaggle.zip"
def run(cmd, cwd=None, env=None):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)
def get_token():
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token: return token
    try:
        from kaggle_secrets import UserSecretsClient
        return UserSecretsClient().get_secret("GITHUB_TOKEN") or ""
    except Exception: return ''
def main():
    if CHECKOUT.exists(): shutil.rmtree(CHECKOUT)
    env = os.environ.copy()
    token = get_token()
    if token:
        auth = base64.b64encode(("x-access-token:" + token).encode()).decode()
        env["GIT_CONFIG_COUNT"] = "1"
        env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraheader"
        env["GIT_CONFIG_VALUE_0"] = "AUTHORIZATION: basic " + auth
    run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, str(CHECKOUT)], env=env)
    tool = CHECKOUT / "tools" / "course_library"
    if not tool.is_dir(): raise SystemExit("Course library tool missing on target branch.")
    run([sys.executable, "-m", "pip", "install", "-r", str(tool / "requirements.txt")])
    script = tool / "pipeline.py"
    run([sys.executable, "-m", "py_compile", str(script)])
    for command in ("init", "audit", "download", "extract"): run([sys.executable, str(script), command], cwd=CHECKOUT)
    library = CHECKOUT / "Cours CodeMaster"
    if not library.exists(): raise SystemExit("Course library was not created.")
    if OUTPUT.exists(): OUTPUT.unlink()
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in library.rglob('*'):
            if path.is_file(): zf.write(path, path.relative_to(CHECKOUT))
        for path in tool.glob('*.csv'): zf.write(path, Path('tools/course_library') / path.name)
    print("ARTIFACT=" + str(OUTPUT))
    print("No fine-tuning or model-weight changes were started.")
if __name__ == "__main__": main()
