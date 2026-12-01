# Règles des données CodeMaster

Les sources originales sont conservées. Ne pas fusionner toutes les branches automatiquement et ne jamais supprimer les fichiers sources pour dédupliquer.

## Corpus pilote

Le corpus d'entraînement utilisé par le workflow Kaggle est construit dans `training/data/pilot/` par `training/build_pilot_dataset.py`. Le générateur assemble les sources validées de `main`, le noyau cybersécurité vérifié et le corpus MoovSecurityLab de la branche dédiée (25 exemples train, 8 eval). Le dossier `pilot/` est généré à chaque préparation ; les fichiers sources ne sont pas modifiés.

## Intégration MoovSecurityLab

- Source train : `training/data/moov_security_lab/train.jsonl` sur `feature/moovsecuritylab-android`.
- Source eval : `training/data/moov_security_lab/eval.jsonl` sur la même branche.
- Le générateur ajoute uniquement les exemples `train.jsonl` aux candidats d'entraînement et ajoute les exemples `eval.jsonl` au jeu d'évaluation.
- Le manifeste `training/data/pilot/manifest.json` enregistre les deux sources.
- Le générateur récupère les branches distantes avec `git fetch origin '+refs/heads/*:refs/remotes/origin/*'`. Il faut donc lancer le workflow Kaggle depuis `feature/moovsecuritylab-android` et publier cette branche sur GitHub.
- Les exemples sont synthétiques et défensifs : aucune instruction USSD, API opérateur privée, transaction réelle, PIN, OTP ou manipulation de fonds réels. La provenance des références publiques est consignée dans `training/data/moov_security_lab/sources.md`.

## Règles obligatoires

- Un objet JSON par ligne, avec des messages alternant entre `user` et `assistant`.
- Dédupliquer les prompts exacts et les réponses exactes.
- Mettre en quarantaine les exemples de cybersécurité nécessitant une revue.
- Garder les exemples `eval`, `validation` et `test` hors du train.
- Aucun secret, mot de passe, clé API, donnée personnelle ou conversation privée sans consentement.
- Les doublons sémantiques, la véracité, les licences et la qualité pédagogique doivent être vérifiés au-delà des contrôles automatiques.

Le corpus pilote reste dominé par OSINT et cybersécurité. Il ne doit pas être considéré comme un corpus généraliste final.

## Conversations courantes françaises — lot 2 000

Le fichier `conversations_courantes_fr_2000.jsonl` contient exactement 2 000 échanges user/assistant en français, avec identifiants `daily-fr-0001` à `daily-fr-2000`. Le générateur `training/build_pilot_dataset.py` l'inclut dans `BASE_FILES` afin qu'il soit intégré au corpus pilote lors de la génération. La séparation train/eval et les contrôles existants du générateur restent appliqués. Le lot a été contrôlé pour la validité JSONL, les identifiants uniques et les doublons exacts internes ; sa diversité sémantique n'a pas fait l'objet d'une validation humaine complète.
