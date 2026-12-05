"""Pratique : le modele resout des exercices, seules les solutions testees sont gardees."""
import ast, json, os, re, secrets, subprocess, sys, tempfile

ALLOWED = {"math", "collections", "itertools", "functools", "heapq", "string", "re"}
BANNED = {"open", "eval", "exec", "compile", "__import__", "input", "globals", "locals", "vars",
          "getattr", "setattr", "delattr", "breakpoint", "exit", "quit"}
BAD_ATTR = {"sys", "os", "enum", "builtins", "copyreg", "format", "format_map"}

def refuse(code):
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return "syntaxe"
    for n in ast.walk(tree):
        if isinstance(n, ast.Import) and any(a.name not in ALLOWED for a in n.names):
            return "import interdit"
        if isinstance(n, ast.ImportFrom) and (n.module not in ALLOWED or any(
                a.name.startswith("_") or a.name in BAD_ATTR or a.name == "*" for a in n.names)):
            return "import interdit"
        if isinstance(n, ast.Name) and (n.id in BANNED or n.id.startswith("__")):
            return "nom interdit"
        if isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr in BAD_ATTR):
            return "attribut interdit"
    return None

def limits():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (1024 ** 3, 1024 ** 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 ** 2, 1024 ** 2))
    if os.geteuid() == 0:
        os.setgroups([])
        os.setgid(65534)
        os.setuid(65534)

def run_sandbox(code, tests):
    if refuse(code):
        return False
    nonce = secrets.token_hex(8)
    script = code + "\n" + "\n".join("assert " + t for t in tests) + "\nprint(%r)\n" % nonce
    with tempfile.TemporaryDirectory() as d:
        try:
            p = subprocess.run([sys.executable, "-I", "-c", script], cwd="/", env={}, capture_output=True,
                               text=True, timeout=10, preexec_fn=limits)
        except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
            return False
    return p.returncode == 0 and p.stdout.strip().endswith(nonce)

def selftest():
    ok = "def f(x):\n    return x * 2"
    checks = [run_sandbox(ok, ["f(2) == 4"]), not run_sandbox(ok, ["f(2) == 5"]),
              not run_sandbox("import os\n" + ok, ["f(2) == 4"]),
              not run_sandbox("open('/tmp/x','w')\n" + ok, ["f(2) == 4"]),
              not run_sandbox("import re\nre.enum.sys\n" + ok, ["f(2) == 4"]),
              not run_sandbox("raise SystemExit(0)", ["False"]),
              not run_sandbox("while True:\n    pass", ["True"])]
    if not all(checks):
        sys.exit("Le bac a sable ne se comporte pas comme prevu : %s" % checks)
    print("Auto-test du bac a sable : OK")

# (fonction, enonce, tests)
EXOS = [
 ("somme_pairs", "renvoie la somme des nombres pairs d'une liste", ["somme_pairs([1,2,3,4]) == 6", "somme_pairs([]) == 0"]),
 ("est_palindrome", "dit si un texte est un palindrome, sans tenir compte de la casse ni des espaces", ["est_palindrome('Esope reste ici et se repose') is True", "est_palindrome('abc') is False"]),
 ("factorielle", "renvoie la factorielle d'un entier positif ou nul", ["factorielle(0) == 1", "factorielle(5) == 120"]),
 ("fibonacci", "renvoie le n-ieme terme de Fibonacci avec fibonacci(0)=0", ["fibonacci(0) == 0", "fibonacci(10) == 55"]),
 ("est_premier", "dit si un entier est premier", ["est_premier(1) is False", "est_premier(2) is True", "est_premier(97) is True", "est_premier(91) is False"]),
 ("pgcd", "renvoie le plus grand commun diviseur de deux entiers positifs", ["pgcd(54,24) == 6", "pgcd(7,3) == 1"]),
 ("compter_voyelles", "compte les voyelles a, e, i, o, u, y d'un texte, sans tenir compte de la casse", ["compter_voyelles('Bonjour') == 3", "compter_voyelles('') == 0"]),
 ("sans_doublons", "retire les doublons d'une liste en gardant l'ordre", ["sans_doublons([3,1,3,2,1]) == [3,1,2]"]),
 ("sont_anagrammes", "dit si deux mots en minuscules sont des anagrammes", ["sont_anagrammes('niche','chien') is True", "sont_anagrammes('a','b') is False"]),
 ("aplatir", "aplatit une liste contenant des listes imbriquees", ["aplatir([1,[2,[3,4]],5]) == [1,2,3,4,5]", "aplatir([]) == []"]),
 ("parentheses_valides", "dit si les symboles ()[]{} d'un texte sont bien equilibres", ["parentheses_valides('([]{})') is True", "parentheses_valides('([)]') is False", "parentheses_valides('(') is False"]),
 ("recherche_binaire", "recoit une liste triee et une valeur, renvoie son indice ou -1", ["recherche_binaire([1,3,5,7],5) == 2", "recherche_binaire([1,3],2) == -1", "recherche_binaire([],1) == -1"]),
 ("fusionner_triees", "fusionne deux listes triees en une liste triee", ["fusionner_triees([1,4],[2,3,5]) == [1,2,3,4,5]"]),
 ("mot_frequent", "renvoie le mot le plus frequent d'un texte dont les mots sont separes par des espaces", ["mot_frequent('a b b c b a') == 'b'"]),
 ("chiffre_cesar", "recoit un texte en minuscules et un decalage, chiffre les lettres a-z par Cesar et garde le reste", ["chiffre_cesar('abc xyz',3) == 'def abc'"]),
 ("deux_somme", "recoit une liste et une cible, renvoie le tuple des indices croissants de deux elements dont la somme vaut la cible", ["deux_somme([2,7,11,15],9) == (0,1)", "deux_somme([3,2,4],6) == (1,2)"]),
 ("rotation", "fait tourner une liste de k positions vers la droite", ["rotation([1,2,3,4],1) == [4,1,2,3]", "rotation([1,2],5) == [2,1]", "rotation([],3) == []"]),
 ("en_binaire", "convertit un entier positif ou nul en chaine binaire", ["en_binaire(0) == '0'", "en_binaire(10) == '1010'"]),
 ("transposer", "renvoie la transposee d'une matrice, sous forme de liste de listes", ["transposer([[1,2,3],[4,5,6]]) == [[1,4],[2,5],[3,6]]"]),
 ("compresser", "compresse un texte par plages, par exemple aaab devient a3b1", ["compresser('aaab') == 'a3b1'", "compresser('') == ''"]),
]

def main():
    selftest()
    import glob, torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    name = "Qwen/Qwen2.5-1.5B-Instruct"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.float16, device_map="auto")
    found = sorted(glob.glob("/kaggle/input/**/adapter_config.json", recursive=True),
                   key=lambda p: ("checkpoint-" in p, len(p)))
    if found:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, os.path.dirname(found[0]))
        print("Adaptateur charge :", found[0])
    else:
        print("ATTENTION : aucun adaptateur trouve, pratique avec le modele de base.")
    model.eval()
    kept, first = [], 0
    for fn, what, tests in EXOS:
        question = ("Ecris en Python une fonction `%s` qui %s. Exemple attendu : %s. "
                    "Reponds avec un seul bloc de code." % (fn, what, tests[0]))
        for attempt in range(3):
            text = tok.apply_chat_template([{"role": "user", "content": question}], tokenize=False, add_generation_prompt=True)
            x = tok(text, return_tensors="pt").to(model.device)
            kw = {"do_sample": True, "temperature": 0.6} if attempt else {"do_sample": False}
            with torch.no_grad():
                y = model.generate(**x, max_new_tokens=400, pad_token_id=tok.eos_token_id, **kw)
            answer = tok.decode(y[0][x["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            m = re.search(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
            if m and run_sandbox(m.group(1), tests):
                first += attempt == 0
                kept.append({"messages": [{"role": "user", "content": question}, {"role": "assistant", "content": answer}],
                             "metadata": {"dataset": "practice", "source": "practice-sandbox", "category": "code", "origin": "synthetique"}})
                break
        print(fn, "OK" if kept and kept[-1]["messages"][0]["content"] == question else "echec")
    print("Reussis au premier essai : %d/%d | verifies au total : %d" % (first, len(EXOS), len(kept)))
    if kept:
        with open("/kaggle/working/practice_new.jsonl", "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept))

if __name__ == "__main__":
    main()
