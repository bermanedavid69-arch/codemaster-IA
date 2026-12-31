# CodeMaster AI — rapport d'exécution du 30 novembre 2026

## Décision

Aucun candidat de LOT-0001 n'a été créé ou crédité pendant cette exécution. Les sources historiques examinées précédemment ne fournissent pas 1 000 scénarios Mobile Money indépendants et conformes. Le compteur reste à **0/700 lots** et **0/700 000 exemples** ; le prochain lot reste **LOT-0001**.

## État du dépôt et du plan

- Dépôt privé : `bermanedavid69-arch/codemaster-IA`, branche par défaut `main`.
- L'arbre Git récursif de `main` a été récupéré sans troncature.
- Le plan canonique et l'allocation des 700 lots sont lisibles sur la branche de la PR #51, mais ne sont pas intégrés à `main`.
- Le registre de `main` est encore daté du 18 novembre ; le registre de la branche PR #48 est daté du 29 novembre et reste à 0/700.
- Les PR #48, #50, #51, #53 et #54 sont encore ouvertes en brouillon au moment de cette vérification. Aucune n'a été fusionnée pendant cette exécution.

## Réconciliation du manifeste : anomalie confirmée sur main

Le contrôle du tree Git et le parsing JSON du manifeste donnent :

| Élément | main | Branche PR #48 |
|---|---:|---:|
| Fichiers `merged_training_01..24.jsonl` présents dans l'arbre | 24 | 24 |
| Entrées shard dans le manifeste | 23 | 24 |
| Total déclaré | 11 377 | 11 377 |
| Somme des tailles par shard | 11 377 | 11 377 |

Le total global de `main` est donc conservé, mais sa ventilation est erronée : elle indique 500 lignes pour les shards 01 à 22 puis 377 pour le shard 23, et omet le shard 24. La réconciliation proposée dans la PR #48 liste les tailles observées 450, 450, 450, 27 puis 20 × 500, soit 11 377 lignes. Le manifeste corrigé de la branche PR #48 a été reparsé avec succès. Cette correction n'est pas sur `main tant que la PR n'est pas fusionnée.

Les séries `cybersecurity_hacking_series_01..10` demeurent des copies exactes des shards `merged_training_05..24` selon l'inventaire précédent ; elles ne doivent pas être ajoutées une seconde fois au volume historique.

## État des workflows GitHub Actions

Les deux exécutions les plus récentes récupérées sur `main` sont en échec :

| Workflow | Run | Job | Résultat |
|---|---:|---:|---|
| CodeMaster hourly GPU watchdog and training | #321 / 46383744597 | 141728820310 (`train`) | failure |
| CodeMaster automatic failure recovery | #339 / 46383756645 | 141728859583 (`diagnose-and-recover`) | failure |

Pour ces deux jobs, l'API retourne une liste d'étapes vide ; la récupération des journaux échoue avec `404 BlobNotFound`. Les détails exposés par la connexion ne donnent pas le runner ni la cause racine. Il serait donc incorrect d'affirmer que le code de formation ou le validateur est la cause, ou de conclure précisément à un problème de facturation/quotas. Aucun workflow de validation de LOT-0001 n'a produit de résultat vert.

## Revue du validateur sur la branche PR #48

Le fichier `training/validate_corpus_batch.py` et ses 13 méthodes de test ont été relus. Les corrections précédemment enregistrées sur cette branche imposent bien `split=train_candidate` et l'énumération canonique des difficultés. Les tests n'ont pas été exécutés dans cette passe.

Limites techniques relevées à conserver dans la revue :

1. Le contrôle de quasi-doublons repose sur SimHash/LSH et Jaccard lexical sur trigrammes. C'est un filtre approximatif ; il ne prouve pas l'indépendance sémantique et peut manquer des paraphrases.
2. Le validateur ne calcule pas de seuils de concentration/diversité par domaine, tâche, difficulté, acteur ou type d'architecture, alors que le plan 700k exige cette analyse.
3. La règle de revue `replay ... otp` peut signaler des explications défensives légitimes sur la protection contre le rejeu. Les drapeaux doivent rester des demandes de revue humaine, pas être interprétés automatiquement comme une intention malveillante.
4. La provenance exige actuellement `type=synthetic` et une méthode non vide ; date de création, identifiant de conception et statut de revue ne sont pas tous imposés par le validateur.
5. Le résultat dépend des fichiers fournis explicitement à `--reference`. Une liste incomplète de branches ou de shards ne permet pas de certifier l'absence de collisions historiques.

Ces limites ne rendent pas le validateur inutile ; elles empêchent simplement de le présenter comme une certification complète à lui seul.

## Production de données

- Nouveaux exemples produits : **0**.
- Exemples candidats rejetés après génération : **0** (aucun candidat nouveau soumis).
- Sources historiques converties artificiellement en provenance synthétique : **0**.
- Fichiers JSONL sources modifiés : **0**.
- Entraînement lancé : non.
- Fusion automatique : aucune.

Les 252 conversations examinées le 29 novembre restent le dernier inventaire ponctuel des PR #11, #12, #13, #24 et #38 ; les chiffres de similarité de ce rapport antérieur n'ont pas été recalculés dans cette exécution.

## Prochaines actions

1. Faire examiner la correction du manifeste dans la PR #48 avant son éventuelle fusion humaine.
2. Ajouter au validateur un rapport de distribution des domaines/tâches/difficultés et documenter ses limites sémantiques.
3. Ajuster les drapeaux de revue pour distinguer une discussion défensive du rejeu d'une demande d'abus.
4. Rétablir une exécution Actions avec étapes et journaux exploitables.
5. Construire les scénarios Mobile Money à partir de cas métier et de preuves synthétiques réellement indépendants ; ne pas enrichir les anciennes lignes en inventant leur provenance.
6. Ne soumettre LOT-0001 que lorsque 1 000 exemples complets ont passé tous les contrôles et la revue humaine.

## Limites de cette exécution

L'arbre principal et les fichiers de plan/registre ciblés ont été lus. Les 24 shards n'ont pas tous été téléchargés et comparés intégralement dans cette passe ; les chiffres historiques de similarité sont repris comme résultats d'audits antérieurs, pas comme une nouvelle mesure. Aucun test local ou CI n'est déclaré réussi. La qualité technique, les licences, l'absence exhaustive de données personnelles et la diversité sémantique exigent encore une revue indépendante.
