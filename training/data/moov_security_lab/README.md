# MoovSecurityLab — mini-corpus pédagogique

Ce mini-corpus est désormais intégré au générateur du corpus pilote CodeMaster.

- `train.jsonl` : 2 exemples synthétiques de raisonnement défensif ; ajoutés aux candidats train par `training/build_pilot_dataset.py`.
- `eval.jsonl` : 2 exemples réservés à l'évaluation ; ajoutés uniquement au jeu eval.
- La source est lue depuis `feature/moovsecuritylab-android` après le fetch des branches distantes.
- Le manifeste du corpus pilote conserve la provenance des deux fichiers.
- Le contrôle de qualité vérifie que les prompts train/eval ne se chevauchent pas.

Tous les exemples sont hors ligne et fictifs. Aucun numéro, PIN, OTP, identifiant réel, commande USSD, endpoint opérateur ou transaction réelle n'est inclus.

L'intégration dans le corpus ne signifie pas qu'un entraînement a déjà eu lieu : les données seront prises en compte lors de la prochaine exécution du workflow Kaggle lancée depuis cette branche.
