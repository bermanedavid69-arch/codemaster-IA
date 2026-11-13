# CodeMaster AI — spécialité cybersécurité

La priorité fonctionnelle du projet est désormais :
1. conversation générale naturelle et suivie ;
2. expertise en cybersécurité, compétence technique principale ;
3. les autres domaines et outils viendront ensuite.

## Domaines couverts

Réseaux et protocoles, Linux, Windows, Active Directory, sécurité Web/API et OWASP, cryptographie, sécurité cloud/mobile, SOC/SIEM, détection, forensic, réponse à incident, audits, gestion des vulnérabilités, DevSecOps et gouvernance.

## Méthode attendue

CodeMaster clarifie le contexte, définit le périmètre autorisé d'un audit, distingue les observations des hypothèses, documente les preuves, explique les risques, propose des mesures correctives et aide à vérifier les corrections. Les exercices pratiques sont orientés vers les systèmes appartenant à l'utilisateur, les environnements explicitement autorisés et les laboratoires isolés.

## Fonctions présentes dans le moteur

- `GET /cybersecurity/profile` : profil et domaines de compétence.
- `GET /cybersecurity/roadmap` : parcours progressif d'apprentissage.
- `POST /cybersecurity/analyze-log` : analyse heuristique locale de journaux texte.
- `GET /cybersecurity/expertise` : état et limites du moteur de cas pratiques.
- `GET /cybersecurity/expertise/search?query=...` : recherche des exemples techniques pertinents.
- Le dialogue récupère automatiquement jusqu'à deux cas proches de la question et les injecte comme exemples de méthode dans le contexte du modèle.
- La recherche documentaire en arrière-plan démarre avec des thèmes cyber prioritaires.

L'analyse de journaux est une première fonction défensive locale. Elle utilise des motifs textuels et peut produire des faux positifs/faux négatifs. Elle ne prouve pas une compromission.

## Données d'entraînement

`training/data/cybersecurity.jsonl` contient 50 exemples de questions/réponses techniques. `training/data/cybersecurity_cases.jsonl` ajoute 23 études de cas dialoguées (SSH, SQLi, IDOR, XSS, TLS, DNS, Windows, ransomware, cloud, Active Directory, phishing, CVE, SOC, sauvegardes, segmentation, API, threat modeling, durcissement, cryptographie et Wi-Fi). Le moteur `engine/expertise.py` recherche les cas pertinents par pondération lexicale IDF et les injecte dans le dialogue. Le validateur et le pipeline QLoRA chargent désormais ces deux corpus cyber en plus du corpus général. Le jeu d'évaluation reste séparé.

Les 73 exemples cyber sont un jeu de départ, pas une certification de compétence experte. Le moteur de récupération actuel est lexical et ne comprend pas les synonymes comme un moteur sémantique à embeddings. Les cas doivent être enrichis, relus par des spécialistes et évalués sur des cas pratiques indépendants avant de considérer le modèle comme expert. Le corpus est désormais inclus dans le pipeline QLoRA, mais aucun entraînement n'a encore été exécuté.

## Limites actuelles

- Aucun scanner réseau actif, exploit, fuzzing ou test d'intrusion distant n'est intégré.
- Aucun outil n'a été exécuté contre un réseau ou une machine.
- Les endpoints sont prévus pour le serveur local. Garde le serveur lié à `127.0.0.1`.
- Le prompt spécialisé améliore l'orientation des réponses mais ne remplace pas un entraînement ni une évaluation sérieuse.
