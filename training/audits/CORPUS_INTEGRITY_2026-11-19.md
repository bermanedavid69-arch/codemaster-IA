# Audit d'intégrité du corpus CodeMaster — 2026-11-19

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Référence auditée : `main` à `4be4e81ecb1f16478db11574b17149703faf7c4d`  
Périmètre : arbre Git complet, 63 fichiers JSONL, 24 shards `merged_training_01..24`, trois PR Mobile Money (#11, #12, #13).

## Décision

**Aucun LOT-0001 n'est proposé et aucun exemple n'est crédité.** Les sources Mobile Money disponibles dans les trois PR dédiées totalisent seulement 132 exemples, et leurs réponses présentent des répétitions exactes et lexicales. Le corpus principal comporte également des incohérences de manifeste et des copies exactes de fichiers qui doivent être documentées avant toute nouvelle ingestion.

Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Le prochain numéro accepté reste `LOT-0001`.

## 1. Intégrité des fichiers JSONL sur main

L'arbre Git de `main` contient **63 chemins JSONL mais seulement 43 contenus de fichiers distincts par SHA de blob**. Vingt groupes de deux chemins sont strictement identiques octet pour octet :

- `cybersecurity_hacking_series_01_1000_part1/part2.jsonl` sont des copies exactes de `merged_training_05/06.jsonl`.
- La même correspondance se poursuit pour les séries 02 à 10 et les shards `merged_training_07..24.jsonl`.

Il s'agit de 20 chemins redondants, pas de 20 lots indépendants. Le script `training/build_pilot_dataset.py` lit explicitement `merged_training_01..24.jsonl` et ne lit pas les chemins `cybersecurity_hacking_series_*` dans sa liste `BASE_FILES`. Les copies ne sont donc pas comptées deux fois par cette liste explicite actuelle ; elles constituent néanmoins un risque pour tout futur import récursif ou par glob.

## 2. Vérification complète des 24 shards merged_training

| Groupe | Fichiers | Lignes observées |
|---|---:|---:|
| Shards 01 à 03 | 3 | 450 chacun |
| Shard 04 | 1 | 27 |
| Shards 05 à 24 | 20 | 500 chacun |
| **Total** | **24** | **11 377** |

Contrôles sur les 11 377 lignes :
- JSON analysable : **11 377/11 377**.
- Structure des messages user/assistant, alternance, contenus non vides et bornes de conversation : **0 erreur**.
- Identifiant `id` absent : **11 377/11 377**.
- Objet `metadata` absent : **11 377/11 377**.
- Champs `domain` et `difficulty` absents : **11 377/11 377**.

La structure conversationnelle est valide, mais la provenance, l'identification stable et la catégorisation ne sont pas portées par les lignes sources.

## 3. Incohérence du manifeste

`training/data/corpus_manifest.json` annonce 11 377 exemples mais son inventaire `merged_training.shards` décrit 23 shards et des tailles qui ne correspondent pas à l'arbre actuel. L'arbre et le builder contiennent 24 shards : 01 à 04 ont respectivement 450, 450, 450 et 27 lignes ; 05 à 24 en ont 500 chacun. Le total observé est bien 11 377, mais le détail du manifeste est obsolète ou erroné et omet le shard 24.

Aucun fichier source n'a été corrigé dans cette passe ; la correction du manifeste doit être proposée séparément après confirmation de la provenance des shards.

## 4. Précontrôle des sources Mobile Money en PR

Les PR #11, #12 et #13 sont toujours ouvertes en brouillon et ne sont pas fusionnées dans `main`.

| PR | Source | Lignes | IDs distincts | Prompts distincts | Réponses distinctes |
|---|---|---:|---:|---:|---:|
| #11 | Pilote Mobile Money | 12 | 12 | 12 | 12 |
| #12 | Batch Mobile Money 2 | 20 | 20 | 20 | 20 |
| #13 | Série Mobile Money 001–010 | 100 | 100 | 100 | 10 |
| **Total** | | **132** | **132** | **132** | **42** |

Les 132 lignes sont des JSON analysables, les rôles sont valides, les identifiants sont distincts et aucun doublon exact de prompt n'a été détecté entre ces trois sources. En revanche, les 100 exemples de la PR #13 n'ont que 10 réponses distinctes : **90 occurrences de réponses répétées en excès** sur l'ensemble combiné.

Comparaison lexicale Jaccard sur les 132 exemples, après normalisation Unicode et tokenisation :
- 8 646 paires de prompts comparées ; **160** atteignent un score ≥ 0,80.
- 8 646 paires de réponses comparées ; **450** atteignent un score ≥ 0,80.
- Score maximal observé : 0,9167 pour les prompts et 1,0000 pour les réponses.

Ce filtre lexical signale des rapprochements à examiner ; il ne prouve pas à lui seul l'équivalence sémantique. Les 132 exemples ne peuvent pas être crédités comme un lot de 1 000.

## 5. État des contrôles et des PR

- PR #46, qui ajoute `training/audit_near_duplicates.py` et ses six tests unitaires, est **fusionnée dans main depuis le 2026-11-18 à 14:27:34 UTC**. Les rapports précédents qui la décrivaient encore ouverte sont désormais obsolètes.
- L'outil actuel compare les quasi-doublons à l'intérieur d'un fichier ; il ne réalise pas de comparaison near-duplicate exhaustive entre tous les fichiers. Les empreintes de blob Git utilisées ici détectent les copies de fichiers strictement identiques.
- PR #11, #12, #13, #20, #21, #28 et #36 restent ouvertes en brouillon selon l'état consulté ; aucune n'est considérée comme un lot validé.
- Aucun entraînement n'a été lancé par cette exécution.

## 6. Limites

- Jaccard lexical : heuristique, non équivalente à une revue sémantique ou experte.
- Pas de revue indépendante ligne par ligne de l'exactitude technique.
- Pas de certification exhaustive des secrets, données personnelles, licences ou droits de réutilisation.
- Pas de comparaison sémantique globale de toutes les branches.
- Les copies de fichiers exactes sont identifiées par SHA de blob ; les doublons internes aux autres corpus ne sont pas tous recalculés dans ce rapport.

## 7. Comptabilisation de cette exécution

| Indicateur | Résultat |
|---|---:|
| Nouveaux candidats de lot générés | 0 |
| Candidats rejetés après génération | 0 |
| Nouveaux exemples validés | **0** |
| Lots validés | **0 / 700** |
| Exemples crédités | **0 / 700 000** |
| Prochain numéro accepté | **LOT-0001** |

Aucune ligne JSONL source n'a été modifiée ou supprimée. Cette branche contient uniquement le rapport d'audit et la mise à jour du registre. Aucune fusion automatique n'a été effectuée.
