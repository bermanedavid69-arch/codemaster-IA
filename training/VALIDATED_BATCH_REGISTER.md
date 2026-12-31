# Registre cumulatif des lots cybersécurité validés

Dernière mise à jour : 2026-11-29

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
| PR #11–13 — sources Mobile Money | 132 | 132 JSONL valides, 132 IDs et prompts distincts | Seulement 42 réponses distinctes ; 450 paires de réponses ont un Jaccard ≥ 0,80 ; PR non fusionnées |
| Corpus transversal de branches (audit du 2026-11-14) | 35 321 conversations exactes distinctes hors évaluation | Audit structurel et déduplication exacte | Les conversations distinctes ne sont pas automatiquement exactes, sûres, pédagogiques ou sémantiquement indépendantes |
| Échantillon main du 2026-11-17 : `merged_training_01`, `merged_training_02`, `merged_training_24`, `train_1000` | 1 591 lignes | JSON/rôles valides ; audit Jaccard lexical | Aucun ID/métadonnée ; très forte similarité de réponses dans `merged_training_24` ; échantillon seulement |

## Sources mises en quarantaine ou à revoir

- Les dix fichiers `advanced_*_1000.jsonl` : seulement 20 réponses exactes distinctes par fichier de 1 000 lignes (2 %).
- `mobile_money_security_series_001_010.jsonl` : 10 réponses exactes distinctes sur 100 exemples (10 %). Les sources Mobile Money des PR #11–13 totalisent 132 exemples et 42 réponses exactes distinctes ; elles ne forment pas un lot validé.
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

## Audit d'intégrité du dépôt — 2026-11-19

Rapport : [CORPUS_INTEGRITY_2026-11-19.md](audits/CORPUS_INTEGRITY_2026-11-19.md)

- L'arbre main contient 63 chemins JSONL et 43 contenus distincts par SHA de blob ; 20 groupes de deux chemins sont des copies exactes entre les séries `cybersecurity_hacking_series_01..10` et `merged_training_05..24`.
- Le builder du corpus pilote lit explicitement `merged_training_01..24`, pas les chemins `cybersecurity_hacking_series_*` ; les copies n'entraînent donc pas un double comptage dans cette liste de sources actuelle, mais elles présentent un risque pour un futur import récursif.
- Les 24 shards merged_training contiennent 11 377 lignes JSON valides avec structure user/assistant correcte ; les 11 377 lignes sont dépourvues de `id`, `metadata`, `domain` et `difficulty`.
- Le manifeste annonce 11 377 exemples mais son inventaire décrit 23 shards et des tailles qui ne correspondent pas à l'arbre actuel (24 shards : 450, 450, 450, 27, puis 20 × 500).
- Les PR Mobile Money #11–13 totalisent 132 lignes valides, 132 IDs et prompts distincts, mais seulement 42 réponses distinctes ; 450 paires de réponses atteignent Jaccard ≥ 0,80.
- La PR #46 a été fusionnée dans main le 2026-11-18 ; les rapports antérieurs la décrivant comme ouverte sont obsolètes.

## Prochaine priorité

Le prochain lot candidat doit privilégier la sécurité Mobile Money : architectures USSD/SMS/STK, applications Android, API d'agrégateurs, webhooks/callbacks, idempotence, contrôle d'accès objet, SIM swap, KYC, agents et marchands, QR, rapprochement, interconnexion opérateurs/banques, disponibilité, clés, journalisation et réponse aux incidents.

Les nouveaux exemples doivent partir de cas métier et d'éléments de preuve synthétiques indépendants, pas de simples variations d'outils, de secteurs ou de formulations autour d'une même réponse. Chaque exemple doit apporter un problème, des indices, des hypothèses, une réponse technique spécifique, une validation et des critères de réussite.

Aucun lot ne doit être généré pour atteindre artificiellement le quota. Si 1 000 scénarios distincts et de qualité suffisante ne peuvent pas être établis et contrôlés, le compteur reste inchangé et le rapport doit expliquer le blocage.

## Audit ciblé des candidats Mobile Money et du validateur — 2026-11-29

Rapport : [CORPUS_EXECUTION_2026-11-29.md](audits/CORPUS_EXECUTION_2026-11-29.md)

- Inventaire direct des candidats des PR #11, #12, #13, #24 et #38 : 252 enregistrements sur six fichiers.
- Les 252 conversations et prompts sont distincts après normalisation ; les réponses ne comptent que 162 formes distinctes, soit 90 répétitions exactes excédentaires.
- Sous-ensemble Mobile Money/Moov : 140 enregistrements, 140 prompts distincts, 50 réponses distinctes et 90 répétitions exactes excédentaires.
- Comparaison de toutes les paires par Jaccard sur trigrammes de mots, seuil 0,80 : 538 paires de réponses proches sur les 252 candidats ; 450 paires dans le sous-ensemble Mobile Money. Aucune paire de prompts n'a atteint le seuil.
- Les 100 lignes de la série Mobile Money PR #13 n'ont que 10 réponses distinctes ; les 90 autres répètent exactement une réponse déjà présente dans le même fichier.
- Les 252 lignes ont des conversations à deux messages avec les rôles user puis assistant. Cependant, aucune ne passe le schéma strict actuel : les exemples des PR #11–13 manquent au minimum l'objet `provenance`, les 8 candidats Moov de la PR #38 n'ont que `id/messages/metadata`, et les 100 exercices de la PR #24 utilisent également une structure `messages/metadata` sans les champs du lot cybersécurité.
- La PR #52 a été fusionnée le 2026-11-27 pour ajouter des conversations françaises généralistes ; elle n'est pas un lot cybersécurité. Les PR #51, #53 et #54 sont encore ouvertes en brouillon.
- Le validateur de la PR #48 a été renforcé pour inclure `scenario`, `provenance` et `tags` dans le texte soumis aux détecteurs de secrets et de revue sécurité. Deux tests ont été ajoutés ; le fichier de tests contient désormais 13 méthodes de test.
- Le workflow de validation déclenché sur le nouveau commit a échoué avant toute étape : run #46244672090, job #141288993142, étapes vides et URL de journaux absente. Une relance a été demandée ; aucun résultat vert n'est confirmé.

Le contrôle Jaccard est lexical et ne constitue pas une revue sémantique. Les sources non fusionnées ont été auditées séparément et ne doivent pas être intégrées automatiquement. Aucune revue experte exhaustive, validation de licence, analyse complète de données personnelles ou exécution locale du jeu de tests n'a été effectuée pendant cette passe.

Aucun exemple nouveau n'a été crédité. Compteur inchangé : **0/700 lots**, **0/700 000 exemples** ; prochain lot : **LOT-0001**.

## Règles de comptabilisation

1. Attribuer un identifiant de lot stable et des identifiants d'exemples uniques.
2. Contrôler chaque ligne JSONL, les champs et l'alternance des rôles.
3. Détecter les doublons exacts de fichiers, conversations, prompts et réponses.
4. Rechercher les quasi-doublons et évaluer la diversité sémantique ; les comparaisons bornées doivent être signalées comme non exhaustives.
5. Contrôler les secrets, données personnelles, contenus dangereux, exactitude technique et provenance/licence.
6. Garder les exemples d'évaluation séparés du train.
7. Conserver les sources originales ; proposer les nouveaux lots dans une branche et une pull request en brouillon.
8. N'incrémenter le compteur qu'après tous les contrôles et une décision explicite de validation. Ne jamais fusionner automatiquement une pull request.

## Réconciliation du manifeste et des copies exactes — 2026-11-20

Rapport : [CORPUS_MANIFEST_RECONCILIATION_2026-11-20.md](audits/CORPUS_MANIFEST_RECONCILIATION_2026-11-20.md)

- Le manifeste a été corrigé dans la PR #48 : les 24 shards `merged_training` sont maintenant listés avec leurs tailles observées (450, 450, 450, 27 puis 20 × 500), totalisant 11 377 lignes.
- Les dix séries `cybersecurity_hacking_series_01..10` sont documentées comme copies exactes des shards `merged_training_05..24`; elles ne doivent pas être additionnées une seconde fois.
- Le constructeur du pilote utilise une liste explicite `merged_training_01..24` et ne charge pas ces chemins de copies dans sa configuration actuelle.
- Le manifeste marque désormais le corpus historique comme candidat non certifié pour l'objectif des 700 000 exemples.
- Le JSON du manifeste a été reparsé avec succès après modification ; aucun contrôle CI GitHub n'a été lancé.

Cette correction de traçabilité n'ajoute aucun exemple et ne change pas le compteur officiel.


## Contrôle du validateur strict et de la CI PR — 2026-11-21

Rapport : [CORPUS_VALIDATION_GATE_2026-11-21.md](audits/CORPUS_VALIDATION_GATE_2026-11-21.md)

- La PR #48 est toujours ouverte en brouillon et non fusionnée ; le manifeste corrigé est présent sur sa branche, pas encore sur main.
- Ajout de training/validate_corpus_batch.py : validation stricte des métadonnées, provenance synthétique, identifiants stables, structure des conversations, doublons exacts et quasi-doublons lexicaux entre candidats et références.
- Ajout de huit tests unitaires couvrant lot valide, métadonnées absentes, IDs dupliqués, doublon exact inter-fichiers, quasi-doublon inter-fichiers, référence invalide, motif de secret et séquence de rôles incorrecte.
- Les huit tests ont réussi localement ; un test de fumée CLI a aussi réussi avec un enregistrement synthétique et neuf contrôles à true.
- Le workflow validate-training.yml a été étendu à pull_request. Le workflow GitHub Actions #205 a toutefois échoué deux fois ; l'API n'a pas fourni les étapes et les logs sont indisponibles (BlobNotFound), donc la cause exacte n'est pas établie.
- Aucun candidat Mobile Money de 1 000 exemples n'a été créé ni accepté pendant cette exécution.
- Compteur inchangé : **0/700 lots**, **0/700 000 exemples** ; prochain lot accepté : LOT-0001.

Limites : SimHash/LSH puis Jaccard sur trigrammes est un filtre lexical approximatif, pas un détecteur sémantique garanti. La validation ne prouve pas l'exactitude technique, la qualité pédagogique, les licences, ni l'absence exhaustive de données personnelles. Toutes les sources de référence pertinentes doivent être passées explicitement au validateur. La revue humaine demeure obligatoire.


### Résultat CI final du 2026-11-21

- Run #205 : échec, y compris après une seconde tentative.
- Run #208 sur la tête finale de la branche : échec également.
- Pour les deux runs, l'API GitHub n'a retourné aucune étape et les journaux n'étaient pas disponibles (`BlobNotFound`). La cause racine reste inconnue ; ne pas considérer le CI comme réussi.

- Run #211, déclenché sur le commit `4b311a02c9cbfb11334c3760a1274fb0cb3be542`, a également échoué sans étapes ni logs récupérables (`BlobNotFound`). Les filtres du workflow ont ensuite été resserrés aux scripts Python, JSONL, manifeste et workflow afin que les rapports et le registre ne déclenchent pas à eux seuls la suite complète.


## Diagnostic CI et précontrôle — 2026-11-22

Rapport : [CORPUS_CI_RUNNER_DIAGNOSTIC_2026-11-22.md](audits/CORPUS_CI_RUNNER_DIAGNOSTIC_2026-11-22.md)

- La PR #48 reste ouverte en brouillon et non fusionnée.
- Le registre et le manifeste corrigé ont été relus sur la branche ; le manifeste de `main` reste inchangé tant que la PR n'est pas fusionnée.
- Le run GitHub Actions #214 a été relancé. La tentative 2 s'est terminée en échec après environ deux secondes, avec aucune étape déclarée, `runner_id=0` et `runner_name` vide. Les logs répondent `BlobNotFound`.
- Ces indices suggèrent que le job n'a pas été affecté à un runner, mais ne démontrent pas la cause racine. La CI reste non vérifiée.
- Aucun nouveau candidat Mobile Money de 1 000 exemples n'a été produit ; les sources #11–13 restent insuffisantes (132 lignes, 42 réponses exactes distinctes, 450 paires de réponses Jaccard ≥ 0,80 selon l'audit antérieur).
- Compteur inchangé : **0/700 lots**, **0/700 000 exemples** ; prochain lot accepté : **LOT-0001**.
- Aucun fichier JSONL source n'a été modifié, aucune fusion automatique et aucun entraînement.

La prochaine étape reste de reprendre la validation CI lorsque GitHub pourra affecter un runner, puis de préparer un lot Mobile Money uniquement à partir de scénarios indépendants et revus.

## Exécution du 2026-11-23 — diagnostic transversal des runners

Rapport : [CORPUS_AUTOMATION_RUN_2026-11-23.md](audits/CORPUS_AUTOMATION_RUN_2026-11-23.md)

- Le registre de la branche confirme toujours **0/700 lots** et **0/700 000 exemples** ; prochain lot accepté : **LOT-0001**.
- Le manifeste de la branche décrit 24 shards merged_training totalisant 11 377 lignes. La version sur main reste antérieure à la réconciliation tant que la PR #48 n'est pas fusionnée.
- Aucun nouveau lot Mobile Money n'a été produit : les 132 exemples des PR #11–13 restent insuffisants selon l'audit précédent (42 réponses exactes distinctes et 450 paires de réponses Jaccard ≥ 0,80). Ces métriques n'ont pas été recalculées dans cette passe.
- Les runs #214 (tentative 2), #190 et #208 échouent tous avant la première étape, avec runner_id=0, nom de runner vide et zéro étape. Les trois utilisent ubuntu-latest.
- Ce motif transversal indique un problème d'attribution/provisionnement des runners ou de disponibilité Actions avant l'exécution du code ; il ne prouve pas un défaut du validateur. Les paramètres de facturation, quotas et politiques Actions du compte ne sont pas accessibles via la connexion utilisée et doivent être vérifiés par le propriétaire du dépôt.
- Aucun candidat JSONL n'a été créé, aucun exemple validé ou rejeté après génération, aucune source modifiée, aucun entraînement et aucune fusion.
- La CI reste non vérifiée. Les huit tests locaux rapportés antérieurement ne sont pas réexécutés pendant cette passe.


## Exécution du 2026-11-28 — revue du plan, du nettoyage et du validateur

Rapport : [CORPUS_EXECUTION_2026-11-28.md](audits/CORPUS_EXECUTION_2026-11-28.md)

- Plan de la PR #51 relu : 700 lots, 1 000 exemples chacun, 15 domaines et 290 lots prioritaires Mobile Money ; le plan reste proposé et non intégré à `main`.
- L'arbre de `main` contient 24 shards `merged_training`, mais le manifeste n'en inventorie que 23. Le registre de `main` reste daté du 18 novembre.
- La PR #53 exclut les shards répétitifs 05–24 du générateur pilote et ajoute un filtre conservateur de quasi-doublons. Son diff ne modifie pas le manifeste malgré la description de la PR ; le README doit clarifier la différence entre l'audit historique au seuil 0,80 et le filtre code au seuil 0,92 sur des 5-grammes.
- La PR #54 porte sur des conversations françaises généralistes, pas sur le corpus cybersécurité. Les runs #46119307464 et #46119314148 échouent avant les étapes avec `runner_id=0`, nom de runner vide et aucune étape ; la cause racine n'est pas établie.
- Le validateur de la PR #48 a été durci dans cette branche : `split` doit être exactement `train_candidate`, et `difficulty` doit appartenir à l'énumération canonique. Trois tests ont été ajoutés ; ils ne sont pas exécutés faute de runner CI fonctionnel et sans exécution locale vérifiée.
- Aucun lot de 1 000 exemples n'a été généré ni accepté. Aucun JSONL source n'a été modifié. Aucun entraînement ni fusion automatique.

Compteur inchangé : **0/700 lots**, **0/700 000 exemples** ; prochain lot : **LOT-0001**.

Limites : le filtre lexical n'est pas une preuve de diversité sémantique ; les contrôles de secrets ne couvrent pas toutes les données personnelles ; exactitude, provenance, licences et qualité pédagogique nécessitent une revue indépendante.


## Exécution du 2026-11-30 — réconciliation du manifeste et revue des contrôles

Rapport : [CORPUS_EXECUTION_2026-11-30.md](audits/CORPUS_EXECUTION_2026-11-30.md)

- L'arbre Git récursif de `main` a été récupéré sans troncature : 24 fichiers `merged_training_01..24.jsonl` sont présents.
- Le manifeste de `main` n'en décrit que 23 : il indique 500 lignes pour les shards 01 à 22 puis 377 pour le shard 23, et omet le shard 24. Le total déclaré de 11 377 coïncide avec la somme erronée, mais la ventilation ne correspond pas à l'arbre.
- Le manifeste sur la branche de la PR #48 décrit les 24 shards avec les tailles observées 450, 450, 450, 27 puis 20 × 500, total 11 377 ; le JSON a été reparsé avec succès. La correction n'est toujours pas intégrée à `main`.
- Le plan et l'allocation 700k sont lisibles sur la branche PR #51, mais ne sont pas intégrés à `main`. Le registre de `main` reste daté du 18 novembre ; celui de la branche PR #48 est daté du 29 novembre.
- Les runs #46383744597 (watchdog/entraînement, job #141728820310) et #46383756645 (récupération, job #141728859583) sont en échec. L'API retourne des étapes vides ; la récupération des logs renvoie `404 BlobNotFound`. La cause racine et les détails du runner ne sont pas exposés par la connexion.
- Revue du validateur PR #48 : 13 méthodes de test présentes, mais non exécutées pendant cette passe. Les limites consignées comprennent le caractère lexical/approximatif de SimHash-LSH/Jaccard, l'absence de mesure de concentration par domaine/tâche/difficulté, le risque de faux positifs de la règle `replay ... otp` sur des explications défensives, et la dépendance à la liste explicite des références.
- Aucun nouveau candidat JSONL n'a été produit ou rejeté après génération ; aucune provenance n'a été inventée ; aucun entraînement ni aucune fusion automatique.
- Compteur inchangé : **0/700 lots**, **0/700 000 exemples** ; prochain lot : **LOT-0001**.

Limites : les 24 shards n'ont pas été téléchargés et comparés intégralement dans cette passe ; les mesures de similarité historiques ne sont pas recalculées. Aucun test local ou CI n'est déclaré réussi. La revue technique, sémantique, juridique et de confidentialité reste nécessaire.
