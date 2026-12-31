# Reconciliation LOT-0001 — 2026-12-15

## Résultat exécutif

Aucun nouveau lot n'est produit et aucun exemple n'est crédité. Le registre officiel sur `main` indique toujours 0/700 lots et 0/700 000 exemples, avec LOT-0001 comme prochain lot.

## Sources relues

- `training/VALIDATED_BATCH_REGISTER.md` sur `main` (SHA blob: registre récupéré pendant cette exécution).
- Plan canonique `training/data/CYBERSECURITY_CORPUS_PLAN.md` sur `plan/cybersecurity-corpus-700k-2026-11-26` (blob SHA `bdd585a2b0dde2dc3a461de98907949171293044`).
- Allocation `training/data/corpus_700k_allocation.json` sur la même branche (blob SHA `8f7c4a2d1ae9c5d96ce5dfa0ce364e75db9710de`).
- Rapport de revue du 14 décembre sur `audit/lot-0001-candidate-0104-schema-review-2026-12-14` (blob SHA `71708af1bd89d1d712528dd8c6a3ae326aadeb95`).
- Candidats du 12 décembre sur `corpus/lot-0001-extension-2026-12-12`.
- Candidats du 13 décembre sur `corpus/lot-0001-extension-2026-12-13`.

## Écart de chemins

Le plan et l'allocation ne sont pas présents aux chemins `training/data/...` sur `main` (réponses GitHub 404), mais ils existent sur la branche de plan indiquée ci-dessus. Ne pas présenter ces fichiers comme intégrés à main.

## Anomalie confirmée

La relecture du fichier du 13 décembre confirme que `CMCS-LOT0001-CAND-0101` est invalide :
- `tags` contient des caractères individuels au lieu d'une liste de tags normalisés ;
- le texte pédagogique est dans le message `user` ;
- le message `assistant` est vide.

Les candidats 0099, 0100, 0102, 0103 et 0104 ont une structure conversationnelle apparente, mais ne sont pas certifiés pour exactitude, confidentialité, unicité sémantique ou qualité pédagogique.

Le fichier du 12 décembre expose un schéma conforme en apparence pour les exemples relus, mais cette opération n'a pas effectué de validation exhaustive de ses 8 lignes ni de comparaison complète inter-branches.

## État des PR ouvertes

Les PR candidates précédemment créées (#59, #61, #63, #65, #67, #73, #75, #78, #79 et #80) sont encore ouvertes selon la recherche GitHub effectuée le 15 décembre. Il existe donc plusieurs PR candidates concurrentes pour LOT-0001. Elles ne doivent pas être additionnées sans déduplication par contenu et sans arbitrage des identifiants.

## Contrôles de cette exécution

- Lecture du registre officiel : réussie.
- Lecture du plan canonique sur sa branche : réussie.
- Lecture de l'allocation sur sa branche : réussie.
- Relecture du défaut 0101 : confirmé.
- Vérification du statut ouvert des PR : réussie.
- Audit exhaustif de toutes les branches et de tous les JSONL : non effectué.
- Déduplication exacte et quasi-doublons sur l'ensemble du dépôt : non effectuée.
- Embeddings, DLP/secrets, tests CI et revue experte : non effectués.

## Décision

- Nouveaux exemples produits : 0.
- Exemples nouvellement validés : 0.
- CAND-0101 : rejet temporaire, correction requise.
- Autres candidats : en attente, non crédités.
- Compteur officiel : 0/700 lots ; 0/700 000 exemples.
- Prochain lot : LOT-0001.

Aucune modification du registre, aucune modification du corpus d'entraînement et aucune fusion automatique.
