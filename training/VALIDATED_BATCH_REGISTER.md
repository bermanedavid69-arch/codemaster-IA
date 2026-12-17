# Registre cumulatif des lots cybersécurité validés

Dernière mise à jour : 2026-11-18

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


## Journal des exécutions

### 2026-11-15 — pré-contrôle du LOT-0001 (Mobile Money)

- Décision : **aucun lot créé ou comptabilisé**.
- Nouveaux candidats produits pendant cette exécution : **0**.
- Nouveaux exemples validés : **0** ; nouveaux exemples rejetés : **0** (aucun nouveau lot n'a été artificiellement généré).
- Source candidate auditée : branche `data/mobile-money-security-series-001-010`, fichier `mobile_money_security_series_001_010.jsonl` (PR #13, toujours ouverte en brouillon).
- Contrôle reproductible du fichier : 100 lignes JSONL analysables ; 100 identifiants uniques ; 100 prompts exacts uniques ; seulement 10 réponses exactes distinctes ; 90 occurrences excédentaires de réponses répétées.
- Conclusion : cette source de 100 exemples est mise en quarantaine pour diversité insuffisante. Les PR #11 et #12 Mobile Money sont également encore ouvertes en brouillon et ne constituent pas des lots acceptés.
- Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Prochain identifiant : **LOT-0001**.
- Aucun entraînement ni fusion de PR effectué.

Rapport détaillé : [LOT-0001_PRECHECK_2026-11-15.md](audits/LOT-0001_PRECHECK_2026-11-15.md).
