# Audit partiel des candidats LOT-0001 — 2026-12-06

## Périmètre réellement lu

Fichiers JSONL récupérés depuis les branches d'extension datées du 2026-12-02 au 2026-12-05 :
- `mobile_money_security_seed_2026-12-02.jsonl`
- `mobile_money_security_seed_2026-12-03.jsonl`
- `mobile_money_security_seed_2026-12-04.jsonl`
- `mobile_money_security_seed_2026-12-05.jsonl`

Les 66 lignes récupérées portent les IDs 0025 à 0090. Le fichier initial annoncé à 24 exemples (IDs 0001 à 0024) n'a pas été retrouvé dans les chemins/branches connus durant cette exécution. Le plan canonique annoncé dans la PR #51 n'a pas été trouvé au chemin supposé `training/data/CYBERSECURITY_CORPUS_PLAN.md`; sa lecture reste à faire depuis le véritable chemin de la PR #51.

## Résultats sur les 66 lignes accessibles

- 66 lignes JSONL analysées, 0 erreur de parsing.
- 66 IDs présents et uniques dans l'échantillon accessible.
- Champs contrôlés : `id`, `domain`, `difficulty`, `task`, `scenario`, `provenance`, `tags`, `messages`.
- 66 dialogues avec exactement un message `user` suivi d'un message `assistant`.
- 0 prompt exactement répété après normalisation.
- 0 réponse exactement répétée après normalisation.
- Similarité Jaccard sur trigrammes de mots : 0 paire de prompts et 0 paire de réponses à >= 0,80 dans les 66 lignes comparées deux à deux.
- 54 domaines distincts sur 66 exemples; aucun domaine ne dépasse 3 exemples dans cet échantillon.

## Limites et anomalies

1. Cet audit ne couvre que les IDs 0025–0090. Les 24 candidats initiaux restent non vérifiés dans cette passe; le chiffre 90 est le cumul annoncé par le registre, pas un total intégralement relu ici.
2. Le Jaccard lexical ne détecte pas toutes les répétitions de raisonnement ni les erreurs factuelles. Aucun modèle d'embeddings, expert métier indépendant, scanner DLP spécialisé, contrôle de licence externe ou CI n'a été exécuté.
3. Les scénarios sont synthétiques et marqués `pending_human_review`; ils ne sont pas acceptés pour l'entraînement.
4. L'audit du dépôt principal et des corpus historiques n'est pas exhaustif.

## Décision

Aucun exemple n'est crédité. Aucun lot n'est accepté. Le compteur reste **0/700 lots** et **0/700 000 exemples**. LOT-0001 reste le prochain lot à accepter. Aucun fichier d'entraînement actif n'est modifié et aucun entraînement n'est lancé.

## Suite nécessaire

- retrouver et auditer les 24 candidats initiaux;
- récupérer le plan canonique à son chemin réel et vérifier l'allocation;
- effectuer une comparaison inter-corpus plus large et une revue sémantique experte;
- ne produire une nouvelle extension que si chaque cas apporte un problème, des preuves synthétiques, une réponse spécifique et des critères de vérification réellement distincts.
