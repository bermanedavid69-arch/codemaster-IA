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
- [Perception écran et orchestration v0.6](docs/V06_PERCEPTION_ORCHESTRATION.md)
- [Exécution locale v0.7](docs/V07_EXECUTION_LOCALE.md)
- [Cybersécurité défensive v0.8](docs/V08_CYBERSECURITE.md)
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
- plans de tâches persistants que le modèle peut créer et que l'utilisateur peut suivre étape par étape ;
- commandes prédéfinies (Python, Ollama, Git, tests) avec jeton à usage unique et confirmation explicite ;
- agent Windows supervisé : ouverture d'applications, d'URL et de raccourcis du menu Démarrer, fermeture douce de fenêtres, création de dossiers, copie/déplacement/renommage et mise à la Corbeille de fichiers, installation winget, tests, inspection UI Automation, clics ciblés et saisie dans des champs ; chaque action réelle nécessite une approbation distincte ;
- inventaire local des applications du menu Démarrer et des processus Windows ;
- spécialisation cybersécurité défensive : audit local Windows en lecture seule (pare-feu, Defender, ports locaux en écoute) et empreinte SHA-256 des fichiers du workspace ; aucun scan distant ni test d'exploitation ;
- installation d'un paquet Python uniquement après confirmation explicite ; le paquet peut exécuter du code pendant l'installation ;
- proposition d'auto-amélioration via un diff, puis sauvegarde, application et restauration par le moteur supervisé ;
- recherche, modification et suppression des mémoires structurées ;
- dictée vocale et lecture des réponses via les fonctions vocales du navigateur lorsqu'elles sont prises en charge ;
- protection des chemins et journal local ;
- API FastAPI et tests unitaires.

**Limites :** aucune commande shell arbitraire n'est accessible au modèle. L'auto-amélioration réelle est limitée à un fichier autorisé par proposition, sur une branche Git isolée, avec tests et restauration en cas d'échec ; les fichiers de sécurité et d'exécution sont protégés. Le modèle Qwen 1.5B est textuel : la compréhension d'écran passe par OCR local et UI Automation, pas par vision directe des pixels. L'OCR exige des dépendances Python optionnelles et le moteur Tesseract Windows. Les plans de tâches sont persistants mais leur exécution reste supervisée, étape par étape. Les propositions d'auto-amélioration ne s'appliquent jamais seules. La dictée vocale dépend du navigateur et peut nécessiter une connexion Internet selon son moteur. Le contrôle souris/clavier Windows, l'environnement sandbox, les tâches autonomes en arrière-plan et la connexion à l'ancienne interface de bureau restent à développer.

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

Le modèle de conversation peut être remplacé avec `CODEMASTER_OLLAMA_MODEL`. Le modèle code facultatif utilisé uniquement lors d'une demande d'auto-amélioration est défini par `CODEMASTER_CODER_MODEL` (par défaut `qwen2.5-coder:1.5b`). Installe-le avec `ollama pull qwen2.5-coder:1.5b` si tu souhaites activer cette fonction. Le workspace par défaut est le dossier `workspace` à la racine du dépôt.

## Principes

1. Le modèle ne possède pas d'accès direct au système.
2. Les conversations et les actions réelles sont séparées.
3. Les fichiers consultables sont limités au workspace.
4. Les secrets ne doivent jamais être déposés dans Git.
5. Les modifications futures devront être prévisualisées, autorisées et journalisées.
6. Une fonctionnalité n'est déclarée opérationnelle qu'après tests.

## Dépôt

Projet indépendant : assistant conversationnel et évolutif.
