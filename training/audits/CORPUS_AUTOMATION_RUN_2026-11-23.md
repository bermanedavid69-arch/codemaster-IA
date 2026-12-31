# Rapport d'exécution corpus cybersécurité — 2026-11-23

Dépôt : bermanedavid69-arch/codemaster-IA
Branche de suivi : audit/corpus-integrity-2026-11-19-run06
Pull request : [#48](https://github.com/bermanedavid69-arch/codemaster-IA/pull/48)
Commit de base observé sur main : 4be4e81ecb1f16478db11574b17149703faf7c4d

## Décision sur le lot

Aucun nouveau lot de 1 000 exemples n'est proposé. Les sources historiques Mobile Money des PR #11–13 restent insuffisantes selon le dernier audit inscrit au registre : 132 lignes, 42 réponses exactes distinctes et 450 paires de réponses avec Jaccard ≥ 0,80. Ces chiffres sont des résultats antérieurs, pas un nouvel audit exhaustif réalisé aujourd'hui.

Le registre de la branche indique toujours :
- lots entièrement validés : **0 / 700** ;
- exemples crédités : **0 / 700 000** ;
- prochain lot accepté : **LOT-0001**.

Aucun nouveau JSONL candidat n'a été créé, aucun exemple n'a été crédité ou rejeté après génération, aucun fichier JSONL source n'a été modifié, aucun entraînement n'a été lancé et aucune fusion n'a été effectuée.

## Plan, inventaire et état GitHub vérifiés

- Lecture du registre cumulatif de la branche : effectuée.
- Lecture du manifeste de la branche : effectuée. Il décrit 24 shards merged_training, soit 11 377 lignes (450, 450, 450, 27 puis 20 × 500).
- La version du manifeste sur main reste antérieure à cette réconciliation tant que la PR #48 n'est pas fusionnée.
- La PR #48 est ouverte, en brouillon, non fusionnée et signalée fusionnable par GitHub.
- Les sources Mobile Money des PR #11–13 ne forment pas un lot complet et ne sont pas comptées.

## Diagnostic nouveau : absence d'attribution de runner GitHub Actions

Trois workflows distincts ont été vérifiés :

| Workflow | Run | Job | Résultat observable |
|---|---:|---:|---|
| Validation corpus sur PR #48 | #214, tentative 2 | 137142969975 | échec, 0 étape, runner_id=0, nom du runner vide |
| Watchdog / entraînement planifié | #190 | 137594347483 | échec, 0 étape, runner_id=0, nom du runner vide |
| Récupération automatique | #208 | 137594396298 | échec, 0 étape, runner_id=0, nom du runner vide |

Les trois jobs ciblent ubuntu-latest et se terminent en environ deux secondes sans exécuter d'étape. Liens :
- [Validation run #214](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/44885382285)
- [Watchdog run #190](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/45145708479)
- [Recovery run #208](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/45145723520)

Ce motif transversal indique un blocage avant l'exécution des étapes, au niveau de l'attribution/provisionnement du runner ou de la disponibilité Actions. Il ne prouve pas une erreur dans le code du validateur. Les étapes sont vides et les journaux de jobs n'ont pas été fournis par l'API.

Les paramètres de facturation, quotas et politiques Actions du compte ne sont pas exposés par la connexion GitHub utilisée ici ; leur état ne peut donc pas être certifié. Le propriétaire du dépôt doit vérifier dans GitHub que Actions est autorisé, que les runners GitHub-hosted sont permis, que les minutes/budgets ne bloquent pas les jobs et qu'aucune politique du compte ou de l'organisation ne suspend les runners.

Ne pas remplacer arbitrairement ubuntu-latest par un autre label : les trois workflows échouent avant la première étape, donc un changement de label ne serait pas une correction démontrée.

## Limites de validation

- Aucun lot candidat de 1 000 lignes n'a été généré ; les contrôles JSONL, ID, secrets, déduplication et diversité ne sont donc pas applicables à un nouveau lot.
- Les résultats historiques de similarité sont lexicaux et approximatifs ; ils ne prouvent pas la similarité ou la différence sémantique.
- Le validateur local ajouté précédemment a huit tests unitaires annoncés réussis dans le rapport antérieur, mais aucun nouveau test local n'a été exécuté pendant cette passe.
- La CI GitHub reste non vérifiée ; aucun succès n'est revendiqué.
- L'exactitude technique, la qualité pédagogique, la provenance/licence et la confidentialité exigent toujours une revue spécialisée.

## Prochaine action

Rétablir d'abord l'attribution de runners GitHub Actions et obtenir au moins une exécution verte du validateur. Ensuite seulement, préparer des scénarios Mobile Money indépendants, avec preuves synthétiques, réponses spécifiques et critères de validation propres à chaque cas. Ne pas remplir artificiellement le lot pour atteindre le quota.

## Comptabilisation de cette exécution

- Nouveaux candidats : **0**
- Exemples rejetés après génération : **0**
- Exemples validés : **0**
- Lots validés : **0 / 700**
- Exemples crédités : **0 / 700 000**
- Prochain lot : **LOT-0001**
- Entraînement : **non lancé**
- Fusion automatique : **aucune**
