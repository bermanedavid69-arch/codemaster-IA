# Audit structurel ciblé — LOT-0001 — 2026-12-21

## Périmètre

- Branche examinée : `corpus/lot-0001-extension-2026-12-20`
- Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-20.jsonl`
- Blob SHA : `b5ed6e511a24b0d326fcc35372550d0a6a56ccec`
- Lignes examinées : 6

## Résultats

- JSON analysable : 6/6
- Champs canoniques et types contrôlés : 6/6
- Identifiants uniques : 6/6
- Prompts exacts distincts dans ce fichier : 6/6
- Réponses exactes distinctes dans ce fichier : 6/6
- Indicateurs limités de secrets : 0
- Décision : **STRUCTURAL_PASS_ONLY**

## Contrôles par ligne

| Ligne | ID | Résultat structurel |
|---:|---|---|
| 1 | `CMCS-LOT0001-CAND-0123` | PASS |
| 2 | `CMCS-LOT0001-CAND-0124` | PASS |
| 3 | `CMCS-LOT0001-CAND-0125` | PASS |
| 4 | `CMCS-LOT0001-CAND-0126` | PASS |
| 5 | `CMCS-LOT0001-CAND-0127` | PASS |
| 6 | `CMCS-LOT0001-CAND-0128` | PASS |

## Limites obligatoires

- Comparaison limitée au fichier candidat du 2026-12-20; aucune déduplication inter-branches ni contre tous les corpus historiques.
- Aucun embedding ou contrôle sémantique exhaustif exécuté.
- Les motifs de secrets ne couvrent qu'un sous-ensemble de formats; absence de signal ne certifie pas l'absence de données sensibles.
- Aucune revue experte indépendante, vérification de provenance externe ou CI GitHub exécutée.
- Six candidats ne constituent pas un lot de 1 000 exemples.

**Conclusion :** ce contrôle ne valide aucun exemple pour le compteur officiel. Le registre reste à 0/700 lots et 0/700 000 exemples. Les six lignes demeurent des `train_candidate` en attente de comparaison globale, revue technique et validation humaine.
