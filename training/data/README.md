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


## Nettoyage des lots répétitifs — 27 novembre 2026

Les fichiers `merged_training_05.jsonl` à `merged_training_24.jsonl` sont exclus du générateur du corpus pilote. Ils restent dans l'historique et dans le dépôt comme sources archivées, mais ne peuvent plus alimenter le dataset pilote. Le générateur bloque également leurs copies exactes si elles réapparaissent dans un autre fichier source.

Contrôle de similarité des réponses : comparaison exhaustive par paires à l'intérieur de chaque shard, sur des ensembles de trigrammes de caractères après normalisation (minuscules, ponctuation et espaces normalisés). Le seuil de signalement est Jaccard ≥ 0,80. Cette mesure est un filtre de répétition, pas une preuve d'identité sémantique.

| Fichier | Lignes | Paires ≥ 0,80 | Taux |
|---|---:|---:|---:|
| 01 | 450 | 3 445 / 101 025 | 3,41 % |
| 02 | 450 | 8 523 / 101 025 | 8,44 % |
| 03 | 450 | 7 307 / 101 025 | 7,23 % |
| 04 | 27 | 80 / 351 | 22,79 % |
| 05–08 | 2 000 | 413 777 / 499 000 | 82,92 % |
| 09–12 | 2 000 | 492 611 / 499 000 | 98,72 % |
| 13–16 | 2 000 | 462 064 / 499 000 | 92,60 % |
| 17–20 | 2 000 | 419 258 / 499 000 | 84,02 % |
| 21–24 | 2 000 | 467 155 / 499 000 | 93,62 % |

Sur les fichiers 05–24 : 2 254 865 paires sur 2 495 000 (90,38 %) dépassent le seuil. Les 10 000 lignes sont donc retirées de la sélection d'entraînement. Les fichiers sources ne sont pas supprimés du dépôt.

Les fichiers 01–04 restent candidats uniquement : le contrôle interne des réponses ne remplace pas une comparaison inter-fichiers, une revue factuelle et une validation de provenance. Aucun nouvel entraînement n'est lancé par cette modification.


## Filtrage global des répétitions — 27 novembre 2026

Le générateur applique désormais, sur l'ensemble des sources candidates retenues, trois niveaux de déduplication :
- doublons exacts de conversation (empreinte SHA-256) des lots archivés exclus ;
- prompts identiques après normalisation et réponses identiques après normalisation ;
- quasi-doublons conservateurs lorsque la similarité Jaccard des trigrammes de caractères de taille 5 atteint au moins 0,92 à la fois pour le prompt et pour la réponse.

Le dernier filtre exige que la question ET la réponse soient presque identiques. Il vise à retirer les variantes artificielles sans éliminer une réponse similaire à une question réellement différente. Le compteur `near_duplicate_prompt_and_answer` dans les statistiques du manifeste mesure les exclusions faites par ce filtre.

Les fichiers sources originaux sont conservés dans Git pour audit et récupération ; seuls les exemples filtrés sont exclus du corpus généré. Le générateur modifié doit encore être exécuté et ses résultats vérifiés sur un environnement disposant du dépôt complet avant de déclarer le corpus final propre. Les contrôles de similarité ne valident ni la vérité des réponses, ni les licences, ni la qualité pédagogique.
