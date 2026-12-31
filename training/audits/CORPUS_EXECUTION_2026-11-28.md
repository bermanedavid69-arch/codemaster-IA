# CodeMaster AI — exécution corpus cybersécurité — 28 novembre 2026

## Décision

Aucun lot n'a été généré ni accepté pendant cette exécution. Le compteur reste à **0/700 lots** et **0/700 000 exemples** ; le prochain lot est **LOT-0001**. Aucun JSONL de formation n'a été modifié et aucun entraînement n'a été lancé.

## Plan et registre

- Le plan canonique et l'allocation des 700 lots ont été relus sur la branche de la PR #51.
- L'allocation JSON contient 700 lots, 1 000 exemples par lot, 15 domaines et 290 lots prioritaires Mobile Money ; les plages sont continues de LOT-0001 à LOT-0700.
- Le registre sur `main` reste daté du 18 novembre et affiche 0 lot accepté. La version plus récente du plan et du registre est toujours proposée dans la PR #51, ouverte en brouillon.
- Le plan canonique n'est pas encore intégré à `main`.

## État du dépôt principal

Commit `main` observé : `98503b77bb610be9f43a140413c48a8a4fc11d18`.

- L'arbre récursif contient les 24 fichiers `merged_training_01.jsonl` à `merged_training_24.jsonl`.
- Le manifeste de `main` est toujours le blob `44029fd537a72091b49f34af1ff1d35bc1ec64f5` et n'inventorie que 23 shards, jusqu'à `merged_training_23.jsonl`.
- Le registre de `main` n'a pas été mis à jour depuis le 18 novembre.
- Le plan 700k et son allocation ne sont pas dans l'arbre de `main`.

## Revue de la PR #53 — nettoyage du corpus actif

PR #53 (`training/clean-repetitive-batches-2026-11-27`) est ouverte en brouillon et indiquée fusionnable. Son diff comporte deux fichiers : `training/build_pilot_dataset.py` et `training/data/README.md`.

Constats :
- Le générateur limite les shards `merged_training` actifs aux fichiers 01–04 et exclut 05–24 du pilote, tout en conservant les fichiers sources dans Git.
- Il construit une empreinte des conversations de 05–24 pour empêcher leur réintroduction exacte par d'autres sources.
- Il applique aussi un filtre de quasi-doublons sur des 5-grammes de caractères, avec seuil Jaccard 0,92 simultanément sur le prompt et la réponse.
- Le README rapporte séparément un audit historique au seuil 0,80, mais emploie de façon incohérente les termes « trigrammes » et « taille 5 » ; il faut distinguer clairement la mesure historique et le filtre du code.
- **Le manifeste n'est pas modifié dans le diff de la PR #53** : son SHA est identique à celui de `main`. La description de la PR mentionne une documentation dans le manifeste, mais le fichier n'est pas inclus dans les changements observés.
- Le générateur n'a pas été exécuté sur un clone complet pendant cette revue. Les exclusions et métriques de sortie ne sont donc pas validées par une exécution de bout en bout.

Cette PR améliore la sélection du pilote, mais ne constitue pas un lot cybersécurité de 1 000 exemples et ne corrige pas le manifeste historique.

## Revue de la PR #54 et des exécutions Actions

La PR #54 concerne l'ajout d'un corpus conversationnel français généraliste ; elle n'ajoute pas de scénarios cybersécurité Mobile Money.

Les runs récents examinés :
- Run #46119307464 — entraînement planifié.
- Run #46119314148 — récupération automatique.

Pour les deux jobs, l'API retourne `runner_id=0`, `runner_name` vide et `steps=[]`. Ils échouent avant la première étape. Cela indique un blocage d'attribution/provisionnement du runner, sans établir la cause racine. Les paramètres de facturation, quotas et politiques Actions ne sont pas accessibles via cette connexion.

Liens :
- https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/46119307464
- https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/46119314148

## Durcissement du validateur dans cette branche

La revue du validateur proposé dans la PR #48 a confirmé deux écarts au plan :
1. La valeur `split=train` était acceptée alors que le lot en revue doit rester `train_candidate` jusqu'à acceptation.
2. Toute difficulté non vide était acceptée, au lieu des quatre valeurs prévues : `foundational`, `intermediate`, `advanced`, `expert`.

Corrections proposées dans cette branche :
- le validateur exige désormais exactement `train_candidate` ;
- il rejette toute difficulté hors de l'énumération canonique ;
- trois tests supplémentaires couvrent le rejet de `train`, le rejet d'une difficulté inconnue et l'acceptation des quatre valeurs autorisées.

Les tests n'ont pas été exécutés dans cette passe. La CI de `main` ne déclenche pas sur `pull_request` ; le workflow modifié dans la PR #48 n'est pas encore intégré à `main`. Les runners Actions observés échouent avant exécution.

## État des candidats Mobile Money

Le dernier audit connu des sources PR #11–13 rapportait 132 lignes, 42 réponses exactement distinctes et 450 paires de réponses avec Jaccard ≥ 0,80. Ces statistiques ne sont pas recalculées dans cette exécution. Aucun autre candidat de 1 000 exemples de qualité suffisante n'a été identifié dans les branches examinées.

## Compteur officiel

- Lots entièrement validés : **0 / 700**
- Exemples crédités : **0 / 700 000**
- Prochain lot : **LOT-0001**
- Nouveaux exemples générés : **0**
- Exemples validés : **0**
- Exemples rejetés après génération : **0** (aucun candidat généré)
- Fichiers JSONL modifiés : **0**
- Entraînement lancé : **non**
- Fusion automatique : **non**

## Limites et prochaine étape

Les contrôles lexicaux SimHash/LSH et Jaccard restent des filtres approximatifs, pas une preuve de diversité sémantique. L'absence de détection par les motifs de secrets ne certifie pas l'absence de données personnelles. La qualité technique, la conformité, les droits et la provenance exigent toujours une revue humaine.

Prochaines actions :
1. faire corriger le manifeste et le workflow de validation dans les PR correspondantes ;
2. faire exécuter le générateur de la PR #53 et vérifier les artefacts réels ;
3. constituer des scénarios Mobile Money indépendants, puis seulement proposer LOT-0001 si 1 000 exemples passent tous les contrôles ;
4. garder les exemples synthétiques, défensifs et limités aux environnements possédés ou explicitement autorisés.
