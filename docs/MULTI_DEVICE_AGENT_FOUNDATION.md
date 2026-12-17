# CodeMaster AI — fondation de l'agent Windows

## Périmètre de cette branche

Branche : `feature/multi-device-agent-foundation`  
Base : `main`  
Objectif : intégrer progressivement l'agent Windows supervisé et les missions persistantes sans modifier `main`.

## Modules intégrés

- `engine/security.py` : confinement des chemins au workspace et blocage des emplacements sensibles.
- `engine/workspace.py` : inventaire, lecture et recherche dans le workspace.
- `engine/permissions.py` : niveaux de risque et règles d'approbation.
- `engine/actions.py` : prévisualisation, diff, sauvegarde et application/retour arrière de modifications.
- `engine/windows_agent.py` : actions Windows proposées puis approuvées individuellement.
- `engine/command_runner.py` : commandes prédéfinies avec jeton à usage unique.
- `engine/process_manager.py` : inventaire des processus en lecture seule.
- `engine/app_manager.py` : inventaire des raccourcis du menu Démarrer.
- `engine/tasks.py` et `engine/orchestration.py` : tâches et missions persistantes.
- `engine/mission_runner.py` : préparation d'une seule étape de mission à la fois.
- `engine/agent.py` : agent conversationnel utilisant les outils supervisés.
- `engine/audit.py` : journal des événements.

## Sécurité

- Le modèle ne reçoit pas d'accès shell arbitraire.
- Les actions Windows modifiant l'appareil exigent une approbation individuelle.
- Les jetons d'approbation sont temporaires et à usage unique.
- Les commandes autorisées sont une liste fermée.
- Les chemins sont confinés au workspace ; les dossiers et fichiers de secrets connus sont bloqués.
- Les routes d'exécution exigent `CODEMASTER_API_KEY`. Sans clé configurée, elles restent désactivées.
- Le serveur doit rester lié à `127.0.0.1` tant que l'appairage et le transport sécurisé des appareils ne sont pas terminés.

## API ajoutée

- `POST /chat` : conversation avec propositions d'actions.
- `GET /workspace`, `GET /workspace/read`, `GET /workspace/search`.
- `POST /files/preview`, `POST /files/apply`, `POST /files/rollback`.
- `GET /windows/pending`, `POST /windows/approve`, `POST /windows/reject`.
- `GET /windows/active-window`, `GET /windows/active-window/controls`, `GET /windows/open-windows`.
- `GET /windows/processes`, `GET /windows/applications`.
- `POST /commands/preview`, `POST /commands/execute`.
- `POST /missions`, `GET /missions`, `GET /missions/{plan_id}`, `POST /missions/{plan_id}/resume`, `POST /missions/{plan_id}/next`.

Toutes les routes d'exécution, de fichiers et de missions requièrent une authentification Bearer.

## Limites non encore résolues

Cette étape ne livre pas encore l'autonomie de fond complète :
- pas encore de service Windows qui démarre automatiquement avec la session ;
- pas encore d'appairage cryptographique PC/téléphone ;
- pas encore de transport réseau local/distant entre les appareils ;
- pas encore de reprise automatique en arrière-plan des missions sans intervention ;
- pas encore d'agent Android.

Les missions persistent dans SQLite, mais l'utilisateur doit encore les reprendre et demander l'étape suivante. Une étape interrompue pendant une action réelle est bloquée pour vérification, pas rejouée automatiquement.

## Validation

La CI Python compile les sources et exécute les tests unitaires sous Python 3.11. Une CI verte ne remplace pas les tests Windows réels. Il faudra encore valider les API Windows, UI Automation, OCR et la consommation mémoire sur le PC cible.

## Étapes suivantes

1. Exécuter la CI et corriger tous les échecs.
2. Ajouter des tests d'API et renforcer l'authentification/appairage.
3. Valider l'agent Windows sur le PC réel.
4. Ajouter le superviseur de fond Windows avec arrêt global et limites de ressources.
5. Ajouter le protocole d'appairage et l'agent Android.
6. Connecter le téléphone et le PC via un transport authentifié.
