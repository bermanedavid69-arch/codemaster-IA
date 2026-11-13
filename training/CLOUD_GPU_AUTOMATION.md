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

Le corpus révisé contient 264 conversations d'entraînement : 191 exemples généralistes sélectionnés et rédigés, 50 exemples de cybersécurité et 23 cas pratiques. Le contrôle actuel relève 264 textes de réponse distincts, soit 100 % d'unicité textuelle exacte.

Le contrôle qualité exige désormais strictement plus de 50 % de réponses assistant distinctes et au moins 200 conversations. Attention : cette mesure détecte les doublons textuels exacts, pas les paraphrases sémantiquement proches. La variété thématique et l'exactitude doivent donc encore être évaluées humainement avant de considérer le corpus comme prêt à produire un bon modèle.

## Limites et vérifications restantes

- Le workflow ne peut pas vérifier la disponibilité future d'un GPU gratuit avant la soumission ; Kaggle peut placer le kernel en attente ou refuser l'accélérateur.
- La première exécution réelle nécessite les deux secrets Kaggle et un compte disposant d'un quota GPU.
- Les tests GitHub vérifient le code et les règles de qualité, pas l'exécution d'un entraînement réel sur Kaggle.
- Le modèle de base est `Qwen/Qwen2.5-1.5B-Instruct`, annoncé sous licence Apache 2.0. Les obligations de conservation des notices de licence restent applicables.
- Après entraînement, le modèle fusionné est disponible comme artefact GitHub Actions pendant 14 jours. Il doit être évalué avant installation sur Windows.

## Références officielles

- [Kaggle GPU usage and quota](https://www.kaggle.com/docs/efficient-gpu-usage)
- [Kaggle Notebooks and accelerator availability](https://www.kaggle.com/docs/notebooks)
- [Kaggle CLI kernel metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md)
- [Kaggle CLI kernels push and output](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)
- [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
