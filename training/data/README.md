# Règles des données CodeMaster

Les sources originales sont conservées. Ne pas fusionner toutes les branches automatiquement et ne jamais supprimer les fichiers sources pour dédupliquer.

## Corpus pilote

Le corpus d'entraînement utilisé par le workflow Kaggle est construit dans `training/data/pilot/` par `training/build_pilot_dataset.py`. Il contient actuellement 1 144 exemples train et 193 exemples eval. Le dossier est généré par le workflow ; les fichiers sources ne sont pas modifiés.

## Règles obligatoires

- Un objet JSON par ligne, avec des messages alternant entre `user` et `assistant`.
- Dédupliquer les prompts exacts et les réponses exactes.
- Mettre en quarantaine les exemples de cybersécurité nécessitant une revue de sécurité.
- Garder les exemples `eval`, `validation` et `test` hors du train.
- Aucun secret, mot de passe, clé API, donnée personnelle ou conversation privée sans consentement.
- Les doublons sémantiques, la véracité, les licences et la qualité pédagogique doivent être vérifiés au-delà des contrôles automatiques.

Le corpus pilote reste dominé par OSINT et cybersécurité. Il ne doit pas être considéré comme un corpus généraliste final.

## Scénarios de cybersécurité 001–150 — 27 novembre 2026

Trois fichiers JSONL ont été ajoutés à cette branche :
- `cybersecurity_scenarios_001_050.jsonl`
- `cybersecurity_scenarios_051_100.jsonl`
- `cybersecurity_scenarios_101_150.jsonl`

Ils contiennent 150 échanges français au format `messages` (un message utilisateur et une réponse assistant), avec les identifiants `cyber_scenario_001` à `cyber_scenario_150`. Les répétitions des lots 1 et 2 présentes dans le message source n'ont pas été réimportées : chaque numéro apparaît une seule fois. Les réponses ont été reformulées pour corriger plusieurs imprécisions techniques et privilégier des mesures défensives.

Le générateur `training/build_pilot_dataset.py` charge ces trois fichiers depuis le checkout courant (`HEAD`) en plus des sources existantes de `main`. Les filtres de validation JSONL, de prompts/réponses exacts, de séparation train/eval et de quarantaine déjà présents restent appliqués. Les 150 lignes sont donc des exemples candidats du corpus ; le nombre effectivement retenu ne peut être confirmé qu'après exécution du générateur et inspection de son manifeste.

Limites : ces scénarios sont des données synthétiques pédagogiques, pas des rapports d'incidents réels. Ils nécessitent encore une revue experte, notamment pour les contextes réglementaires, les détails propres aux produits et les recommandations opérationnelles. Leur ajout ne signifie pas qu'un entraînement a été lancé.
