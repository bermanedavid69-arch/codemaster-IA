# Entraînement GPU Kaggle de CodeMaster

Ce kernel est piloté par le workflow GitHub Actions `.github/workflows/train-kaggle.yml`.

## Fonctionnement autonome

- Le workflow se réveille au début de chaque heure (cron UTC).
- Il consulte le statut du kernel Kaggle privé `codemaster-private-training`.
- Si le kernel est déjà en attente ou en cours d'exécution, il ne soumet pas un doublon.
- Sinon, il soumet le kernel avec accélérateur Tesla T4 ; Kaggle attribue un GPU disponible ou place le travail en attente.
- Le workflow surveille l'attente et l'exécution, jusqu'à la fin de la session.
- Une session peut entraîner au maximum 5 heures, puis vérifier l'adaptateur, fusionner le modèle de base et publier les artefacts vérifiés.
- Le cycle horaire suivant relance une session si le kernel précédent est terminé ou arrêté.
- **Limite actuelle :** les checkpoints QLoRA ne sont pas encore réinjectés dans la session suivante. Une nouvelle session repart donc du modèle de base ; le système assure la relance automatique, mais pas encore la reprise exacte du même entraînement. Il faudra ajouter un stockage persistant des checkpoints avant de parler d'apprentissage continu sans interruption.

## Limites importantes

- Le workflow ne peut pas réserver ni garantir un GPU gratuit. Seul Kaggle décide de l'attribution et de la durée de disponibilité.
- Le contrôle de disponibilité passe par la soumission/queue Kaggle : l'API ne fournit pas de liste publique fiable des GPU libres avant soumission.
- Les sessions gratuites, quotas, interruptions et files d'attente restent soumis aux règles et à la capacité de Kaggle.
- Le workflow GitHub Actions doit lui-même obtenir un runner. Si GitHub ne démarre pas le runner, le cycle horaire ne peut pas contacter Kaggle ; le prochain déclenchement retentera.
- Les identifiants Kaggle doivent rester dans les secrets GitHub `KAGGLE_USERNAME` et `KAGGLE_API_TOKEN`. Aucun secret ne doit être écrit dans le dépôt.

## Corpus et modèle

Le dataset privé contient le corpus pilote et les scripts d'entraînement. Chaque candidat est validé avant promotion. Une perte d'évaluation plus faible n'est pas, à elle seule, une preuve de qualité ; les rapports et les contrôles restent nécessaires avant de remplacer le modèle champion.

Le script entraîne un adaptateur QLoRA, le fusionne au modèle de base et exporte les artefacts dans `/kaggle/working`. Le PC Windows 4 Go n'est pas utilisé pour entraîner ni fusionner le modèle.
