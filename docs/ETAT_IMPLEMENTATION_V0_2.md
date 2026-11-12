# État de l'implémentation — version 0.2

Cette version est une première tranche fonctionnelle. Elle ne prétend pas implémenter toutes les capacités prévues dans l'architecture.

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
- Script de démarrage Windows, dépendances et tests de sécurité automatisés.

## Routes API ajoutées ou disponibles

- `GET /health`
- `GET /model/status`
- `GET /security/policy`
- `GET /workspace?path=`
- `GET /workspace/read?path=nom-du-fichier`
- `POST /workspace/search`
- `GET /projects`
- `POST /projects`
- `GET /memory`
- `POST /memory`
- `DELETE /memory/{memory_id}`
- `GET /audit`
- `POST /chat`

La documentation interactive FastAPI est disponible sur `/docs` lorsque le serveur est lancé.

## Limites explicites

Cette version ne donne pas encore à l'IA la capacité de modifier des fichiers, lancer des commandes, installer des logiciels, contrôler la souris ou le clavier, naviguer sur Internet, parler à voix haute ou s'auto-modifier. Le module de permissions classe les risques, mais le flux complet de confirmation et d'exécution supervisée reste à développer.

Les mémoires structurées sont stockées et consultables, mais leur sélection automatique dans le contexte de chaque conversation reste à implémenter.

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
