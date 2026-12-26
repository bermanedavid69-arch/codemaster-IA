# Audit ciblé des candidats LOT-0001 — 2026-12-26

## Décision
Aucun lot de 1 000 exemples n'est proposé ni crédité. Le registre officiel reste à 0/700 lots et 0/700 000 exemples; prochain lot LOT-0001.

## Références canoniques relues
- Registre: `training/VALIDATED_BATCH_REGISTER.md` sur `main`; SHA blob `3c17db479032041611c1f4599459b50afa433b15`.
- Plan: `training/data/CYBERSECURITY_CORPUS_PLAN.md` sur `plan/cybersecurity-corpus-700k-2026-11-26`; SHA blob `bdd585a2b0dde2dc3a461de98907949171293044`.
- Allocation: `training/data/corpus_700k_allocation.json` sur la branche du plan; la définition réserve LOT-0001 au volet portefeuille Mobile Money.

## Inventaire récupéré
Onze branches d'extension ont été interrogées individuellement et leurs fichiers candidats distants récupérés:
- 2026-12-02: 30 lignes
- 2026-12-03: 12 lignes
- 2026-12-04: 12 lignes
- 2026-12-05: 12 lignes
- 2026-12-12: 8 lignes
- 2026-12-13: 6 lignes
- 2026-12-17: 6 lignes
- 2026-12-18: 6 lignes
- 2026-12-19: 6 lignes
- 2026-12-20: 6 lignes
- 2026-12-22: 6 lignes

Total observé: 110 lignes sur 11 fichiers/branches. Les identifiants vont de `CMCS-LOT0001-CAND-0025` à `CMCS-LOT0001-CAND-0134`; les 110 IDs sont uniques et continus dans cet échantillon.

## Contrôles effectués sur les 110 lignes
- Erreurs de parsing JSON: 0.
- Champs canoniques absents: 0.
- Identifiants dupliqués dans l'échantillon: 0.
- Prompts exactement dupliqués après concaténation/trim: 0.
- Réponses exactement dupliquées après concaténation/trim: 0.
- Statut de revue: les 110 déclarent `pending_human_review`.
- Split: les 110 sont `train_candidate`.
- Défaut de conversation détecté: 1.

### Défaut à corriger
`CMCS-LOT0001-CAND-0101` (fichier du 2026-12-13, ligne 3) contient un message `assistant` sans champ `content`. Il ne satisfait donc pas le contrat conversationnel et doit être corrigé dans sa branche source avant toute consolidation.

Résultat structurel: 109/110 conversations conformes au contrôle minimal des rôles et contenus; 1 rejet structurel dans cet échantillon. Les 110 enregistrements restent candidats et aucun n'est crédité.

## Références techniques publiques consultées le 2026-12-26
- OWASP Webhook Security Cheat Sheet: authentification des callbacks, horodatage et identifiant authentifiés, déduplication persistante, idempotence, validation de schéma, limites de débit, traitement asynchrone et journalisation minimisée.
  https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html
- OWASP Third Party Payment Gateway Integration Cheat Sheet: vérification de l'état de paiement côté serveur, correspondance montant/devise/commande, authentification des callbacks et idempotence des effets métier.
  https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html
- OWASP WSTG — Inbound Webhooks (WSTG-APIT-09): liaison du tenant et de l'objet, traitement des événements répétés/concurrents, invalidation après révocation ou rotation.
  https://wstg.owasp.org/latest/16-API_Testing/09-Inbound_Webhooks/

Ces sources sont des critères de conception/revue; elles ne constituent pas une revue technique des candidats.

## Contrôles non effectués / limites
- Pas de comparaison exhaustive contre tous les fichiers de `main`, toutes les PR et toutes les branches du dépôt.
- Pas de déduplication par empreinte de fichier ou conversation sur le dépôt entier.
- Pas de similarité lexicale inter-exemples ni de recherche de voisins par embeddings.
- Pas de scan DLP spécialisé ni de validation exhaustive de secrets/données personnelles.
- Pas de revue technique indépendante, seconde revue des cas à fort impact, audit de licences ou validation humaine.
- Les branches d'extension sont ciblées par nom et ne représentent pas une exploration exhaustive de tout l'historique Git.

## Compteur
- Lots acceptés: 0/700.
- Exemples crédités: 0/700 000.
- Candidats récupérés dans cet audit: 110.
- Conformes au contrôle minimal de conversation: 109.
- Rejets structurels identifiés: 1 (`CMCS-LOT0001-CAND-0101`).
- Décision: conserver les candidats en quarantaine/revue; ne pas avancer le compteur.

Aucune modification de `main`, aucune fusion et aucun entraînement.
