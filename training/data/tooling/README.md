# Corpus pratique — outils de cybersécurité (v1)

Ce corpus contient 29 exemples conversationnels en français consacrés à ADB, JADX, Python, Burp Suite Community, Wireshark et SQLite.

## Périmètre pédagogique
- Configuration, commandes de base et interprétation des résultats.
- Analyse d'applications et de trafic dans des environnements possédés ou explicitement autorisés.
- Collecte de preuves, reproductibilité, confidentialité et validation humaine.
- Scripts Python simples adaptés à un poste modeste.

## Limites
- Les exemples ne remplacent pas les documentations officielles ni une revue experte.
- Les commandes et interfaces peuvent varier selon les versions et systèmes.
- Les exercices proxy et réseau doivent rester limités aux appareils, comptes et domaines de laboratoire autorisés.
- Ce corpus n'enseigne pas la falsification de transactions, le contournement d'un système financier réel ou l'extraction de fonds.
- Les exemples doivent être vérifiés, enrichis et évalués avant un entraînement de production.

## Format
Chaque ligne du fichier JSONL contient une conversation user/assistant et des métadonnées de thème, langue et provenance. Le builder principal référence explicitement ce fichier.

## Documentation officielle
- ADB : https://developer.android.com/tools/adb
- JADX : https://github.com/skylot/jadx
- Python : https://docs.python.org/3/
- Burp Suite : https://portswigger.net/burp/documentation
- Wireshark : https://www.wireshark.org/docs/
- SQLite : https://www.sqlite.org/docs.html
