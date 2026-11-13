# Modèle spécialisé CodeMaster AI — plan de construction

## Objectif

Créer une variante de modèle portant l'identité et les compétences conversationnelles de CodeMaster AI, tout en gardant une exécution locale légère sur le PC Windows cible (4 Go de RAM).

## Choix technique initial

- Base candidate : `mylesgoose/Llama-3.2-1B-Instruct-abliterated`.
- Famille : Llama 3.2 1B, pas Qwen.
- Adaptation : QLoRA 4 bits avec adaptateur LoRA.
- Entraînement : environnement Linux distant avec GPU CUDA, idéalement T4 16 Go ou équivalent.
- Déploiement local visé : GGUF quantifié Q4_K_M via Ollama.
- Nom de déploiement visé : `codemaster-1b`.

Cette base est un point de départ expérimental. Les variantes dites abliterated réduisent certains comportements de refus, mais peuvent perdre en qualité et ne garantissent pas de répondre à toutes les requêtes. Le modèle doit être évalué avec un jeu français/anglais propre au projet.

La licence affichée pour la base est Llama 3.2 Community License. Lire et respecter cette licence et les règles d'utilisation associées avant toute redistribution ou usage commercial.

## Pourquoi pas d'entraînement sur le PC cible ?

Le PC cible dispose de 4 Go de RAM. Cela ne suffit pas pour charger confortablement les dépendances d'entraînement, le modèle, les états d'optimisation et les données. La machine locale doit uniquement exécuter le modèle exporté et quantifié. L'entraînement et la fusion doivent être réalisés sur une machine GPU distante.

## Pipeline

1. Construire et relire un corpus de conversations JSONL.
2. Valider les fichiers avec `python training/prepare_dataset.py`.
3. Lancer QLoRA depuis un environnement GPU avec `python training/train_qlora.py`.
4. Évaluer le modèle et comparer la base avec l'adaptateur.
5. Fusionner avec `python training/merge_adapter.py`.
6. Convertir le modèle fusionné en GGUF avec llama.cpp et quantifier en Q4_K_M.
7. Créer le modèle Ollama avec `training/Modelfile.example`.
8. Configurer le moteur avec `CODEMASTER_OLLAMA_MODEL=codemaster-1b`.
9. Tester d'abord dans CMD, puis dans l'interface CodeMaster.

## État

Le dépôt contient le pipeline initial, un jeu de démonstration et les consignes. Aucun entraînement n'a encore été exécuté, aucun adaptateur n'a été produit et aucun modèle n'est installé sur le PC. Ces étapes nécessitent l'exécution effective sur une machine GPU puis sur Windows.
