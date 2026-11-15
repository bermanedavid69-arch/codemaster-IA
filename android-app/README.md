# CodeMaster Cyber — application Android

Cette application planifie une synchronisation toutes les 12 heures et une synchronisation immédiate à la demande. WorkManager utilise `NetworkType.CONNECTED` : Wi-Fi et données mobiles sont acceptés ; une tâche interrompue est réessayée au retour du réseau.

## Connexion initiale obligatoire
Le dépôt CodeMaster est privé. Pour éviter d'intégrer un secret dans l'APK, l'application utilise GitHub OAuth Device Flow. Créer une OAuth App GitHub, activer Device Flow, puis saisir son **Client ID public** dans l'application. Le jeton est chiffré avec Android Keystore et n'est pas écrit en clair dans les préférences.

Scopes : `repo` pour lire les Releases privées. Le jeton peut être révoqué depuis les paramètres GitHub ou par le bouton Déconnecter.

## Publication du modèle
La dernière GitHub Release doit contenir :
- `codemaster-mobile-manifest.json`
- le fichier GGUF indiqué dans `model_asset`

Exemple de manifeste :
```json
{
  "model_version": "2026.11.15.1",
  "model_asset": "codemaster-cyber-q4_k_m.gguf",
  "sha256": "HASH_SHA256_HEXADECIMAL",
  "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
  "specialization": "cybersecurity"
}
```

L'application télécharge l'asset via l'API GitHub authentifiée, vérifie SHA-256, puis active le fichier en mettant à jour atomiquement `files/models/active_model.json`. Elle conserve les anciens dossiers de modèles pour permettre un retour arrière manuel.

## Limites actuelles
Cette version synchronise et active un fichier GGUF vérifié. Elle n'embarque pas encore le runtime llama.cpp/NDK : le téléchargement du modèle ne signifie donc pas que l'inférence locale Android est déjà disponible. Android n'autorise pas une application ordinaire à s'installer silencieusement elle-même ; l'APK doit être installé une première fois par l'utilisateur. Les mises à jour du modèle, elles, sont automatiques.
