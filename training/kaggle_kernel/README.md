# Entraînement GPU Kaggle de CodeMaster

Ce kernel est piloté par le workflow GitHub Actions `.github/workflows/train-kaggle.yml`.

## Fonctionnement autonome

- Le workflow se réveille au début de chaque heure (cron UTC).
- Il consulte le statut du kernel Kaggle privé `codemaster-private-training`.
- Si le kernel est déjà en attente ou en cours d'exécution, il ne soumet pas un doublon.
- Sinon, il soumet le kernel avec accélérateur Tesla T4 ; Kaggle attribue un GPU disponible ou place le travail en attente.
- Le workflow surveille l'attente et l'exécution, jusqu'à la fin de la session.
- Une session peut entraîner au maximum 5 heures.
- Les checkpoints complets (poids LoRA, état Trainer, optimiseur, scheduler et RNG) sont enregistrés dans le dataset Kaggle privé `codemaster-training-state`.
- La session suivante restaure le checkpoint et reprend le même entraînement au lieu de repartir du modèle de base.
- Le cycle horaire continue jusqu'à ce que l'objectif d'entraînement configuré soit atteint.

## Fusion et vérification

- Le kernel supprime l'ancienne version incompatible de `torchao` avant d'importer PEFT.
- L'adaptateur est fusionné au modèle Qwen de base avec `safe_merge=True`.
- Le modèle fusionné est sauvegardé, rechargé depuis les fichiers sauvegardés et soumis à un vrai passage avant (forward pass) avec vérification de la finitude des logits.
- Seuls les artefacts qui passent les contrôles structurels et les métriques sont transmis à l'étape de comparaison.
- **La correction de fusion est implémentée mais pas encore déclarée validée :** il faut qu'une exécution Kaggle réelle passe l'étape de fusion et le test d'inférence.

## Limites importantes

- Le workflow ne peut pas réserver ni garantir un GPU gratuit. Kaggle décide de l'attribution, de la file d'attente, des quotas et de la durée de disponibilité.
- Le contrôle de disponibilité se fait en soumettant le kernel et en surveillant son statut ; l'API Kaggle ne fournit pas une liste publique fiable des GPU libres avant soumission.
- Le workflow GitHub Actions doit lui-même obtenir un runner. Si GitHub ne démarre pas le runner, le contrôle horaire ne peut pas contacter Kaggle ; le prochain déclenchement retentera.
- Les identifiants Kaggle restent dans les secrets GitHub `KAGGLE_USERNAME` et `KAGGLE_API_TOKEN`. Aucun secret n'est écrit dans le dépôt.

## Corpus et modèle

Le dataset privé contient le corpus pilote et les scripts d'entraînement. Chaque candidat est comparé au modèle champion sur le même jeu d'évaluation avant promotion. Une perte d'évaluation plus faible n'est pas, à elle seule, une preuve suffisante de qualité.

Le PC Windows 4 Go n'est pas utilisé pour entraîner ni fusionner le modèle.
