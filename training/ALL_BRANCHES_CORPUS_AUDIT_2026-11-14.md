# Audit transversal des corpus CodeMaster AI — 14 novembre 2026

## Périmètre et méthode

Audit automatisé en lecture seule exécuté par GitHub Actions, run **43524796107** (succès), à partir de 16 commits de branches distincts et de tous les fichiers `training/data/**/*.jsonl` trouvés dans ces commits. Le rapport machine lisible est l'artefact `codemaster-all-branches-corpus-audit` (ID `14085030850`, conservé jusqu'au 27 novembre 2026).

L'auditeur vérifie la structure JSONL, les rôles user/assistant, les empreintes SHA-256 des fichiers, les doublons exacts de conversations, prompts et réponses, ainsi qu'une mesure simple de diversité exacte des réponses par fichier. Il ajoute des indicateurs de revue cybersécurité par mots-clés. Il ne modifie aucune source.

## Résultats globaux

- 16 commits de branches distincts analysés (dont `main`).
- 186 occurrences de fichiers JSONL trouvées ; 75 contenus de fichiers distincts par SHA-256.
- 66 969 occurrences de lignes non vides ; 66 969 structures valides ; 0 invalide.
- 35 327 conversations uniques par empreinte exacte, dont 35 321 hors évaluation et 6 d'évaluation.
- 25 137 groupes de conversations exactement dupliquées ; 31 642 occurrences excédentaires.
- 25 137 groupes de prompts identiques ; 31 642 occurrences excédentaires.
- 15 347 groupes de réponses identiques ; 41 622 occurrences excédentaires.
- 25 347 réponses distinctes par empreinte exacte.
- 96 occurrences de lignes d'évaluation à travers les branches, correspondant à 6 conversations d'évaluation uniques.
- Aucune fuite exacte de conversation entre les fichiers/records d'évaluation et les candidats d'entraînement détectée.
- 40 groupes de fichiers identiques, avec 111 occurrences de fichiers excédentaires.
- 46 063 occurrences (23 771 conversations uniques) ont déclenché au moins un indicateur lexical de revue cybersécurité. Ce n'est pas une preuve de contenu nuisible ; chaque lot doit être examiné.

**Interprétation :** les 66 969 lignes sont des occurrences répétées entre branches et fichiers hérités, pas 66 969 exemples indépendants. 35 321 est le nombre de conversations distinctes hors évaluation selon l'empreinte exacte, pas le nombre d'exemples de qualité approuvée.

## Anomalies de qualité importantes

### Séries à exclure de la consolidation automatique

- Les 10 fichiers `advanced_*_1000.jsonl` (10 000 lignes dans la branche avancée, recopiés dans la branche `hacking-all-domains-10x1000`) n'ont que **20 réponses distinctes sur 1 000 par fichier (2 %)**. Ils sont fortement répétitifs et ne doivent pas être entraînés tels quels.
- `mobile_money_security_series_001_010.jsonl` : 100 exemples, seulement 10 réponses distinctes (10 %).
- `deep_dark_web_navigation_series_011_020.jsonl` : 100 exemples, seulement 10 réponses distinctes (10 %).
- Les séries `attacker_tools`, `hacking_*`, `new_cybersecurity_domains`, `android_windows` et `remote_device_system_control` ont souvent une unicité exacte des réponses élevée, mais les échantillons inspectés utilisent des gabarits fortement répétitifs. Une réponse différente au niveau des noms, scénarios ou objectifs n'est pas une preuve de diversité sémantique. Ces lots restent en quarantaine pour revue, sans inclusion automatique.
- `cybersecurity_merged_verified_clean.jsonl` et `cybersecurity_verified_003_pr18_pr19.jsonl` sont des copies binaires exactes (même SHA-256). N'en compter qu'une seule si une future sélection les retient.
- Le lot `cybersecurity_verified_002_pr15_pr17.jsonl` reprend des données déjà présentes dans les branches dédiées (navigation Internet, outils cyber, administration distante) ; il ne faut pas le compter comme 1 500 exemples nouveaux.

### Sources à examiner en priorité

- Le corpus principal `merged_training_01.jsonl` à `merged_training_04.jsonl` (1 377 conversations) : majoritairement OSINT passif et scénarios de cybersécurité, pas un corpus généraliste couvrant suffisamment programmation, mathématiques, sciences, raisonnement et conversation.
- `train_1000.jsonl` ne contient que 191 exemples.
- `cybersecurity.jsonl` et `cybersecurity_cases.jsonl` : petits lots complémentaires (50 et 23 exemples).
- `cybersecurity_verified_001_core.jsonl` : 254 exemples provenant de plusieurs domaines ; échantillon plus concret, mais inclut 200 exemples Wi-Fi qui doivent être revus pour les gabarits et la diversité.
- Les fichiers `cybersecurity_osint_01.jsonl` à `cybersecurity_osint_10.jsonl` sont structurellement valides et ont des réponses exactes distinctes, mais partagent une construction de réponse répétitive ; revue sémantique nécessaire.

## Décisions de préparation

1. Conserver toutes les branches et sources originales ; aucune suppression ou fusion destructive.
2. Ne pas fusionner toutes les branches à l'aveugle.
3. Exclure systématiquement les fichiers `eval.jsonl` et tout record marqué `eval`, `validation` ou `test` de l'entraînement.
4. Dédupliquer les conversations exactes et les prompts exacts ; signaler les réponses exactes répétées.
5. Mettre en quarantaine les lots à faible diversité de réponses ou à gabarits trop réguliers.
6. Effectuer une revue sémantique et factuelle, en particulier pour les contenus de cybersécurité ; les drapeaux lexicaux ne sont qu'un outil de tri.
7. Créer un jeu d'évaluation indépendant et stratifié (au moins 100 à 200 exemples, sans chevauchement de prompts/conversations avec le train) avant un entraînement sérieux.
8. Vérifier la couverture généraliste : français/anglais, conversation multi-tours, programmation, débogage, mathématiques, sciences, raisonnement, rédaction, culture générale et cybersécurité défensive.
9. Corriger et tester le pipeline de préparation avant d'autoriser le workflow Kaggle.

## État d'entraînement

**NON PRÊT POUR UN ENTRAÎNEMENT DE QUALITÉ.** Les données passent le contrôle structurel, mais la répétition exacte et sémantique est trop élevée, et le corpus est trop orienté cybersécurité/OSINT. Le nombre de conversations uniques ne doit pas être présenté comme un nombre d'exemples validés.

Le pipeline Kaggle existant appelle `prepare_dataset.py`, qui appelle l'ancien moteur de fusion. Celui-ci utilise des séparateurs de lignes invalides/littéraux et supprime les fragments de sortie absents de sa liste fixe. Le test historique de qualité importe `TRAIN_FILES`, qui n'est pas défini dans le module. **Ne pas lancer le workflow d'entraînement actuel avant correction et tests de non-destruction.**

Aucun entraînement Kaggle n'a été lancé par cet audit. Aucun poids n'a été modifié.

## Corpus pilote construit et pipeline corrigé

Le workflows GitHub Actions `43526144678`, `43526264384` et `43526424984` ont réussi (le second valide le commit final de cette branche) :
- compilation de tous les modules Python de `training/` ;
- tests unitaires de construction du corpus et de qualité ;
- génération non destructive du corpus pilote ;
- validation du train et de l'évaluation ;
- téléversement de l'artefact `codemaster-pilot-dataset` (dernier ID `14084823999`).

Résultat mesuré du builder :
- 1 708 enregistrements candidats lus depuis la liste blanche ;
- 100 exemples de l'archive Deep Web enrichie exclus ;
- 277 prompts dupliqués retirés ;
- 1 331 conversations acceptées avant séparation ;
- **1 144 exemples train** ;
- **193 exemples eval** ;
- 0 chevauchement exact de prompts train/eval.

Les exemples dupliqués et l'archive ont été laissés intacts dans leurs sources. Le dossier pilote est un artefact généré par CI, pas une réécriture des fichiers originaux.

Le pipeline Kaggle a également été modifié dans cette branche pour :
- construire le corpus pilote avant validation et transfert ;
- utiliser `KAGGLE_API_TOKEN` (cohérent avec le workflow) ;
- charger explicitement `train.jsonl` et `eval.jsonl` ;
- mesurer la loss d'évaluation pendant QLoRA ;
- ne plus déclencher l'ancien moteur de fusion destructif pendant la préparation ;
- corriger le moteur historique et le rediriger vers `training/data/legacy_rebuilt/`, sans suppression de fragments.

**Décision mise à jour :** un jeu pilote est maintenant prêt pour un essai technique QLoRA, mais il ne constitue pas encore un dataset généraliste de production. L'entraînement pilote n'a pas été lancé. La qualité factuelle et sémantique doit encore être évaluée ; le corpus reste très orienté OSINT/cybersécurité.
