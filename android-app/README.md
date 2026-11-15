# CodeMaster Cyber — application Android

L'application propose une interface de chat avec historique local, identifiant de conversation persistant et connexion au moteur CodeMaster via HTTPS. Elle conserve également la connexion GitHub et la synchronisation du modèle.

## Chat

1. Démarrer le moteur FastAPI CodeMaster (`engine/main.py`) sur un ordinateur ou serveur accessible depuis le téléphone.
2. Configurer une adresse HTTPS publique ou privée joignable par le téléphone et terminant sur le moteur (par exemple un reverse proxy HTTPS vers le port 8000).
3. Dans l'application, saisir cette URL, puis envoyer un message.
4. Si le moteur est configuré avec `CODEMASTER_API_KEY`, saisir la même clé dans le champ dédié. Le serveur vérifie `Authorization: Bearer <clé>`.

Ne pas exposer directement le port du moteur sur Internet sans HTTPS et clé API. Le moteur Ollama doit être accessible au serveur CodeMaster, pas directement au téléphone. Le chat actuel est connecté au moteur distant : il ne prétend pas exécuter localement le GGUF sur le téléphone.

## Connexion GitHub et mises à jour

Le dépôt CodeMaster est privé. Créer une OAuth App GitHub, activer Device Flow, puis saisir son **Client ID public** dans l'application. Le jeton est chiffré avec Android Keystore.

Scopes : `repo` pour lire les Releases privées. Le jeton peut être révoqué depuis GitHub ou par le bouton Déconnecter.

La synchronisation utilise WorkManager avec `NetworkType.CONNECTED` : Wi-Fi et données mobiles sont acceptés. Elle vérifie périodiquement les Releases, reprend après le retour du réseau, contrôle le SHA-256 et active seulement le modèle vérifié.

## Manifeste mobile attendu

La dernière GitHub Release doit contenir `codemaster-mobile-manifest.json` et le GGUF nommé dans `model_asset`.

```json
{
  "model_version": "2026.11.15.1",
  "model_asset": "codemaster-cyber-q4_k_m.gguf",
  "sha256": "HASH_SHA256_HEXADECIMAL",
  "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
  "specialization": "cybersecurity_defensive_authorized_audit"
}
```

Android n'autorise pas une application ordinaire à s'installer silencieusement elle-même : l'APK doit être installé une première fois par l'utilisateur. Les modèles, eux, peuvent être téléchargés et activés automatiquement.
