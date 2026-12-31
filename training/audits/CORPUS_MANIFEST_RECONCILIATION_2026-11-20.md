# Réconciliation du manifeste du corpus — 2026-11-20

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Référence de base auditée : `main` à `4be4e81ecb1f16478db11574b17149703faf7c4d`  
Branche de proposition : `audit/corpus-integrity-2026-11-19-run06`  
Pull request : #48

## Décision

Aucun nouveau lot de 1 000 exemples n'est proposé. Le corpus historique comporte des copies exactes de fichiers et un inventaire de shards incorrect. Le manifeste a été corrigé dans cette branche afin que les futurs outils d'import ne comptent pas deux fois les mêmes données.

Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Le prochain numéro accepté reste `LOT-0001`.

## 1. Inventaire exact des 24 shards merged_training

Le contrôle d'intégrité du 2026-11-19 a relevé :

| Shards | Nombre de fichiers | Lignes par fichier | Total |
|---|---:|---:|---:|
| 01 à 03 | 3 | 450 chacun | 1 350 |
| 04 | 1 | 27 | 27 |
| 05 à 24 | 20 | 500 chacun | 10 000 |
| **Total** | **24** | | **11 377** |

Les 11 377 lignes avaient été analysées comme JSON et leurs conversations user/assistant étaient structurellement valides dans l'audit précédent.

L'ancien manifeste annonçait le total global de 11 377, mais décrivait 23 shards avec des tailles de 500 lignes et omettait le shard 24. Le total était donc correct par coïncidence, mais l'inventaire détaillé était faux.

## 2. Copies exactes entre chemins sources

L'audit Git du 2026-11-19 avait identifié 20 chemins `cybersecurity_hacking_series_01..10` strictement identiques, par SHA de blob, aux shards `merged_training_05..24` :

- Série 01 → merged_training_05 et 06
- Série 02 → merged_training_07 et 08
- Série 03 → merged_training_09 et 10
- Série 04 → merged_training_11 et 12
- Série 05 → merged_training_13 et 14
- Série 06 → merged_training_15 et 16
- Série 07 → merged_training_17 et 18
- Série 08 → merged_training_19 et 20
- Série 09 → merged_training_21 et 22
- Série 10 → merged_training_23 et 24

Il s'agit de 20 chemins redondants, pas de 10 000 exemples supplémentaires. Le constructeur actuel `training/build_pilot_dataset.py` utilise une liste explicite des shards `merged_training_01..24` et ne lit pas les chemins `cybersecurity_hacking_series_*`. Il ne double donc pas ces fichiers dans cette liste de sources précise. Un import récursif futur pourrait toutefois les compter deux fois.

## 3. Modifications proposées dans cette PR

Fichier modifié : `training/data/corpus_manifest.json`.

- Inventaire des shards remplacé par les 24 tailles observées : 450, 450, 450, 27 puis 20 × 500.
- Ajout d'une correspondance `duplicate_of` pour chaque série hacking afin de documenter les copies exactes.
- Ajout d'une note explicite interdisant de compter ces copies comme des exemples supplémentaires.
- Ajout d'un statut `candidate_not_quality_certified` : le corpus ne peut pas être crédité à l'objectif des 700 000 sur la seule base de sa validité structurelle.

Le JSON modifié a été reparsé avec succès avant l'envoi à GitHub. Le total recalculé est de 11 377 lignes sur 24 shards.

## 4. Ce qui n'a pas été fait

- Aucun fichier JSONL source n'a été modifié, déplacé ou supprimé.
- Aucun nouveau scénario n'a été généré.
- Aucun exemple n'a été accepté ou crédité.
- Aucun entraînement n'a été lancé.
- Aucune fusion automatique n'a été effectuée.

## 5. Limites

- Cette passe s'appuie sur l'audit d'intégrité du 2026-11-19 à la référence de base indiquée ; elle ne relit pas à nouveau les 63 chemins JSONL.
- Les SHA de blobs établissent l'identité octet pour octet des fichiers, pas la diversité sémantique des autres sources.
- Les similarités lexicales déjà relevées nécessitent une revue ciblée ; Jaccard n'est pas une mesure de compréhension.
- L'exactitude technique, la provenance/licence, l'absence de données personnelles et la valeur pédagogique ne sont pas certifiées par cette réconciliation.
- Aucun workflow CI n'a été exécuté par cette modification.

## 6. Comptabilisation de cette exécution

| Indicateur | Résultat |
|---|---:|
| Nouveaux candidats de lot générés | 0 |
| Candidats rejetés après génération | 0 |
| Nouveaux exemples validés | **0** |
| Lots validés | **0 / 700** |
| Exemples crédités | **0 / 700 000** |
| Prochain numéro accepté | **LOT-0001** |

La correction du manifeste vise à fiabiliser les prochaines étapes de constitution et de déduplication ; elle ne transforme pas les sources historiques en données validées.
