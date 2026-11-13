# Règles de préparation du jeu de données

Les fichiers `train.jsonl` et `deep_dark_web_navigation_enriched_100.jsonl` sont des sources d’entraînement; `merged_training_01.jsonl` à `merged_training_04.jsonl` constituent le corpus consolidé de 1 377 conversations. `deep_dark_web_navigation_series_011_020.jsonl` est conservé comme archive brute et ne doit pas être fusionné directement. `eval.jsonl` reste un jeu de test distinct. Chaque ligne doit être un objet JSON valide contenant `messages`.

## Qualité attendue

Avant une vraie session :
- viser au moins 200 conversations d'entraînement relues, puis augmenter progressivement vers 1 000 ou plus ;
- garder un jeu d'évaluation distinct, jamais copié dans l'entraînement ;
- couvrir français et anglais, dialogues courts et longs, questions de suivi et corrections d'erreurs ;
- inclure les domaines réellement visés par CodeMaster : programmation, informatique, sciences, culture, analyse et cybersécurité défensive ;
- inclure des exemples où le modèle explique un sujet controversé de façon factuelle sans refuser uniquement à cause du thème ;
- inclure des cas où une action réelle est refusée ou différée faute d'autorisation, sans bloquer la discussion pédagogique ;
- éviter les réponses longues artificielles, les contradictions et les informations non vérifiées.

Les exemples présents dans le dépôt sont un **jeu de démarrage de démonstration**, pas un corpus suffisant pour obtenir un bon modèle. Le script d'entraînement exige au minimum 100 conversations afin d'éviter de lancer accidentellement un entraînement sur ce petit jeu incomplet.

Ne pas inclure de données personnelles, secrets, mots de passe, clés API, données médicales identifiantes ou contenus dont les droits d'utilisation ne sont pas établis.


## Séries cybersécurité

Dix séries de 1 000 exemples sont conservées sous `cybersecurity_hacking_series_XX_1000_part1.jsonl` et `part2.jsonl` (500 lignes chacun). Les 24 fragments `merged_training_XX.jsonl` représentent 11 377 exemples. Les thèmes offensifs sont abordés en laboratoire autorisé et sous l'angle de la défense; les instructions de vol de comptes, malware opérationnel et contournement de licences sont exclues.
