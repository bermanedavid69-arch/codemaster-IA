# CodeMaster AI — exécution corpus cybersécurité — 27 novembre 2026

## Décision

Aucun lot n'a été généré ni accepté pendant cette exécution. Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Le prochain lot est **LOT-0001**. Aucun fichier JSONL de formation n'a été modifié et aucun entraînement n'a été lancé.

## État du plan canonique

Le plan complet et son allocation existent sur la branche `plan/cybersecurity-corpus-700k-2026-11-26`, proposée dans la PR #51. Ils ne sont pas encore présents sur `main`.

Contrôles effectués sur `training/data/corpus_700k_allocation.json` :
- JSON reparsé avec succès.
- 15 domaines de travail.
- Somme des plages : 700 lots.
- Somme des volumes : 700 000 exemples.
- Plages contiguës de LOT-0001 à LOT-0700, sans trou ni chevauchement.
- Priorité Mobile Money : 290 lots / 290 000 exemples (41,4 %).

La PR #51 est ouverte, en brouillon et indiquée fusionnable au moment de cette vérification. Elle n'a pas été fusionnée.

## Réconciliation du manifeste historique sur main

L'arbre Git récursif de `main` a été lu sans troncature :
- 24 chemins `training/data/merged_training_01.jsonl` à `merged_training_24.jsonl` sont présents.
- Le `corpus_manifest.json` de `main` n'inventorie que 23 shards, de `merged_training_01.jsonl` à `merged_training_23.jsonl`.
- Le manifeste annonce 11 377 exemples, mais omet le fichier 24 et attribue des volumes uniformes de 500 aux fichiers 01–22 puis 377 au fichier 23.
- Les tailles Git des quatre premiers fichiers sont nettement différentes de celles des vingt suivants ; les tailles en octets ne permettent toutefois pas, à elles seules, de certifier les nombres de lignes.
- L'audit antérieur du 18 novembre rapportait 450, 450, 450 et 27 lignes pour les fichiers 01–04, puis 500 lignes pour chacun des fichiers 05–24. Ce comptage antérieur n'a pas été intégralement rejoué dans cette exécution.

Conclusion : l'inventaire du manifeste est incohérent avec l'arbre de `main`. La correction détaillée est proposée dans la PR #48 ; elle n'est pas intégrée à `main`.

## Contrôle du validateur proposé dans la PR #48

La lecture de `training/validate_corpus_batch.py` a révélé deux écarts entre le plan et le contrôle actuel :
1. Le validateur accepte `split="train"` pour un candidat, alors que le plan exige `train_candidate` jusqu'à l'acceptation du lot.
2. Le champ `difficulty` est vérifié comme chaîne non vide, mais les quatre valeurs prévues par le plan (`foundational`, `intermediate`, `advanced`, `expert`) ne sont pas imposées.

Ces écarts doivent être corrigés et couverts par des tests avant d'utiliser le validateur comme porte d'acceptation. Les heuristiques SimHash/LSH + Jaccard restent un filtre lexical et ne constituent pas une preuve de diversité sémantique.

## État des pull requests vérifiées

| PR | État observé | Objet |
|---|---|---|
| #48 | ouverte, brouillon, fusionnable | audit d'intégrité, validateur et correction proposée du manifeste |
| #50 | ouverte, brouillon, fusionnable | inventaire des corpus candidats |
| #51 | ouverte, brouillon, fusionnable | plan canonique et allocation 700k |

Aucune PR n'a été fusionnée pendant cette exécution.

## Contrôles et limites

- Lecture du dépôt privé via la connexion GitHub ; branche par défaut `main`.
- Arbre récursif de `main` non tronqué ; 24 shards retrouvés.
- Manifeste JSON reparsé ; 23 entrées de shards constatées.
- Allocation JSON reparsée et contrôlée arithmétiquement.
- Registre cumulatif lu sur la branche de la PR #51.
- Validateur strict relu, mais ses tests unitaires n'ont pas été exécutés dans cette exécution.
- Aucun audit complet des 24 fichiers JSONL, de toutes les branches ou de tous les quasi-doublons n'a été relancé.
- Aucun contrôle exhaustif de confidentialité, de licences ou de validité technique des contenus n'a été réalisé.
- Aucun lot candidat produit : nombre valide = 0 ; nombre rejeté après génération = 0 (aucune génération effectuée).
- Aucun workflow CI déclenché ou déclaré vert.

## Prochaine action recommandée

Corriger les deux écarts du validateur (split strict et énumération de difficulté), ajouter des tests négatifs, puis relancer les tests locaux et la CI. Ensuite, construire LOT-0001 à partir de fiches de conception indépendantes Mobile Money et de preuves entièrement synthétiques. Ne pas compter les anciens pilotes, copies consolidées ou exemples simplement reformulés.

**Compteur inchangé : 0/700 lots ; 0/700 000 exemples.**
