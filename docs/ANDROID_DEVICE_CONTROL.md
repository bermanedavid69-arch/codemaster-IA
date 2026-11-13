# Contrôle Android depuis CodeMaster AI

## Comportement

La commande conversationnelle de déverrouillage suit obligatoirement deux étapes :

1. L'utilisateur demande de déverrouiller son téléphone.
2. CodeMaster explique qu'il peut réveiller l'écran et demander à Android d'afficher son authentification sécurisée, puis demande confirmation.
3. Une réponse affirmative dans la même conversation déclenche l'action ADB.
4. Une réponse négative annule l'action.

Une confirmation isolée dans une autre conversation ne déclenche rien. La demande en attente expire après cinq minutes.

## Authentification Android

L'application compagnon \`CodeMaster Bridge\` utilise l'API Android officielle \`KeyguardManager.requestDismissKeyguard\`. Elle demande au système d'afficher son interface de PIN, schéma, mot de passe ou biométrie. Android reste seul responsable de la vérification.

CodeMaster ne saisit, ne récupère et ne contourne aucun identifiant. L'application ne lit ni ne stocke les secrets d'authentification.

Si Bridge n'est pas installé, CodeMaster réveille seulement l'écran et indique comment installer l'application compagnon.

## Installation

1. Dans GitHub, ouvrir **Actions > CodeMaster validation** et télécharger l'artefact \`codemaster-android-bridge\`.
2. Installer \`app-debug.apk\` sur le téléphone Android.
3. Connecter le téléphone au PC en USB.
4. Activer les options développeur et le débogage USB, puis accepter l'autorisation RSA de cet ordinateur.
5. Installer Android Platform Tools (ADB) sur Windows.

Package : \`com.codemaster.bridge\`
Activité : \`com.codemaster.bridge/.MainActivity\`
Android minimum : 8.0 (API 26). Compatible avec Android 12.

ADB doit être dans le PATH ou accessible via \`ANDROID_HOME\`, \`ANDROID_SDK_ROOT\` ou le chemin standard \`%LOCALAPPDATA%\\Android\\Sdk\\platform-tools\\adb.exe\`.

## Précautions

- Un seul appareil Android autorisé doit être connecté : si plusieurs appareils sont détectés, aucune action n'est lancée.
- Un téléphone non autorisé ou hors ligne n'est pas manipulé.
- Le bouton d'action ne supprime ni ne désactive le verrouillage.
- Les tests automatisés simulent ADB. La validation réelle exige un téléphone connecté et autorisé ; elle ne peut pas être affirmée depuis GitHub Actions.
