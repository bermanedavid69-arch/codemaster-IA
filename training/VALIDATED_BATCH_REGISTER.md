# Registre cumulatif des lots cybersécurité validés

Dernière mise à jour : 2026-11-26

## Objectif

Constituer 700 lots de 1 000 exemples chacun, soit 700 000 exemples réellement distincts, validés avant toute intégration au corpus d'entraînement.

## Compteur officiel

| Indicateur | Valeur |
|---|---:|
| Lots de 1 000 entièrement validés | **0 / 700** |
| Exemples crédités à l'objectif | **0 / 700 000** |
| Prochain numéro de lot accepté | **LOT-0001** |

Un lot n'est comptabilisé qu'après validation de ses 1 000 exemples, contrôle des doublons et quasi-doublons contre les sources accessibles, diversité sémantique, exactitude technique, sécurité, provenance et revue qualité. La validité JSONL ou l'unicité des identifiants ne suffit pas.

## Historique des lots acceptés

Aucun lot de 1 000 exemples n'a encore franchi l'ensemble des critères. Cette section sera complétée uniquement après validation complète d'un lot.

## Jeux partiels ou candidats — non comptabilisés

| Source | Volume observé | État | Motif d'exclusion du compteur |
|---|---:|---|---|
| PR #24 — exercices pratiques ADB, JADX, Python, Burp Suite Community, Wireshark et SQLite | 100 | Contrôles structurels et de similarité annoncés réussis, PR fusionnée | Lot inférieur à 1 000 ; revue indépendante des résultats d'exécution encore recommandée |
| Corpus pilote de préparation QLoRA | 1 144 train + 193 eval | Pipeline et séparation vérifiés par CI | Corpus pilote multi-source, pas un lot thématique de 1 000 validé selon tous les critères |
| Corpus transversal de branches (audit du 2026-11-14) | 35 321 conversations exactes distinctes hors évaluation | Audit structurel et déduplication exacte | Les conversations distinctes ne sont pas automatiquement exactes, sûres, pédagogiques ou sémantiquement indépendantes |
| Échantillon main du 2026-11-17 : `merged_training_01`, `merged_training_02`, `merged_training_24`, `train_1000` | 1 591 lignes | JSON/rôles valides ; audit Jaccard lexical | Aucun ID/métadonnée ; très forte similarité de réponses dans `merged_training_24` ; échantillon seulement |

## Sources mises en quarantaine ou à revoir

- Les dix fichiers `advanced_*_1000.jsonl` : seulement 20 réponses exactes distinctes par fichier de 1 000 lignes (2 %).
- `mobile_money_security_series_001_010.jsonl` : 10 réponses exactes distinctes sur 100 exemples (10 %).
- `deep_dark_web_navigation_series_011_020.jsonl` : 10 réponses exactes distinctes sur 100 exemples (10 %).
- Les séries `hacking_*`, `new_cybersecurity_domains`, `attacker_tools`, `android_windows` et administration distante : échantillons fortement templatisés signalés ; revue sémantique requise.
- Les fichiers historiques dupliqués et les sources de branches non fusionnées ne doivent pas être comptés plusieurs fois.
- L'échantillon de `merged_training_24.jsonl` du 2026-11-17 : 97 784 paires de réponses sur 124 750 ont un Jaccard lexical ≥ 0,80 ; signal de forte répétition de canevas, à examiner avant réutilisation.

## Dernier audit transversal connu

Rapport : [ALL_BRANCHES_CORPUS_AUDIT_2026-11-14.md](ALL_BRANCHES_CORPUS_AUDIT_2026-11-14.md)

- 16 commits de branches inspectés.
- 186 occurrences de fichiers JSONL, correspondant à 75 contenus de fichiers distincts.
- 66 969 occurrences de lignes non vides et structurellement valides.
- 35 327 conversations uniques par empreinte exacte, dont 35 321 hors évaluation.
- 31 642 occurrences excédentaires de conversations/prompts exacts dupliqués.
- 41 622 occurrences excédentaires de réponses exactes répétées.
- 96 occurrences d'évaluation correspondant à 6 conversations uniques ; elles restent exclues du train.
- Les quasi-doublons sémantiques, l'exactitude technique, les licences et la qualité pédagogique ne sont pas validés par cet audit structurel.

## Audit ponctuel du corpus principal — 2026-11-17

Rapport : [MAIN_CORPUS_SIMILARITY_2026-11-17.md](audits/MAIN_CORPUS_SIMILARITY_2026-11-17.md)

- Quatre fichiers lus intégralement : 1 591 lignes JSONL, toutes analysables.
- Aucun défaut d'alternance des rôles dans l'échantillon.
- Aucun identifiant `id` ni champ `metadata` dans les 1 591 lignes.
- Aucun chevauchement exact de prompt, réponse ou conversation entre ces quatre fichiers.
- `train_1000.jsonl` contient 191 lignes non vides dans l'état observé, et non 1 000.
- Dans `merged_training_24.jsonl`, 97 784/124 750 paires de réponses (78,39 %) ont un Jaccard lexical ≥ 0,80.
- Le contrôle existant `training/check_dataset_quality.py` vérifie les répétitions exactes mais pas la similarité lexicale/sémantique ni la concentration thématique.
- Ce contrôle ponctuel ne remplace pas un audit complet des 24 shards, des branches, des secrets, des licences ou une revue experte.

## Audit des dix séries hacking — 2026-11-18

Rapport : [HACKING_SERIES_NEAR_DUPLICATE_AUDIT_2026-11-18.md](audits/HACKING_SERIES_NEAR_DUPLICATE_AUDIT_2026-11-18.md)

- 20 shards lus sur `main`, 10 000 lignes JSON analysables.
- 10 000 lignes sans identifiant stable ; les métadonnées de lot prévues par le plan sont absentes.
- Chaque shard de 500 lignes possède 500 prompts et 500 réponses exactement distincts après normalisation.
- 1 153 015 paires de réponses sur 2 495 000 comparées à l'intérieur des shards atteignent un Jaccard lexical de 0,80 ou plus (46,21 %).
- Les comparaisons inter-shards, inter-séries et contre les autres corpus n'ont pas été réalisées dans cette passe.
- Un outil de mesure reproductible et ses tests sont ajoutés dans la PR #46 ; 6 tests unitaires ont réussi localement. Aucun workflow CI n'a été déclenché ; l'outil ne remplace ni la revue experte ni une comparaison sémantique inter-fichiers.

## Prochaine priorité

Le prochain lot candidat doit privilégier la sécurité Mobile Money : architectures USSD/SMS/STK, applications Android, API d'agrégateurs, webhooks/callbacks, idempotence, contrôle d'accès objet, SIM swap, KYC, agents et marchands, QR, rapprochement, interconnexion opérateurs/banques, disponibilité, clés, journalisation et réponse aux incidents.

Les nouveaux exemples doivent partir de cas métier et d'éléments de preuve synthétiques indépendants, pas de simples variations d'outils, de secteurs ou de formulations autour d'une même réponse. Chaque exemple doit apporter un problème, des indices, des hypothèses, une réponse technique spécifique, une validation et des critères de réussite.

Aucun lot ne doit être généré pour atteindre artificiellement le quota. Si 1 000 scénarios distincts et de qualité suffisante ne peuvent pas être établis et contrôlés, le compteur reste inchangé et le rapport doit expliquer le blocage.

## Règles de comptabilisation

1. Attribuer un identifiant de lot stable et des identifiants d'exemples uniques.
2. Contrôler chaque ligne JSONL, les champs et l'alternance des rôles.
3. Détecter les doublons exacts de fichiers, conversations, prompts et réponses.
4. Rechercher les quasi-doublons et évaluer la diversité sémantique ; les comparaisons bornées doivent être signalées comme non exhaustives.
5. Contrôler les secrets, données personnelles, contenus dangereux, exactitude technique et provenance/licence.
6. Garder les exemples d'évaluation séparés du train.
7. Conserver les sources originales ; proposer les nouveaux lots dans une branche et une pull request en brouillon.
8. N'incrémenter le compteur qu'après tous les contrôles et une décision explicite de validation. Ne jamais fusionner automatiquement une pull request.


## Inventaire des branches candidates — 2026-11-24

Rapport : [CORPUS_CANDIDATE_INVENTORY_2026-11-24.md](audits/CORPUS_CANDIDATE_INVENTORY_2026-11-24.md)

- L'examen des branches candidates et des PR #10 à #21 confirme qu'aucun lot Mobile Money de 1 000 exemples n'est actuellement validable.
- Sources Mobile Money des PR #11–13 : 132 lignes JSONL, 132 IDs et prompts distincts, mais 42 réponses distinctes seulement ; 90 occurrences de réponses répétées en excès et 450 paires de réponses avec Jaccard trigrammes ≥ 0,80 dans la série de 100 lignes. Les 132 lignes n'ont pas de provenance synthétique structurée conforme au validateur.
- Le dossier `training/data/merged_clean` de la branche `data/cybersecurity-corpus-deduplicated-13954` contient 254 lignes dans les cinq fichiers inspectés ; le sous-ensemble Mobile Money dédupliqué représente 42 lignes, pas un lot de 1 000.
- Les dix fichiers `advanced_*_1000.jsonl` totalisent 10 000 lignes JSON valides. Chaque fichier a 1 000 IDs et prompts distincts, mais seulement 20 réponses normalisées distinctes ; les 19 900 paires d'un échantillon de 200 réponses par fichier dépassent toutes le seuil Jaccard de 0,80. Les champs difficulty, task, scenario, provenance et tags manquent dans chaque ligne ; la valeur authorization_scope ne correspond pas au schéma strict.
- `new_cybersecurity_domains_practical_001_1000.jsonl` contient 1 000 lignes JSON valides, IDs/prompts/réponses exactement distincts, réparties en 50 sujets × 20 exercices. Les champs difficulty, task, scenario, provenance et tags manquent dans les 1 000 lignes ; authorization_scope est incompatible. Dans le premier groupe de 20 exercices, les 190 paires de réponses ont un Jaccard ≥ 0,80. Les 1 000 exemples sont aussi présents à l'identique dans le fichier consolidé PR #18–19 ; ne pas les compter deux fois.
- Le fichier consolidé PR #15–17 contient 1 500 lignes JSON valides et IDs/prompts/réponses distincts, mais provenance manque dans les 1 500 lignes ; difficulty, task, scenario et tags manquent dans 500 lignes et authorization_scope est incompatible.
- Le fichier consolidé PR #18–19 contient 2 000 lignes JSON valides et IDs/prompts/réponses distincts, mais difficulty, task, scenario, provenance et tags manquent dans les 2 000 lignes ; il recopie les 1 000 lignes du candidat PR #19.
- Le fichier `cybersecurity_verified_001_core.jsonl` contient 254 lignes, mais provenance manque dans les 254, authorization_scope ne correspond pas au schéma dans 200, et 12 lignes n'ont pas scenario/tags ; il reste inférieur à 1 000.
- Sur les 13 artefacts volumineux analysés (10 fichiers avancés, le lot nouveaux domaines et deux consolidations), 14 500 occurrences de lignes correspondent à 13 500 prompts normalisés distincts et 3 700 réponses normalisées distinctes ; 1 000 occurrences de prompts et 10 800 occurrences de réponses sont répétées entre artefacts. Ces volumes ne sont pas additifs.
- Le scan de motifs courants n'a détecté aucun e-mail, Bearer token, jeton GitHub, clé AWS, clé privée ou secret de paiement dans les 14 500 lignes analysées. Ce contrôle ne constitue pas une revue exhaustive des données personnelles.
- Le manifeste de `main` reste incohérent : il inventorie 23 shards merged_training alors que l'arbre contient 24. La correction à 24 shards est présente dans la PR #48, toujours ouverte en brouillon et non fusionnée.
- Les deux exécutions Actions les plus récentes (#45356181305 et #45356166225) sont en échec ; l'API ne fournit aucune étape exploitable. Aucune validation CI verte n'est confirmée.

Décision : aucun lot accepté, aucun exemple crédité. Prochain lot accepté : LOT-0001. Ne pas compter les copies consolidées comme de nouvelles données.


## Exécution automatisée — 2026-11-25

Rapport : [CORPUS_AUTOMATION_2026-11-25.md](audits/CORPUS_AUTOMATION_2026-11-25.md)

- Le plan canonique `training/data/CYBERSECURITY_CORPUS_PLAN.md` n'existe pas sur `main`. Le roadmap disponible couvre dix séries de 1 000 exercices, mais pas toute la répartition des 700 lots.
- Le registre `main` est daté du 18 novembre et reste à 0/700 ; la mise à jour du 24 novembre est seulement proposée dans la PR #50.
- L'arbre `main` contient 24 shards `merged_training`, tandis que le manifeste sur `main` en inventorie 23 avec des tailles incohérentes. La correction est proposée dans la PR #48 et n'est pas fusionnée.
- Les sources Mobile Money PR #11–13 restent à 132 lignes et 42 réponses distinctes ; elles ne constituent pas un lot de 1 000. La PR #38 est un laboratoire synthétique et un flux de revue humaine, pas un lot validé.
- Les runs Actions #45565889382 (entraînement planifié) et #45565909247 (récupération automatique) ont échoué le 25 novembre vers 07:09 UTC. Les jobs retournent une liste d'étapes vide et les logs sont indisponibles (`BlobNotFound`) ; la cause exacte n'est pas établie.
- Le workflow de validation sur `main` n'a pas de déclencheur `pull_request`. La PR #48 propose ce déclencheur, mais elle n'est pas fusionnée ; ses filtres proposés excluent toutefois les fichiers Markdown du registre et des rapports de la PR #50.
- Aucun JSONL n'a été généré ou modifié ; aucun entraînement n'a été lancé ; aucune CI verte n'est confirmée.

Décision : aucun lot accepté. Compteur inchangé à **0/700 lots** et **0/700 000 exemples**. Prochain lot : **LOT-0001**.


## Exécution automatisée — 2026-11-26

Rapport : [CORPUS_PLAN_RECONCILIATION_2026-11-26.md](audits/CORPUS_PLAN_RECONCILIATION_2026-11-26.md)

- Un plan canonique est proposé dans `training/data/CYBERSECURITY_CORPUS_PLAN.md`, accompagné de l'allocation machine-lisible `training/data/corpus_700k_allocation.json`.
- Le plan répartit exactement 700 lots en 15 domaines contigus. Les six premiers domaines Mobile Money représentent 290 lots / 290 000 exemples (41,4 %). Le contrôle arithmétique a confirmé 700 lots, 700 000 exemples et aucune rupture/chevauchement des plages.
- Précision sur l'historique : le plan canonique n'existait pas sur `main`, mais un fichier du même nom existe sur la branche de la PR #11 ; ce fichier décrit un pilote de 12 exemples et une répartition indicative, pas l'allocation prioritaire détaillée proposée ici.
- Le pilote Mobile Money de la branche PR #11 contient 12 scénarios candidats ; il n'est pas un lot de 1 000. L'inventaire conservé pour les PR #11–13 indique 132 lignes et 42 réponses normalisées distinctes. Cette exécution n'a pas relancé l'audit sémantique complet de ces lignes.
- Le manifeste de `main` reste incohérent avec l'arbre de 24 shards `merged_training`. La correction et le validateur strict sont proposés dans la PR #48, non fusionnée.
- Le workflow de validation sur `main` déclenche sur `push` et `workflow_dispatch`, pas sur `pull_request`. La modification proposée dans la PR #48 n'est pas active sur `main`.
- Aucun exemple nouveau généré ou rejeté ; aucun JSONL source modifié ; aucun entraînement lancé ; aucune CI verte revendiquée.
- Compteur inchangé à **0/700 lots** et **0/700 000 exemples**. Prochain lot : **LOT-0001**.



## Exécution automatisée — 2026-11-27

Rapport : [CORPUS_EXECUTION_2026-11-27.md](audits/CORPUS_EXECUTION_2026-11-27.md)

- Le plan canonique et l'allocation 700k sont présents sur la branche de la PR #51, pas encore sur `main`.
- Allocation JSON reparsée : 15 domaines, 700 lots, 700 000 exemples, plages contiguës sans chevauchement ; priorité Mobile Money de 290 lots / 290 000 exemples.
- L'arbre récursif non tronqué de `main` contient 24 fichiers `merged_training_01.jsonl` à `merged_training_24.jsonl`, alors que le manifeste sur `main` ne liste que 23 shards et omet le fichier 24. Le manifeste annonce 11 377 exemples, mais son inventaire par shard ne correspond pas à l'arbre.
- Le validateur proposé dans la PR #48 accepte encore `split=train` pour un candidat et ne contraint pas `difficulty` aux quatre valeurs du plan. Ces écarts doivent être corrigés et testés avant d'utiliser le validateur comme porte d'acceptation.
- PR #48, #50 et #51 vérifiées ouvertes, en brouillon et fusionnables à la date de cette exécution ; aucune fusion effectuée.
- Aucun audit complet des 24 JSONL ni des quasi-doublons inter-branches relancé ; tests unitaires du validateur non exécutés ; aucune CI verte revendiquée.
- Aucun exemple généré ou rejeté après génération ; aucun JSONL source modifié ; aucun entraînement lancé.

Décision : aucun lot accepté. Compteur inchangé à **0/700 lots** et **0/700 000 exemples**. Prochain lot : **LOT-0001**.
