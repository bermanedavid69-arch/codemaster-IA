# Architecture cible de CodeMaster AI

Ce document décrit une architecture de départ. Il ne signifie pas que les modules sont déjà développés.

## 1. Vue d'ensemble

CodeMaster AI suit une architecture modulaire, locale par défaut et extensible. Le modèle de langage ne commande jamais directement le système d'exploitation : il dialogue avec un orchestrateur qui valide chaque intention et passe par un moteur de permissions avant d'appeler un outil.

Flux principal :

Utilisateur → Interface → Orchestrateur → Mémoire et contexte → Fournisseur IA → Intention structurée → Moteur de permissions → Outil contrôlé → Vérification → Résultat.

## 2. Interface conversationnelle

Responsabilités :
- présenter une conversation naturelle ;
- afficher les réponses, extraits de code et résultats des outils ;
- permettre à l'utilisateur de sélectionner un projet ;
- demander une validation avant les actions sensibles ;
- montrer l'état réel du modèle et des tâches.

L'interface doit rester indépendante du moteur d'IA.

## 3. Orchestrateur

Le cœur de CodeMaster AI reçoit la demande, identifie le contexte, choisit les outils autorisés et organise les étapes de travail.

Il doit distinguer une question, une analyse et une demande de modification ; établir un plan pour les tâches complexes ; suivre les actions et leurs résultats ; signaler les incertitudes et les échecs au lieu d'inventer une réussite.

## 4. Couche des modèles d'IA

Une interface commune doit permettre de connecter différents fournisseurs ou modèles sans réécrire l'application. Ollama et un modèle Qwen local constituent le premier point de départ envisagé. Le fournisseur en ligne reste facultatif.

Les clés et paramètres sensibles restent dans la configuration locale ou dans un gestionnaire de secrets, jamais dans Git.

Détails : [Cerveau conversationnel](CERVEAU_CONVERSATIONNEL.md).

## 5. Politique conversationnelle

CodeMaster doit pouvoir discuter de sujets variés et distinguer l'étude théorique, l'analyse et l'exécution réelle. La liberté de discussion n'accorde jamais une permission d'agir sur un ordinateur, un réseau ou un service tiers.

Détails : [Politique conversationnelle](POLITIQUE_CONVERSATIONNELLE.md).

## 6. Mémoire et contexte des projets

La mémoire sépare les préférences générales, les informations propres à chaque projet, les décisions techniques, les tâches et les résumés de conversation. L'utilisateur doit pouvoir consulter, corriger, exporter et supprimer les informations mémorisées.

Détails : [Mémoire et contexte](MEMOIRE_ET_CONTEXTE.md).

## 7. Moteur de tâches et outils

Les outils pourront progressivement permettre de parcourir les fichiers d'un projet, rechercher des symboles et des erreurs, proposer des modifications, lire l'état Git, lancer des compilations et exécuter des tests autorisés.

Toute écriture doit être limitée au projet explicitement sélectionné et être traçable.

Détails : [Moteur de tâches et outils](MOTEUR_TACHES_ET_OUTILS.md).

## 8. Permissions et sécurité

Le modèle n'obtient aucun accès direct au terminal, au système de fichiers ou aux secrets. Les actions sont classées par niveau de risque. Les actions sensibles nécessitent une confirmation éclairée. L'exécution suit le principe du moindre privilège.

Détails : [Permissions et sécurité Windows](PERMISSIONS_ET_SECURITE.md).

## 9. Exécution isolée

Le code inconnu ne doit jamais être exécuté directement sur le système principal sans protection. Prévoir un environnement isolé avec limites de temps et de ressources, accès réseau désactivé par défaut, accès limité aux fichiers, journalisation des commandes et arrêt possible.

## 10. Amélioration contrôlée

Boucle envisagée : recueillir un retour ou détecter un échec ; analyser les journaux ; proposer une modification ; créer une branche ou sauvegarde ; appliquer le changement dans un environnement séparé ; lancer les tests ; présenter le diff et les résultats ; demander l'approbation avant intégration.

L'assistant ne doit pas modifier silencieusement son propre cœur, ses règles de sécurité ou ses accès.

Détails : [Auto-amélioration contrôlée](AUTO_AMELIORATION_CONTROLEE.md).

## 11. Qualité et observabilité

Prévoir des tests unitaires et d'intégration, des tests de sécurité, des journaux compréhensibles, la gestion des erreurs et un historique des actions.

## 12. Plan de réalisation

Consulter le [plan d'implémentation](PLAN_IMPLEMENTATION.md) et la [feuille de route](ROADMAP.md). Les documents sont des spécifications ; chaque fonction devra être implémentée et vérifiée avant d'être déclarée opérationnelle.
