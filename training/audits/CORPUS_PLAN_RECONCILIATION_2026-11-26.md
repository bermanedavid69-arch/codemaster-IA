# Réconciliation du plan du corpus CodeMaster — 26 novembre 2026

## Décision de cette exécution

**Aucun nouveau lot n'a été généré ni accepté.** La cible reste 0/700 lots et 0/700 000 exemples. Le prochain lot est LOT-0001. Aucun JSONL source n'a été modifié et aucun entraînement n'a été lancé.

Cette exécution a produit un plan canonique détaillé pour les 700 lots, une allocation machine-lisible et une mise à jour du registre. Elle ne présente pas ces documents comme des exemples d'entraînement.

## État GitHub vérifié

- Dépôt : `bermanedavid69-arch/codemaster-IA`, branche par défaut `main`.
- Commit `main) observé : `4be4e81ecb1f16478db11574b17149703faf7c4d`.
- L'arbre récursif de `main` ne contient pas `training/data/CYBERSECURITY_CORPUS_PLAN.md`.
- Le fichier portant ce nom existe sur la branche `data/mobile-money-cybersecurity-pilot`, tête de la PR #11. Son contenu décrit un pilote de 12 exemples et une répartition indicative générique en dix domaines ; il ne définit pas l'allocation prioritaire des 700 lots.
- Le roadmap `training/data/ADVANCED_CYBERSECURITY_10_SERIES_10000_ROADMAP.md` sur `main` définit dix séries avancées de 1 000 exercices, pas les 700 lots.
- Le registre sur `main` est daté du 18 novembre. La version mise à jour jusqu'au 25 novembre se trouve dans la branche de la PR #50, qui reste ouverte en brouillon.
- Le manifeste sur `main` annonce 23 shards `merged_training`, tandis que l'arbre contient 24 fichiers. La correction et le validateur strict sont proposés dans la PR #48, toujours ouverte en brouillon ; ils ne sont pas actifs sur `main`.
- Le workflow `.github/workflows/validate-training.yml` sur `main` déclenche sur `push` et `workflow_dispatch`, pas sur `pull_request`. La modification proposée dans la PR #48 n'est pas fusionnée.
- Les PR #48 et #50 sont ouvertes en brouillon. Aucune n'a été fusionnée pendant cette exécution.

## Allocation proposée

Le plan nouveau répartit exactement 700 lots de 1 000 exemples en 15 domaines contigus. Les six premiers couvrent le Mobile Money et ses interfaces, soit 290 lots / 290 000 exemples (41,4 %). Les plages vont de LOT-0001 à LOT-0700 sans trou ni chevauchement.

Le fichier `training/data/corpus_700k_allocation.json` contient les plages et volumes par domaine. Contrôle de cohérence exécuté dans cette exécution : somme des lots = 700 ; somme des exemples = 700 000 ; chaque plage est contiguë et sa longueur correspond au nombre de lots.

## Sources Mobile Money

Les branches des PR #11–13 restent des sources candidates, pas des lots validés. Les mesures du dernier inventaire conservé dans la PR #50 indiquent 132 lignes, 42 réponses normalisées distinctes et des répétitions/quasi-doublons dans la série de 100 exemples. Cette exécution n'a pas relancé l'analyse sémantique complète de ces 132 lignes.

La branche du pilote contient un fichier `mobile_money_security_pilot_001.jsonl` de 12 scénarios et un plan de pilote. Les thèmes visibles comprennent SIM swap, ingénierie sociale, QR marchand, écarts agent, comptes relais, téléphone perdu, abus interne, incohérence KYC et rapprochement après panne. Les 12 lignes ne forment pas un lot de 1 000 et ne sont pas créditées.

## Contrôles de plan exécutés

- Vérification de l'existence du plan sur `main` et découverte du plan pilote sur une autre branche.
- Lecture du registre `main` et de sa version la plus récente sur la branche de la PR #50.
- Lecture du manifeste, du roadmap et du workflow de validation de `main`.
- Lecture du validateur strict proposé dans la PR #48 et de ses champs obligatoires.
- Vérification des états et têtes des PR #11, #48 et #50.
- Contrôle arithmétique de l'allocation : 15 domaines, 700 lots, 700 000 exemples, plages continues sans chevauchement.
- Le JSON d'allocation a été construit et reparsé avant son enregistrement.

## Limites

- Aucun lot de données n'a été généré, donc aucun nombre de candidats valides ou rejetés n'est applicable à cette exécution.
- Aucun audit sémantique exhaustif de tous les fichiers JSONL de toutes les branches et PR n'a été relancé.
- Aucun test unitaire du validateur n'a été exécuté pendant cette exécution.
- Aucune exécution CI n'a été déclenchée ni déclarée verte.
- Les contrôles de confidentialité antérieurs étaient basés sur des motifs courants et ne sont pas une certification exhaustive.
- Le plan définit les exigences ; il ne remplace ni revue experte ni validation de lot.

## Résultat

Plan canonique et allocation proposés dans une branche dédiée. Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Aucun entraînement, aucune fusion automatique et aucune modification de données sources.
