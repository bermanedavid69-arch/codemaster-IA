# Plan d'implémentation de CodeMaster AI

**Version du document :** 1.0  
**Statut :** plan proposé, à valider au fil du développement

## 1. Contraintes de départ

- Application principalement destinée à Windows.
- Développement du moteur en Python.
- API locale avec FastAPI.
- Mémoire SQLite.
- Modèle local via Ollama par défaut, Qwen comme premier modèle testé.
- Connexion Internet facultative, jamais obligatoire pour les fonctions locales.
- Interface indépendante du fournisseur de modèle.
- Extension Android envisagée ultérieurement, sans la confondre avec l'application Windows.
- Développement et tests adaptés à une machine aux ressources limitées.

## 2. Structure cible indicative

```text
codemaster-IA/
├── engine/
│   ├── main.py
│   ├── api/
│   ├── orchestrator/
│   ├── providers/
│   ├── memory/
│   ├── tools/
│   ├── permissions/
│   ├── execution/
│   ├── audit/
│   └── config/
├── interface/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── security/
├── docs/
├── data/                 # données locales, non versionnées
├── .env.example          # noms de variables seulement, aucune clé
├── .gitignore
├── requirements.txt
└── README.md
```

Cette structure est une cible. Ne pas déplacer ou renommer les fichiers existants sans les avoir inspectés et sans préserver les commandes de démarrage actuelles.

## 3. Étapes de réalisation

### Étape 1 — Stabiliser le cerveau conversationnel

- Vérifier l'état d'Ollama et la liste des modèles.
- Vérifier le nom exact du modèle configuré.
- Tester une requête depuis l'interface graphique, pas seulement depuis le terminal.
- Centraliser la configuration du fournisseur.
- Gérer les états connecté, indisponible, délai dépassé et réponse invalide.

**Validation :** la même conversation fonctionne depuis l'interface et l'API, et le modèle affiché correspond au modèle réellement utilisé.

### Étape 2 — Séparer conversation et actions

- Ajouter un orchestrateur.
- Définir un schéma d'intention d'outil.
- Créer un registre d'outils.
- Faire en sorte que les réponses en texte libre ne soient jamais exécutées.

**Validation :** une demande de commande produit une proposition structurée et n'exécute rien sans autorisation.

### Étape 3 — Installer la mémoire

- Créer la base SQLite et les migrations.
- Isoler les données par projet.
- Enregistrer conversations, résumés, décisions et tâches.
- Ajouter consultation, export et suppression.

**Validation :** reprise d'un projet sans mélange de contexte.

### Étape 4 — Ajouter les outils de lecture

- Parcourir le dossier de projet sélectionné.
- Lire et rechercher des fichiers texte.
- Protéger les chemins et masquer les secrets.
- Journaliser les consultations sensibles.

**Validation :** impossible de lire un fichier hors périmètre.

### Étape 5 — Ajouter les modifications supervisées

- Préparer des diffs.
- Sauvegarder les fichiers concernés.
- Demander confirmation.
- Appliquer le patch validé.
- Vérifier le résultat.

**Validation :** toute écriture est traçable et réversible lorsque possible.

### Étape 6 — Ajouter l'exécution isolée

- Créer un environnement d'exécution limité.
- Ajouter timeout et limites de ressources.
- Désactiver le réseau par défaut.
- Exécuter les tests du projet et capturer les résultats.

**Validation :** un programme de test ne peut pas sortir de son périmètre autorisé.

### Étape 7 — Ajouter l'auto-amélioration

- Analyser les erreurs et retours.
- Produire des propositions de changements.
- Travailler sur une branche dédiée.
- Exécuter les tests et contrôles de sécurité.
- Présenter les résultats pour approbation.

**Validation :** aucune modification du cœur stable sans approbation.

### Étape 8 — Interface avancée et voix

- Améliorer l'interface de discussion.
- Ajouter l'historique et la sélection du projet.
- Ajouter progressivement reconnaissance et synthèse vocales.
- Tester les performances sur la machine cible.

**Validation :** l'interface indique clairement l'état du modèle, de la tâche et des confirmations.

## 4. Ordre de priorité

1. Fiabilité du modèle et de l'interface.
2. Séparation conversation / exécution.
3. Permissions et journalisation.
4. Mémoire de projet.
5. Lecture et recherche de fichiers.
6. Modifications avec diff et sauvegarde.
7. Exécution isolée et tests.
8. Auto-amélioration.
9. Voix et extensions.

## 5. Règles de développement

- Inspecter les fichiers existants avant toute modification.
- Faire une sauvegarde ou un commit avant un changement structurel.
- Effectuer une seule évolution vérifiable à la fois.
- Fournir des chemins et commandes Windows exacts.
- Ne pas déclarer une fonctionnalité terminée avant son test.
- Ne pas exposer les clés ou données personnelles dans GitHub.
- Garder le fonctionnement local disponible lorsque l'accès Internet est absent.

## 6. Définition de « terminé »

Une fonctionnalité est terminée uniquement si son code existe, ses tests pertinents passent, ses erreurs sont gérées, sa documentation est à jour et ses permissions ont été vérifiées.
