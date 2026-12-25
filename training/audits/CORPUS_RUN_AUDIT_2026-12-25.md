# Audit du corpus CodeMaster — 2026-12-25

## Décision
Aucun lot de 1 000 exemples n'est produit ni crédité. Le registre officiel indique toujours 0/700 lots et 0/700 000 exemples; le prochain lot reste LOT-0001.

## Sources GitHub consultées
- Registre main: `training/VALIDATED_BATCH_REGISTER.md` (blob SHA `3c17db479032041611c1f4599459b50afa433b15`).
- Plan canonique: `training/data/CYBERSECURITY_CORPUS_PLAN.md` sur `plan/cybersecurity-corpus-700k-2026-11-26` (SHA `bdd585a2b0dde2dc3a461de98907949171293044`).
- Allocation: `training/data/corpus_700k_allocation.json` sur la même branche (SHA `8f7c4a2d1ae9c5d96ce5dfa0ce364e75db9710de`).

Le plan définit le schéma candidat: id, domain, difficulty, task, authorization_scope, source_type, split, scenario, provenance, tags et messages; il exige 1 000/1 000 cas distincts et revus avant acceptation.

## Inventaire de branches
- Recherche GitHub `corpus`: 25 résultats sur la première page, curseur retourné; page suivante vide.
- Recherche GitHub `LOT-0001`: 19 branches candidates/audit sur la première page, curseur retourné; page suivante vide.
- Les branches d'extension visibles comprennent les séries des 2–5, 12–13, 17–20 et 22 décembre, ainsi que plusieurs audits et le seed du 1er décembre.
- Cette recherche par termes ne constitue pas un inventaire complet de tous les fichiers JSONL du dépôt ou de toutes les PR.

## Échantillons effectivement récupérés
Deux fichiers distants ont été récupérés:
- `corpus/lot-0001-extension-2026-12-20`: six candidats CMCS-LOT0001-CAND-0123 à 0128.
- `corpus/lot-0001-extension-2026-12-22`: six candidats CMCS-LOT0001-CAND-0129 à 0134.

Les 12 identifiants observés sont distincts entre ces deux fichiers. Les lignes affichées sont des objets JSONL avec les champs canoniques attendus, des messages user/assistant et une provenance déclarée synthétique. Tous portent `review_status=pending_human_review`; ils ne sont donc pas acceptés.

## Contrôles non réalisés
- Déduplication exacte exhaustive contre toutes les branches, PR, fichiers consolidés et main.
- Similarité lexicale et sémantique/embeddings sur l'ensemble du corpus.
- Scan DLP/secret spécialisé.
- Revue technique indépendante, seconde revue des sujets à impact élevé, vérification des licences.
- CI et exécution du validateur sur l'ensemble des candidats.

Aucun score de similarité, taux de rejet global ou résultat CI n'est revendiqué.

## Référence technique publique ajoutée au processus
La fiche OWASP Webhook Security consultée le 25 décembre 2026 recommande notamment l'authentification des callbacks, la protection anti-rejeu, l'idempotence persistante, la validation de schéma, les limites de débit et la minimisation des journaux. La fiche OWASP Third Party Payment Gateway Integration insiste sur la vérification serveur-à-serveur de l'état de paiement et sur l'idempotence des effets métier. Ces références servent de critères de revue, pas de preuve que les candidats ont passé une revue experte.

- https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html
- https://owasp.org/www-project-api-security/

## Compteur
- Lots acceptés: 0/700
- Exemples crédités: 0/700000
- Candidats récupérés dans les deux fichiers échantillonnés: 12
- Rejets formels décidés dans cet audit: 0; les 12 restent en attente, pas acceptés.

Aucune modification de main, aucune fusion et aucun entraînement.
