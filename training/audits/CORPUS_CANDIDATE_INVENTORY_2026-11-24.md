# Inventaire des candidats de corpus — 24 novembre 2026

## Décision de cette exécution

**LOT-0001 n'est pas accepté.** Aucun nouvel exemple n'a été généré ou ajouté au dépôt. Le compteur reste à **0 lot / 700** et **0 exemple / 700 000**. Aucun entraînement n'a été lancé et aucune source JSONL n'a été modifiée.

Cette exécution a examiné les plans, les registres, les branches et les artefacts candidats existants afin de déterminer si un lot de 1 000 exemples était déjà récupérable sans paraphrases ni double comptage.

## État GitHub et traçabilité

- La branche `main` indique toujours 0 lot validé dans `training/VALIDATED_BATCH_REGISTER.md` (version précédente datée du 18 novembre).
- La PR #48 contient une version plus récente du registre (22 novembre), un validateur strict et une correction du manifeste. Elle reste ouverte en brouillon et n'est pas fusionnée.
- Les PR candidates #10 à #21 sont des propositions non fusionnées vers `main` ou vers d'autres branches de travail. Leur présence ne vaut pas validation.
- La branche `merge/verified-cybersecurity-clean` et la branche `data/cybersecurity-corpus-deduplicated-13954` ont également été examinées ; elles ne fournissent pas 1 000 exemples qui satisfont l'ensemble du schéma et des contrôles.
- Le manifeste sur `main` décrit 23 shards merged_training alors que l'arbre contient 24 shards. La correction est en attente dans la PR #48.

## Priorité Mobile Money

| Source | Lignes | IDs / prompts | Réponses distinctes | Constat |
|---|---:|---:|---:|---|
| PR #11 — pilote Mobile Money | 12 | 12 / 12 | 12 | Sous-volume ; provenance structurée absente |
| PR #12 — batch Mobile Money 002 | 20 | 20 / 20 | 20 | Sous-volume ; provenance structurée absente |
| PR #13 — série Mobile Money 001–010 | 100 | 100 / 100 | 10 | 90 répétitions d'answers en excès ; 450 paires proches sur 4 950 |
| **Total PR #11–13** | **132** | **132 / 132** | **42** | **Aucun lot de 1 000** |

La série de 100 lignes a 4 950 paires possibles de réponses ; 450 atteignent un Jaccard de trigrammes ≥ 0,80. Les 132 lignes ne déclarent pas une provenance synthétique structurée conforme au validateur de la PR #48. Le sous-ensemble Mobile Money du dossier `merged_clean` contient 42 lignes après déduplication, pas 1 000.

## Autres candidats examinés

### Dix séries avancées — PR #20

- 10 fichiers de 1 000 lignes chacun ; 10 000 lignes JSON analysables.
- Chaque fichier possède 1 000 IDs et prompts distincts.
- Chaque fichier ne possède que 20 réponses normalisées distinctes.
- Dans un échantillon systématique de 200 réponses par fichier, les 19 900 paires comparées par fichier atteignent toutes Jaccard ≥ 0,80.
- Les champs `difficulty`, `task`, `scenario`, `provenance` et `tags` manquent dans les lignes examinées ; `authorization_scope` ne correspond pas à la valeur attendue par le validateur strict.

**Décision : quarantaine.** L'unicité des prompts et IDs masque une répétition massive des réponses.

### Nouveaux domaines — PR #19

- 1 000 lignes JSON valides ; 1 000 IDs, prompts et réponses exactement distincts.
- 50 sujets × 20 exercices ; les prompts et réponses suivent un canevas fortement stable.
- Les champs `difficulty`, `task`, `scenario`, `provenance` et `tags` manquent dans les 1 000 lignes.
- `authorization_scope` vaut `defensive_or_explicitly_authorized_lab_only`, incompatible avec le schéma strict actuel.
- Dans le premier groupe de 20 exercices d'un même sujet, 190/190 paires de réponses ont Jaccard ≥ 0,80 ; dans un échantillon de 200 lignes réparti sur le fichier, 1 527/19 900 paires dépassent ce seuil.
- Les 1 000 lignes sont présentes à l'identique dans le fichier consolidé PR #18–19 ; elles ne doivent pas être comptées deux fois.

**Décision : non accepté.** L'ajout de métadonnées ne corrigerait pas à lui seul la répétition de canevas.

### Consolidations PR #15–17 et PR #18–19

| Artefact | Lignes | IDs / prompts / réponses distincts | Défauts de schéma observés |
|---|---:|---:|---|
| Consolidation PR #15–17 | 1 500 | 1 500 / 1 500 / 1 500 | provenance absente partout ; difficulty, task, scenario et tags absents dans 500 lignes ; authorization_scope incompatible |
| Consolidation PR #18–19 | 2 000 | 2 000 / 2 000 / 2 000 | difficulty, task, scenario, provenance et tags absents partout ; authorization_scope incompatible |

La consolidation PR #18–19 recopie exactement les 1 000 lignes du candidat PR #19. Les consolidations ne sont pas des lots validés.

### Corpus « verified clean » et dossier merged_clean

- `cybersecurity_verified_001_core.jsonl` : 254 lignes, IDs/prompts/réponses distincts, mais provenance absente dans les 254 lignes, authorization_scope non conforme dans 200 lignes et scenario/tags absents dans 12 lignes.
- Le dossier `training/data/merged_clean` de la branche `data/cybersecurity-corpus-deduplicated-13954` contient cinq fichiers totalisant 254 lignes : 12 + 20 + 12 + 10 + 200.
- L'échantillon Wi-Fi de 200 lignes possède 200 IDs/prompts/réponses distincts, mais provenance manque partout et 900/19 900 paires de réponses atteignent Jaccard ≥ 0,80.
- Ces 254 lignes restent un corpus partiel, non un lot de 1 000.

## Mesures globales anti-double-comptage

Sur 13 artefacts volumineux (10 séries avancées, le candidat nouveaux domaines et deux consolidations) :

| Mesure | Résultat |
|---|---:|
| Occurrences de lignes JSON | 14 500 |
| Prompts normalisés distincts | 13 500 |
| Réponses normalisées distinctes | 3 700 |
| Occurrences excédentaires de prompts | 1 000 |
| Occurrences excédentaires de réponses | 10 800 |

Ces chiffres décrivent des artefacts qui se recouvrent ; ils ne sont pas un total d'exemples indépendants. Un scan limité de motifs n'a trouvé aucun e-mail, Bearer token, jeton GitHub, clé AWS, clé privée ou secret de paiement. Il ne remplace pas une revue complète des données personnelles, des numéros de téléphone, de la provenance, des licences ou du contenu.

## CI et limites de validation

Les deux exécutions Actions les plus récentes consultées (#45356181305 — récupération automatique et #45356166225 — watchdog/entraînement, le 24 novembre) se sont terminées en échec. L'API des jobs n'a fourni aucune étape exploitable. Il n'est donc pas possible de confirmer une validation CI verte ni d'attribuer avec certitude la cause au code ou à l'infrastructure.

Les contrôles de cette passe comprennent le parsing JSONL, les IDs, les prompts/réponses exacts, la présence et les valeurs des métadonnées, les rôles, des comparaisons Jaccard échantillonnées ou ciblées, les recouvrements exacts entre artefacts et six familles de motifs de secrets. Ils ne remplacent pas :
- une revue technique indépendante par spécialistes Mobile Money et cybersécurité ;
- une revue de sécurité détaillée de chaque réponse ;
- une analyse sémantique exhaustive sur toutes les paires inter-fichiers ;
- un audit complet des données personnelles et licences ;
- une exécution CI verte.

## Prochaine étape

Construire de nouveaux scénarios Mobile Money à partir de cas métier indépendants et de preuves synthétiques : états USSD, transitions de session, événements webhook hors ordre, rapprochement opérateur/agrégateur/banque, autorisation objet, limites de débit, gestion de clés, KYC, SIM swap, terminaux agents, QR marchands et résilience télécom. Chaque exemple doit comporter un scénario spécifique, une question qui exige une analyse, une réponse technique propre au cas, des critères de vérification et une provenance synthétique structurée.

Ne pas réutiliser les réponses-canevas des sources mises en quarantaine. Le compteur ne change que lorsqu'un lot complet de 1 000 exemples passe tous les contrôles.
