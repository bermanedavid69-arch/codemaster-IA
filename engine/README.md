# CodeMaster AI Engine — V0.1

Premier socle exécutable du moteur local-first.

## Prérequis
- Windows 10/11 64 bits
- Python 3.10 ou supérieur accessible avec `py`
- Git

## Mise à jour du code
Depuis le dossier du dépôt :

```cmd
git pull origin main
```

## Démarrage sous Windows
Dans CMD :

```cmd
cd /d "%USERPROFILE%\Documents\codemaster-IA\engine"
start.cmd
```

Le script crée un environnement Python, installe les dépendances et démarre l'API sur `http://127.0.0.1:8000`.

Documentation interactive : `http://127.0.0.1:8000/docs`
Vérification : `http://127.0.0.1:8000/health`

## État actuel
- API FastAPI avec routes `/health` et `/chat`.
- Historique des conversations enregistré dans SQLite.
- Adaptateur Ollama facultatif pour un modèle local.
- Aucun accès aux fichiers de projets ni exécution de commandes activés à ce stade.
- Aucun fournisseur cloud configuré à ce stade.

Sans modèle Ollama configuré, l'API répond explicitement que le modèle reste à connecter : le moteur est amorcé, mais ce n'est pas encore un assistant IA complet.
