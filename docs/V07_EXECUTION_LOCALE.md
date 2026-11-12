# CodeMaster AI v0.7 — premières capacités d'exécution locale réelles

## Nouveautés

### Applications Windows
- Découverte des raccourcis présents dans les menus Démarrer utilisateur et machine.
- Chaque raccourci reçoit un identifiant dérivé de son chemin relatif ; le modèle ne fournit jamais un chemin exécutable arbitraire.
- L'ouverture d'une application trouvée dans le menu Démarrer nécessite une proposition et une approbation.
- Les quatre actions prédéfinies de la v0.5 restent disponibles.

### Fenêtres et processus
- Inventaire des processus via `tasklist.exe`, en lecture seule.
- Inventaire des fenêtres visibles avec titre, handle et PID.
- Fermeture douce d'une fenêtre via `WM_CLOSE`, après revalidation du handle, du titre et du PID, puis approbation.
- CodeMaster refuse de fermer son propre processus et bloque les processus Windows essentiels.
- Une application peut afficher une boîte de dialogue d'enregistrement ; la demande de fermeture n'est pas une preuve que l'application a quitté.

### Compréhension de l'écran
- OCR local avec coordonnées de mots et niveau de confiance.
- Les coordonnées OCR sont reconverties vers la résolution physique de l'écran.
- Le modèle conversationnel peut utiliser les mots reconnus pour proposer une action graphique ciblée.
- L'interface continue d'afficher la capture ; aucune image n'est envoyée à un service distant ni sauvegardée.
- Le modèle 1.5B reste un modèle textuel : il ne comprend pas directement les pixels. Les zones graphiques sans texte ou contrôles UIA ne sont pas comprises.

### Orchestration qui prépare et suit les vraies actions
- Le modèle peut créer un plan persistant de plusieurs étapes à partir d'une mission.
- Le bouton « Exécuter l'étape suivante » appelle réellement l'agent local pour analyser et préparer cette étape.
- Les actions proposées sont liées à l'étape dans SQLite ; l'approbation ou le refus met à jour la progression.
- Les propositions en attente sont récupérées dans l'interface après actualisation.
- Au redémarrage, les propositions encore en attente sont expirées pour empêcher leur double exécution ; une action interrompue pendant son exécution bloque le plan et exige une vérification manuelle.
- Les étapes en lecture seule peuvent être enregistrées comme terminées sans action Windows.
- Chaque action réelle reste approuvée individuellement : l'orchestration n'accorde pas une autorisation globale.

### Auto-amélioration réelle sur demande
- Le modèle code local `qwen2.5-coder:1.5b` peut proposer une nouvelle version complète d'un fichier ciblé.
- Une proposition affiche un diff et ne modifie rien.
- À l'approbation, CodeMaster vérifie que le dépôt est propre, crée une branche Git isolée, vérifie que le fichier n'a pas changé, applique la modification de façon atomique, compile le code et lance les tests unittest.
- En cas d'échec, le fichier original est restauré.
- Aucun commit ni push n'est créé automatiquement.
- Les modifications sont limitées à un fichier par proposition dans `engine/`, `interface/`, `tests/` ou `docs/`.
- Les modules critiques `security.py`, `permissions.py`, `windows_agent.py`, `actions.py`, `command_runner.py`, `main.py` et `config.py` sont protégés.
- Le dépôt doit être propre avant application ; les changements locaux non validés bloquent l'opération.
- Le modèle code est chargé à la demande et déchargé ensuite (`keep_alive=0`) pour limiter la pression mémoire.

## Configuration du modèle code

Dans Ollama :
```bat
ollama pull qwen2.5-coder:1.5b
```

La conversation continue d'utiliser `qwen2.5:1.5b`. Le modèle code est configuré séparément avec `CODEMASTER_CODER_MODEL=qwen2.5-coder:1.5b`.

## Limites encore présentes
- L'orchestration v0.6 sait conserver et récupérer les plans, mais n'est pas encore un orchestrateur général qui convertit toute mission en séquence d'actions liée automatiquement aux validations.
- Les actions GUI restent limitées à l'UI Automation et à des coordonnées OCR ; pas de vision multimodale directe ni de compréhension fiable des applications dessinant leur interface en canvas.
- La gestion des fichiers n'inclut pas encore la suppression/récupération via Corbeille, les archives et les transferts entre volumes.
- Suppression de fichiers et dossiers limitée à l'envoi dans la Corbeille Windows avec possibilité de restauration ; pas d'effacement permanent.
- L'inventaire des processus est borné à 120 lignes ; aucune terminaison forcée de processus n'est fournie.
- Les opérations restent synchrones et supervisées ; pas de service de fond permanent.
- La compatibilité et les performances doivent être vérifiées sur le PC Windows réel avec 4 Go de RAM et les modèles Ollama de l'utilisateur.

## Validation avant usage
1. Installer la branche v0.7 dans le dépôt local.
2. Conserver l'environnement Python existant.
3. Installer les dépendances de capture et, si nécessaire, UI Automation.
4. Installer le modèle code optionnel dans Ollama.
5. Vérifier `/health`, `/model/status`, `/system/apps`, `/system/processes` et `/screen/inspect`.
6. Tester d'abord l'ouverture d'une application non critique et la fermeture douce d'une fenêtre sans document important.
7. Tester l'auto-amélioration sur un fichier de test, jamais sur un fichier critique en premier.
