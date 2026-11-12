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
- [ ] Exécuter et valider la CI GitHub.
- [ ] Tester le démarrage et le dialogue depuis le PC Windows.

## Phase 2 — Compréhension des projets

- [ ] Ajouter la sélection de projet dans l'interface.
- [ ] Injecter automatiquement les mémoires pertinentes dans le contexte.
- [ ] Générer et actualiser un résumé d'architecture du projet.
- [ ] Ajouter l'import contrôlé de fichiers de référence.

## Phase 3 — Modifications supervisées

- [ ] Générer des diffs de fichiers.
- [ ] Ajouter un mécanisme de confirmation à usage unique.
- [ ] Appliquer les modifications approuvées uniquement dans le workspace.
- [ ] Créer des sauvegardes et un retour arrière.
- [ ] Journaliser chaque modification.

## Phase 4 — Exécution contrôlée

- [ ] Ajouter un environnement isolé.
- [ ] Ajouter une liste d'outils et commandes autorisés.
- [ ] Ajouter limites de temps, ressources et accès réseau.
- [ ] Ajouter l'exécution de tests et compilations après approbation.

## Phase 5 — Agent et auto-amélioration

- [ ] Ajouter la planification multi-étapes.
- [ ] Ajouter les tâches persistantes et leur état.
- [ ] Proposer des corrections sur une branche Git séparée.
- [ ] Tester les changements automatiquement.
- [ ] Exiger une approbation avant fusion ou déploiement.

## Phase 6 — Interface, voix et extensions

- [ ] Relier l'interface graphique existante à l'API et au modèle.
- [ ] Ajouter la reconnaissance vocale et la synthèse vocale.
- [ ] Ajouter le contrôle graphique avec permissions.
- [ ] Étudier l'extension Android.

## Priorité

Stabiliser d'abord la conversation et les outils de lecture sur l'ordinateur limité en mémoire. Ne pas activer les modifications automatiques avant que les permissions, les sauvegardes et les tests soient fiables.
