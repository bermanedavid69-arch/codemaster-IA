# CodeMaster Bridge pour Android

Application compagnon minimale qui demande au système Android de présenter son parcours officiel de déverrouillage via \`KeyguardManager.requestDismissKeyguard\`.

Elle ne lit, ne stocke et ne saisit aucun PIN, schéma ou mot de passe. Android conserve entièrement le contrôle de l'authentification biométrique ou par identifiant.

## Installation

Le workflow GitHub Actions de validation construit \`app-debug.apk\` et le publie comme artefact \`codemaster-android-bridge\`. Installe cet APK sur le téléphone, puis connecte le téléphone au PC avec le débogage USB autorisé.

Package : \`com.codemaster.bridge\`
Activité : \`com.codemaster.bridge/.MainActivity\`
Android minimum : 8.0 (API 26)

CodeMaster peut ensuite réveiller l'écran et lancer cette activité après confirmation explicite dans la conversation.
