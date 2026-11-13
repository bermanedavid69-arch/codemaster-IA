# Entraînement GPU distant gratuit de CodeMaster

## Ce qui est maintenant implémenté

Le dépôt contient un workflow GitHub Actions manuel : `.github/workflows/train-kaggle.yml`.

Quand il est lancé depuis l'onglet **Actions** de GitHub, il :
1. vérifie les secrets Kaggle ;
2. valide la qualité du corpus avant tout transfert ;
3. prépare et téléverse un dataset Kaggle privé ;
4. crée ou met à jour un kernel Kaggle privé avec GPU ;
5. demande un accélérateur NVIDIA T4 ;
6. limite l'entraînement à 1, 2 ou 3 heures ;
7. entraîne l'adaptateur QLoRA, puis fusionne les poids ;
8. télécharge le modèle fusionné comme artefact GitHub Actions.

GitHub Actions sert ici d'orchestrateur. Le calcul GPU est effectué sur Kaggle, pas sur les runners GitHub standard. Le workflow ne publie ni le dataset ni le kernel publiquement et n'écrit pas les secrets dans le dépôt.

## Configuration manuelle requise une seule fois

Dans le dépôt GitHub, ouvrir **Settings > Secrets and variables > Actions > New repository secret** et créer :
- `KAGGLE_USERNAME` : nom d'utilisateur Kaggle ;
- `KAGGLE_KEY` : clé API Kaggle.

Créer le token depuis les paramètres API du compte Kaggle. Ne jamais le mettre dans un fichier du dépôt, un commit, un notebook ou un message.

## Lancement

Dans GitHub : **Actions > CodeMaster private GPU training (Kaggle) > Run workflow**. Choisir 60, 120 ou 180 minutes.

Le workflow est manuel, pas planifié automatiquement. Il ne bascule jamais vers une ressource payante. La disponibilité du GPU et les quotas Kaggle sont contrôlés par Kaggle et ne sont pas garantis.

## Blocage actuel : qualité des données

Le corpus de démonstration actuel contient 1 000 exemples dans `train_1000.jsonl`, mais seulement 50 réponses assistant distinctes (5 %). Un entraînement sur ce corpus risquerait d'apprendre des réponses répétitives plutôt qu'un dialogue fluide.

Le nouveau contrôle exige au moins 20 % de réponses assistant distinctes. Le workflow s'arrêtera avant tout transfert vers Kaggle tant que le corpus ne respecte pas ce seuil. Il faut enrichir les données avec des conversations rédigées et relues, pas générer artificiellement des variantes de la même réponse.

## Limites et vérifications restantes

- Le workflow ne peut pas vérifier la disponibilité future d'un GPU gratuit avant la soumission ; Kaggle peut placer le kernel en attente ou refuser l'accélérateur.
- La première exécution réelle nécessite les deux secrets Kaggle et un compte disposant d'un quota GPU.
- Les tests GitHub vérifient le code et les règles de qualité, pas l'exécution d'un entraînement réel sur Kaggle.
- Le modèle de base reste celui configuré dans `training/train_qlora.py`. La licence de ce modèle doit être relue avant diffusion ou usage commercial.
- Après entraînement, le modèle fusionné est disponible comme artefact GitHub Actions pendant 14 jours. Il doit être évalué avant installation sur Windows.

## Références officielles

- [Kaggle GPU usage and quota](https://www.kaggle.com/docs/efficient-gpu-usage)
- [Kaggle Notebooks and accelerator availability](https://www.kaggle.com/docs/notebooks)
- [Kaggle CLI kernel metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md)
- [Kaggle CLI kernels push and output](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)
- [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
