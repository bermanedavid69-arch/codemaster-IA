# Feuille de route

Les étapes cochées indiquent que la conception ou le code correspondant existe. Les fonctions ne sont déclarées stables qu'après validation sur la machine Windows cible.

## Phase 0 — Fondations et conception

- [x] Créer le dépôt GitHub privé.
- [x] Définir la vision et l'architecture cible.
- [x] Documenter les modules et les exigences de sécurité.
- [x] Établir le plan d'implémentation.
- [x] Choisir le mode local par défaut avec Internet facultatif.
- [x] Définir Python, FastAPI et SQLite comme base initiale.

## Phase 1 — Cerveau conversationnel et fondations v0.2

- [x] Ajouter un fournisseur Ollama configurable.
- [x] Définir Qwen 2.5 1.5B comme modèle local par défaut.
- [x] Ajouter les instructions système conversationnelles.
- [x] Ajouter le contrôle de disponibilité du modèle.
- [x] Conserver l'historique des conversations dans SQLite.
- [x] Ajouter une mémoire structurée pour projets et éléments mémorisés.
- [x] Ajouter l'API de lecture et de recherche du workspace.
- [x] Ajouter la validation des chemins et les protections de fichiers sensibles.
- [x] Ajouter un journal local et des tests unitaires de sécurité.
- [x] Exécuter la CI GitHub : compilation Python et tests unitaires réussis sur la branche.
- [ ] Tester le démarrage et le dialogue depuis le PC Windows.

## Phase 2 — Compréhension des projets

- [x] Ajouter la sélection de projet dans l'interface web locale.
- [x] Injecter automatiquement les mémoires pertinentes dans le contexte (recherche lexicale initiale).
- [ ] Générer et actualiser un résumé d'architecture du projet.
- [ ] Ajouter l'import contrôlé de fichiers de référence.

## Phase 3 — Modifications supervisées

- [x] Générer des diffs de fichiers.
- [x] Ajouter un mécanisme de confirmation à usage unique et expiration.
- [x] Appliquer les modifications approuvées uniquement dans le workspace.
- [x] Créer des sauvegardes et un retour arrière contrôlé.
- [x] Journaliser chaque modification.

## Phase 4 — Exécution contrôlée

- [ ] Ajouter un environnement isolé (sandbox).
- [x] Ajouter un registre fermé d'outils et diagnostics autorisés, sans commande libre.
- [x] Ajouter des commandes prédéfinies avec approbation à usage unique.
- [x] Ajouter l'exécution des tests unittest du workspace après approbation.
- [ ] Ajouter compilation ciblée et limites CPU/RAM/réseau renforcées.

## Phase 5 — Agent et auto-amélioration

- [x] Ajouter la planification multi-étapes sous forme de plans persistants.
- [x] Ajouter les tâches persistantes, leurs étapes et leur état.
- [x] Proposer des améliorations via diff supervisé, sauvegarde et restauration.
- [ ] Créer automatiquement une branche Git dédiée aux propositions.
- [ ] Tester automatiquement chaque proposition avant de la présenter.
- [ ] Exiger une approbation avant fusion ou déploiement.
- [ ] Ajouter l'exécution autonome multi-étapes avec points de contrôle.

## Phase 6 — Interface, voix et extensions

- [x] Créer une interface web locale légère reliée à l'API et au modèle.
- [ ] Relier l'éventuelle interface de bureau existante (son code source doit être intégré au dépôt ou fourni).
- [x] Ajouter la dictée et la lecture vocale via les API du navigateur.
- [ ] Ajouter le contrôle graphique Windows avec permissions et confirmation.
- [ ] Étudier l'extension Android.

## Priorité

Les plans de tâches, commandes allowlistées avec approbation, outils de mémoire et voix navigateur sont codés sur la branche. À vérifier : CI du dernier commit, dialogue tool-calling avec Qwen 2.5 1.5B sur le PC Windows, tests du workspace et fonctionnement vocal réel. Les tâches autonomes, le sandbox et le contrôle GUI restent des chantiers séparés.
