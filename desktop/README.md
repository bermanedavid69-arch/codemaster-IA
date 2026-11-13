# Fenêtre Windows CodeMaster AI

Cette interface est une nouvelle fenêtre de bureau légère, construite avec Tkinter (inclus dans Python sur Windows). Elle est conçue pour Windows 10 et Windows 11 et ne nécessite pas l'activation de Windows.

## Lancer

Depuis la racine du dépôt, double-cliquer sur `Lancer-CodeMaster.bat`, ou exécuter :

```bat
python desktop\app.py
```

Pré-requis :
- Python 3.10 ou plus récent avec Tkinter ;
- dépendances du moteur installées depuis `engine\requirements.txt` ;
- Ollama installé et le modèle configuré dans `engine\.env`.

Le bouton « Démarrer le moteur » lance l'API locale si elle ne répond pas déjà. Le serveur reste lié à `127.0.0.1:8000`. Si le moteur est déjà lancé dans un terminal, la fenêtre le réutilise et ne crée pas un deuxième serveur.

## Panneaux

- **Conversation** : dialogue avec conservation du `conversation_id` pendant la session.
- **Expertise cyber** : recherche dans le corpus de cas et lecture du profil du moteur.
- **Entraînement GPU** : lecture de l'état et réglage de la cible de 1 à 3 heures par jour. Cette interface n'invente pas de lancement distant : Kaggle/Colab restent en mode vérification, aucun job GPU n'est démarré automatiquement.
- **Diagnostic Windows** : diagnostic local en lecture seule via l'API.

## Limites honnêtes

- La fenêtre graphique est ajoutée au dépôt ; elle n'est pas installée sur le PC de l'utilisateur par cette modification GitHub.
- Elle nécessite que le moteur Python et Ollama soient installés et configurés.
- Fermer la fenêtre arrête uniquement le processus API qu'elle a elle-même démarré ; un serveur déjà lancé séparément n'est pas arrêté.
- Aucun scan réseau ni action sur les fichiers personnels n'est déclenché.
