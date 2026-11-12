# Agent Windows supervisé

## Principe

CodeMaster peut analyser une demande, proposer une action puis attendre une décision humaine. La préparation d'une action n'exécute rien. Seul l'appel d'approbation avec un jeton aléatoire, non réutilisable et valable cinq minutes déclenche l'opération.

## Cycle d'une action

1. Le modèle appelle `propose_windows_action` avec un type d'action et ses paramètres.
2. Le moteur valide le type, les paramètres et le périmètre.
3. Le moteur enregistre la demande en SQLite avec le hash du jeton, la description, le niveau de risque et l'expiration.
4. L'interface affiche la cible et les effets attendus.
5. L'utilisateur clique sur « Approuver et exécuter », puis confirme dans la boîte de dialogue.
6. Le moteur consomme le jeton avant l'exécution, exécute une commande fixe ou une opération Python sans shell, puis enregistre le résultat.
7. Un refus ou un jeton expiré ne peut pas être réutilisé.

## Actions autorisées dans cette version

| Action | Portée |
|---|---|
| Ouvrir une application | Bloc-notes, Calculatrice, Explorateur, Paramètres |
| Ouvrir une URL | HTTP ou HTTPS uniquement |
| Créer un dossier | Workspace CodeMaster uniquement, sans écrasement |
| Copier un fichier | Workspace uniquement, source ordinaire, limite 20 Mo, destination inexistante |
| Installer un logiciel | Identifiant exact winget, confirmation obligatoire |
| Lancer les tests | Tests unittest du workspace, confirmation obligatoire |

L'inspection du titre de la fenêtre active et de la taille de l'écran est disponible en lecture seule. Cette version ne capture pas encore l'écran : l'agent ne voit donc pas automatiquement les boutons et champs d'une application. Les coordonnées doivent provenir d'une information fiable, pas d'une supposition.

Les modifications de fichiers restent soumises au mécanisme séparé de diff, sauvegarde et approbation.

## Limites et précautions

- Aucune commande shell libre n'est exposée au modèle.
- Aucun programme arbitraire ne peut être lancé par l'agent.
- Les installations winget et les tests peuvent exécuter du code tiers ou du code du projet : vérifier la source avant d'approuver.
- Les interactions souris/clavier sont élémentaires ; elles ne constituent pas encore une automatisation visuelle générale. Il n'y a pas encore de capture d'écran ni de reconnaissance des contrôles UI.
- La suppression de fichiers et la gestion des privilèges administrateur ne sont pas implémentées.
- Les plans ne doivent jamais être considérés comme une autorisation permanente.
- Le serveur doit rester lié à `127.0.0.1` et ne pas être exposé sur le réseau.

## API

- `GET /windows/actions/pending` : métadonnées des propositions en attente.
- `POST /windows/actions/approve` : exécuter une proposition après approbation.
- `POST /windows/actions/reject` : refuser une proposition.

Les jetons en clair ne sont pas stockés dans la base de données.
