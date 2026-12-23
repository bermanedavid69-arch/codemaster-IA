"""Compile l'APK CodeMaster sur Kaggle (Internet = On) et le publie en pré-version GitHub."""
import base64, json, os, subprocess, time, urllib.request
from pathlib import Path

REPO = "bermanedavid69-arch/codemaster-IA"
BRANCH = "feature/app-taches-locale"
ROOT = Path("/tmp/codemaster-build")
SDK = ROOT / "sdk"
NDK, CMAKE = "27.2.12479018", "3.31.6"


def secret(name):
    try:
        from kaggle_secrets import UserSecretsClient
        return (UserSecretsClient().get_secret(name) or "").strip()
    except Exception:
        return os.environ.get(name, "").strip()


def sh(command, env=None):
    print("+", command, flush=True)
    subprocess.run(["bash", "-o", "pipefail", "-c", command], check=True, env=env)


def github(url, token, data, content_type="application/json", method="POST"):
    request = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "Content-Type": content_type})
    with urllib.request.urlopen(request, timeout=1800) as response:
        return json.load(response)


token = secret("GITHUB_PUBLISH_TOKEN")
if not token:
    raise SystemExit("Secret GITHUB_PUBLISH_TOKEN absent : coche-le dans Add-ons > Secrets.")

ROOT.mkdir(parents=True, exist_ok=True)
os.chdir(ROOT)
sh("rm -rf src llama.cpp")
sh(f"git clone -q --depth 1 --branch {BRANCH} https://github.com/{REPO}.git src")
sh("git clone -q --depth 1 --branch v1.0.0 https://github.com/ggml-org/llama.cpp.git llama.cpp")
sh("apt-get update -qq && apt-get install -y -qq openjdk-17-jdk-headless >/dev/null")
java = "/usr/lib/jvm/java-17-openjdk-amd64"
env = dict(os.environ, JAVA_HOME=java, ANDROID_HOME=str(SDK), ANDROID_SDK_ROOT=str(SDK),
           PATH=java + "/bin:" + os.environ["PATH"], GRADLE_OPTS="-Xmx3g")

manager = SDK / "cmdline-tools/latest/bin/sdkmanager"
if not manager.is_file():
    sh("wget -q https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -O tools.zip")
    sh(f"mkdir -p {SDK}/cmdline-tools && unzip -qo tools.zip -d {SDK}/cmdline-tools")
    sh(f"mv {SDK}/cmdline-tools/cmdline-tools {SDK}/cmdline-tools/latest")
# « yes » est interrompu quand sdkmanager a fini : pas de pipefail pour cette commande
subprocess.run(f"yes | {manager} --sdk_root={SDK} --licenses >/dev/null", shell=True, env=env, check=True)
sh(f"{manager} --sdk_root={SDK} 'platforms;android-35' 'build-tools;35.0.0' 'ndk;{NDK}' 'cmake;{CMAKE}' >/dev/null", env)
if not (ROOT / "gradle-8.9").is_dir():
    sh("wget -q https://services.gradle.org/distributions/gradle-8.9-bin.zip -O gradle.zip && unzip -qo gradle.zip")

keystore = Path.home() / ".android/debug.keystore"
saved_key = secret("CODEMASTER_DEBUG_KEYSTORE_B64")
if saved_key:
    keystore.parent.mkdir(parents=True, exist_ok=True)
    keystore.write_bytes(base64.b64decode(saved_key))
    print("Clé de signature restaurée : mise à jour possible sans désinstaller (si c'est la même clé).")

sh(f"{ROOT}/gradle-8.9/bin/gradle -p src/android-app assembleDebug --no-daemon --console=plain "
   f"-PllamaDir={ROOT}/llama.cpp -PndkVersion={NDK} -PcmakeVersion={CMAKE}", env)

apk = ROOT / "src/android-app/app/build/outputs/apk/debug/app-debug.apk"
tag = "apk-" + time.strftime("%Y%m%d-%H%M%S")
api = f"https://api.github.com/repos/{REPO}/releases"
release = github(api, token, json.dumps({"tag_name": tag, "target_commitish": BRANCH, "name": tag,
                                         "draft": True, "prerelease": True}).encode())
upload = release["upload_url"].split("{")[0] + "?name=codemaster-taches.apk"
github(upload, token, apk.read_bytes(), "application/vnd.android.package-archive")
done = github(f"{api}/{release['id']}", token,
              json.dumps({"draft": False, "prerelease": True, "make_latest": "false"}).encode(), method="PATCH")
print("\nAPK PUBLIÉ :", done["html_url"])

if not saved_key:
    out = Path("/kaggle/working/debug-keystore-b64.txt")
    out.write_text(base64.b64encode(keystore.read_bytes()).decode())
    print("Nouvelle clé : copie le contenu de", out, "dans le secret CODEMASTER_DEBUG_KEYSTORE_B64 (ne le publie jamais).")
