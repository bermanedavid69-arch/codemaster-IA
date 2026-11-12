# Feuille de route

Les étapes ci-dessous sont des objectifs. Une étape ne sera considérée comme terminée qu'après vérification.

## Phase 0 — Fondations et conception

- [x] Créer le dépôt GitHub privé.
- [x] Définir la vision générale du projet.
- [x] Documenter l'architecture cible.
- [x] Établir une première feuille de route.
- [x] Choisir une architecture hybride : moteur local par défaut, accès Internet facultatif.
- [x] Définir les plateformes cibles : ordinateur et téléphone Android.
- [x] Choisir la plateforme initiale et les technologies : moteur Python, API FastAPI, mémoire SQLite.
- [x] Spécifier le cerveau conversationnel et la couche de fournisseurs.
- [x] Définir la politique conversationnelle.
- [x] Spécifier les permissions et la sécurité Windows.
- [x] Spécifier la mémoire et le contexte.
- [x] Spécifier le moteur de tâches et les outils.
- [x] Définir la boucle d'auto-amélioration contrôlée.
- [x] Établir un plan d'implémentation détaillé.
- [ ] Implémenter et tester les exigences minimales de sécurité.

## Phase 1 — Stabiliser l'assistant conversationnel minimal

- [ ] Vérifier la connexion réelle au modèle local depuis l'API et l'interface.
- [ ] Gérer les états connecté, indisponible, délai dépassé et réponse invalide.
- [ ] Mettre en place une interface de conversation stable.
- [ ] Connecter un modèle via une interface interchangeable.
- [ ] Gérer les erreurs, limites et secrets de configuration.

## Phase 2 — Compréhension des projets et mémoire

- [ ] Importer ou sélectionner un dossier de projet.
- [ ] Explorer les fichiers autorisés en lecture seule.
- [ ] Construire un résumé de l'architecture.
- [ ] Créer la mémoire SQLite avec séparation par projet.
- [ ] Ajouter consultation, correction, export et suppression des mémoires.

## Phase 3 — Assistance au code et modifications supervisées

- [ ] Expliquer et rechercher les erreurs.
- [ ] Proposer des modifications sous forme de diff.
- [ ] Créer et modifier des fichiers après autorisation.
- [ ] Intégrer Git et les sauvegardes.
- [ ] Journaliser les actions et leurs résultats.

## Phase 4 — Exécution isolée et vérification

- [ ] Exécuter des commandes dans un environnement isolé.
- [ ] Appliquer des limites de temps, de ressources et d'accès réseau.
- [ ] Lancer les tests et compilations.
- [ ] Lire et expliquer les résultats.
- [ ] Vérifier les changements avant leur intégration.

## Phase 5 — Amélioration contrôlée

- [ ] Collecter les retours et les erreurs.
- [ ] Proposer des améliorations mesurables.
- [ ] Tester les améliorations sur une branche séparée.
- [ ] Exiger une validation humaine avant intégration.

## Phase 6 — Interface avancée et voix

- [ ] Améliorer l'interface et l'historique.
- [ ] Ajouter la reconnaissance vocale.
- [ ] Ajouter la synthèse vocale.
- [ ] Évaluer les performances sur la machine cible.
- [ ] Étudier l'extension Android sans fragiliser le moteur Windows.

## Priorité produit

Construire d'abord un assistant fiable qui comprend les projets et aide réellement à coder. Ajouter l'automatisation avancée seulement lorsque les bases de sécurité et de test sont solides.
