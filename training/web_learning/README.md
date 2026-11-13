# Recherche web avec autorisation explicite

Ce module permet à CodeMaster de récupérer une page HTTPS publique uniquement après une autorisation explicite de l'utilisateur.

## Récupérer une page

Depuis la racine du dépôt :

```bash
python training/web_learning/ingest_url.py --url "https://example.org/article"
```

Le programme demande une confirmation avant la requête. Pour une autorisation explicite donnée dans la commande :

```bash
python training/web_learning/ingest_url.py --url "https://example.org/article" --consent
```

Les pages sont limitées à 2 Mo, seuls les contenus HTML/texte sont acceptés, les redirections sont refusées et les adresses IP privées/locales sont bloquées. Cela réduit les risques d'accès involontaire à des services internes, sans remplacer une revue de sécurité complète.

## Approuver après lecture

Les fichiers récupérés sont déposés dans `pending/`. Lis le contenu et vérifie la fiabilité, les droits d'utilisation, la date et l'absence de données privées. Ensuite :

```bash
python training/web_learning/ingest_url.py --approve source_YYYYMMDDTHHMMSSZ.json
```

Les sources approuvées vont dans `approved/`. Elles sont réservées à une future fonction de recherche documentaire (RAG). Elles ne sont pas automatiquement utilisées pour entraîner les poids du modèle.

## Pourquoi ne pas entraîner automatiquement à chaque connexion ?

La connexion Internet n'est pas une autorisation pour chaque site ou contenu. L'entraînement continu sur des pages non vérifiées expose le modèle aux erreurs, au spam, aux instructions malveillantes cachées (prompt injection), aux violations de droits et à l'oubli de connaissances antérieures.

Architecture recommandée :
1. Détecter qu'une connexion est disponible.
2. Demander l'autorisation pour la recherche ou appliquer une liste de domaines préalablement approuvée.
3. Récupérer les pages comme données externes non fiables.
4. Les examiner et les approuver explicitement.
5. Les rendre consultables par RAG sans modifier les poids du modèle.
6. Ne faire un nouvel entraînement que sur un corpus contrôlé, versionné et évalué, après confirmation.

L'utilisateur garde le contrôle de l'accès réseau, des sources et de toute mise à jour des poids.
