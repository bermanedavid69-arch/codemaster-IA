"""Ajoute les solutions nouvelles au corpus et ouvre un PR (jamais de fusion automatique)."""
import collections, datetime, glob, json, os, re, subprocess, sys, tempfile
from pathlib import Path

BUILDER = "training/build_pilot_dataset.py"

def run(cmd, env=None, check=True):
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if check and p.returncode:
        sys.exit("Echec : %s\n%s\n%s" % (" ".join(cmd), p.stdout[-800:], p.stderr[-800:]))
    return p

def simulate(text, ref, out):
    tmp = Path(tempfile.mkdtemp()) / "build_sim.py"
    tmp.write_text(text.replace("refs/remotes/origin/main", ref), encoding="utf-8")
    run([sys.executable, str(tmp), "--output-dir", str(out)])
    c = collections.Counter()
    for sp in ("train", "eval"):
        for line in open(out / (sp + ".jsonl"), encoding="utf-8"):
            if line.strip():
                c[json.loads(line)["metadata"]["source"]] += 1
    return c

seen = set()
for p in glob.glob("training/data/practice_*.jsonl"):
    seen |= {json.loads(l)["messages"][0]["content"] for l in open(p, encoding="utf-8") if l.strip()}
rows = [l for l in open(sys.argv[1], encoding="utf-8") if l.strip() and json.loads(l)["messages"][0]["content"] not in seen]
if not rows:
    print("::notice::Aucune solution nouvelle : pas de PR.")
    sys.exit(0)
stamp = datetime.datetime.utcnow().strftime("%Y%m%d%H%M")
path = "training/data/practice_%s.jsonl" % stamp
branch = "training/practice-" + stamp
run(["git", "config", "user.name", "codemaster-bot"])
run(["git", "config", "user.email", "codemaster-bot@users.noreply.github.com"])
run(["git", "switch", "-C", branch, "origin/main"])
old = Path(BUILDER).read_text(encoding="utf-8")
tmp = Path(tempfile.mkdtemp())
before = simulate(old, "refs/remotes/origin/main", tmp / "before")
m = re.search(r"(BASE_FILES\s*=\s*MERGED_CORPUS_FILES\s*\+\s*\[)(.*?)(\n\])", old, re.S)
if not m:
    sys.exit("Liste BASE_FILES introuvable.")
body = m.group(2).rstrip()
body += "" if body.endswith(",") else ","
new = old[:m.start()] + m.group(1) + body + '\n    "' + path + '",' + m.group(3) + old[m.end():]
Path(path).write_text("".join(rows), encoding="utf-8")
Path(BUILDER).write_text(new, encoding="utf-8")
run(["git", "add", path, BUILDER])
run(["git", "commit", "-m", "Corpus : solutions verifiees " + stamp])
after = simulate(new, "HEAD", tmp / "after")
added = sum(v for k, v in after.items() if path in k)
intact = all(after[k] == v for k, v in before.items())
q = run([sys.executable, "training/check_dataset_quality.py"], env=dict(os.environ, CODEMASTER_DATA_DIR=str(tmp / "after")), check=False)
if not (added and intact and q.returncode == 0):
    sys.exit("Controles non satisfaits (ajoutes=%s, anciennes intactes=%s)\n%s" % (added, intact, (q.stdout + q.stderr)[-800:]))
run(["git", "push", "origin", branch])
p = run(["gh", "pr", "create", "--base", "main", "--head", branch, "--title", "Corpus : solutions verifiees " + stamp,
         "--body", "%d exemples. Ne pas fusionner pendant un entrainement." % added], check=False)
if p.returncode:
    print("::warning::Ouvre le PR ici : https://github.com/%s/compare/main...%s?expand=1" % (os.environ["GITHUB_REPOSITORY"], branch))
else:
    print(p.stdout)
