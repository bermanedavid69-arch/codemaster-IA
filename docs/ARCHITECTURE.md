# Architecture cible de CodeMaster AI

Ce document décrit une architecture de départ. Il ne signifie pas que les modules sont déjà développés.

## 1. Interface conversationnelle

Responsabilités :
- présenter une conversation naturelle ;
- afficher les réponses, extraits de code et résultats des outils ;
- permettre à l'utilisateur de joindre ou sélectionner un projet ;
- demander une validation avant les actions sensibles.

L'interface doit rester indépendante du moteur d'IA.

## 2. Orchestrateur

Le cœur de CodeMaster AI reçoit la demande, identifie le contexte, choisit les outils autorisés et organise les étapes de travail.

Il doit :
- distinguer une question, une analyse et une demande de modification ;
- établir un plan avant les tâches complexes ;
- suivre les actions et leurs résultats ;
- signaler les incertitudes et les échecs au lieu d'inventer une réussite.

## 3. Couche des modèles d'IA

Une interface commune doit permettre de connecter différents fournisseurs ou modèles sans réécrire l'application.

Les clés et paramètres sensibles restent dans la configuration locale ou dans un gestionnaire de secrets, jamais dans Git.

## 4. Mémoire et contexte des projets

La mémoire doit séparer :
- les préférences générales de l'utilisateur ;
- les informations propres à chaque projet ;
- les décisions techniques ;
- les tâches en cours et leur état.

L'utilisateur doit pouvoir consulter, corriger et supprimer les informations mémorisées.

## 5. Outils de développement

Les outils pourront progressivement permettre de :
- parcourir les fichiers d'un projet ;
- rechercher des symboles et des erreurs ;
- créer ou modifier des fichiers ;
- lire l'état Git et préparer des changements ;
- lancer des compilations et tests autorisés.

Toute écriture doit être limitée au projet explicitement sélectionné et être traçable.

## 6. Exécution isolée

Le code inconnu ne doit jamais être exécuté directement sur le système principal sans protection.

Prévoir un environnement isolé avec :
- limites de temps et de ressources ;
- accès réseau désactivé par défaut ;
- accès limité aux fichiers ;
- journalisation des commandes ;
- arrêt possible en cas de comportement anormal.

## 7. Amélioration contrôlée

Boucle envisagée :

1. recueillir un retour ou détecter un échec ;
2. analyser les journaux et identifier une cause probable ;
3. proposer une modification ;
4. créer une branche ou une sauvegarde ;
5. appliquer le changement dans un environnement de travail séparé ;
6. lancer les tests ;
7. présenter le diff et les résultats ;
8. demander l'approbation avant intégration.

L'assistant ne doit pas modifier silencieusement son propre cœur, ses règles de sécurité ou ses accès.

## 8. Qualité et observabilité

Prévoir des tests unitaires et d'intégration, des journaux compréhensibles, la gestion des erreurs et un historique des actions.

## Flux général

Demande utilisateur → Interface → Orchestrateur → Contexte et outils autorisés → Modèle(s) d'IA → Vérifications → Réponse et éventuelle validation utilisateur.
