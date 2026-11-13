# Programme hacking multi-domaines — 10 séries / 10 000 exemples

Branche : `data/hacking-all-domains-10x1000`

1. `training/data/hacking_web_pentest_1000.jsonl` — Web et API — tests d'intrusion autorisés (1 000 exemples)
2. `training/data/hacking_network_1000.jsonl` — Réseaux et protocoles — audit et pentest en lab (1 000 exemples)
3. `training/data/hacking_linux_windows_1000.jsonl` — Linux et Windows — audit système et élévation de privilèges en lab (1 000 exemples)
4. `training/data/hacking_wireless_1000.jsonl` — Wi-Fi, Bluetooth et NFC — sécurité sans fil (1 000 exemples)
5. `training/data/hacking_mobile_1000.jsonl` — Android et iOS — audit mobile (1 000 exemples)
6. `training/data/hacking_malware_reverse_1000.jsonl` — Malware, reverse engineering et analyse forensique (1 000 exemples)
7. `training/data/hacking_vuln_exploit_1000.jsonl` — Recherche de vulnérabilités et développement d'exploits en environnement contrôlé (1 000 exemples)
8. `training/data/hacking_osint_social_1000.jsonl` — OSINT et ingénierie sociale — simulation et prévention (1 000 exemples)
9. `training/data/hacking_cloud_devsecops_1000.jsonl` — Cloud, conteneurs, CI/CD et DevSecOps (1 000 exemples)
10. `training/data/hacking_redteam_purple_1000.jsonl` — Red team, purple team et réponse aux incidents (1 000 exemples)

Format JSONL : id, domain, difficulty, task, authorization_scope, source_type, split, messages user/assistant.

Cadre : exercices défensifs, audit et laboratoires explicitement autorisés. Les exemples ne doivent jamais être interprétés comme une autorisation de viser des tiers. Pas de vol d'identifiants, persistance furtive, exfiltration, sabotage ou malware déployable.

Limites de qualité : génération synthétique structurée par matrices de cas et tâches; IDs uniques et validité JSONL seront contrôlés, mais cela ne garantit pas la diversité sémantique. Déduplication avec tout le corpus, revue humaine experte, vérification technique, licence/provenance et séparation train/validation/test restent nécessaires. Aucun entraînement n'est lancé par ce commit.
