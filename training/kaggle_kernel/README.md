# Entraînement GPU Kaggle de CodeMaster

Ce script est envoyé par le workflow GitHub Actions. Il utilise un dataset Kaggle privé et un GPU Kaggle lorsqu'un accélérateur est disponible.

Le notebook :
- vérifie la présence d'un GPU CUDA ;
- revalide le corpus ;
- entraîne l'adaptateur QLoRA pendant au plus 180 minutes ;
- fusionne l'adaptateur avec le modèle de base ;
- écrit les artefacts dans `/kaggle/working` pour téléchargement.

Aucun mot de passe Kaggle ou Hugging Face ne doit être écrit dans ce dossier. Le workflow utilise les secrets du dépôt GitHub pour authentifier le CLI Kaggle. Le kernel et le dataset sont privés.
