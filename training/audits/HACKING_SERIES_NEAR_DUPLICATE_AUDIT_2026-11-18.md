# Audit de similarité des 10 séries hacking — 2026-11-18

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Branche : `audit/main-corpus-similarity-2026-11-17-run04`  
Périmètre : les 20 fichiers `cybersecurity_hacking_series_01_1000_part1/part2.jsonl` présents sur `main`, soit les dix séries numérotées de 1 000 exemples annoncées.

## Décision

**Aucun LOT-0001 n'est proposé et aucun exemple n'est crédité.** Les fichiers sont analysables en JSON et les questions/réponses sont distinctes à l'identique dans les shards examinés, mais les réponses présentent une forte similarité lexicale au sein de chaque shard. Les lignes n'ont pas d'identifiants stables ni de métadonnées de provenance. Elles ne satisfont donc pas le niveau de preuve exigé pour les 700 000 exemples.

## Résultats mesurés

Chaque shard contient 500 lignes JSON analysables. Pour chaque shard, les 500 prompts et les 500 réponses sont distincts après normalisation exacte. Les 5 000 lignes du premier groupe de dix fichiers et les 5 000 lignes du second groupe ont été analysées séparément ; aucun calcul de chevauchement exact entre ces deux groupes n'est revendiqué ici.

Méthode de similarité : normalisation Unicode NFKD, suppression des accents, minuscules, extraction des mots alphanumériques de plus de deux caractères, puis Jaccard sur les ensembles de mots. Les paires dont le score est supérieur ou égal à 0,80 sont signalées. Pour chaque shard, 124 750 paires théoriques sont possibles ; le préfiltre de rapport de taille exclut les paires dont le ratio de tailles de vocabulaire est inférieur à 0,75.

| Série | Paires de réponses ≥ 0,80 | Paires comparées | Part signalée |
|---|---:|---:|---:|
| 01 | 84 851 | 249 500 | 34,01 % |
| 02 | 114 514 | 249 500 | 45,90 % |
| 03 | 106 047 | 249 500 | 42,50 % |
| 04 | 167 368 | 249 500 | 67,08 % |
| 05 | 110 488 | 249 500 | 44,28 % |
| 06 | 114 436 | 249 500 | 45,87 % |
| 07 | 80 794 | 249 500 | 32,38 % |
| 08 | 127 197 | 249 500 | 50,98 % |
| 09 | 102 402 | 249 500 | 41,04 % |
| 10 | 144 918 | 249 500 | 58,08 % |
| **Total** | **1 153 015** | **2 495 000** | **46,21 %** |

Le chiffre agrégé correspond aux comparaisons effectuées **à l'intérieur de chacun des 20 shards** ; il n'inclut pas les comparaisons entre les deux parties d'une même série, entre séries, ni contre les autres corpus. Le préfiltre et le Jaccard sont des heuristiques lexicales. Un score élevé indique un canevas textuel commun, mais ne prouve pas à lui seul que deux réponses ont le même sens.

## Structure et métadonnées

- Fichiers lus : 20/20.
- Lignes JSON analysables : 10 000/10 000.
- Lignes sans champ `id` : 10 000/10 000.
- Les fichiers examinés utilisent essentiellement un objet contenant `messages` ; les champs `domain`, `difficulty`, `task`, `authorization_scope`, `source_type` et `split` sont absents dans les enregistrements observés.
- L'audit de similarité n'a pas effectué de revue technique ligne par ligne, de scan exhaustif de secrets, ni de vérification de licences.
- Contrôle des rôles : 10 000/10 000 conversations respectent le début `user`, la fin `assistant`, l'alternance et les contenus non vides.

## Exemple de cause probable

Les exemples échantillonnés de la série 01 demandent des livrables différents autour de divers outils de reconnaissance, mais les réponses réutilisent le même canevas : domaine, outil, objectif, méthode, livrable et avertissement de sécurité. La substitution du nom de l'outil ou du contexte suffit à rendre les textes exactement différents sans apporter nécessairement un raisonnement nouveau.

## Outil de contrôle ajouté

Cette PR ajoute `training/audit_near_duplicates.py` et ses tests. L'outil :
- valide le JSONL et les conversations user/assistant ;
- relève les métadonnées manquantes et quelques motifs de secrets courants sans afficher les valeurs ;
- mesure les doublons exacts entre les fichiers fournis ;
- compare prompts et réponses par Jaccard au sein de chaque fichier ;
- marque explicitement comme incomplet tout fichier dépassant la limite de comparaison paire à paire.

Limites connues de l'outil : il ne mesure pas les quasi-doublons entre fichiers, n'effectue pas d'embeddings sémantiques et ne remplace pas la revue experte. Il ne doit pas être utilisé comme preuve suffisante d'acceptation d'un lot.

Exécution locale après récupération du dépôt :

```bash
python training/audit_near_duplicates.py training/data/cybersecurity_hacking_series_01_1000_part1.jsonl training/data/cybersecurity_hacking_series_01_1000_part2.jsonl --threshold 0.80 --output training/audits/near_duplicates_series_01.json
```

Tests unitaires exécutés dans un environnement local isolé : **6/6 réussis**. Aucun workflow GitHub Actions n'a été déclenché pour cette branche.

Tests :

```bash
cd training
python -m unittest test_audit_near_duplicates.py -v
```

## Comptabilisation

| Indicateur | Résultat |
|---|---:|
| Nouveaux exemples produits | 0 |
| Nouveaux exemples rejetés après génération | 0 |
| Nouveaux exemples validés | 0 |
| Lots validés | **0 / 700** |
| Exemples crédités | **0 / 700 000** |
| Prochain lot accepté | **LOT-0001** |

Aucun fichier JSONL source n'a été modifié ou supprimé. Aucun entraînement n'a été lancé. Aucune fusion automatique n'a été effectuée.
