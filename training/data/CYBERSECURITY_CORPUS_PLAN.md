# CodeMaster — corpus cybersécurité, lot 001

Statut : pilote de 12 exemples synthétiques originaux. Ce fichier n'est pas le corpus final de 700 000 exemples.

## Périmètre de sécurité
Priorité à la défense, réponse aux incidents, ingénierie sécurisée, forensique, threat hunting, résilience et tests explicitement autorisés en laboratoire contrôlé. Exclure les procédures opérationnelles facilitant intrusion non autorisée, vol d'identifiants, furtivité, persistance malveillante, évasion, destruction ou exfiltration.

## Cible
700 000 exemples distincts, produits par lots et soumis à validation avant entraînement.

Répartition indicative à affiner : réseau/infrastructure 90k ; sécurité applicative/API 100k ; identité/IAM/AD 75k ; cloud/conteneurs/chaîne logicielle 80k ; SOC/SIEM/EDR/threat hunting 90k ; réponse aux incidents/forensique/analyse défensive de malwares 100k ; cryptographie/PKI/secrets 45k ; mobile/IoT/OT 45k ; gouvernance/risques/architecture 40k ; audit autorisé et remédiation 35k.

## Format
JSONL, un objet par ligne : id, domain, difficulty, task, authorization_scope, source_type, split, messages. Chaque conversation commence par user et se termine par assistant. Les sources externes devront avoir provenance et licence vérifiables ; les exemples synthétiques sont marqués original_synthetic.

## Contrôles obligatoires
1. JSON et schéma valides ; IDs uniques.
2. Déduplication exacte et proche entre tous les lots.
3. Diversité des contextes, contraintes, objectifs, raisonnements et formes de réponse ; pas de simples paraphrases.
4. Relecture technique par domaine ; versionner les faits dépendants d'un produit.
5. Séparation train/validation/test par famille de scénarios pour éviter les fuites.
6. Vérification des licences et de la provenance pour toute donnée non synthétique.
7. Contrôle de sécurité : pas d'instructions exploitables de compromission non autorisée, furtivité, vol, destruction ou exfiltration.
8. Mesure de couverture, difficulté, langues, longueurs et diversité des réponses.
9. Jeu d'évaluation gelé, jamais utilisé pour l'entraînement.

## Lot 001
12 scénarios pilotes couvrant identité, cloud/Kubernetes, forensique Windows, API multi-tenant, chaîne logicielle, détection DNS, sécurité conteneur, PKI, EDR, résilience des sauvegardes, Android et IoT hospitalier. Ces exemples sont des candidats à la revue, pas une validation experte indépendante.