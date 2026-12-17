# LOT-0001 — inventaire vérifié des candidats au 2026-12-10

## Résumé exécutif

Cette passe confirme l'existence de **90 enregistrements candidats** dans cinq PR/branches distinctes. Les 90 lignes ont été récupérées depuis GitHub, parsées individuellement comme JSON et comparées pour les collisions exactes d'identifiants, de prompts, de réponses et de conversations.

**Décision : aucun lot accepté.** Il manque 910 exemples pour atteindre 1 000, et les contrôles sémantiques, techniques, de confidentialité et de sécurité ne sont pas achevés. Le compteur officiel demeure à 0/700 lots et 0/700 000 exemples.

## Références effectivement lues

| PR | Branche source | Fichier | Lignes | SHA blob |
|---|---|---|---:|---|
| #59 | corpus/lot-0001-seed-2026-12-01 | training/data/candidates/LOT-0001/mobile_money_seed_2026-12-01.jsonl | 24 | f995e9070113fbf7293acff98bf648e228abfcb0 |
| #61 | corpus/lot-0001-extension-2026-12-02 | training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-02.jsonl | 30 | de07b9e2decd5d0329dc39faa15420864185ee9b |
| #63 | corpus/lot-0001-extension-2026-12-03 | training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-03.jsonl | 12 | a5201d2f40fc10745e4fbc4bdd77416e82c876a3 |
| #65 | corpus/lot-0001-extension-2026-12-04 | training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-04.jsonl | 12 | 56195ba2b139bb6ce0505208df4e7845f503002d |
| #67 | corpus/lot-0001-extension-2026-12-05 | training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-05.jsonl | 12 | 4159996fab67f53a2e495d2fef81b8d8cec0e51e |

Les PR #59, #61, #63, #65 et #67 sont ouvertes en brouillon au moment de cette inspection. Les fichiers ont été lus à partir des branches exactes indiquées, et non déduits de leur nom.

## Contrôles exécutés dans cette passe

| Contrôle | Résultat |
|---|---:|
| Lignes JSONL lues | 90 |
| Erreurs de parsing JSON | 0 |
| Identifiants uniques | 90/90 |
| Prompts exacts uniques après extraction/trim | 90/90 |
| Réponses exactes uniques après extraction/trim | 90/90 |
| Conversations exactes uniques | 90/90 |
| Collisions d'identifiants entre les cinq fichiers | 0 |
| Champs présents et cohérents avec le schéma proposé | 11 clés observées |

Les identifiants vont de `CMCS-LOT0001-CAND-0001` à `CMCS-LOT0001-CAND-0090`. Les domaines déclarés couvrent 54 catégories distinctes.

Schéma observé : `id`, `domain`, `difficulty`, `task`, `authorization_scope`, `source_type`, `split`, `scenario`, `provenance`, `tags`, `messages`.

## Limites importantes

Cette passe n'a pas exécuté :
- la comparaison Jaccard ou embeddings des quasi-doublons ;
- la comparaison avec l'intégralité des corpus historiques de toutes les branches et tous les shards ;
- le scanner DLP/secrets ;
- la vérification de licence/provenance externe (les lignes se déclarent synthétiques, ce qui ne constitue pas à lui seul une preuve de qualité) ;
- la revue de justesse technique, de sécurité et de pédagogie par expert ;
- les tests du validateur strict du projet et les contrôles CI.

Les résultats d'unicité exacte ne prouvent donc pas la diversité sémantique ni la qualité du contenu.

## Réconciliation documentaire

Le registre canonique sur `main`, `training/VALIDATED_BATCH_REGISTER.md`, indique :
- lots acceptés : 0/700 ;
- exemples crédités : 0/700 000 ;
- prochain lot accepté : LOT-0001.

Le plan canonique et l'allocation 700k ont été retrouvés sur la branche `plan/cybersecurity-corpus-700k-2026-11-26`, et non à ces chemins sur `main`. Le plan indique que 290 lots sont réservés aux six volets Mobile Money prioritaires. Son statut est proposé ; il ne certifie aucun candidat.

## Décision et suite

- Conserver les 90 lignes comme **candidats non validés**.
- Ne pas les verser dans le train et ne pas incrémenter le registre.
- Produire 910 scénarios réellement indépendants seulement après conception par cas métier et preuves synthétiques, sans grille de paraphrases.
- Avant acceptation, exécuter le validateur strict, la déduplication inter-corpus, le contrôle DLP, la revue de sécurité et la revue technique indépendante.
- Aucune fusion automatique ; aucune modification de `main` dans cette passe.
