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

L'inspection du titre de la fenêtre active et de la taille de l'écran est disponible en lecture seule. L'inspection des contrôles UI Automation est disponible avec la dépendance optionnelle `requirements-windows.txt`. Elle renvoie les noms, types, identifiants et rectangles des contrôles visibles. L'agent peut ensuite proposer un clic sur un contrôle exact ou renseigner un champ Edit exact. Les coordonnées ne doivent jamais être devinées. Cette version ne réalise pas encore de capture d'écran ni de compréhension visuelle des contenus qui ne sont pas exposés par UI Automation.

Les modifications de fichiers restent soumises au mécanisme séparé de diff, sauvegarde et approbation.

## Limites et précautions

- Aucune commande shell libre n'est exposée au modèle.
- Aucun programme arbitraire ne peut être lancé par l'agent.
- Les installations winget et les tests peuvent exécuter du code tiers ou du code du projet : vérifier la source avant d'approuver.
- L'automatisation UIA dépend de pywinauto et ne fonctionne que sur les contrôles exposés par Windows UI Automation. Les canvas, jeux, applications distantes et contenus graphiques peuvent rester invisibles.
- La suppression de fichiers et la gestion des privilèges administrateur ne sont pas implémentées.
- Les plans ne doivent jamais être considérés comme une autorisation permanente.
- Le serveur doit rester lié à `127.0.0.1` et ne pas être exposé sur le réseau.

## Dépendance Windows facultative

Dans le terminal du projet, après avoir activé l'environnement virtuel existant :

```bat
python -m pip install -r requirements-windows.txt
```

Cette installation ajoute pywinauto et ses dépendances. Elle n'est pas nécessaire pour le chat, les actions de fichiers ou les autres fonctions de base.

## API

- `GET /windows/actions/pending` : métadonnées des propositions en attente.
- `POST /windows/actions/approve` : exécuter une proposition après approbation.
- `POST /windows/actions/reject` : refuser une proposition.

Les jetons en clair ne sont pas stockés dans la base de données. Le navigateur conserve temporairement les jetons de session afin de restaurer les cartes en attente après un simple rafraîchissement de la page. Une action n'est proposée qu'une à la fois ; l'utilisateur choisit explicitement de poursuivre après son résultat.
