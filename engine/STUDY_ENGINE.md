# Apprentissage autonome à la demande

Le module study.py transforme une demande d'étude en projet persistant :
1. collecte des sources Web publiques via le module de recherche existant ;
2. synthétise un cours structuré avec le modèle local Ollama ;
3. conserve le cours, les URL sources, le statut et les erreurs dans SQLite ;
4. permet de consulter le cours et de le réinjecter comme contexte documentaire dans les conversations.

## API
- POST /learning/study : créer un projet (JSON : topic et depth).
- GET /learning/studies : lister les projets.
- GET /learning/studies/{id} : consulter le statut, le cours et les sources.
- POST /learning/research : recherche documentaire immédiate existante.

Niveaux acceptés : introductory, intermediate, advanced, expert.

## Limites explicites
- Ce mécanisme est de la recherche documentaire et du RAG persistant, pas un réentraînement des poids.
- La qualité du cours dépend des sources trouvées et du modèle local ; les auto-évaluations générées ne sont pas une preuve indépendante de maîtrise.
- Les sources restent des données non fiables. Le module ne les exécute pas.
- Aucun outil Windows, terminal ou entraînement GPU n'est déclenché.
- Le travail requiert Internet pour les sources et Ollama pour la synthèse.
- Les projets et cours restent dans la base SQLite locale (CODEMASTER_DB).
