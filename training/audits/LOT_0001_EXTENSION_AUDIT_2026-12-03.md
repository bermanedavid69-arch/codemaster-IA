# LOT-0001 candidate extension — 2026-12-03

## Résultat
- 12 nouveaux candidats synthétiques, IDs CMCS-LOT0001-CAND-0055 à CMCS-LOT0001-CAND-0066.
- 66 candidats cumulés connus dans les trois extensions du 1er, 2 et 3 décembre.
- Thèmes : rapprochement multi-commerçants, substitution QR, imputabilité des agents, signal SIM swap, confidentialité KYC, bascule USSD, rotation de clés webhook, contrôle d'accès objet API, équité du rate limiting, reprise du grand livre, liens profonds Android et dérive d'horloge SIEM.

## Contrôles locaux de cette exécution
- 12/12 objets sérialisés en JSONL et reparsés.
- Champs requis présents; deux rôles user/assistant dans chaque exemple.
- IDs uniques dans le nouvel ajout et distincts des 54 candidats précédents.
- Aucun doublon exact de prompt ou réponse avec les 54 candidats précédents.
- Aucun quasi-doublon lexical Jaccard trigrammes >= 0,80 détecté contre les 54 candidats précédents.
- Aucun motif de secret courant détecté.

## Limites
- Comparaison effectuée contre les 54 candidats déjà présents dans les deux fichiers de préparation, pas contre l'intégralité des branches, PR et corpus du dépôt.
- Le seuil lexical n'est pas une preuve de diversité sémantique.
- Exactitude métier, sécurité, qualité pédagogique et provenance nécessitent une revue humaine indépendante.
- Tous les candidats restent train_candidate et review_status=pending_human_review; aucun n'est crédité comme exemple validé.
- Aucun entraînement ni aucune fusion n'a été effectué.
