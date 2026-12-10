# Pont GitHub ↔ Kaggle — CodeMaster AI

Ce workflow permet à GitHub Actions de lancer le kernel Kaggle, de suivre son exécution, de récupérer ses journaux et ses fichiers de sortie, puis de publier les rapports texte sur la branche de travail.

## Périmètre de sécurité

- Branche ciblée : `feature/university-course-library`.
- Aucune écriture sur `main`.
- Le kernel Kaggle est privé.
- Les clés ne sont jamais écrites dans le code.
- Le workflow n'entraîne aucun modèle : il exécute uniquement le pipeline de bibliothèque de cours existant.
- Les archives complètes sont conservées comme artefacts GitHub Actions pendant 14 jours. Les rapports texte sont publiés dans `reports/kaggle/latest/`.
- Les sorties de Kaggle sont des données non fiables : elles doivent être inspectées avant toute réutilisation.

## Configuration nécessaire une seule fois

Dans GitHub, ouvrir **Settings → Secrets and variables → Actions** pour le dépôt.

1. Ajouter le secret `KAGGLE_API_TOKEN` avec le jeton API Kaggle généré depuis https://www.kaggle.com/settings/api.
2. Ajouter la variable de dépôt `KAGGLE_KERNEL_REF` au format `TON_IDENTIFIANT_KAGGLE/codemaster-course-library` (ou le slug choisi).
3. Dans Kaggle, créer le kernel correspondant et le garder privé. Le premier push via le workflow peut créer/mettre à jour le kernel à partir des métadonnées.
4. Dans les secrets du kernel Kaggle (**Add-ons → Secrets**), ajouter `GITHUB_TOKEN` avec un jeton GitHub limité à ce dépôt et en lecture seule (Contents: read), afin que le script puisse cloner le dépôt s'il est privé.

Ne jamais coller ces jetons dans une cellule, un fichier, un commit ou une conversation.

## Déclenchement

- Après configuration, un nouveau commit sur `feature/university-course-library` déclenche le workflow.
- Pour un lancement manuel, utiliser l'onglet **Actions → Kaggle course-library bridge → Run workflow** si GitHub rend le déclencheur disponible sur la branche. Choisir CPU ou GPU. Le GPU Kaggle T4 est demandé, mais sa disponibilité dépend des quotas et de l'éligibilité du compte.
- Le workflow interroge l'état du kernel, récupère ses logs et télécharge ses sorties.
- Consulter **Actions → exécution → Artifacts** pour récupérer l'archive complète.
- Les rapports texte sont commités dans `reports/kaggle/latest/` sur cette branche.

## Première exécution

La première exécution est un test de liaison et du pipeline de cours. Le manifeste contient encore des ressources dont les liens directs et les licences doivent être vérifiés. Un rapport d'audit peut donc signaler qu'aucun cours n'a été téléchargé. Ce n'est pas une preuve que le contenu pédagogique complet est constitué.

## Limites

- GitHub Actions ne donne pas à ChatGPT un accès direct à ton compte Kaggle. Il sert d'intermédiaire d'exécution.
- Les secrets GitHub doivent être configurés par le propriétaire du dépôt.
- Le workflow ne fusionne aucune branche et ne lance pas d'entraînement de modèle.
