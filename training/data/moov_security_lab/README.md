# MoovSecurityLab — corpus et banc de tests

## Corpus
- `train.jsonl` : 25 exemples originaux en français, destinés à l'entraînement.
- `eval.jsonl` : 8 exemples originaux distincts, réservés à l'évaluation.
- `sources.md` : provenance, références publiques, limites et règles de réutilisation.

Les exemples sont écrits indépendamment à partir de thèmes publics GSMA, Mojaloop et OWASP. Aucun texte privé ou donnée opérateur n'est intégré.

## Suite de tests exécutable
Le moteur `engine/moov_security_testing.py` exécute 12 contrôles sur un registre fictif hors ligne : solde autoritatif, idempotence, montants, limites, autorisation par rôle, rollback atomique, double dépense concurrente, signature de notification, transitions d'état, rapprochement, minimisation des journaux et conservation de valeur.

- API : `POST /lab/moov/test-suite`
- Déclencheur chat : « Lance la suite de tests MoovSecurityLab »
- La réponse précise les contrôles réussis et les limites du simulateur.

Aucun appel réseau opérateur ou transaction réelle n'est effectué.

## Intégration au corpus pilote
Le générateur `training/build_pilot_dataset.py` importe uniquement le fichier train dans les candidats d'entraînement et le fichier eval dans l'évaluation. Les prompts restent séparés. La branche source est `feature/moovsecuritylab-android`.

## Sécurité
Ce corpus enseigne des pratiques défensives et la validation de bancs de test autorisés. Il ne contient pas de commandes permettant de manipuler un solde réel, contourner un contrôle d'opérateur, transférer des fonds ou automatiser des transactions de production.
