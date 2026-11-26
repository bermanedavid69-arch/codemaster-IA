# CodeMaster AI — plan canonique du corpus cybersécurité 700 000

**Version :** 1.0  
**Date :** 2026-11-26  
**Statut :** plan de production proposé ; **0 lot validé**  
**Objectif :** 700 lots de 1 000 exemples acceptés, soit 700 000 exemples réellement distincts.

## 1. Règle de comptabilisation

- Un lot porte un numéro stable de `LOT-0001` à `LOT-0700` et contient exactement 1 000 enregistrements candidats.
- Le compteur n'avance qu'après réussite de tous les contrôles structurels, d'identité, de provenance, de confidentialité, de sécurité, de diversité et de qualité technique, puis revue humaine.
- Un fichier de 1 000 lignes JSONL n'est pas automatiquement un lot validé. Unicité des IDs, prompts ou réponses ne suffit pas.
- Les candidats restent dans une branche dédiée et une pull request en brouillon. Aucune fusion automatique.
- Les données déjà présentes dans plusieurs branches, PR ou fichiers consolidés ne sont comptées qu'une fois. Les fichiers identiques par contenu SHA sont des copies, pas de nouveaux exemples.
- État initial : **0/700 lots ; 0/700 000 exemples ; prochain numéro : LOT-0001**.

## 2. Répartition des 700 lots

Les plages sont contiguës, sans chevauchement, et chaque numéro représente exactement 1 000 exemples. Les six premiers domaines donnent la priorité au Mobile Money : **290 lots, soit 290 000 exemples (41,4 % de la cible)**.

| Lots | Lots | Exemples | Domaine prioritaire |
|---|---:|---:|---|
| 0001–0090 | 90 | 90 000 | Mobile Money : portefeuille, cycle de vie, sécurité des comptes et opérations |
| 0091–0135 | 45 | 45 000 | USSD, SMS, STK et dépendances télécom |
| 0136–0185 | 50 | 50 000 | API de paiement, agrégateurs, callbacks et webhooks |
| 0186–0225 | 40 | 40 000 | SIM lifecycle, KYC, authentification, OTP, PIN et sessions |
| 0226–0260 | 35 | 35 000 | Réseaux d'agents, marchands, QR et risques internes |
| 0261–0290 | 30 | 30 000 | Intégrité transactionnelle, grand livre, idempotence, règlement et rapprochement |
| 0291–0340 | 50 | 50 000 | Réseaux, segmentation, DNS, DDoS, disponibilité et résilience |
| 0341–0375 | 35 | 35 000 | Android, applications mobiles, stockage local et mises à jour |
| 0376–0420 | 45 | 45 000 | Sécurité applicative et API hors paiements |
| 0421–0455 | 35 | 35 000 | IAM, Active Directory, Entra ID et gestion des privilèges |
| 0456–0500 | 45 | 45 000 | Cloud, conteneurs, Kubernetes et chaîne logicielle |
| 0501–0545 | 45 | 45 000 | SOC, SIEM, EDR, détection et threat hunting |
| 0546–0600 | 55 | 55 000 | Réponse aux incidents, forensique et analyse défensive de malwares |
| 0601–0645 | 45 | 45 000 | Cryptographie, PKI, TLS, secrets, protection des données et conformité |
| 0646–0700 | 55 | 55 000 | IoT, OT/ICS, architecture, continuité, résilience et gouvernance des risques |
| **Total** | **700** | **700 000** | |

La répartition détaillée machine-lisible est conservée dans `training/data/corpus_700k_allocation.json`. Elle est la source de vérité pour l'affectation des numéros de lots ; toute modification future doit préserver le total, la continuité et l'historique des lots déjà attribués.

## 3. Format canonique d'un exemple

Un objet JSON par ligne JSONL. Le validateur strict actuellement proposé dans la PR #48 attend les champs suivants :

- `id` : identifiant stable, globalement unique, format conseillé `CMCS-LOT0001-EX0001`.
- `domain` : domaine contrôlé, par exemple `mobile_money_security`.
- `difficulty` : `foundational`, `intermediate`, `advanced` ou `expert`.
- `task` : objectif pédagogique concret, par exemple `incident_response`, `reconciliation`, `security_review` ou `authorized_testing`.
- `authorization_scope` : valeur exacte `defensive_or_explicitly_authorized`.
- `source_type` : `original_synthetic` pour les scénarios créés spécifiquement. Une source externe ne doit pas être transformée en synthétique ; elle exige une provenance et une licence vérifiables ainsi qu'une évolution du schéma/validateur.
- `split` : `train_candidate` pendant la revue ; `train` uniquement après acceptation. Les jeux validation/test restent séparés et gelés.
- `scenario` : contexte autonome d'au moins 40 caractères, avec système, acteurs, frontière de confiance, actif et contraintes.
- `provenance` : objet contenant au minimum `{"type":"synthetic","method":"..."}`, avec méthode de création, date et état de revue recommandés.
- `tags` : liste non vide de tags normalisés et non répétés.
- `messages` : conversation commençant par `user`, alternant les rôles et se terminant par `assistant`. Chaque message doit avoir un contenu non vide.

Seuils structurels du validateur proposé : prompt cumulé ≥ 60 caractères, réponse cumulée ≥ 160 caractères, message ≤ 20 000 caractères, ID de 6 à 128 caractères selon `[A-Za-z0-9_-]`. Ces seuils évitent les entrées vides mais ne prouvent pas la qualité.

## 4. Exigences de diversité réelle

Chaque exemple doit apporter une situation de décision distincte, et non une substitution de nom d'opérateur, d'outil, de ville ou de formulation. La fiche de conception doit varier plusieurs dimensions indépendantes :

1. acteur et rôle métier ;
2. architecture et frontière de confiance ;
3. actif et impact métier ;
4. mode de défaillance ou hypothèse de menace ;
5. preuves synthétiques disponibles et éléments contradictoires ;
6. contraintes opérationnelles, réglementaires et de disponibilité ;
7. décision attendue et arbitrages ;
8. validation sûre, remédiation et critères de réussite.

Éviter les grilles mécaniques du type « N sujets × M variantes ». Une réponse doit expliquer le raisonnement lié au cas : faits établis, hypothèses, limites, contrôles, remédiation, surveillance et critères de clôture. Varier les formats pédagogiques (triage, revue d'architecture, analyse de journaux, post-mortem, plan de test, arbitrage de risque, procédure de reprise), sans répéter le même canevas.

## 5. Contrôles avant acceptation

### Structure et identité
- Parser chaque ligne JSONL ; refuser toute ligne invalide, champ manquant, rôle inattendu ou conversation mal formée.
- Vérifier 1 000 IDs uniques dans le lot et l'absence de collision avec tous les lots et candidats connus.
- Vérifier longueurs, types, valeurs autorisées, tags et provenance.
- Calculer les empreintes exactes des fichiers, conversations, prompts et réponses normalisés.

### Déduplication et diversité
- Inventorier `main`, les branches de données, les têtes de PR et les fichiers consolidés accessibles ; dédupliquer d'abord par SHA de contenu.
- Comparer chaque candidat aux références historiques pertinentes, pas uniquement aux autres lignes du même fichier.
- Utiliser les similarités lexicales comme filtre de revue, jamais comme preuve sémantique. Un score Jaccard ≥ 0,80 déclenche une revue ; un score inférieur ne prouve pas l'indépendance.
- Compléter par recherche de voisins sémantiques/embeddings et revue humaine des voisins les plus proches. Signaler les scans incomplets, références non analysables et limites des index LSH.
- Examiner la concentration des scénarios, réponses, tâches, difficultés, opérateurs, architectures et formes de raisonnement.

### Sécurité, confidentialité et exactitude
- Utiliser des identités, numéros, comptes, montants, journaux et transactions entièrement synthétiques ; aucun secret, OTP, PIN, jeton, clé ou donnée personnelle réelle.
- Rester défensif. Les tests offensifs sont limités à des laboratoires isolés ou à un périmètre explicitement autorisé, avec preuves synthétiques et contrôles non destructifs.
- Exclure les procédures permettant le vol de fonds/comptes, le détournement de SIM, la collecte d'OTP/PIN, l'évasion, la persistance furtive, le sabotage ou l'exfiltration.
- Faire relire techniquement les 1 000 exemples. Les cas de paiement, identité, cryptographie et réponse à incident à fort impact exigent une seconde revue.
- Vérifier les faits propres à un opérateur ou à une version de produit contre une documentation publique actuelle ; ne pas inventer de détails internes sur Airtel Money, Moov Money ou un agrégateur.
- Pour toute source non synthétique future : conserver URL, auteur/éditeur, date, licence et transformations ; exclure si la licence ou les droits sont incertains.

### Décision
Un lot est accepté seulement si 1 000/1 000 exemples sont valides, sans doublon exact, sans collision d'ID, sans quasi-doublon non résolu, avec provenance, sécurité, confidentialité et revue technique approuvées. Tout rejet laisse le lot incomplet ; ne pas remplacer par des paraphrases pour atteindre 1 000.

## 6. Flux de travail

1. Lire ce plan, l'allocation, le registre et l'inventaire de branches/PR avant chaque lot.
2. Générer les cas à partir de fiches de conception distinctes et d'éléments de preuve synthétiques.
3. Exécuter le validateur JSONL et les contrôles exacts/quasi-doublons contre les références disponibles.
4. Corriger puis relancer l'ensemble des contrôles ; conserver le rapport brut.
5. Faire relire le contenu et consigner les rejets et décisions.
6. Créer une branche dédiée et une PR en brouillon ; ne jamais fusionner automatiquement.
7. N'inscrire le lot dans l'historique accepté et n'incrémenter le compteur qu'après validation complète et intégration approuvée.

## 7. État initial

Le pilote de 12 scénarios présent dans la branche `data/mobile-money-cybersecurity-pilot` est un candidat de démonstration, pas un lot validé. Le roadmap de dix séries avancées est également un plan partiel. Ce document établit la répartition cible des 700 lots ; il ne certifie aucun corpus existant.

**Compteur officiel à la date du plan : 0/700 lots et 0/700 000 exemples. Prochain lot : LOT-0001.**
