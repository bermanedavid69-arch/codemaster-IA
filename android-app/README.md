# CodeMaster Cyber Android

## Compatibilité

- Application ID : `com.codemaster.cybersync`
- Android minimum : API 26 (Android 8.0)
- Android cible : API 35
- Le Samsung Galaxy Note 10 Plus sous Android 12 (API 31) est compatible avec ces niveaux SDK.

## Modes de conversation

Dans l'application, le sélecteur de moteur propose :

1. **Hybride : distant puis local** — utilise d'abord le moteur CodeMaster HTTPS (`POST /chat`). En cas d'échec de connexion, tente le serveur local llama.cpp.
2. **Moteur distant CodeMaster** — utilise uniquement le moteur HTTPS.
3. **Moteur local llama.cpp** — utilise l'API compatible OpenAI de llama.cpp à `/v1/chat/completions`.

Le moteur local par défaut est `http://localhost:8080`. Pour des raisons de sécurité, le trafic HTTP en clair n'est autorisé que vers `localhost`; les autres destinations doivent utiliser HTTPS.

## Limite importante de cette version

L'application sait dialoguer avec un serveur llama.cpp local, mais **elle n'embarque pas encore le runtime natif llama.cpp**. Le mode local nécessite donc qu'un serveur llama.cpp soit déjà lancé sur le téléphone et écoute sur le port configuré. Le téléchargement d'un fichier GGUF par la synchronisation GitHub ne lance pas à lui seul le modèle. L'intégration native du moteur et le démarrage automatique du modèle restent à réaliser et à tester avant de promettre un fonctionnement hors connexion immédiat.

## Synchronisation du modèle

- GitHub OAuth Device Flow.
- Jeton GitHub chiffré dans Android Keystore.
- Téléchargement d'un GGUF depuis la dernière Release.
- Vérification SHA-256 avant activation.
- Activation du pointeur de modèle par remplacement atomique lorsque le système de fichiers le permet.
- L'ancien pointeur actif est préservé si l'activation échoue.
- Les erreurs permanentes et les tentatives de synchronisation sont bornées pour éviter une boucle infinie en arrière-plan.

## Diagnostic et compilation

Lancer :

```bash
python3 android-app/tools/android_repair.py --self-test
python3 android-app/tools/android_repair.py --project android-app --attempts 3
python3 android-app/tools/android_repair.py --project android-app --attempts 1 --device-diagnostics
```

Le script :
- vérifie Java, Gradle, Android SDK, Build Tools et la configuration Gradle ;
- répare uniquement l'attribut `android:exported` manquant sur une activité launcher, après sauvegarde ;
- relance les erreurs transitoires connues avec un nombre maximal de tentatives ;
- conserve les journaux et un rapport JSON ;
- peut, en option, relancer une application déjà installée via ADB et capturer logcat avec `--device-diagnostics` (n'installe ni ne désinstalle rien) ;
- ne réécrit pas automatiquement le code Java en cas d'erreur de compilation déterministe : il s'arrête et conserve le diagnostic pour éviter de casser une fonction qui marche.

## Validation requise avant installation

Une compilation verte ne suffit pas. Vérifier également :
- présence et intégrité de `app-debug.apk` ;
- installation sur Android 12 ;
- ouverture et conservation de l'application ;
- connexion au moteur HTTPS ;
- réponse du mode local avec un serveur llama.cpp réel ;
- bascule hybride après indisponibilité du moteur distant ;
- synchronisation GGUF et conservation du modèle actif après un échec de téléchargement.
