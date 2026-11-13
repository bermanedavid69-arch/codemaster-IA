# Modèle personnalisé CodeMaster AI

## Objectif

Créer une variante de modèle portant l'identité et les compétences conversationnelles de CodeMaster AI, tout en gardant une exécution locale légère sur le PC Windows cible (4 Go de RAM).

## Modèle de base retenu pour le premier entraînement

- Base : \`Qwen/Qwen2.5-1.5B-Instruct\`.
- Licence déclarée : Apache 2.0.
- Taille : 1,54 milliard de paramètres.
- Langues : plus de 29 langues annoncées, dont le français.
- Adaptation : QLoRA 4 bits avec adaptateur LoRA.
- Entraînement : GPU distant Kaggle, si un accélérateur gratuit est disponible.
- Déploiement local visé : modèle fusionné puis quantifié GGUF Q4_K_M.
- Nom de déploiement visé : \`codemaster-1.5b\`.

La base Qwen n'est pas le produit final. Après l'entraînement, les poids seront personnalisés à partir des conversations et des données CodeMaster, puis fusionnés dans un modèle nommé CodeMaster. L'architecture et une partie des poids hérités restent toutefois ceux du modèle de départ : ce n'est pas un entraînement depuis zéro.

Références : [carte du modèle Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [présentation Qwen2.5 et licences](https://qwenlm.github.io/blog/qwen2.5/).

## Pourquoi cette base ?

Elle offre un bon compromis de taille, de dialogue déjà instruction-tuné, de compétences en programmation et de couverture multilingue. Sa licence Apache 2.0 est plus simple à exploiter que des modèles soumis à des conditions supplémentaires, sous réserve de conserver les notices de licence requises.

## Contraintes matérielles

Le PC Windows cible dispose de 4 Go de RAM. Il ne doit pas servir à entraîner le modèle. L'entraînement et la fusion s'effectuent sur un GPU distant. Le PC local ne recevra que le modèle fusionné et quantifié. Même en Q4, l'utilisation de 4 Go restera serrée : le contexte sera limité et les performances dépendront du processeur et de la mémoire disponible.

## Pipeline

1. Construire un corpus conversationnel français/anglais de qualité et le relire.
2. Valider la structure et la diversité des réponses.
3. Envoyer le corpus dans un dataset Kaggle privé via le workflow GitHub Actions.
4. Lancer QLoRA sur GPU Kaggle pour 1 à 3 heures maximum.
5. Sauvegarder les checkpoints et l'adaptateur.
6. Fusionner l'adaptateur avec la base pour créer les poids personnalisés.
7. Évaluer les réponses françaises, anglaises, la cohérence multi-tours, les hallucinations et les compétences visées.
8. Convertir en GGUF, quantifier en Q4_K_M et tester localement.
9. Configurer Ollama avec \`CODEMASTER_OLLAMA_MODEL=codemaster-1.5b\`.

## État actuel

Le pipeline QLoRA, la fusion, le workflow Kaggle privé et les contrôles de qualité sont préparés dans le dépôt. Aucun entraînement n'a encore été exécuté et aucun poids CodeMaster n'a encore été produit.

Le corpus de démonstration actuel contient 1 073 exemples et 123 réponses assistant distinctes, soit environ 11,5 %. Le seuil de qualité configuré est de 20 %. L'entraînement est donc volontairement bloqué jusqu'à ce que le corpus soit enrichi et relu.
