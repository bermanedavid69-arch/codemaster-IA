#!/usr/bin/env python3
"""Non-destructive course-library bootstrap, downloader, auditor and extractor."""
from __future__ import annotations
import argparse, csv, hashlib, json, mimetypes, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import requests

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "Cours CodeMaster"
MANIFEST = Path(__file__).with_name("manifest.csv")
USER_AGENT = "CodeMasterCourseLibrary/1.0 (educational resource downloader; contact repository maintainer)"
MAX_BYTES = 150 * 1024 * 1024
TIMEOUT = (15, 90)
DIRS = [
"00_PROGRAMME_UNIVERSITAIRE",
"01_INFORMATIQUE_FONDAMENTALE/algorithmique","01_INFORMATIQUE_FONDAMENTALE/structures_de_donnees","01_INFORMATIQUE_FONDAMENTALE/logique_informatique","01_INFORMATIQUE_FONDAMENTALE/architecture_des_ordinateurs","01_INFORMATIQUE_FONDAMENTALE/memoire_et_processeurs","01_INFORMATIQUE_FONDAMENTALE/examens_corriges",
"02_PROGRAMMATION_AVANCEE/python","02_PROGRAMMATION_AVANCEE/langage_C","02_PROGRAMMATION_AVANCEE/C_plus_plus","02_PROGRAMMATION_AVANCEE/java","02_PROGRAMMATION_AVANCEE/assembleur","02_PROGRAMMATION_AVANCEE/programmation_systeme","02_PROGRAMMATION_AVANCEE/programmation_orientee_objet","02_PROGRAMMATION_AVANCEE/programmation_fonctionnelle","02_PROGRAMMATION_AVANCEE/examens_corriges",
"03_INGENIERIE_LOGICIELLE/architecture_logicielle","03_INGENIERIE_LOGICIELLE/conception_logicielle","03_INGENIERIE_LOGICIELLE/patrons_de_conception","03_INGENIERIE_LOGICIELLE/genie_logiciel","03_INGENIERIE_LOGICIELLE/tests_automatises","03_INGENIERIE_LOGICIELLE/debogage","03_INGENIERIE_LOGICIELLE/maintenance","03_INGENIERIE_LOGICIELLE/bases_de_donnees","03_INGENIERIE_LOGICIELLE/compilateurs","03_INGENIERIE_LOGICIELLE/examens_corriges",
"04_TELECOMMUNICATIONS/signaux_et_systemes","04_TELECOMMUNICATIONS/transmission_numerique","04_TELECOMMUNICATIONS/modulation_numerique","04_TELECOMMUNICATIONS/theorie_de_l_information","04_TELECOMMUNICATIONS/communications_sans_fil","04_TELECOMMUNICATIONS/reseaux_cellulaires","04_TELECOMMUNICATIONS/GSM","04_TELECOMMUNICATIONS/UMTS","04_TELECOMMUNICATIONS/LTE_4G","04_TELECOMMUNICATIONS/5G","04_TELECOMMUNICATIONS/SIM_USIM_UICC","04_TELECOMMUNICATIONS/APDU","04_TELECOMMUNICATIONS/examens_corriges",
"05_RESEAUX_INFORMATIQUES/modele_OSI","05_RESEAUX_INFORMATIQUES/TCP_IP","05_RESEAUX_INFORMATIQUES/ethernet","05_RESEAUX_INFORMATIQUES/routage","05_RESEAUX_INFORMATIQUES/DNS","05_RESEAUX_INFORMATIQUES/HTTP_HTTPS","05_RESEAUX_INFORMATIQUES/UDP_TCP","05_RESEAUX_INFORMATIQUES/reseaux_sans_fil","05_RESEAUX_INFORMATIQUES/administration_reseau","05_RESEAUX_INFORMATIQUES/virtualisation_reseau","05_RESEAUX_INFORMATIQUES/examens_corriges",
"06_CYBERSECURITE_ET_CRYPTOGRAPHIE/fondamentaux_cybersecurite","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/cryptographie_symetrique","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/cryptographie_asymetrique","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/hachage_et_signatures","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/authentification","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/securite_des_systemes","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/securite_des_reseaux","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/securite_mobile","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/audit_de_securite","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/pentesting_en_laboratoire","06_CYBERSECURITE_ET_CRYPTOGRAPHIE/examens_corriges",
"07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/algebre_lineaire","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/mathematiques_discretes","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/analyse_mathematique","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/probabilites","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/statistiques","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/theorie_des_graphes","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/logique_booleenne","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/complexite_algorithmique","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/mathematiques_pour_telecommunications","07_MATHEMATIQUES_ET_SCIENCES_FONDAMENTALES/examens_corriges",
"08_INTELLIGENCE_ARTIFICIELLE/apprentissage_automatique","08_INTELLIGENCE_ARTIFICIELLE/deep_learning","08_INTELLIGENCE_ARTIFICIELLE/reseaux_neuronaux","08_INTELLIGENCE_ARTIFICIELLE/traitement_du_langage_naturel","08_INTELLIGENCE_ARTIFICIELLE/transformers","08_INTELLIGENCE_ARTIFICIELLE/modeles_de_langage","08_INTELLIGENCE_ARTIFICIELLE/fine_tuning","08_INTELLIGENCE_ARTIFICIELLE/quantification","08_INTELLIGENCE_ARTIFICIELLE/RAG","08_INTELLIGENCE_ARTIFICIELLE/agents_autonomes","08_INTELLIGENCE_ARTIFICIELLE/evaluation_des_modeles","08_INTELLIGENCE_ARTIFICIELLE/examens_corriges",
"09_SYSTEMES_AVANCES/systemes_exploitation","09_SYSTEMES_AVANCES/linux","09_SYSTEMES_AVANCES/windows","09_SYSTEMES_AVANCES/android","09_SYSTEMES_AVANCES/systemes_distribues","09_SYSTEMES_AVANCES/cloud_computing","09_SYSTEMES_AVANCES/virtualisation","09_SYSTEMES_AVANCES/calcul_parallele","09_SYSTEMES_AVANCES/administration_systeme","09_SYSTEMES_AVANCES/examens_corriges",
"10_TRAVAUX_PRATIQUES/exercices_programmation","10_TRAVAUX_PRATIQUES/projets_informatiques","10_TRAVAUX_PRATIQUES/simulations_reseau","10_TRAVAUX_PRATIQUES/laboratoires_cybersecurite","10_TRAVAUX_PRATIQUES/laboratoires_telecommunications","10_TRAVAUX_PRATIQUES/projets_ia",
"11_EXAMENS_ET_EVALUATIONS/examens_par_matiere","11_EXAMENS_ET_EVALUATIONS/examens_par_niveau","11_EXAMENS_ET_EVALUATIONS/QCM","11_EXAMENS_ET_EVALUATIONS/problemes_a_resoudre","11_EXAMENS_ET_EVALUATIONS/exercices_pratiques","11_EXAMENS_ET_EVALUATIONS/corriges","11_EXAMENS_ET_EVALUATIONS/evaluations_finales",
"12_SOURCES_ET_LICENCES","13_CORPUS_CODEMASTER/raw","13_CORPUS_CODEMASTER/extracted","13_CORPUS_CODEMASTER/cleaned","13_CORPUS_CODEMASTER/train","13_CORPUS_CODEMASTER/validation","13_CORPUS_CODEMASTER/evaluation","13_CORPUS_CODEMASTER/metadata","13_CORPUS_CODEMASTER/rapports_qualite"
]
def now(): return datetime.now(timezone.utc).isoformat()
def read_manifest():
    if not MANIFEST.exists(): raise SystemExit(f"Manifest absent: {MANIFEST}")
    with MANIFEST.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
def init():
    for d in DIRS: (LIB/d).mkdir(parents=True, exist_ok=True)
    (LIB/"00_PROGRAMME_UNIVERSITAIRE/progression_academique.md").write_text(PROGRAMME, encoding="utf-8")
    (LIB/"12_SOURCES_ET_LICENCES/licences_et_autorisations.md").write_text("# Licences et autorisations\n\nAucune ressource ne peut alimenter le fine-tuning tant que les droits de réutilisation ne sont pas établis.\n", encoding="utf-8")
    print(f"Structure créée/vérifiée : {LIB}")
def audit():
    rows=read_manifest(); issues=[]; seen=set()
    for n,r in enumerate(rows,2):
        rid=r.get("id","").strip()
        if not rid: issues.append(f"Ligne {n}: id manquant")
        if rid in seen: issues.append(f"Ligne {n}: id dupliqué {rid}")
        seen.add(rid)
        u=r.get("download_url","").strip(); source=r.get("source_url","").strip()
        if source and (urlparse(source).scheme!="https" or not urlparse(source).netloc): issues.append(f"Ligne {n}: source_url invalide ({rid})")
        if u and urlparse(u).scheme!="https": issues.append(f"Ligne {n}: URL non HTTPS ({rid})")
        if u and not urlparse(u).netloc: issues.append(f"Ligne {n}: URL invalide ({rid})")
        if r.get("license","").upper() in ("","UNKNOWN"): issues.append(f"Ligne {n}: licence inconnue ({rid})")
        if r.get("training_use","").upper() not in ("ALLOWED","NOT_ALLOWED","REVIEW_REQUIRED"): issues.append(f"Ligne {n}: training_use invalide ({rid})")
    report={"generated_at":now(),"manifest_rows":len(rows),"issues":issues,"status":"PASS" if not issues else "REVIEW_REQUIRED"}
    write_json(LIB/"13_CORPUS_CODEMASTER/rapports_qualite/manifest_audit.json",report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
def download():
    rows=read_manifest(); catalog=[]; session=requests.Session(); session.headers.update({"User-Agent":USER_AGENT})
    for r in rows:
        rid=r.get("id","").strip(); url=r.get("download_url","").strip()
        if not rid or not url: continue
        if urlparse(url).scheme!="https" or r.get("license","").upper() in ("","UNKNOWN") or r.get("training_use","").upper()!="ALLOWED":
            print(f"SKIP {rid}: URL ou licence/droits à vérifier"); continue
        if r.get("training_use","").upper() not in ("ALLOWED","NOT_ALLOWED"): print(f"SKIP {rid}: statut d'usage invalide"); continue
        try:
            with session.get(url,stream=True,timeout=TIMEOUT,allow_redirects=True) as resp:
                resp.raise_for_status()
                size=int(resp.headers.get("Content-Length") or 0)
                if size>MAX_BYTES: raise ValueError(f"Fichier trop volumineux: {size} octets")
                data=bytearray()
                for chunk in resp.iter_content(1024*256):
                    if chunk:
                        data.extend(chunk)
                        if len(data)>MAX_BYTES: raise ValueError("Limite de taille dépassée")
                if not data: raise ValueError("Réponse vide")
                ctype=resp.headers.get("Content-Type","").split(";")[0].lower()
                ext={"application/pdf":".pdf","text/plain":".txt","text/markdown":".md","application/zip":".zip"}.get(ctype)
                if not ext: raise ValueError(f"Type non pris en charge ou non vérifié: {ctype}")
                if ext==".pdf" and not data.startswith(b"%PDF-"): raise ValueError("Signature PDF invalide")
                name=re.sub(r"[^A-Za-z0-9._-]+","_",rid)+ext
                dest=LIB/"13_CORPUS_CODEMASTER/raw"/name
                if dest.exists(): print(f"SKIP {rid}: fichier déjà présent"); continue
                dest.write_bytes(data)
                catalog.append({**r,"retrieved_at":now(),"final_url":resp.url,"content_type":ctype,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"stored_path":str(dest.relative_to(LIB)),"download_status":"SUCCESS"})
                print(f"OK {rid}: {len(data)} octets")
        except Exception as e:
            catalog.append({**r,"retrieved_at":now(),"download_status":"FAILED","error":str(e)})
            print(f"ERROR {rid}: {e}")
        time.sleep(1)
    write_json(LIB/"12_SOURCES_ET_LICENCES/catalogue_telechargements.json",catalog)
def extract():
    try: from pypdf import PdfReader
    except ImportError: raise SystemExit("Installer les dépendances: pip install -r tools/course_library/requirements.txt")
    raw=LIB/"13_CORPUS_CODEMASTER/raw"; out=LIB/"13_CORPUS_CODEMASTER/extracted"; records=[]
    for p in raw.iterdir():
        if not p.is_file(): continue
        if p.suffix.lower()==".pdf":
            try:
                reader=PdfReader(str(p)); pages=[]
                for i,page in enumerate(reader.pages,1):
                    txt=page.extract_text() or ""
                    if txt.strip(): pages.append({"page":i,"text":txt})
                obj={"source_file":p.name,"page_count":len(reader.pages),"pages":pages}
                write_json(out/(p.stem+".json"),obj); records.append({"file":p.name,"pages":len(reader.pages),"status":"EXTRACTED" if pages else "NO_TEXT_OCR_REQUIRED"})
            except Exception as e: records.append({"file":p.name,"status":"FAILED","error":str(e)})
        elif p.suffix.lower() in (".txt",".md"):
            txt=p.read_text(encoding="utf-8",errors="replace")
            write_json(out/(p.stem+".json"),{"source_file":p.name,"text":txt})
            records.append({"file":p.name,"status":"EXTRACTED"})
    write_json(LIB/"13_CORPUS_CODEMASTER/rapports_qualite/extraction_report.json",{"generated_at":now(),"files":records})
    print(json.dumps(records,ensure_ascii=False,indent=2))
PROGRAMME = """# Parcours universitaire CodeMaster\n\n1. **Niveau 1 — Fondamentaux :** logique, mathématiques, algorithmique, Python, C, structures de données.\n2. **Niveau 2 — Informatique approfondie :** architecture, assembleur, mémoire, systèmes, programmation système, bases de données.\n3. **Niveau 3 — Ingénierie logicielle :** C/C++, Java, compilateurs, conception, tests, débogage, architecture.\n4. **Niveau 4 — Télécommunications et réseaux :** signaux, transmission, modulation, TCP/IP, sans-fil, GSM/UMTS/LTE/5G, SIM/UICC/APDU.\n5. **Niveau 5 — Cybersécurité :** cryptographie, sécurité système/réseau/mobile, audit et laboratoires autorisés.\n6. **Niveau 6 — Ingénierie avancée et IA :** ML, deep learning, transformers, LLM, fine-tuning, RAG, agents, systèmes distribués et calcul parallèle.\n\nUn niveau est acquis uniquement après réussite d'évaluations indépendantes et de travaux pratiques. Le téléchargement de documents ne constitue pas une validation de compétence.\n"""
def main():
    p=argparse.ArgumentParser(); p.add_argument("command",choices=["init","audit","download","extract"]); a=p.parse_args()
    {"init":init,"audit":audit,"download":download,"extract":extract}[a.command]()
if __name__=="__main__": main()
