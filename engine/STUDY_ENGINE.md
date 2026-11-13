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

## Progression et validation
- Chaque étude conserve son cours, ses sources, son état et son avancement dans SQLite.
- Après la synthèse, un second appel au modèle produit une évaluation séparée de 5 à 10 QCM ; les bonnes réponses ne sont pas exposées avant la soumission.
- La correction est déterministe à partir du corrigé enregistré. Chaque tentative et son score sont conservés.
- Le seuil de validation du parcours est fixé à 80 %. En dessous, l'étude reste au statut « learning » et les corrections sont affichées ; à partir de 80 %, elle passe à « mastered ».
- Les projets interrompus pendant la génération sont repris au redémarrage.
- Les connaissances des cours au statut ready_for_assessment, learning ou mastered sont réinjectées dans le contexte de conversation par recherche lexicale sur le sujet et le contenu.

## Limite de preuve
L'évaluation est générée séparément par le même modèle local que celui qui produit le cours. La correction du QCM est déterministe, mais cela ne constitue pas une validation externe indépendante de la vérité du contenu. Les scores mesurent la réussite à cette évaluation, pas une certification professionnelle ni une preuve universelle de maîtrise.
