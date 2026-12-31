# Exécution du corpus CodeMaster — 25 novembre 2026

## Décision

**LOT-0001 n'est pas créé ni accepté.** Aucun nouvel exemple n'a été généré ou ajouté pendant cette exécution. Le registre reste à **0/700 lots** et **0/700 000 exemples**. Aucun entraînement n'a été lancé et aucune source JSONL n'a été modifiée.

Le dépôt a été relu sur `main`, puis les branches des PR #48 et #50 ont été consultées pour distinguer l'état réellement fusionné des corrections encore proposées.

## État du plan et du registre

- La branche par défaut est `main`, commit observé : `4be4e81ecb1f16478db11574b17149703faf7c4d`.
- Le fichier `training/data/CYBERSECURITY_CORPUS_PLAN.md` n'existe pas dans l'arbre actuel de `main`.
- Les documents de cadrage présents sont `training/data/ADVANCED_CYBERSECURITY_10_SERIES_10000_ROADMAP.md`, `training/data/README.md` et `training/VALIDATED_BATCH_REGISTER.md`. Le roadmap décrit dix séries avancées de 1 000 exercices, mais ne constitue pas à lui seul un plan complet de répartition des 700 lots.
- Le registre sur `main` est encore daté du 18 novembre et indique 0 lot accepté. La PR #50 contient la mise à jour du 24 novembre, mais elle n'est pas fusionnée.
- Prochain numéro autorisé : **LOT-0001**.

## Intégrité des sources

- L'arbre de `main` contient 24 fichiers `merged_training_01.jsonl` à `merged_training_24.jsonl`.
- Les SHA de plusieurs paires `cybersecurity_hacking_series_*` / `merged_training_*` sont identiques : les chemins dupliqués ne doivent pas être additionnés comme de nouvelles données.
- Le manifeste de `main` n'est pas encore réconcilié avec l'arbre : il déclare 23 shards et des tailles qui ne correspondent pas à l'inventaire observé.
- La version corrigée du manifeste et le validateur strict sont présents dans la PR #48, ouverte en brouillon et non fusionnée. La correction n'est donc pas disponible sur `main`.
- La PR #50 reste ouverte en brouillon, base `main`, branche `audit/corpus-candidate-inventory-2026-11-24-run11`. Elle contient l'inventaire du 24 novembre.

## Priorité Mobile Money

L'état connu des sources des PR #11–13 reste insuffisant pour un lot :

| Source | Lignes | Réponses distinctes | Limite principale |
|---|---:|---:|---|
| PR #11 | 12 | 12 | Sous-volume ; provenance structurée non établie |
| PR #12 | 20 | 20 | Sous-volume ; provenance structurée non établie |
| PR #13 | 100 | 10 | Répétitions de réponses et forte similarité |
| **Total** | **132** | **42** | **Pas de lot de 1 000** |

La PR #38 propose un laboratoire Moov synthétique et un mécanisme de collecte avec revue humaine ; elle reste une PR de fonctionnalité, pas un lot de 1 000 exemples validés. Aucun accès à une infrastructure opérateur réelle n'est requis ni utilisé.

## État CI observé le 25 novembre

Deux exécutions récentes sur `main` ont échoué :

| Workflow | Run | Job | Résultat observé |
|---|---:|---:|---|
| CodeMaster hourly GPU watchdog and training | [45565889382](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/45565889382) | 139040451777 | Échec ; liste d'étapes vide ; archive de logs introuvable |
| CodeMaster automatic failure recovery | [45565909247](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/45565909247) | 139040519320 | Échec ; liste d'étapes vide ; archive de logs introuvable |

Les deux runs datent du 25 novembre 2026 vers 07:09 UTC. Les appels de lecture des jobs ont retourné `steps: []`; le téléchargement des logs a répondu `BlobNotFound`. Ces éléments montrent que les jobs n'ont fourni aucune étape diagnostiquable. Ils ne suffisent pas à attribuer la cause aux runners, aux permissions, aux quotas ou au code.

Autre point de configuration confirmé :
- Le workflow `.github/workflows/validate-training.yml` sur `main` est déclenché par `push` et `workflow_dispatch`, mais pas par `pull_request`.
- La version de ce workflow dans la PR #48 ajoute un déclencheur `pull_request` vers `main`, avec filtres sur les scripts Python, les JSONL, le manifeste et le workflow.
- Tant que la PR #48 n'est pas fusionnée, ce déclencheur n'est pas actif sur `main`. En outre, les filtres `pull_request` proposés dans la PR #48 ne couvrent que les scripts Python, les JSONL, le manifeste et le workflow : ils n'incluent pas les fichiers Markdown du registre et des rapports modifiés par la PR #50. Même après fusion de la PR #48, cette PR #50 ne déclencherait donc pas ce workflow sans élargissement des filtres.

La cause des échecs des deux workflows planifiés reste indéterminée. Aucune CI verte n'est revendiquée.

## Contrôles effectués pendant cette exécution

- Lecture de l'arbre Git complet de `main` et identification des chemins de plan, registre, manifeste, scripts et données.
- Lecture du registre `main`, du manifeste `main`, du roadmap et du README des données.
- Lecture du registre, du manifeste corrigé et du workflow proposés dans la branche de la PR #48.
- Vérification des métadonnées et de l'état des PR #48, #50 et #38.
- Lecture des deux runs Actions récents, de leurs jobs, des étapes et des archives de logs.

## Limites

- Aucun JSONL historique complet n'a été re-téléchargé ni repassé dans un audit sémantique exhaustif pendant cette exécution ; les mesures de similarité du 24 novembre restent des résultats antérieurs, pas un nouveau contrôle.
- Les tests unitaires du validateur n'ont pas été exécutés dans cet environnement pendant cette exécution.
- Les logs Actions manquants empêchent de déterminer la cause exacte des échecs.
- La revue technique indépendante, la revue humaine de chaque réponse, l'analyse exhaustive des données personnelles et l'examen des licences restent nécessaires.
- La présence d'un fichier ou d'une PR n'est pas une preuve de validation d'un lot.

## Prochaine étape

1. Faire examiner la PR #48 et son changement de workflow/manifest par le propriétaire, sans fusion automatique.
2. Obtenir une exécution CI diagnostiquable, puis une exécution verte du validateur sur une branche candidate.
3. Construire les scénarios Mobile Money à partir de cas métier indépendants : machines à états USSD, événements webhook retardés ou désordonnés, rapprochement multi-acteurs, contrôle d'accès objet, gestion des clés, KYC, SIM swap, terminaux agents, QR marchands et résilience télécom.
4. N'accepter LOT-0001 que lorsque 1 000 exemples complets, distincts, sûrs, traçables et relus ont passé tous les contrôles.

**Compteur inchangé : 0 lot / 700 ; 0 exemple / 700 000.**
