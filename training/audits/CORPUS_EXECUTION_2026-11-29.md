# CodeMaster AI — rapport d'exécution du 29 novembre 2026

## Résultat

Aucun lot de 1 000 exemples n'a été créé ou crédité. L'inventaire confirme que les candidats Mobile Money existants ne satisfont pas le schéma de provenance ni les exigences de diversité des réponses.

## Plan et état GitHub

- Dépôt : `bermanedavid69-arch/codemaster-IA`, branche principale `main`.
- Le plan canonique des 700 lots et son allocation machine-lisible sont proposés dans la PR #51 ; ils ne sont pas encore intégrés à `main`.
- Le registre sur `main` est ancien (mise à jour du 18 novembre). Le présent registre est actualisé sur la branche de la PR #48.
- PR #48 : ouverte, brouillon, branche `audit/corpus-integrity-2026-11-19-run06`.
- PR #51 : ouverte en brouillon ; plan 700k.
- PR #53 : ouverte en brouillon ; nettoyage du corpus pilote.
- PR #54 : ouverte en brouillon ; collecte de conversations françaises généralistes.
- PR #52 : fusionnée ; elle ajoute 2 000 conversations courantes françaises, pas un lot cybersécurité.

## Inventaire audité

Six fichiers candidats ont été lus depuis les branches exactes de leurs PR :

| Source | Lignes | Prompts distincts | Réponses distinctes | Champs de premier niveau |
|---|---:|---:|---:|---|
| PR #11 — pilote Mobile Money | 12 | 12 | 12 | 9 champs, provenance absente |
| PR #11 — batch cybersécurité 001 | 12 | 12 | 12 | scénario et provenance absents |
| PR #12 — Mobile Money 002 | 20 | 20 | 20 | provenance absente |
| PR #13 — séries Mobile Money 001–010 | 100 | 100 | 10 | provenance absente |
| PR #38 — candidats du laboratoire Moov | 8 | 8 | 8 | seulement id, messages, metadata |
| PR #24 — exercices pratiques tooling | 100 | 100 | 100 | seulement messages, metadata |

Total : **252 lignes**, **252 conversations distinctes**, **252 prompts distincts**, **162 réponses distinctes** et **90 répétitions exactes excédentaires**.

### Sous-ensemble Mobile Money / Moov

PR #11 pilote + PR #12 + PR #13 + PR #38 :

- 140 lignes ;
- 140 prompts distincts ;
- 50 réponses distinctes ;
- 90 répétitions exactes excédentaires ;
- 450 paires de réponses avec Jaccard ≥ 0,80 ;
- aucune paire de prompts au seuil Jaccard ≥ 0,80.

### Comparaison lexicale globale

Sur les 252 candidats, toutes les paires ont été comparées (31 626 paires) à l'aide de trigrammes de mots après normalisation Unicode, suppression des accents et ponctuation, puis Jaccard :

- 538 paires de réponses atteignent 0,80 ;
- 450 de ces paires appartiennent au sous-ensemble Mobile Money / Moov ;
- aucune paire de prompts n'atteint 0,80.

Cette mesure détecte des recouvrements lexicaux ; elle ne prouve pas à elle seule une identité sémantique. Elle ne remplace pas une revue technique humaine.

## Contrôle du schéma

Les 252 lignes sont des dialogues de deux messages, avec rôle `user` puis `assistant`. En revanche, **0/252** ne passe le schéma strict actuel :

- PR #11 pilote : champ `provenance` absent.
- PR #11 batch 001 : `scenario` et `provenance` absents.
- PR #12 batch 002 : `provenance` absent.
- PR #13 série 001–010 : `provenance` absente ; répétition forte des réponses.
- PR #38 laboratoire Moov : forme `id/messages/metadata`, incompatible avec le schéma candidat canonique sans conversion et traçabilité.
- PR #24 tooling : forme `messages/metadata`, sans ID ni métadonnées canoniques du corpus cybersécurité.

Les données originales ne sont pas réécrites pour masquer ces défauts. Toute conversion future devra préserver la provenance réelle et ne pas inventer une origine synthétique.

## Renforcement du validateur

Dans la branche de la PR #48 :

- le champ de texte contrôlé par les détecteurs inclut maintenant les messages, le scénario, la provenance et les tags ;
- deux tests supplémentaires vérifient un indicateur de donnée sensible dans le scénario et un signal de revue de sécurité dans le scénario ;
- le fichier de tests contient 13 méthodes de test.

La CI associée au commit `ecc36704c9cbeaf9b8e2d1a74f31541204052f2a` a échoué : run [#46244672090](https://github.com/bermanedavid69-arch/codemaster-IA/actions/runs/46244672090), job #141288993142. GitHub a renvoyé `steps: []` et aucun lien de journaux. Une relance a été demandée, mais aucun succès n'est confirmé. Les tests n'ont pas été exécutés localement pendant cette passe.

## Décision de lot

- LOT-0001 : non constitué.
- Exemples nouveaux produits : 0.
- Exemples acceptés : 0.
- Rejets de candidats historiques : 252 non conformes au schéma strict ; le sous-ensemble Mobile Money présente en plus des répétitions exactes et quasi-doublons lexicaux.
- Entraînement : non lancé.
- Fusion automatique : aucune.

Compteur officiel : **0/700 lots ; 0/700 000 exemples**. Prochain lot : **LOT-0001**.

## Limites et prochaine action

L'audit couvre les six fichiers nommés ci-dessus, pas l'intégralité de tous les fichiers de toutes les branches et de tous les historiques Git. Le test lexical n'est pas un modèle sémantique. Aucune revue humaine exhaustive des 252 réponses, vérification juridique de licences, ni analyse exhaustive des données personnelles n'a été effectuée.

Prochaine action : rétablir une exécution GitHub Actions avec étapes et journaux, compléter les métadonnées uniquement à partir de provenance vérifiable, puis produire des scénarios Mobile Money indépendants. Ne pas compter les sources templatisées ou les conversions de schéma comme de nouveaux exemples.
