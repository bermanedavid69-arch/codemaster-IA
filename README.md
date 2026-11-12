# CodeMaster AI

**Assistant intelligent de développement informatique, conversationnel et évolutif.**

CodeMaster AI est un assistant local-first conçu pour comprendre les demandes, accompagner le développement logiciel et, progressivement, réaliser des tâches informatiques avec un contrôle explicite de l'utilisateur.

## Documentation

- [Architecture générale](docs/ARCHITECTURE.md)
- [Feuille de route](docs/ROADMAP.md)
- [Plan d'implémentation](docs/PLAN_IMPLEMENTATION.md)
- [Cerveau conversationnel](docs/CERVEAU_CONVERSATIONNEL.md)
- [Politique conversationnelle](docs/POLITIQUE_CONVERSATIONNELLE.md)
- [Permissions et sécurité](docs/PERMISSIONS_ET_SECURITE.md)
- [Mémoire et contexte](docs/MEMOIRE_ET_CONTEXTE.md)
- [Moteur de tâches et outils](docs/MOTEUR_TACHES_ET_OUTILS.md)
- [Auto-amélioration contrôlée](docs/AUTO_AMELIORATION_CONTROLEE.md)
- [État de l'implémentation v0.2](docs/ETAT_IMPLEMENTATION_V0_2.md)

## Première implémentation

La branche `feature/implementation-foundations` ajoute :
- intégration Ollama avec Qwen 2.5 1.5B par défaut ;
- orchestrateur de tool calling Ollama avec registre fermé d'outils autorisés ;
- diagnostics système prédéfinis (version Python, modèles Ollama, état Git) sans commande shell libre ;
- interface web locale légère avec conversation, sélection de projet, aperçu des diffs, confirmation et restauration ;
- instructions conversationnelles et vérification du modèle ;
- mémoire SQLite des conversations, projets et mémoires structurées ;
- lecture, liste et recherche de fichiers dans un workspace limité ;
- prévisualisation des modifications avec diff, confirmation à usage unique, sauvegarde et restauration ;
- outils que le modèle peut appeler pour explorer le workspace et préparer un changement, sans pouvoir l'appliquer lui-même ;
- sélection de mémoires pertinentes et injection dans le contexte du chat ;
- protection des chemins et journal local ;
- API FastAPI et tests de sécurité.

**Important :** les modifications de fichiers sont maintenant disponibles uniquement via le flux supervisé de l'API : prévisualisation, confirmation explicite, sauvegarde et restauration. L'exécution de commandes, l'installation de logiciels, le contrôle graphique, la voix et l'auto-amélioration ne sont pas encore activés.

## Installation Windows

Prérequis : Python 3.10+, Git et Ollama.

```bat
ollama pull qwen2.5:1.5b
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
start.cmd
```

Puis ouvrir l'interface : http://127.0.0.1:8000

Documentation API : http://127.0.0.1:8000/docs

Le modèle peut être remplacé avec la variable d'environnement `CODEMASTER_OLLAMA_MODEL`. Le workspace par défaut est le dossier `workspace` à la racine du dépôt.

## Principes

1. Le modèle ne possède pas d'accès direct au système.
2. Les conversations et les actions réelles sont séparées.
3. Les fichiers consultables sont limités au workspace.
4. Les secrets ne doivent jamais être déposés dans Git.
5. Les modifications futures devront être prévisualisées, autorisées et journalisées.
6. Une fonctionnalité n'est déclarée opérationnelle qu'après tests.

## Dépôt

Projet indépendant : assistant conversationnel et évolutif.
