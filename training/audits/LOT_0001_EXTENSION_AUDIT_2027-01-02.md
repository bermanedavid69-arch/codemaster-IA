# LOT-0001 — rapport d'extension candidate du 2027-01-02

## Résumé
Six nouveaux exemples candidats CAND-0153 à CAND-0158 : arrondis FX transfrontaliers, cycle de vie mTLS des agrégateurs, révocation des délégations de portefeuille, intégrité des files hors ligne des terminaux agents, minimisation des preuves de litige et dérive d'horloge des terminaux marchands.

## Contrôles effectués sur le contenu généré
- 6 objets sérialisés en 6 lignes JSONL.
- Champs canoniques présents : id, domain, difficulty, task, authorization_scope, source_type, split, scenario, provenance, tags, messages.
- 6 identifiants distincts; rôles user puis assistant; contenus non vides.
- Scénarios autonomes et provenance synthétique déclarée.
- Rejets structurels dans ce fichier : 0.

## Limites
Le validateur Python du dépôt n'a pas été exécuté. Aucun scan DLP spécialisé, aucune déduplication exhaustive inter-branches/PR/corpus, aucun calcul d'embeddings, aucune revue experte indépendante et aucun résultat CI ne sont revendiqués. Les six éléments restent des candidats. Le compteur officiel reste 0/700 lots et 0/700 000 exemples. Aucun lot complet n'est proposé.

Références de conception : plan canonique sur la branche plan/cybersecurity-corpus-700k-2026-11-26 et registre officiel sur main. Aucune fusion automatique, aucune modification de main et aucun entraînement.
