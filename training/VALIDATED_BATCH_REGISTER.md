# Registre cumulatif des lots cybersécurité validés

Dernière mise à jour : 2026-11-14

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

## Sources mises en quarantaine ou à revoir

- Les dix fichiers `advanced_*_1000.jsonl` : seulement 20 réponses exactes distinctes par fichier de 1 000 lignes (2 %).
- `mobile_money_security_series_001_010.jsonl` : 10 réponses exactes distinctes sur 100 exemples (10 %).
- `deep_dark_web_navigation_series_011_020.jsonl` : 10 réponses exactes distinctes sur 100 exemples (10 %).
- Les séries `hacking_*`, `new_cybersecurity_domains`, `attacker_tools`, `android_windows` et administration distante : échantillons fortement templatisés signalés ; revue sémantique requise.
- Les fichiers historiques dupliqués et les sources de branches non fusionnées ne doivent pas être comptés plusieurs fois.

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

## Prochaine priorité

Le prochain lot candidat doit privilégier la sécurité Mobile Money : architectures USSD/SMS/STK, applications Android, API d'agrégateurs, webhooks/callbacks, idempotence, contrôle d'accès objet, SIM swap, KYC, agents et marchands, QR, rapprochement, interconnexion opérateurs/banques, disponibilité, clés, journalisation et réponse aux incidents.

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
