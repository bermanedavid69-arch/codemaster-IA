# Registre cumulatif des lots cybersécurité validés

Dernière mise à jour : 2026-12-02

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


## Semences candidates LOT-0001 — 2026-12-01

- Fichier : `training/data/candidates/LOT-0001/mobile_money_seed_2026-12-01.jsonl`.
- 24 exemples originaux synthétiques; contrôles structurels en mémoire réussis.
- Références comparées : 529 conversations issues de 10 contenus JSONL distincts (PR #11–13, PR #38 et fichiers ciblés de `main`). Aucun doublon exact ni quasi-doublon lexical Jaccard ≥ 0,80 détecté dans ce périmètre.
- Revue experte et comparaison exhaustive avec tous les fichiers/branches encore requises. Ce jeu partiel n'est pas un lot accepté.
- Compteur inchangé : **0/700 lots ; 0/700 000 exemples**. LOT-0001 reste le prochain lot à accepter.


## Extension de candidats LOT-0001 — 2026-12-02

- Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-02.jsonl`.
- 30 nouveaux exemples originaux synthétiques, IDs `CMCS-LOT0001-CAND-0025` à `CMCS-LOT0001-CAND-0054`.
- Cumul de préparation : **54 candidats / 1 000** (24 initiaux + 30 nouveaux); 20 domaines, 12 tâches et 3 niveaux de difficulté sur l'ensemble des 54 candidats.
- Contrôles structurels sur les 54 : JSON, champs, rôles, longueurs, provenance, tags et IDs conformes; aucun doublon exact; aucune paire Jaccard trigrammes ≥ 0,80 en interne.
- Les 30 nouveaux candidats ont été comparés à 33 141 enregistrements de référence accessibles (main, PR #11–13/#38 et PR #20/#21) : aucun doublon exact ou quasi-doublon lexical ≥ 0,80.
- Les 24 candidats initiaux ont également été comparés à 32 989 références main + PR #20/#21, en complément de l'audit antérieur de 529 références ciblées.
- Rapport : [LOT_0001_EXTENSION_AUDIT_2026-12-02.md](audits/LOT_0001_EXTENSION_AUDIT_2026-12-02.md).
- Limites : trois grands corpus généralistes et certaines branches/PR restent hors périmètre; pas d'embeddings, de revue experte indépendante ni de CI sur cette branche. Les candidats restent en attente de revue humaine.
- Compteur inchangé : **0/700 lots ; 0/700 000 exemples**. LOT-0001 reste le prochain lot à accepter.


## Extension candidate LOT-0001 — 2026-12-03

- Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-03.jsonl`.
- 12 nouveaux candidats (IDs 0055–0066); 66 candidats cumulés avec les extensions des 1er et 2 décembre.
- Contrôles structurels, rôles, identifiants, doublons exacts et similarité lexicale interne réalisés contre les 54 candidats précédents; 12/12 conformes, aucun doublon exact ni quasi-doublon lexical >= 0,80 détecté.
- Comparaison globale du dépôt et revue experte toujours requises. Aucun exemple crédité; tous restent en attente de revue.
- Rapport : `training/audits/LOT_0001_EXTENSION_AUDIT_2026-12-03.md`.


## Extension candidate LOT-0001 — 2026-12-04

- Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-04.jsonl`.
- 12 nouveaux candidats, IDs `CMCS-LOT0001-CAND-0067` à `CMCS-LOT0001-CAND-0078`.
- Thèmes : rapprochement FX, preuves de contestation, ordre des événements, localisation USSD, dépendances télécom, attestation Android, caisse agent, contrats API, quorum HSM, saturation des files, PKI et secrets Kubernetes.
- Contrôles de génération : JSONL, champs requis, rôles, identifiants et comparaison lexicale interne des prompts réussis.
- Comparaison avec les candidats précédents et corpus complet, revue experte, scanner spécialisé et CI restent à effectuer.
- Compteur inchangé : **0/700 lots ; 0/700 000 exemples**. Les candidats restent en attente de revue.
- Rapport : `training/audits/LOT_0001_EXTENSION_AUDIT_2026-12-04.md`.


## Extension candidate LOT-0001 — 2026-12-05

- Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-05.jsonl`.
- 12 nouveaux candidats, IDs `CMCS-LOT0001-CAND-0079` à `CMCS-LOT0001-CAND-0090`; cumul préparatoire : **90/1 000**.
- Contrôles en mémoire : JSON, schéma, rôles, longueurs, identifiants et comparaison lexicale Jaccard trigrammes >= 0,80 contre les 78 candidats des quatre fichiers datés du 1er au 4 décembre.
- Aucun doublon exact ou quasi-doublon lexical détecté dans ce périmètre.
- Comparaison dépôt complet, revue sémantique, scanner DLP spécialisé, revue humaine et CI restent à effectuer. Les 12 exemples restent en attente de revue.
- Compteur officiel inchangé : **0/700 lots ; 0/700 000 exemples**.
- Rapport : `training/audits/LOT_0001_EXTENSION_AUDIT_2026-12-05.md`.
