# CodeMaster AI — entraînement du modèle 1B

Ce dossier prépare un modèle spécialisé CodeMaster à partir de **Llama 3.2 1B Instruct Abliterated** et d'un jeu de données contrôlé. Le résultat attendu est un adaptateur LoRA entraîné pour le style, les domaines et les méthodes de travail de CodeMaster AI.

> **Important :** aucun poids n'est entraîné ni inclus dans GitHub par ces fichiers. Le dépôt contient le pipeline et un petit jeu de démarrage. L'entraînement réel doit être exécuté sur une machine GPU distante (par exemple un notebook Colab avec T4 16 Go, si disponible). Le PC Windows de 4 Go de RAM servira à l'inférence du modèle quantifié, pas à son entraînement.

## 1. Modèle de départ

- Identifiant Hugging Face : `mylesgoose/Llama-3.2-1B-Instruct-abliterated`
- Famille : Llama, pas Qwen
- Taille : environ 1 milliard de paramètres
- Format d'entraînement : QLoRA 4 bits + adaptateur LoRA
- Sortie : adaptateur `training/outputs/codemaster-lora`

Cette base est une variante dont les refus automatiques ont été réduits. Cela ne garantit ni une réponse à absolument toute demande, ni une qualité supérieure. Les résultats doivent être évalués, surtout en français. Respecter la licence Llama 3.2 et ses conditions d'utilisation.

## 2. Jeu de données

État consolidé au 13 novembre 2026 : `data/merged_training_01.jsonl` à `data/merged_training_04.jsonl` contiennent 1 377 conversations uniques. Le corpus comprend les 1 264 conversations déjà fusionnées, 13 conversations générales auparavant omises et 100 scénarios Deep Web/Dark Web enrichis avec des réponses contextualisées. Le fichier Deep Web brut reste une archive et n’est pas utilisé directement, car ses réponses étaient trop répétitives. `data/eval.jsonl` (6 exemples) reste séparé. Le manifeste `data/corpus_manifest.json` décrit les sources et les comptes.

Le format est JSONL : un objet JSON par ligne, avec une liste `messages` utilisant les rôles `user` et `assistant`.

- `data/train_1000.jsonl` : 1 000 exemples de conversation courante.
- `data/cybersecurity.jsonl` : questions/réponses de cybersécurité pour donner une priorité technique au domaine.
- `data/eval.jsonl` : questions de contrôle qui ne doivent pas être utilisées pour l'entraînement.

Les exemples enseignent à CodeMaster son identité, un dialogue français/anglais, la distinction entre discussion théorique et action réelle, et une réponse nuancée aux sujets sensibles. Ils ne doivent pas enseigner l'exécution d'actes nuisibles ou non autorisés.

Pour améliorer réellement le modèle, remplacer progressivement les exemples de démonstration par un corpus plus varié et relu, car les 1 000 exemples actuels sont des formulations d'entraînement initiales sur 25 thèmes, pas un corpus expert complet, relues et autorisées. Ne pas ajouter de conversations privées, secrets, mots de passe ou données personnelles sans consentement.

## 3. Entraînement GPU

Sur une session GPU compatible (T4 16 Go ou mieux) :

```bash
pip install -r training/requirements.txt
python training/prepare_dataset.py
python training/train_qlora.py
```

Le script de préparation reconstruit les fragments à partir des sources conservées; le script QLoRA charge automatiquement tous les fichiers `merged_training_*.jsonl`. Le jeu eval reste séparé. Le script vérifie la présence d'un GPU CUDA et s'arrête proprement si aucun GPU n'est disponible. Les paramètres sont volontairement prudents : séquence 1024, batch 1, accumulation 8, gradient checkpointing.

Chaque session d'entraînement est plafonnée à 3 heures (10 800 secondes maximum), sauvegarde un checkpoint toutes les 25 étapes et peut reprendre depuis le dernier checkpoint trouvé. La limite protège la durée d'une session, elle ne planifie pas à elle seule les prochaines journées. Ne pas lancer l'entraînement sur le PC Windows 4 Go.

Voir `training/CLOUD_GPU_AUTOMATION.md` pour la cible gratuite de 3 h/jour et les limites actuelles des fournisseurs.

## 4. Après l'entraînement

Le dossier `training/outputs/codemaster-lora` contient l'adaptateur, pas encore un modèle Ollama autonome. Pour le déployer :

1. Fusionner l'adaptateur avec la base sur la même machine GPU.
2. Convertir le modèle fusionné en GGUF avec une version compatible de llama.cpp.
3. Quantifier en Q4_K_M pour réduire la mémoire.
4. Créer un modèle Ollama avec un Modelfile pointant vers le GGUF.
5. Tester la conversation dans CMD, puis via l'API CodeMaster.

Ne jamais téléverser les poids volumineux dans le dépôt Git. Les publier éventuellement sur Hugging Face dans un dépôt séparé, après vérification de la licence et des données.

## 5. Contrôle qualité obligatoire

Comparer la base et le modèle entraîné avec les mêmes questions dans `data/eval.jsonl`. Vérifier :

- réponses naturelles et exactes en français ;
- suivi du contexte et identité CodeMaster ;
- discussion possible des thèmes sensibles à visée informative ;
- absence de refus automatiques injustifiés ;
- refus des demandes d'actions clairement malveillantes ou non autorisées ;
- absence de réponses inventées et de prétentions d'action non réalisée.

Ne pas remplacer le modèle actuellement configuré tant que les tests ne sont pas satisfaisants. Conserver un moyen de revenir au modèle précédent.

## 6. Configuration cible d'Ollama

Après création et test du GGUF, le nom local pourra être `codemaster-1b`. Le moteur CodeMaster devra ensuite utiliser ce nom dans son fichier `.env`. Le modèle ne sera pas disponible avant l'étape d'export et son installation locale.


## 7. Recherche web autorisée

Le module `training/web_learning/ingest_url.py` permet de récupérer une page HTTPS publique après consentement explicite, de la placer en attente de vérification, puis de l'approuver manuellement. Les pages approuvées sont destinées à une future recherche documentaire (RAG), pas à un apprentissage automatique des poids. Voir `training/web_learning/README.md`.


## Extension cybersécurité — 10 000 exemples

Le corpus comporte désormais 10 séries de 1 000 conversations chacune : OSINT/reconnaissance; réseau/scanners; Web/API; audit de mots de passe et hachages; Wi-Fi; pentest en cyber-range; rétro-ingénierie; analyse de malwares; forensique; cloud/DevSecOps/SOC. Chaque série est conservée dans deux fragments de 500 lignes. Les fragments fusionnés `merged_training_01.jsonl` à `merged_training_24.jsonl` contiennent 11 377 conversations avec le corpus précédent. Le jeu `eval.jsonl` reste séparé. Les exemples traitent les outils dans des contextes légaux, défensifs ou de laboratoire.
