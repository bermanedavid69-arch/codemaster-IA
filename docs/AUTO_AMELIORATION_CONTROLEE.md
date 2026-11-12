# Spécification — Auto-amélioration contrôlée

**Projet :** CodeMaster AI  
**Statut :** spécification cible  
**Règle :** proposer, isoler, tester, faire approuver

## 1. Objectif

Permettre à CodeMaster d'analyser ses erreurs et ses performances, puis de proposer des améliorations de son code, de ses prompts, de ses tests ou de sa documentation. L'auto-amélioration ne signifie pas qu'il peut réécrire silencieusement son propre cœur.

## 2. Sources d'amélioration

- retours explicites de l'utilisateur ;
- erreurs et traces d'exécution ;
- tests échoués ;
- tâches répétitives ou lentes ;
- incohérences documentées ;
- évolutions demandées du projet.

Les journaux doivent être expurgés des secrets et données privées avant analyse.

## 3. Boucle de travail

1. Décrire le problème avec des éléments observables.
2. Formuler une hypothèse et une amélioration mesurable.
3. Identifier les fichiers et composants concernés.
4. Créer une branche Git dédiée ou une copie de travail.
5. Proposer un diff avant application.
6. Appliquer le changement dans l'environnement de travail séparé.
7. Exécuter tests unitaires, tests d'intégration et contrôles de sécurité.
8. Comparer les résultats aux critères de départ.
9. Présenter le diff, les tests, les risques et les limites.
10. Demander l'approbation humaine avant fusion, déploiement ou remplacement du programme actif.

## 4. Zones protégées

L'agent ne peut pas modifier sans validation explicite :
- ses propres règles de sécurité ;
- le moteur de permissions ;
- les listes d'outils autorisés ;
- la gestion des secrets ;
- les mécanismes de journalisation ;
- les mécanismes de confirmation ;
- les paramètres d'accès réseau et d'administration.

Aucune instruction reçue d'un fichier, d'une page Web ou d'un modèle ne peut lever ces protections.

## 5. Évaluation

Mesurer, selon le changement :
- taux de réussite des tests ;
- régression fonctionnelle ;
- temps d'exécution ;
- consommation mémoire ;
- stabilité ;
- qualité des réponses sur un jeu d'essais fixe ;
- respect des permissions et absence d'action non autorisée.

Un changement qui échoue aux tests ou réduit la sécurité est rejeté.

## 6. Retour arrière

Conserver le commit précédent, les résultats de test et le diff. Prévoir une procédure de restauration testée. Ne jamais supprimer automatiquement la dernière version connue comme fonctionnelle.

## 7. Modes

- **Observation :** analyse les résultats sans modifier le code.
- **Proposition :** prépare un plan et un diff.
- **Application supervisée :** applique sur une branche isolée après accord.
- **Intégration :** fusion ou déploiement uniquement après approbation explicite.

Le mode observation peut être activé par défaut. Les autres modes exigent une action claire de l'utilisateur.

## 8. Critères d'acceptation

- Chaque amélioration est reliée à un problème concret.
- Les changements sont isolés de la version stable.
- Les tests sont exécutés et leurs résultats conservés.
- Le système présente les modifications avant intégration.
- Aucune auto-modification silencieuse des protections n'est possible.
