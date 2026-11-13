# CodeMaster AI Engine — V0.2.1

Moteur conversationnel local-first basé sur FastAPI, SQLite et Ollama.

## Prérequis
- Windows 10/11 64 bits
- Python 3.10 ou supérieur accessible avec `py`
- Ollama installé et démarré
- Un modèle téléchargé, par exemple `qwen2.5:1.5b`

## Configuration
Copie `.env.example` vers `.env`, puis vérifie le nom exact du modèle installé avec :

```cmd
ollama list
```

Définis ensuite `CODEMASTER_OLLAMA_MODEL` dans `.env` avec le nom exact retourné par cette commande. Le moteur charge automatiquement ce fichier au démarrage.

Les réglages par défaut sont volontairement modérés pour les ordinateurs disposant de peu de mémoire. Ils peuvent être ajustés dans `.env`.

## Démarrage sous Windows
Depuis CMD :

```cmd
cd /d "%USERPROFILE%\Documents\codemaster-IA\engine"
start.cmd
```

API : `http://127.0.0.1:8000`
Documentation : `http://127.0.0.1:8000/docs`
État du moteur et du modèle : `http://127.0.0.1:8000/health`

## Conversation
La route `POST /chat` accepte `message` et un `conversation_id` facultatif. Réutilise le même identifiant pour poursuivre un fil ; un nouvel identifiant démarre une nouvelle conversation.

La mémoire conserve les messages dans SQLite. Le constructeur de contexte ajoute un prompt système, garde les échanges récents et limite la taille envoyée au modèle. Le fichier `.env` est chargé automatiquement.

Tests du contexte conversationnel :

```cmd
py -m unittest discover -s tests -v
```

## Apprentissage autonome à la demande

Consulte [STUDY_ENGINE.md](STUDY_ENGINE.md). Depuis l'interface Windows, ouvre l'onglet
« Apprentissage », saisis un sujet et choisis un niveau. Dans la conversation, les commandes
explicites « Apprends-moi … », « Étudie … » ou « Forme-toi sur … » lancent aussi un projet.
Les cours et leurs sources sont conservés dans SQLite et peuvent enrichir les conversations
ultérieures. Ce mécanisme est documentaire (RAG) : il ne modifie pas les poids du modèle et
ne lance aucun entraînement.

## Limites actuelles
- Un seul fournisseur : Ollama local.
- Pas encore de réponse en streaming.
- Pas encore de mémoire sémantique ou de résumé automatique des longues conversations.
- Aucun accès aux fichiers, au terminal ou aux applications de Windows n'est activé.
- Le statut de `/health` confirme la disponibilité d'Ollama et la présence du modèle ; il ne garantit pas la qualité de ses réponses.
