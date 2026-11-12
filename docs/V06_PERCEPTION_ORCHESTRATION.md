# CodeMaster AI v0.6 — perception et orchestration supervisée

## Fonctions ajoutées

### Capture et lecture locale de l'écran
- Endpoint `POST /screen/inspect`.
- Capture du bureau Windows avec aperçu PNG.
- Capture conservée uniquement en mémoire ; aucun fichier image n'est écrit.
- Aucune image envoyée à un service distant.
- OCR local facultatif via pytesseract et Tesseract.
- Le modèle Qwen 2.5 1.5B reste textuel : l'agent reçoit le texte OCR, pas les pixels. Les contrôles accessibles sont également lisibles via UI Automation.

Dépendances Python facultatives :
```bat
call engine\.venv\Scripts\activate.bat
python -m pip install -r requirements-screen.txt
```

Installer séparément Tesseract OCR pour Windows et les données linguistiques français/anglais. Sans Tesseract, la capture et l'aperçu fonctionnent mais l'OCR est signalé indisponible.

### Orchestration longue durée
- Plans persistants dans SQLite, indépendants des tâches v0.5.
- Jusqu'à 50 étapes, progression, tentatives et résultats.
- Après redémarrage, une étape restée en cours est remise en attente et le plan est suspendu.
- L'utilisateur peut reprendre un plan depuis l'interface.
- Une seule étape est délivrée à la fois.
- Une étape n'autorise jamais implicitement un clic, une saisie, une installation ou une modification.

La récupération après interruption est automatique ; la reprise de l'exécution reste explicite afin d'éviter de répéter une action qui aurait pu réussir juste avant l'arrêt.

### Auto-diagnostic et auto-amélioration sur commande
- `POST /self-improvement/diagnose` vérifie Python, les modèles Ollama et l'état Git.
- La v0.7 remplace ce simple plan par un flux réel : le modèle code local prépare un diff pour un fichier autorisé, puis l'application sur une branche isolée et les tests attendent une approbation.
- Les fichiers peuvent ensuite être lus, analysés et des diffs proposés via les outils de modification déjà supervisés.
- Aucune modification automatique du code, des permissions, des secrets ou des protections n'est appliquée.
- L'exécution de tests et l'intégration doivent rester approuvées.

### Conversation
Le prompt ne doit pas refuser un sujet uniquement parce qu'il est inhabituel ou sensible. Les restrictions portent sur les opérations concrètes qui touchent un système réel, pas sur la conversation générale, l'explication ou l'apprentissage.

## Limites à traiter dans la prochaine itération
- Le modèle Qwen 1.5B ne comprend pas directement les images. Ajouter un modèle vision sur 4 Go de RAM serait probablement trop coûteux ; l'approche actuelle privilégie OCR et UI Automation.
- Les opérations avancées de déplacement, renommage, suppression réversible, gestion des fenêtres et des processus restent à compléter.
- L'orchestration conserve et récupère les plans mais n'est pas encore un service autonome en arrière-plan.
- L'auto-amélioration prépare un vrai workflow et des diffs, mais n'effectue pas de réécriture silencieuse de son propre programme.
- Validation obligatoire sur le PC Windows cible avec Ollama et Qwen ; la CI ne remplace pas ce test.

## Sécurité
Le serveur reste local sur 127.0.0.1. La capture est une opération de lecture sensible déclenchée par l'utilisateur. Les actions effectives restent soumises à confirmation individuelle et les étapes ne sont jamais répétées automatiquement après redémarrage.
