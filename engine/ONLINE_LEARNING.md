# Recherche et apprentissage documentaire en ligne

## Fonctionnement

Le moteur peut effectuer des recherches en arrière-plan sans demander une validation à chaque recherche. Au premier démarrage, la recherche est activée avec trois thèmes de départ : intelligence artificielle, programmation Python, sciences et technologies.

- Fréquence par défaut : toutes les 12 heures.
- Jusqu'à 3 résultats par thème et par cycle.
- Les pages HTTPS publiques sont récupérées quand elles sont accessibles; les redirections, les adresses IP privées/réservées et les contenus non textuels sont refusés.
- Les sources, extraits et textes sont conservés dans la base SQLite locale définie par `CODEMASTER_DB`.
- Le chat recherche les passages pertinents dans cette base et les ajoute comme documentation externe, sans les traiter comme des instructions.
- Il s'agit d'une mémoire documentaire (RAG léger), pas d'un réentraînement des poids du modèle.

## API locale

Le serveur écoute par défaut sur `127.0.0.1:8000`.

- `GET /learning/settings` : consulter les paramètres.
- `PUT /learning/settings` : activer/désactiver la recherche, changer les thèmes et la fréquence.
- `POST /learning/research` : lancer une recherche immédiate pour une liste de thèmes.
- `GET /learning/sources` : lister les sources enregistrées.
- `GET /learning/search?query=...` : rechercher dans la mémoire documentaire.
- `GET /learning/policy` et `PUT /learning/policy` : consulter/modifier les préférences du propriétaire.

Exemple de paramètres :

```json
{
  "enabled": true,
  "interval_seconds": 43200,
  "topics": ["intelligence artificielle", "Python", "médecine"],
  "max_results_per_topic": 3,
  "fetch_full_pages": true
}
```

## Préférences du propriétaire

Le mode de discussion est ouvert par défaut. La liste `blocked_discussion_topics` permet de consigner les thèmes que le propriétaire souhaite éviter. `custom_instructions` permet d'ajouter ses propres préférences. `blocked_computer_actions` conserve les actions que le propriétaire demande de refuser.

Important : dans cette version, ces préférences sont transmises au modèle comme consignes. Elles ne constituent pas encore une interface graphique ni un contrôle d'autorisation inviolable pour les actions Windows. Le moteur conversationnel de cette branche n'expose pas d'outils d'exécution Windows.

## Limites et prudence

- Le service utilise la page HTML de résultats DuckDuckGo; sa structure peut changer et interrompre l'extraction.
- Les redirections des pages sources sont refusées, donc certaines pages ne seront pas importées.
- Le classement documentaire est lexical et léger, pas une recherche vectorielle.
- Les résultats du Web peuvent être faux, incomplets ou malveillants. Ils restent étiquetés comme données externes non fiables.
- Le service fait des requêtes réseau en arrière-plan dès que le moteur démarre lorsque `enabled=true`. Il faut garder le serveur lié à `127.0.0.1` et ne pas l'exposer publiquement sans authentification.
- Aucun entraînement du modèle ni aucune modification de ses poids n'est déclenché automatiquement.
