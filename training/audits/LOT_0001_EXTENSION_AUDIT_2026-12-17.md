# LOT-0001 — extension de candidats — 2026-12-17

## Résultat
Six scénarios synthétiques défensifs supplémentaires proposés, IDs CMCS-LOT0001-CAND-0105 à CMCS-LOT0001-CAND-0110. Ils restent en `train_candidate`; aucun exemple n'est crédité et LOT-0001 n'est pas validé.

## Couverture
- 0105 : gouvernance des versions contradictoires de fichiers de règlement et conservation probatoire.
- 0106 : recyclage d'un numéro mobile et dissociation du numéro comme identifiant de contact.
- 0107 : confidentialité des notifications Android sur écran verrouillé.
- 0108 : évolution de schéma d'API et refus sûr des états financiers inconnus.
- 0109 : chronologie forensique avec dérive d'horloge et incertitude temporelle.
- 0110 : accessibilité des terminaux agents et confidentialité des annonces vocales.

## Références et déduplication effectuées
- Lecture du registre sur main : 0/700 lots, 0/700 000 exemples; prochain lot LOT-0001.
- Plan canonique et allocation relus sur la branche plan/cybersecurity-corpus-700k-2026-11-26.
- Patches des PR #59, #61, #63, #65, #67, #78 et #79 récupérés.
- 158 occurrences de lignes candidates parsées à partir des patches; 104 identifiants distincts dans les candidats historiques, les occurrences répétées provenant notamment de diffs de PR empilées.
- Six nouveaux IDs distincts de l'inventaire historique.
- Aucun doublon exact de prompt ou réponse détecté dans le périmètre analysé.
- Aucun prompt des six nouveaux exemples n'atteint Jaccard token 0,50 avec les prompts historiques analysés.

## Contrôles structurels locaux
- 6/6 objets JSON sérialisés et reparsés.
- 6/6 champs canoniques présents.
- 6/6 conversations user puis assistant, contenus non vides.
- Scénarios, provenance et tags non vides; difficultés et tâches dans les valeurs prévues.
- Les réponses dépassent le seuil minimal de 160 caractères; les prompts dépassent 60 caractères.

## Limites
- Les patches consultés ne représentent pas un inventaire exhaustif de toutes les branches, fichiers consolidés et données historiques.
- La similarité Jaccard est un filtre lexical seulement; aucun modèle d'embeddings ni revue sémantique experte n'a été exécuté.
- Aucun scanner DLP/secrets spécialisé, contrôle de licence, validateur CI complet ou revue technique indépendante n'a été exécuté.
- La PR #59 expose un écart de chemin pour le fichier du 1er décembre; son contenu a été observé dans son patch, mais le fichier distant n'a pas été récupéré par le chemin présumé.
- Les six exemples restent en attente de validation humaine.

## Décision
- Nouveaux candidats ajoutés : 6.
- Candidats rejetés dans cette extension : 0 au contrôle structurel; revue métier en attente.
- Exemples crédités : 0.
- Lots acceptés : 0/700.
- Aucun changement du registre, aucun entraînement, aucune fusion automatique.
