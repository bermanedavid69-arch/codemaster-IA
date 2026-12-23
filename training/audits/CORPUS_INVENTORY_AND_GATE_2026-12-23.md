# Audit d'inventaire et de périmètre — 2026-12-23

## Références officielles consultées
- Registre : `training/VALIDATED_BATCH_REGISTER.md` sur `main` (SHA blob `3c17db479032041611c1f4599459b50afa433b15`). Il indique 0/700 lots et 0/700 000 exemples acceptés; prochain numéro LOT-0001.
- Plan : `training/data/CYBERSECURITY_CORPUS_PLAN.md` sur `plan/cybersecurity-corpus-700k-2026-11-26`. Il exige 1 000 exemples, validation structurelle, provenance, confidentialité, sécurité, diversité, exactitude technique et revue humaine.
- Allocation : `training/data/corpus_700k_allocation.json` sur la même branche de plan.

## État des candidats du 22 décembre
Fichier : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-22.jsonl` sur `corpus/lot-0001-extension-2026-12-22`.
- Lignes JSONL analysées : 6.
- Champs requis du plan présents : 11 champs vérifiés par ligne.
- IDs distincts dans le fichier : 6.
- Défauts structurels détectés par ce contrôle : 0.
- Statut : candidats, pas exemples acceptés; provenance `original_synthetic`, split `train_candidate`.

Aucun défaut détecté dans les contrôles structurels ciblés.

## Comparaison lexicale bornée
Références consultées : fichiers candidats du 13, 17, 18, 19 et 20 décembre 2026 (6 lignes chacun, soit 30 lignes historiques).
- Comparaisons candidat-candidat : 180 paires.
- Paires avec prompt ou réponse identique après normalisation : 0.
- Paires avec Jaccard token ≥ 0,50 sur prompt ou réponse : 0.
- Jaccard maximal observé — prompts : 0.217; réponses : 0.210.
- Cette comparaison est limitée à ces cinq fichiers; elle ne constitue pas une déduplication de toutes les branches, PR ou corpus de `main`.

## Inventaire GitHub et blocage de comptabilisation
- La recherche des branches `lot-0001` retourne une page avec un curseur de continuation; l'inventaire n'est pas exhaustif dans cette passe.
- Les PR #80, #81, #83, #85, #87, #88 et #89 sont des demandes ouvertes de revue/audit ou d'extensions partielles de LOT-0001; elles ne prouvent pas qu'un lot de 1 000 a été accepté.
- Le registre officiel reste la source de vérité : 0 lot validé, 0 exemple crédité, prochain numéro LOT-0001.
- Le validateur `training/check_dataset_quality.py` présent sur `main` ne contrôle que le corpus pilote train/eval et les répétitions exactes de réponses; il ne valide pas le schéma complet du lot ni les quasi-doublons sémantiques.

## Décision
Aucun nouveau lot de 1 000 n'est proposé dans cette exécution. Les six candidats du 22 décembre restent en attente. Il manque un inventaire exhaustif de toutes les branches et PR, un scan de similarité sémantique/embeddings, un contrôle DLP spécialisé, une revue technique indépendante et la validation humaine requise par le plan. Ne pas créditer ces candidats au compteur.

Aucune fusion automatique; aucune modification de `main`; aucun entraînement lancé.
