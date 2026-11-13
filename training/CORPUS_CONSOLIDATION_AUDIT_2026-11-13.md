# CodeMaster AI — audit et consolidation du corpus

Date de l'audit : 2026-11-13  
Branche de travail : \`audit/corpus-consolidation-2026-11-13\`  
Branche de référence : \`main\`

## Règle de sécurité

Cette branche ne fusionne aucune PR et ne supprime ni ne remplace aucun corpus source. Les fichiers d'entraînement, de validation et d'évaluation restent séparés. L'entraînement est interdit tant que l'audit complet local/Kaggle n'a pas produit un rapport accepté et qu'un contrôle humain des échantillons n'a pas été effectué.

## Constats confirmés pendant l'inspection GitHub

1. Le manifeste \`training/data/corpus_manifest.json\` annonce 11 377 exemples et décrit les fragments \`merged_training_01.jsonl\` à \`merged_training_23.jsonl\`, mais le dépôt contient aussi \`merged_training_24.jsonl\`. Le manifeste et les fichiers ne sont donc pas synchronisés.
2. Le code de fusion \`training/merge_training_data.py\` ne déclare comme sources consolidées que les fragments 01 à 04 et les 20 fichiers des séries cybersécurité. Il ne prend pas en compte toutes les contributions récemment découvertes ni les lots vérifiés des branches de travail.
3. Le script de fusion supprime les fichiers \`merged_training_*.jsonl\` qui ne sont pas dans sa sortie calculée. Exécuter ce script sans sauvegarde peut donc supprimer les fragments 05 à 24.
4. Les chaînes de normalisation et d'écriture dans les scripts existants doivent être corrigées et testées : les expressions régulières de normalisation utilisent une séquence d'échappement incorrecte, et le séparateur de ligne du script de fusion est écrit comme une séquence littérale échappée plutôt qu'un saut de ligne réel. L'argument `newline` fourni à `open()` est lui aussi invalide et peut faire échouer la fusion avant même l'écriture.
5. Le workflow `validate-training.yml` est déclenché sur les pushes vers `main`, pas sur les PR. Il exécute le pipeline de fusion existant et ne permet donc pas une validation sûre de cette PR tant que ce pipeline n'est pas corrigé.
6. Le test existant \`training/test_check_dataset_quality.py\` importe \`TRAIN_FILES\`, alors que le fichier \`check_dataset_quality.py\` inspecté ne définit pas cette constante. Le test est donc incohérent avec l'implémentation actuelle.
6. \`training/check_dataset_quality.py\` examine tous les fichiers \`merged_training_*.jsonl\`, ce qui peut inclure le fragment 24 non listé dans le manifeste.
8. Le fichier consolidé \`cybersecurity_merged_verified_clean.jsonl\` de la branche \`merge/verified-cybersecurity-clean\` a le même SHA Git que \`cybersecurity_verified_003_pr18_pr19.jsonl\` : ne pas les compter deux fois.
9. Dans cette même branche, le lot 002 et le lot 003 utilisent des gabarits de réponse très similaires. L'échantillon de fin du lot 001 montre aussi des formulations très répétitives. Les volumes déclarés ne sont pas une validation de qualité.
9. \`train_1000.jsonl\` ne doit pas être admis automatiquement : les extraits consultés sont des conseils génériques et le diff antérieur montrait 191 lignes ajoutées, pas 1 000.
10. \`eval.jsonl\` reste isolé. Les six exemples actuellement décrits ne suffisent pas à démontrer une évaluation représentative.

## Décision provisoire sur les sources

| Source | Décision |
|---|---|
| \`merged_training_01..23\` | Sources historiques candidates ; audit complet requis |
| \`merged_training_24\` | Quarantaine logique jusqu'à audit ; absente du manifeste et très templatisée dans l'échantillon |
| Séries cybersécurité 01..10, deux parties chacune | Audit structurel, doublons et qualité requis avant sélection |
| Branche \`data/cybersecurity-corpus-deduplicated-13954\` | Ne pas fusionner directement ; base divergente |
| Branche \`merge/verified-cybersecurity-clean\` | Ne pas fusionner directement ; comparer les lots et éliminer les copies |
| \`cybersecurity_merged_verified_clean.jsonl\` | Exclure comme copie exacte du lot 003 |
| \`train_1000.jsonl\` | Exclure provisoirement, reconstruire ou réécrire |
| \`train.jsonl\` | Petit lot candidat à évaluer |
| \`deep_dark_web_navigation_series_011_020.jsonl\` | Archive brute, ne pas fusionner directement |
| \`deep_dark_web_navigation_enriched_100.jsonl\` | Candidat à contrôler, pas validé par son nom seul |
| \`eval.jsonl\` | Évaluation uniquement, jamais entraînement |

## Outil d'audit ajouté

\`audit_corpus.py\` effectue une inspection en lecture seule de tous les fichiers JSONL du dossier de données :
- nombre de lignes, exemples valides et invalides par fichier ;
- validation du schéma conversationnel ;
- empreintes SHA-256 des fichiers pour détecter les copies exactes ;
- doublons exacts de conversations et de prompts ;
- réponses répétées ;
- candidats de prompts quasi identiques, avec comparaison bornée ;
- signalement des fichiers d'évaluation par leur nom.

Commande depuis la racine du dépôt :

\`\`\`bash
python training/audit_corpus.py --data-dir training/data --output training/corpus_audit_report.json
\`\`\`

Le rapport est un audit structurel et de similarité, pas un jugement d'exactitude technique. Les quasi-doublons nécessitent une revue humaine. Le script ne fusionne, ne renomme et ne supprime aucune donnée.

Des tests unitaires ciblés ont été ajoutés dans `training/test_audit_corpus.py`, avec un workflow PR isolé `.github/workflows/audit-corpus.yml`. Ce workflow ne lance pas le pipeline d'entraînement ni le script de fusion ; il compile uniquement l'outil d'audit et exécute ses tests.

## Conditions préalables à toute consolidation

- Exécuter l'audit sur une copie complète de tous les fichiers de données.
- Contrôler chaque erreur JSONL et chaque schéma invalide.
- Comparer les SHA de fichiers et de lignes, puis examiner les quasi-doublons.
- Définir une liste blanche explicite des sources retenues.
- Séparer train/validation/eval par groupes de conversations et prévenir les fuites entre splits.
- Réécrire les scripts de fusion pour qu'ils soient non destructifs par défaut, déterministes et testés ; aucune suppression automatique de fragments.
- Corriger les tests et faire tourner toute la suite.
- Mettre à jour le manifeste uniquement à partir des résultats mesurés par l'audit.
- Exiger une revue humaine de l'exactitude, de la diversité, des droits et de la sécurité des exemples.

## Statut

- [x] Inspection des branches et des PR disponibles
- [x] Identification des anomalies de manifeste et du pipeline
- [x] Détection d'une copie exacte entre deux lots vérifiés
- [x] Création d'une branche de consolidation isolée
- [x] Ajout d'un audit JSONL en lecture seule
- [x] Ajout de tests unitaires dédiés et d'un workflow PR sans entraînement
- [x] Compilation Python et 3 tests unitaires de l'auditeur réussis sur GitHub Actions (run 3)
- [x] Audit automatisé réussi sur les 61 fichiers JSONL présents à la racine de `training/data` (run GitHub Actions 43522983815)
- [ ] Correction et tests du pipeline
- [ ] Constitution du corpus canonique
- [ ] Manifeste mesuré et validé
- [ ] Préparation finale Kaggle
- [ ] Entraînement et évaluation

Aucun entraînement n'a été lancé.


## Résultats mesurés de l'audit global (run GitHub Actions 43522983815)

L'audit en lecture seule a terminé avec succès le 2026-11-13 sur le contenu de `training/data` de cette branche. Le rapport JSON a été téléversé dans l'artefact `codemaster-corpus-audit-report` (ID 14083118094 ; conservation jusqu'au 2026-11-27).

- 61 fichiers JSONL analysés ; 22 860 lignes non vides ; 22 860 structures conversationnelles valides ; 0 ligne invalide ; 0 ligne vide.
- 20 paires de fichiers sont des copies binaires exactes. Dans 19 cas, les fichiers `cybersecurity_hacking_series_*` sont recopiés à l'identique dans `merged_training_05.jsonl` à `merged_training_24.jsonl` (10 000 lignes redondantes). La 20e paire est également signalée par SHA-256 et doit être conservée dans le rapport d'exclusion avant toute consolidation.
- 11 354 groupes de conversations exactement dupliquées (11 354 occurrences excédentaires ; groupes de 2), soit environ 11 506 conversations uniques au niveau de l'empreinte complète sur ce seul dossier.
- 11 377 groupes de prompts identiques ; 11 387 groupes de réponses répétées ; 381 candidats de prompts quasi identiques détectés avant la limite de comparaison.
- Le comparateur de quasi-doublons a atteint sa limite opérationnelle de 50 000 comparaisons (le compteur final affiche 50 001 en raison du contrôle après incrément) : la liste de 381 candidats n'est donc pas exhaustive.
- `eval.jsonl` contient 6 exemples ; il reste séparé du train et doit être exclu de toute consolidation d'entraînement.

### Interprétation et limites

Le taux de validité de 100 % signifie uniquement que les lignes sont du JSON valide et respectent le schéma conversationnel simple attendu par l'auditeur. Il ne valide ni l'exactitude technique, ni l'utilité pédagogique, ni la diversité réelle, ni l'innocuité, ni les droits d'utilisation. Les réponses répétées et les 20 paires de fichiers identiques montrent que le total brut de 22 860 ne correspond pas à 22 860 exemples indépendants.

Le script utilise actuellement `glob("*.jsonl")` : le périmètre est donc limité aux fichiers JSONL directement dans `training/data`, pas aux sous-dossiers, aux autres branches non fusionnées, aux PR ouvertes non intégrées ni aux fichiers stockés ailleurs dans le dépôt. Les corpus des PR/branches séparées doivent être audités dans un passage complémentaire avant de parler d'un audit exhaustif de tout GitHub.

**Décision : audit structurel du dossier terminé et réussi ; corpus non validé pour l'entraînement.** Les doublons exacts doivent être neutralisés dans la future liste blanche sans supprimer les sources. Les quasi-doublons, réponses répétées et contenus techniques exigent encore une revue qualité indépendante. Aucun fichier source, manifeste, pipeline ou entraînement n'a été modifié par cet audit.
