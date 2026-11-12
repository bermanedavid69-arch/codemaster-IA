# Spécification — Moteur de tâches et outils

**Projet :** CodeMaster AI  
**Base technique envisagée :** Python et FastAPI  
**Statut :** spécification cible

## 1. Mission

Transformer une demande utilisateur en une suite d'étapes vérifiables, utiliser uniquement les outils enregistrés et présenter les résultats réels.

## 2. Pipeline d'exécution

1. Recevoir la demande.
2. Identifier l'objectif et le projet concerné.
3. Consulter le contexte et la mémoire utiles.
4. Décomposer le travail en étapes.
5. Déterminer les outils nécessaires.
6. Valider chaque appel avec le registre d'outils et le moteur de permissions.
7. Demander confirmation si nécessaire.
8. Exécuter avec limites de temps et de ressources.
9. Vérifier les résultats.
10. Présenter ce qui a été fait, échoué ou reste à faire.

## 3. Registre d'outils

Chaque outil doit déclarer :
- un identifiant stable ;
- une description ;
- un schéma de paramètres ;
- les permissions requises ;
- les ressources accessibles ;
- le caractère réversible ;
- les limites de temps et de sortie ;
- les tests associés.

Outils initiaux possibles :
- `list_directory` ;
- `read_text_file` ;
- `search_in_project` ;
- `create_file` ;
- `propose_file_patch` ;
- `apply_approved_patch` ;
- `git_status` ;
- `run_project_tests` ;
- `open_application`.

Ajouter progressivement les outils d'installation, de navigation graphique et d'accès réseau, chacun avec des permissions spécifiques.

## 4. Planification

Les tâches simples peuvent être exécutées en une étape si elles sont autorisées. Les tâches complexes doivent produire un plan lisible, avec étapes, dépendances et critères de réussite. L'utilisateur peut modifier ou interrompre le plan.

Ne pas lancer toutes les étapes d'un plan automatiquement si une étape ultérieure exige une confirmation.

## 5. Exécution locale

- Utiliser des processus séparés pour les commandes.
- Préférer des arguments structurés à une ligne de commande assemblée.
- Fixer un répertoire de travail explicite.
- Définir timeout, limites de sortie et arrêt du processus.
- Capturer les résultats.
- Utiliser un environnement isolé pour du code inconnu.
- Désactiver l'accès réseau par défaut dans les tests isolés.

## 6. Accès Internet facultatif

Le mode hybride fonctionne localement par défaut. Une fonction réseau doit être activée explicitement et limitée à un besoin identifié. Les requêtes réseau, téléchargements et publications sont journalisés. Les téléchargements sont inspectés avant toute exécution.

## 7. États d'une tâche

`proposed → awaiting_approval → running → verifying → completed`

États alternatifs : `rejected`, `cancelled`, `failed`, `needs_input`.

Chaque transition doit être persistée. Une tâche interrompue ne doit pas être relancée aveuglément si elle peut avoir produit des effets.

## 8. API interne indicative

- `POST /tasks/plan` : préparer un plan.
- `POST /tasks/{id}/approve` : approuver une action en attente.
- `POST /tasks/{id}/cancel` : demander l'arrêt.
- `GET /tasks/{id}` : consulter l'état.
- `GET /audit` : consulter le journal autorisé.

Les routes sont des propositions de conception, pas des endpoints déjà disponibles.

## 9. Critères d'acceptation

- Chaque action a un identifiant et un état.
- L'utilisateur peut annuler une tâche en cours lorsque techniquement possible.
- Les erreurs et codes de sortie sont conservés.
- Une action non autorisée n'atteint jamais le processus d'exécution.
- Le moteur vérifie le résultat au lieu de se fier à la seule réponse du modèle.
