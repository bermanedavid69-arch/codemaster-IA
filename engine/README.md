# CodeMaster AI Engine — hybride local/cloud

Le moteur expose une véritable API de conversation. Chaque message est transmis à un modèle configuré : Ollama en local ou une API distante compatible avec le format Chat Completions. Aucun texte de réponse fictif n'est généré par le serveur.

## Installation Windows

Depuis CMD :

```cmd
cd /d "%USERPROFILE%\\Documents\\codemaster-IA\\engine"
start.cmd
```

Le script prépare l'environnement et démarre FastAPI sur `http://127.0.0.1:8000`.

Pour Ollama, télécharge au préalable le modèle configuré, par défaut :

```cmd
ollama pull qwen2.5:1.5b
```

## Configuration

Copie `.env.example` vers un fichier de configuration local et définis les variables d'environnement avant de lancer le serveur. Pour le cloud, renseigne l'URL de base compatible, la clé API et le nom exact du modèle. Ne publie jamais la clé dans GitHub.

## API

- `GET /health` : état du moteur et présence de la configuration des fournisseurs.
- `POST /chat` : conversation réelle avec le modèle.

Exemple :

```json
{
  "message": "Bonjour CodeMaster, présente-toi.",
  "mode": "local"
}
```

Modes acceptés : `local`, `cloud`, `auto`. Le mode auto tente Ollama en premier puis le cloud si celui-ci est configuré. La réponse fournit `conversation_id`, `reply`, `mode` et `model`. Réutilise `conversation_id` au message suivant pour conserver le contexte SQLite.

Documentation API : `http://127.0.0.1:8000/docs`.

## Limites honnêtes de cette étape

Cette version connecte réellement le backend au modèle et conserve le contexte des échanges. Elle ne prouve pas encore que l'interface graphique existante appelle correctement `POST /chat` : l'intégration UI et un test de bout en bout sur le PC restent nécessaires. Les outils qui modifient le système ne sont pas activés par cette étape.
