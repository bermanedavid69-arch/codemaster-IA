# Contrôle Android depuis CodeMaster AI

## Comportement

La commande conversationnelle de déverrouillage suit obligatoirement deux étapes :

1. L'utilisateur demande de déverrouiller son téléphone.
2. CodeMaster explique qu'il peut réveiller l'écran, précise que l'authentification Android reste obligatoire et demande confirmation.
3. Une réponse affirmative dans la même conversation déclenche l'action ADB.
4. Une réponse négative annule l'action.

Une confirmation isolée dans une autre conversation ne déclenche rien. La demande en attente expire après cinq minutes.

## Limite de sécurité Android

CodeMaster ne saisit, ne récupère et ne contourne aucun PIN, schéma, mot de passe ou contrôle biométrique. L'action implémentée envoie uniquement `KEYCODE_WAKEUP` à l'appareil sélectionné. L'écran de verrouillage reste protégé et l'utilisateur effectue lui-même l'authentification.

## Prérequis

- Android Platform Tools (ADB) installés sur Windows.
- Téléphone connecté en USB.
- Options développeur et débogage USB activés.
- Autorisation RSA de cet ordinateur acceptée sur le téléphone.
- Un seul appareil Android autorisé connecté pour éviter toute ambiguïté.

ADB doit être dans le PATH ou accessible via `ANDROID_HOME`, `ANDROID_SDK_ROOT` ou le chemin standard `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`.

## Vérification

Les tests unitaires vérifient le flux de confirmation, l'annulation, l'absence d'action sans confirmation et le refus d'agir lorsque plusieurs téléphones sont connectés.

Ces tests simulent ADB. Une validation réelle exige un téléphone connecté et autorisé ; elle ne peut pas être affirmée depuis GitHub Actions.
