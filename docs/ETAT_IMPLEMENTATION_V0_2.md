# État de l'implémentation — version 0.3

Cette version ajoute les premières actions supervisées et une sélection automatique de mémoires. Elle ne prétend pas implémenter toutes les capacités prévues dans l'architecture.

## Fonctionnalités ajoutées dans cette branche

- Instructions système conversationnelles en français et multilingues.
- Fournisseur Ollama avec modèle local par défaut `qwen2.5:1.5b`.
- Vérification de l'état du serveur Ollama et de la présence du modèle.
- API de santé et de statut du modèle.
- Mémoire SQLite des conversations existante, conservée.
- Tables et API pour les projets et les mémoires structurées.
- Dossier de travail dédié, configurable.
- Outils de lecture, de liste et de recherche limités au dossier de travail.
- Protection contre les chemins hors périmètre, les traversées de dossiers, certains fichiers secrets et les liens symboliques sortant du workspace.
- Journal local des opérations de lecture et de gestion mémoire.
- Classification initiale des niveaux de risque.
- Orchestrateur Ollama avec liste fermée d'outils : lister, lire, rechercher, diagnostiquer et préparer un diff.
- Diagnostics locaux prédéfinis : version Python, modèles Ollama et état Git d'un dossier autorisé ; aucune commande libre n'est acceptée.
- Prévisualisation des créations et modifications de fichiers texte avec diff.
- Confirmation à usage unique, expiration après 10 minutes et détection des changements concurrents.
- Sauvegarde avant écriture, application atomique et restauration contrôlée.
- Journalisation des prévisualisations, applications et restaurations.
- Recherche lexicale de mémoires pertinentes injectées dans le contexte du chat, avec filtre de projet.
- Script de démarrage Windows, dépendances et tests de sécurité automatisés.

## Routes API ajoutées ou disponibles

- `GET /` — interface web locale.
- `GET /health`
- `GET /model/status`
- `GET /security/policy`
- `GET /workspace?path=`
- `GET /workspace/read?path=nom-du-fichier`
- `POST /workspace/search`
- `POST /actions/preview`
- `POST /actions/apply`
- `POST /actions/{action_id}/rollback`
- `GET /projects`
- `POST /projects`
- `GET /memory`
- `POST /memory`
- `DELETE /memory/{memory_id}`
- `GET /audit`
- `POST /chat`

L'interface utilisateur est disponible sur `/`. La documentation interactive FastAPI est disponible sur `/docs` lorsque le serveur est lancé.

## Limites explicites

Le modèle peut appeler automatiquement les outils de lecture et préparer des modifications de fichiers texte. L'application des changements reste séparée et exige le jeton de confirmation. Une interface web locale légère est maintenant fournie à `/`. Si l'utilisateur possède une autre interface de bureau séparée, son code source reste nécessaire pour la connecter sans la remplacer. L'exécution de commandes, l'installation de logiciels, le contrôle de la souris ou du clavier, la navigation Web, la voix et l'auto-amélioration restent à développer.

La mémoire est injectée par correspondance lexicale simple. Une mémoire sémantique plus robuste, les résumés automatiques et la gestion des préférences restent à développer. Les actions de création/modification sont limitées au workspace, aux extensions texte autorisées et à des dossiers parents déjà existants.

## Mise en route Windows

1. Installer Python 3.10 ou plus récent.
2. Installer Ollama et télécharger le modèle avec `ollama pull qwen2.5:1.5b`.
3. À la racine du dépôt, créer l'environnement : `py -m venv .venv`.
4. Installer les dépendances : `.venv\\Scripts\\python.exe -m pip install -r requirements.txt`.
5. Lancer `start.cmd`.
6. Ouvrir `http://127.0.0.1:8000/docs`.

Si le modèle installé porte un autre nom, définir la variable d'environnement `CODEMASTER_OLLAMA_MODEL` avant de lancer le programme.

## Vérification

La CI GitHub compile les modules Python et lance les tests unitaires sur chaque push et pull request. La branche doit être fusionnée uniquement après lecture du résultat de la CI et vérification sur le PC Windows cible.
