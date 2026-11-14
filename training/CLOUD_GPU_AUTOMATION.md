# Entraînement GPU distant de CodeMaster

## Workflow disponible

Le dépôt contient `.github/workflows/train-kaggle.yml`. Il utilise GitHub Actions comme orchestrateur et Kaggle comme environnement GPU. Le workflow :
1. vérifie les secrets Kaggle ;
2. récupère les branches de corpus ;
3. construit le corpus pilote depuis une liste blanche ;
4. valide le schéma, les doublons exacts et l'absence de fuite train/eval ;
5. prépare un dataset Kaggle privé ;
6. crée ou versionne le dataset privé ;
7. soumet le kernel privé avec GPU NVIDIA T4 ;
8. limite la session à 60, 120 ou 180 minutes ;
9. entraîne QLoRA, fusionne l'adaptateur et télécharge les artefacts.

Le workflow ne publie pas les données ou le kernel publiquement et n'écrit pas les secrets dans le dépôt.

## Secrets requis

Dans GitHub **Settings > Secrets and variables > Actions**, créer :
- `KAGGLE_USERNAME` ;
- `KAGGLE_API_TOKEN`.

Le workflow configure le jeton Kaggle dans le fichier temporaire attendu par le CLI. Ne jamais partager le jeton dans le chat, un commit ou un notebook.

## Lancement

Dans GitHub : **Actions > CodeMaster private GPU training (Kaggle) > Run workflow**. Choisir une durée de 60, 120 ou 180 minutes et lancer depuis la branche de préparation du corpus.

La session GPU est soumise à la disponibilité et aux quotas Kaggle. Aucun basculement vers une ressource payante n'est configuré.

## Corpus pilote

Dernière construction vérifiée : 1 144 exemples train et 193 eval, prompts sans chevauchement. Il s'agit d'un corpus expérimental, pas d'un corpus généraliste prêt pour la production. Les branches contiennent beaucoup de données synthétiques templatisées ; l'audit a mis en quarantaine plusieurs grands lots à faible diversité de réponses. Le corpus reste surtout OSINT/cybersécurité et doit être enrichi avant d'attendre une grande qualité généraliste.

Le builder ne supprime ni ne modifie les sources. Les données d'évaluation restent séparées. Les quasi-doublons sémantiques et l'exactitude technique ne sont pas entièrement vérifiés automatiquement.

## Limites

- Le GPU gratuit n'est pas garanti et le quota peut varier.
- Un run réussi de GitHub Actions ne garantit pas un entraînement réussi ni un bon modèle.
- Les métriques doivent être interprétées avec le jeu d'évaluation et des tests humains.
- Les artefacts GitHub Actions sont conservés 14 jours ; archiver les résultats avant expiration.
- Le PC Windows de 4 Go de RAM ne doit pas servir à l'entraînement.
