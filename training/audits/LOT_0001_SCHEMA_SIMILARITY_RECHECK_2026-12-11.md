# LOT-0001 — recontrôle du schéma et des similarités (2026-12-11)

## Périmètre réellement lu

Cinq fichiers JSONL ont été récupérés directement depuis les têtes de branches des PR ouvertes :

| Source | Branche | Lignes |
|---|---|---:|
| 2026-12-01 | corpus/lot-0001-seed-2026-12-01 | 24 |
| 2026-12-02 | corpus/lot-0001-extension-2026-12-02 | 30 |
| 2026-12-03 | corpus/lot-0001-extension-2026-12-03 | 12 |
| 2026-12-04 | corpus/lot-0001-extension-2026-12-04 | 12 |
| 2026-12-05 | corpus/lot-0001-extension-2026-12-05 | 12 |
| **Total** | | **90** |

Chemins exacts :
- `training/data/candidates/LOT-0001/mobile_money_seed_2026-12-01.jsonl`
- `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-02.jsonl`
- `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-03.jsonl`
- `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-04.jsonl`
- `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-05.jsonl`

Les noms de fichiers des extensions des 2–5 décembre diffèrent du nom supposé dans le précédent contrôle. Les chemins ci-dessus ont été confirmés par les listes de fichiers des PR #61, #63, #65 et #67 et par lecture du contenu.

## Résultats des contrôles exécutés

| Contrôle | Résultat |
|---|---:|
| Lignes JSONL lues et parsées | 90/90 |
| Champs obligatoires du plan présents | 90/90 |
| IDs au format candidat attendu | 90/90 |
| IDs uniques | 90/90 |
| Difficultés dans l'énumération du plan | 90/90 |
| Périmètre d'autorisation défensif | 90/90 |
| Source synthétique déclarée | 90/90 |
| Split train_candidate | 90/90 |
| Scénario ≥ 40 caractères | 90/90 |
| Tags non vides et sans répétition interne | 90/90 |
| Conversations alternées user/assistant et non vides | 90/90 |
| Prompt cumulé ≥ 60 caractères | 90/90 |
| Réponse cumulée ≥ 160 caractères | 90/90 |
| Messages ≤ 20 000 caractères | 90/90 |
| Doublons exacts de prompts normalisés | 0 |
| Doublons exacts de réponses normalisées | 0 |

Les IDs couvrent continûment `CMCS-LOT0001-CAND-0001` à `CMCS-LOT0001-CAND-0090`. Les 90 candidats couvrent 55 valeurs distinctes de `domain`.

## Similarité lexicale recalculée

Une comparaison exhaustive des paires internes aux 90 candidats a été réalisée sur des ensembles de tokens après normalisation Unicode, minuscules et ponctuation.

- Paires comparées : 4 005.
- Similarité Jaccard maximale des prompts : 0,6364 (candidats 0061 et 0085).
- Similarité Jaccard maximale des réponses : 0,3304 (candidats 0015 et 0085).
- Paires de prompts à Jaccard ≥ 0,80 : 0.
- Paires de réponses à Jaccard ≥ 0,80 : 0.

Cette mesure est un filtre lexical interne au lot, pas une preuve d'indépendance sémantique. Les valeurs ne doivent pas être comparées directement à des résultats calculés sur des trigrammes ou une autre tokenisation. Le voisinage des candidats 0061/0085 mérite une revue humaine, même sous le seuil d'alerte.

## Contrôles non effectués / limites

- Pas d'embeddings ni de recherche de voisins sémantiques.
- Pas de comparaison exhaustive avec tous les corpus historiques, fichiers consolidés, branches et PR.
- Pas de scanner DLP/secrets spécialisé.
- Pas de revue humaine de l'exactitude technique, de la pédagogie ou de la sécurité de chaque réponse.
- Pas de vérification indépendante des licences ou de provenance externe ; les entrées déclarent être synthétiques.
- Pas d'exécution du validateur du dépôt ni de CI sur ces fichiers dans cette exécution.

## Décision

Les 90 enregistrements satisfont les contrôles structurels et les contrôles lexicaux internes décrits ci-dessus. Ils restent des `train_candidate` non validés. **Aucun exemple n'est crédité au compteur officiel** et LOT-0001 reste incomplet : 910 candidats supplémentaires de qualité suffisante sont nécessaires, sans paraphrases ni remplissage artificiel.

Le registre canonique n'est pas modifié. État confirmé par `training/VALIDATED_BATCH_REGISTER.md` sur `main` : 0/700 lots acceptés, 0/700 000 exemples crédités, prochain lot accepté LOT-0001.

Aucune donnée d'entraînement n'a été modifiée. Aucune fusion ni aucun entraînement n'a été effectué.
