# Audit ponctuel de similarité du corpus principal — 2026-11-17

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Branche d'audit : `audit/main-corpus-similarity-2026-11-17-run04`  
Périmètre : quatre fichiers JSONL lus intégralement sur `main`.

## Décision

**Aucun LOT-0001 n'est proposé.** L'échantillon confirme qu'une unicité exacte des questions et réponses ne suffit pas à démontrer une diversité sémantique. Un des fichiers audités présente une similarité lexicale extrêmement élevée entre les réponses. Les enregistrements examinés ne contiennent pas d'identifiant stable ni de métadonnées de provenance.

Le registre reste à **0/700 lots** et **0/700 000 exemples crédités**.

## Fichiers réellement lus et contrôlés

| Fichier sur main | Lignes non vides | JSON analysables | Erreurs de structure conversationnelle | Prompts exacts distincts | Réponses exactes distinctes | ID absent | metadata absente |
|---|---:|---:|---:|---:|---:|---:|---:|
| `merged_training_01.jsonl` | 450 | 450 | 0 | 450 | 450 | 450 | 450 |
| `merged_training_02.jsonl` | 450 | 450 | 0 | 450 | 450 | 450 | 450 |
| `merged_training_24.jsonl` | 500 | 500 | 0 | 500 | 500 | 500 | 500 |
| `train_1000.jsonl` | 191 | 191 | 0 | 191 | 191 | 191 | 191 |
| **Total** | **1 591** | **1 591** | **0** | **1 591** | **1 591** | **1 591** | **1 591** |

Contrôles structurels appliqués : chaque ligne non vide est un JSON analysable ; `messages` contient une conversation commençant par `user`, finissant par `assistant`, avec rôles alternés et contenus non vides. Aucun champ `id` ni `metadata` n'a été trouvé dans les 1 591 enregistrements.

Le nom `train_1000.jsonl` est trompeur dans l'état observé : le fichier contient 191 lignes non vides, pas 1 000.

Aucun chevauchement exact de prompt, de réponse ou de conversation n'a été trouvé entre ces quatre fichiers. Ce résultat est limité à ces quatre fichiers et ne constitue pas une déduplication globale du dépôt.

## Similarité lexicale paire à paire

Méthode reproductible utilisée : normalisation Unicode, suppression des accents, passage en minuscules, tokenisation alphanumérique, puis indice de Jaccard sur les ensembles de tokens. Une paire est signalée si son score est supérieur ou égal à **0,80**. Il s'agit d'un filtre lexical, pas d'un jugement sémantique expert.

| Fichier | Paires comparées | Paires de prompts ≥ 0,80 | Paires de réponses ≥ 0,80 | Similarité maximale prompt | Similarité maximale réponse |
|---|---:|---:|---:|---:|---:|
| `merged_training_01.jsonl` | 101 025 | 81 | 3 445 | 0,900 | 0,990 |
| `merged_training_02.jsonl` | 101 025 | 232 | 8 521 | 0,933 | 0,990 |
| `merged_training_24.jsonl` | 124 750 | 0 | 97 784 | 0,724 | 0,953 |

Pour `merged_training_24.jsonl`, **97 784 des 124 750 paires de réponses (78,39 %) atteignent le seuil lexical de 0,80**. Les premières lignes illustrent une structure de réponse répétée autour de l'audit IAM : domaine et outil, objectif, méthode, livrable et consignes de sécurité, avec variation du nom d'outil et du contexte. Les 500 réponses sont différentes à l'identique, mais ce taux de similarité indique un risque sérieux de diversité sémantique insuffisante.

Dans `merged_training_02.jsonl`, les premiers exemples appliquent une même démarche OSINT d'archives web à différents secteurs. Dans `merged_training_01.jsonl`, les premiers exemples portent sur des conseils généraux de vie quotidienne plutôt que sur la cybersécurité. Ces observations concernent les échantillons inspectés ; elles ne doivent pas être extrapolées à toutes les lignes non lues de chaque autre fichier.

## Contrôle du garde-fou existant

Le fichier `training/check_dataset_quality.py` vérifie notamment les doublons exacts de réponses et l'absence de chevauchement exact des prompts train/eval. Il ne réalise pas de comparaison de similarité lexicale ou sémantique, ne contrôle pas la concentration thématique et ne requiert pas d'identifiant/provenance par exemple.

Ainsi, un ratio de réponses exactement distinctes de 100 % peut coexister avec des réponses presque toutes construites sur le même canevas. Le garde-fou actuel ne suffit donc pas, à lui seul, pour certifier les lots de 1 000 demandés.

## État des PR et du registre

- PR #20 : ouverte, brouillon, non fusionnée ; 10 séries avancées annoncées, non créditées comme lots validés.
- PR #21 : ouverte, brouillon, non fusionnée ; 10 séries de hacking annoncées, non créditées comme lots validés.
- PR #28 et PR #36 : rapports de contrôle Mobile Money en brouillon, non fusionnés.
- PR #25 : registre initial fusionné ; compteur officiel toujours à zéro.

Aucune de ces PR en brouillon ne constitue une validation du contenu. Les volumes annoncés dans les titres ou les fichiers ne sont pas additionnés au compteur.

## Contrôles et limites

- JSON ligne par ligne : **1 591/1 591 analysables**.
- Rôles et limites de conversation : **0 erreur** sur l'échantillon.
- Identifiants stables : **absents sur 1 591/1 591**.
- Métadonnées : **absentes sur 1 591/1 591**.
- Doublons exacts inter-fichiers : **0 chevauchement observé** entre les quatre fichiers examinés.
- Similarité lexicale : **signaux élevés**, surtout dans `merged_training_24.jsonl`.
- Secrets et données personnelles : **pas de scan exhaustif exécuté dans cette passe**.
- Exactitude technique, provenance/licences, innocuité et valeur pédagogique : **non certifiées**.
- Embeddings ou revue humaine de toutes les paires : **non exécutés**.
- Audit global des 24 shards de fusion et de toutes les branches : **non exécuté dans cette passe**.

## Actions recommandées avant tout LOT-0001

1. Ne pas reprendre les lignes des shards templatisés comme base de paraphrases.
2. Construire les scénarios à partir de cas d'architecture, journaux, chronologies, invariants métier et décisions de remédiation indépendants.
3. Exiger pour chaque nouvel exemple un identifiant stable, un domaine, une difficulté, un scénario, une provenance synthétique et des messages user/assistant.
4. Ajouter au contrôle de lot une mesure de similarité, une revue de concentration thématique et une revue technique humaine ; publier les paires signalées et les faux positifs.
5. Pour Mobile Money, privilégier les machines à états transactionnelles, événements retardés, callbacks signés, idempotence, rapprochement, cycle SIM/KYC, terminaux agents, QR marchands, continuité télécom et réponse à incident, avec données entièrement fictives et tests autorisés.
6. N'accepter que 1 000 exemples satisfaisant l'ensemble des contrôles. Sinon, conserver le compteur à zéro.

## Comptabilisation de cette exécution

| Indicateur | Résultat |
|---|---:|
| Nouveaux candidats de lot produits | 0 |
| Nouveaux candidats rejetés après génération | 0 |
| Nouveaux exemples validés | 0 |
| Lots validés | **0 / 700** |
| Exemples crédités | **0 / 700 000** |
| Prochain numéro accepté | **LOT-0001** |

Aucune donnée JSONL source n'a été modifiée ou supprimée. Aucun entraînement n'a été lancé. Aucune pull request n'a été fusionnée.
