# Compte rendu CI et précontrôle du corpus — 2026-11-22

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Branche : `audit/corpus-integrity-2026-11-19-run06`  
Pull request : [#48](https://github.com/bermanedavid69-arch/codemaster-IA/pull/48)  
Référence de travail : `31223340f79f6828dafa996a5f6d276c8ff8e31d`

## Décision

Aucun nouveau lot Mobile Money de 1 000 exemples n'est proposé. Les sources précédemment auditées restent insuffisantes et aucun candidat inédit n'a passé la revue sémantique, technique et de provenance. Le compteur reste à **0/700 lots** et **0/700 000 exemples**. Prochain lot accepté : `LOT-0001`.

## Vérification du plan et des sources

- Le registre de la branche indique toujours zéro lot complet accepté.
- Le manifeste corrigé de la branche décrit 24 shards `merged_training`, totalisant 11 377 lignes (450, 450, 450, 27 puis 20 × 500).
- La version du manifeste sur `main` n'a pas encore reçu cette correction tant que la PR #48 reste non fusionnée.
- Les 20 fichiers `cybersecurity_hacking_series` restent des copies exactes des shards `merged_training_05..24` ; ils ne doivent pas être comptés une seconde fois.
- Les sources Mobile Money des PR #11–13 représentent 132 lignes, mais seulement 42 réponses exactement distinctes et 450 paires de réponses avec Jaccard ≥ 0,80 selon l'audit précédent. Elles ne constituent pas un lot accepté.
- Aucun fichier JSONL candidat nouveau n'a été créé dans cette exécution.

## Vérification GitHub Actions

Workflow : `CodeMaster training data validation`  
Run : [#214](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/44885382285)  
Commit : `31223340f79f6828dafa996a5f6d276c8ff8e31d`

Une relance des jobs en échec a été demandée. La seconde tentative s'est également terminée en échec en environ deux secondes.

Détails observables pour la tentative 2 :
- job `validate-training` : échec ;
- tableau des étapes : vide ;
- `runner_id = 0` et `runner_name` vide ;
- téléchargement des journaux : réponse `BlobNotFound`.

Ces éléments indiquent que le job n'a apparemment pas été pris en charge par un runner GitHub. Ils ne permettent pas d'établir une cause racine certaine dans le code du dépôt. La CI reste donc **non vérifiée** ; aucun succès n'est revendiqué.

## Contrôles et limites

| Contrôle | Résultat |
|---|---|
| Lecture du registre et du manifeste de la branche | Effectuée |
| Vérification du statut de la PR #48 | Ouverte, brouillon, non fusionnée |
| Vérification de la dernière tentative CI | Échec, runner non attribué dans les données disponibles |
| Revue d'un lot candidat de 1 000 exemples | Aucun candidat nouveau |
| Déduplication globale d'un nouveau lot | Non applicable, aucun candidat |
| Revue experte et validation pédagogique | Non effectuées pour un nouveau lot |
| Entraînement | Non lancé |

Le validateur existant utilise SimHash/LSH et Jaccard sur des trigrammes : ce filtre est lexical et approximatif, pas une preuve d'indépendance sémantique. Les motifs de secrets sont partiels et ne remplacent pas une revue de confidentialité. L'exactitude technique et la provenance/licence demandent toujours une validation humaine.

## Comptabilisation

- Nouveaux exemples candidats : **0**
- Exemples rejetés après génération : **0**
- Exemples crédités : **0**
- Lots validés : **0/700**
- Exemples crédités : **0/700 000**
- Prochain lot : **LOT-0001**

Aucune fusion automatique n'a été effectuée. Aucun fichier source JSONL n'a été modifié ou supprimé.
