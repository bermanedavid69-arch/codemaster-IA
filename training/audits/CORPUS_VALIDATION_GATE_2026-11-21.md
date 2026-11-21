# Gate de validation des lots — 2026-11-21

Dépôt : `bermanedavid69-arch/codemaster-IA`  
Branche de travail : `audit/corpus-integrity-2026-11-19-run06`  
Pull request : [#48](https://github.com/bermanedavid69-arch/codemaster-IA/pull/48)  
Référence du registre : `training/VALIDATED_BATCH_REGISTER.md`

## Décision de cette exécution

**Aucun lot de 1 000 exemples n'est proposé.** Les sources Mobile Money disponibles restent insuffisantes pour constituer un lot de qualité et le corpus historique contient des exemples sans métadonnées, des réponses répétitives et des copies de fichiers déjà documentées.

Compteur officiel inchangé : **0/700 lots** et **0/700 000 exemples**. Prochain lot accepté : `LOT-0001`.

## État GitHub vérifié

- La PR #48 est ouverte, en brouillon et non fusionnée.
- Le manifeste réconcilié est présent sur la branche de la PR ; la version de `main` reste inchangée tant que cette PR n'est pas fusionnée.
- La branche de la PR #48 contient désormais un validateur strict, ses tests, la documentation d'utilisation et ce rapport.
- Aucun fichier JSONL source n'a été modifié ou supprimé.
- Aucun entraînement n'a été lancé.

## Nouvel outil ajouté

Fichier : `training/validate_corpus_batch.py`

Le validateur accepte une ou plusieurs sources candidates et une liste explicite de références. Il vérifie :

1. JSONL analysable et structure des messages alternés user/assistant ;
2. champs requis : identifiant stable, domaine, difficulté, tâche, périmètre autorisé, type de source, split, scénario, provenance synthétique et tags ;
3. longueur minimale du prompt et de la réponse, limites de longueur des messages ;
4. unicité des IDs dans le lot et contre les références qui portent un ID ;
5. doublons exacts de prompts, réponses et conversations ;
6. quasi-doublons lexicaux prompt/réponse entre candidats et références, ainsi qu'entre candidats ;
7. motifs courants de secrets et contenus nécessitant une revue de sécurité ;
8. intégrité de lecture des fichiers de référence.

Le validateur échoue en cas de référence illisible ou de conversation de référence invalide. Les anciennes sources sans métadonnées peuvent servir de références si leurs messages restent lisibles ; elles ne sont pas, pour autant, certifiées.

## Tests exécutés

Fichier : `training/test_validate_corpus_batch.py`

**Résultat local : 8 tests réussis, 0 échec, 0 erreur.** Un test de fumée CLI a aussi validé un enregistrement synthétique : code de sortie 0 et neuf contrôles à true.

Les cas testés couvrent un candidat valide, métadonnées manquantes, IDs dupliqués, doublon exact inter-fichiers, quasi-doublon inter-fichiers, référence invalide, motif de secret et séquence de rôles invalide.

La CI GitHub a bien été déclenchée sur la PR #48 (workflow run #205, commit `5ae5a4975e814889cb22ccf44ccad3e9d06855bd`) mais s'est terminée en échec ; une seconde tentative a également échoué. Les étapes n'ont pas été retournées par l'API et le téléchargement des logs a répondu `BlobNotFound`, donc la cause exacte reste indéterminée. Le workflow `.github/workflows/validate-training.yml` a été étendu à l'événement `pull_request`, puis ses filtres de chemins ont été resserrés aux scripts Python, aux JSONL, au manifeste et au workflow lui-même afin d'éviter de relancer toute la suite sur de simples mises à jour de rapports. La CI ne peut donc pas être déclarée verte.

## Exemple d'utilisation

Depuis la racine d'un clone complet du dépôt :

```bash
python training/validate_corpus_batch.py \\
  --candidate training/data/candidate_mobile_money_001.jsonl \\
  --reference training/data/merged_training_01.jsonl training/data/merged_training_02.jsonl \\
  --expected-count 1000 \\
  --threshold 0.80 \\
  --output training/audits/candidate_mobile_money_001_report.json
```

Il faut fournir **toutes** les références pertinentes : les 24 shards historiques, les corpus thématiques déjà retenus et les autres lots candidats acceptés ou en revue. Un contrôle limité à deux fichiers ne certifie pas l'absence de doublons dans le dépôt entier.

## Limites importantes

- SimHash/LSH puis Jaccard sur des trigrammes est un filtre lexical approximatif. Il peut manquer des paraphrases sémantiques et ne prouve pas l'indépendance des idées.
- Les motifs de secrets sont limités ; ils ne certifient pas l'absence de données personnelles ou de secrets inconnus.
- Les drapeaux de sécurité demandent une revue humaine ; ils ne remplacent pas une analyse du caractère défensif de chaque réponse.
- Le validateur ne certifie ni exactitude factuelle, ni qualité pédagogique, ni provenance/licence externe.
- Les résultats de tests locaux ne sont pas un résultat CI GitHub.
- Les workflows GitHub Actions #205 (deux tentatives), #208 et #211 ont échoué ; aucun détail d'étape n'a été retourné et les logs sont indisponibles via l'API connectée, donc aucune cause racine n'est affirmée.

## Comptabilisation

| Indicateur | Résultat |
|---|---:|
| Nouveaux exemples candidats générés | 0 |
| Exemples rejetés après génération | 0 |
| Exemples validés et crédités | **0** |
| Lots validés | **0 / 700** |
| Exemples crédités | **0 / 700 000** |
| Prochain lot accepté | **LOT-0001** |

Aucune fusion automatique n'a été effectuée.
