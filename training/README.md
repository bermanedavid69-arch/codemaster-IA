# CodeMaster AI — entraînement QLoRA

## État actuel

Le pipeline a produit un **corpus pilote** à partir d'une liste blanche de sources. Dernier résultat vérifié : **1 144 exemples d'entraînement et 193 exemples d'évaluation**, sans chevauchement exact des prompts.

Ce corpus est utile pour tester le pipeline et obtenir un premier adaptateur expérimental. Il n'est pas encore un corpus généraliste de production : il reste fortement orienté OSINT et cybersécurité. Il faut ajouter et relire des exemples de programmation, débogage, mathématiques, sciences, raisonnement, conversations multi-tours et anglais avant de viser une version robuste.

Le corpus pilote est construit de manière reproductible par \`training/build_pilot_dataset.py\`. Les fichiers sources restent intacts. Le rapport détaillé de toutes les branches est dans \`training/ALL_BRANCHES_CORPUS_AUDIT_2026-11-14.md\`.

## Modèle de base

- Modèle : \`Qwen/Qwen2.5-1.5B-Instruct\`
- Méthode : QLoRA 4 bits + adaptateur LoRA
- GPU cible : NVIDIA T4 16 Go ou mieux, selon disponibilité Kaggle
- Sortie : adaptateur \`codemaster-lora\`, puis modèle fusionné \`codemaster-merged\`

Le modèle de base est déjà un modèle instruct généraliste. Le fine-tuning pilote vise surtout le style, les consignes de dialogue et les domaines retenus ; il ne crée pas à lui seul des connaissances fiables. Respecter la licence du modèle de base et les droits associés aux données.

## Construire et vérifier le corpus pilote

Dans un clone complet du dépôt, avec les branches distantes disponibles :

\`\`\`bash
git fetch origin '+refs/heads/*:refs/remotes/origin/*'
python training/build_pilot_dataset.py --output-dir training/data/pilot
python training/prepare_dataset.py
python training/check_dataset_quality.py
\`\`\`

Le builder :
- lit uniquement les sources explicitement listées ;
- écarte les archives Deep Web brutes retenues pour exclusion ;
- retire les prompts identiques et les réponses exactement répétées ;
- met en quarantaine certains contenus de cybersécurité nécessitant une revue ;
- crée une séparation déterministe train/eval ;
- vérifie qu'aucun prompt d'évaluation n'est présent dans le train.

Les quasi-doublons sémantiques, l'exactitude factuelle et la qualité pédagogique nécessitent encore une revue humaine.

## Valider un nouveau lot de 1 000 exemples

Le validateur strict \`training/validate_corpus_batch.py\` contrôle les nouveaux candidats contre un ensemble explicite de fichiers de référence. Il exige notamment un identifiant stable, un domaine, une difficulté, un scénario, une provenance synthétique, des tags et des messages user/assistant valides. Il vérifie aussi les doublons exacts, les quasi-doublons lexicaux candidats, certains motifs de secrets et des contenus nécessitant une revue de sécurité.

Exemple depuis la racine du dépôt :

\`\`\`bash
python training/validate_corpus_batch.py \\
  --candidate training/data/candidate_mobile_money_001.jsonl \\
  --reference training/data/merged_training_01.jsonl training/data/merged_training_02.jsonl \\
  --expected-count 1000 \\
  --threshold 0.80 \\
  --output training/audits/candidate_mobile_money_001_report.json
\`\`\`

Ajouter **toutes** les sources historiques pertinentes à \`--reference\` avant de considérer le résultat. Le validateur échoue si un fichier de référence est illisible ou contient des conversations invalides. Les signaux de secrets et les motifs de sécurité exigent une revue. Le score Jaccard/SimHash est une heuristique lexicale approximative : il ne prouve pas l'indépendance sémantique. Un résultat positif ne remplace jamais la revue technique, pédagogique, de provenance/licence et de confidentialité.

Les tests sont exécutés par :

\`\`\`bash
cd training
python -m unittest test_validate_corpus_batch.py -v
\`\`\`

Le workflow de validation s'exécute désormais aussi sur les pull requests qui modifient \`training/**\` ou le workflow de validation. Il ne fusionne aucune pull request automatiquement.

## Lancer sur Kaggle

Le workflow GitHub Actions \`.github/workflows/train-kaggle.yml\` prépare le dataset privé, le téléverse vers Kaggle, soumet un kernel privé avec GPU et récupère les artefacts.

Secrets nécessaires dans GitHub **Settings > Secrets and variables > Actions** :
- \`KAGGLE_USERNAME\` : nom d'utilisateur Kaggle ;
- \`KAGGLE_API_TOKEN\` : jeton API Kaggle.

Ne jamais placer le jeton dans un fichier, un commit ou un notebook. Le workflow planifié vérifie Kaggle chaque heure, avec une limite quotidienne calculée sur le fuseau Africa/Ndjamena. Dès qu'un GPU est attribué, il laisse au fine-tuning un budget maximal de cinq heures. Une seule exécution réussie est autorisée par jour local (N'Djamena). Si Kaggle garde le kernel en file d'attente, le workflow réessaie à la vérification horaire suivante sans soumettre un second kernel. Le lancement manuel reste disponible dans **Actions > CodeMaster private GPU training (Kaggle) > Run workflow** (60, 120, 180 ou 300 minutes). Lancer le workflow depuis la branche contenant les dernières corrections du pipeline.

La disponibilité du GPU gratuit et les quotas sont décidés par Kaggle ; ils ne sont pas garantis. Le statut \`queued\` signifie qu'aucun GPU n'a encore été attribué ; \`running\` confirme le démarrage de la session. La limite de cinq heures est un budget maximal : l'entraînement peut terminer plus tôt si les époques prévues sont achevées. Le calcul se déroule sur Kaggle, jamais sur le PC Windows de 4 Go de RAM.

## Évaluer avant de déployer

Comparer la base et l'adaptateur sur le même jeu \`eval.jsonl\`. Examiner :
- loss d'évaluation et évolution pendant l'entraînement ;
- qualité du français et de l'anglais ;
- suivi du contexte et des demandes de clarification ;
- exactitude des réponses et capacité à reconnaître l'incertitude ;
- diversité des formulations et absence de répétitions ;
- explications de cybersécurité défensive sans instructions d'abus ;
- refus des actions malveillantes ou non autorisées ;
- absence de fausses affirmations d'exécution.

Les objectifs historiques de loss, perplexité et taux de réussite sont des cibles, pas des résultats garantis. Ne pas remplacer le modèle utilisé par CodeMaster tant que l'évaluation indépendante n'est pas satisfaisante.

## Après entraînement

Le dossier \`codemaster-lora\` contient l'adaptateur ; \`codemaster-merged\` contient le modèle fusionné. Pour l'utiliser dans Ollama :
1. convertir le modèle fusionné en GGUF avec une version compatible de llama.cpp ;
2. quantifier, par exemple en Q4_K_M ;
3. créer un Modelfile Ollama ;
4. tester en ligne de commande puis via l'API CodeMaster ;
5. conserver le modèle précédent pour pouvoir revenir en arrière.

Ne pas publier de poids, de données privées ou de secrets dans GitHub. Les artefacts GitHub Actions expirent après 14 jours : télécharger et archiver les sorties utiles avant expiration.
