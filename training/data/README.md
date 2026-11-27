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

## Conversations courantes françaises — lot 2 000

Le fichier `conversations_courantes_fr_2000.jsonl` contient exactement 2 000 échanges user/assistant en français, avec identifiants `daily-fr-0001` à `daily-fr-2000`. Le générateur `training/build_pilot_dataset.py` l'inclut dans `BASE_FILES` afin qu'il soit intégré au corpus pilote lors de la génération. La séparation train/eval et les contrôles existants du générateur restent appliqués. Le lot a été contrôlé pour la validité JSONL, les identifiants uniques et les doublons exacts internes ; sa diversité sémantique n'a pas fait l'objet d'une validation humaine complète.
