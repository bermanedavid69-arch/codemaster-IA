# Fenêtre Windows CodeMaster AI

Une nouvelle interface de bureau est disponible dans `desktop/app.py`. Elle utilise Tkinter, inclus avec les distributions standard de Python pour Windows, afin de rester légère et adaptée à une machine disposant de peu de mémoire. Elle fonctionne sous Windows 10 et Windows 11, que Windows soit activé ou non.

## Lancement

Depuis la racine du dépôt : double-cliquer sur `Lancer-CodeMaster.bat`, ou exécuter `python desktop\\app.py`.

Pré-requis :
- Python 3.10 ou plus récent avec Tkinter ;
- dépendances du moteur installées avec `python -m pip install -r engine\\requirements.txt` ;
- Ollama installé et le modèle configuré dans `engine\\.env`.

Le bouton « Démarrer le moteur » vérifie d'abord si l'API répond. Si elle n'est pas active, il lance Uvicorn sur `127.0.0.1:8000`. Si un serveur existe déjà, il le réutilise au lieu de créer un doublon.

## Onglets

- **Conversation** : dialogue avec conservation du `conversation_id` pendant la session.
- **Expertise cyber** : recherche dans le corpus et consultation du profil d'expertise.
- **Entraînement GPU** : lecture de l'état et réglage de la cible de 1 à 3 heures/jour. Aucun entraînement distant n'est lancé automatiquement dans cette version.
- **Diagnostic Windows** : diagnostic local en lecture seule via l'API.

## Limites et sécurité

- Les modifications sont ajoutées au dépôt GitHub ; elles ne sont pas installées automatiquement sur le PC.
- Fermer la fenêtre arrête uniquement le serveur qu'elle a elle-même démarré.
- Le serveur reste lié à `127.0.0.1`.
- Aucun scan réseau ni accès aux fichiers personnels n'est déclenché.
- La fenêtre ne nécessite pas l'activation de Windows.
