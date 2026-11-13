# CodeMaster AI

**Assistant conversationnel généraliste spécialisé en cybersécurité.**

CodeMaster AI place la conversation naturelle et la cybersécurité au cœur de son architecture. Il accompagne l'apprentissage, l'analyse défensive, les audits autorisés, la réponse à incident et la sécurisation des systèmes, applications et réseaux.

La programmation, le développement logiciel et les autres domaines constituent des capacités complémentaires qui viendront après ces deux priorités.

## Objectifs

- Dialoguer naturellement et comprendre les besoins exprimés.
- Analyser un projet et son architecture avant de proposer des changements.
- Lire, créer et modifier des fichiers de code avec une traçabilité claire.
- Expliquer les erreurs et proposer des corrections vérifiables.
- Exécuter des tests dans un environnement contrôlé lorsque les outils le permettent.
- Conserver une mémoire structurée des projets, décisions et préférences utiles.
- Proposer des améliorations à partir des retours et des résultats des tests.

## Principes de conception

1. **Sécurité d'abord :** protéger les clés, données et fichiers de l'utilisateur.
2. **Validation :** tester les changements avant de les considérer comme fiables.
3. **Contrôle humain :** aucune modification risquée ou auto-amélioration importante sans validation explicite.
4. **Traçabilité :** sauvegardes, historique des changements et possibilité de retour arrière.
5. **Modularité :** séparer l'interface, l'orchestration, la mémoire, les modèles et les outils.
6. **Indépendance :** CodeMaster AI est un projet autonome qui peut utiliser différents fournisseurs de modèles via une couche d'intégration.
7. **Local d'abord :** le modèle local est privilégié ; Internet reste facultatif.

## Documentation technique

### Vision et conception générale
- [Architecture générale](docs/ARCHITECTURE.md)
- [Feuille de route](docs/ROADMAP.md)
- [Plan d'implémentation détaillé](docs/PLAN_IMPLEMENTATION.md)

### Modules fonctionnels
- [Cerveau conversationnel et fournisseurs de modèles](docs/CERVEAU_CONVERSATIONNEL.md)
- [Politique conversationnelle et liberté intellectuelle](docs/POLITIQUE_CONVERSATIONNELLE.md)
- [Permissions et sécurité Windows](docs/PERMISSIONS_ET_SECURITE.md)
- [Mémoire et contexte](docs/MEMOIRE_ET_CONTEXTE.md)
- [Moteur de tâches et outils](docs/MOTEUR_TACHES_ET_OUTILS.md)
- [Auto-amélioration contrôlée](docs/AUTO_AMELIORATION_CONTROLEE.md)
- [Modèle spécialisé CodeMaster 1B et pipeline d'entraînement](docs/MODELE_PERSONNALISE.md)
- [Spécialité cybersécurité CodeMaster](docs/CYBERSECURITE_CODEMASTER.md)\n- [Contrat d'intégration de la fenêtre Windows](docs/INTERFACE_GRAPHIQUE_API.md)\n- [Plan d'entraînement GPU gratuit](training/CLOUD_GPU_AUTOMATION.md)

## État du projet

**Phase actuelle :** fondations, conception et stabilisation du moteur conversationnel.

Les documents décrivent la cible et les exigences ; ils ne signifient pas que toutes les fonctions sont déjà développées. Une fonctionnalité sera considérée opérationnelle uniquement après implémentation et tests.

## Sécurité

Ne jamais déposer de mots de passe, clés API, jetons d'accès, fichiers `.env`, clés privées ou données personnelles dans ce dépôt.
