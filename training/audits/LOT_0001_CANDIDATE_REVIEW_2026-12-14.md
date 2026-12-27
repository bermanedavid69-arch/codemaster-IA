# Audit de conformité des candidats LOT-0001 — 2026-12-14

## Périmètre vérifié
Fichier distant relu depuis `corpus/lot-0001-extension-2026-12-13` :
`training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-13.jsonl`

Six enregistrements annoncés : CMCS-LOT0001-CAND-0099 à CMCS-LOT0001-CAND-0104.

## Résultats de la revue du contenu récupéré
- Les six objets sont présents dans le fichier.
- CAND-0099, 0100, 0102, 0103 et 0104 ont chacun une structure conversationnelle apparente avec un message `user` puis un message `assistant`, et des contenus non vides.
- CAND-0101 est **non conforme** : son champ `tags` contient une chaîne découpée en caractères individuels (texte de commentaire au lieu de tags normalisés) ; le contenu pédagogique destiné à la réponse est placé dans le message `user`, tandis que le message `assistant` est vide. Il doit être corrigé avant toute réutilisation.
- Le fait que le document soit analysable comme JSON ne suffit donc pas à établir la conformité au schéma canonique.
- Le rapport d'audit attaché à la branche source déclarait les six conversations conformes, ce qui contredit le contenu effectivement relu pour CAND-0101. Cette déclaration doit être considérée comme erronée pour cet enregistrement.

## Limites
Cette revue ciblée ne constitue pas une comparaison exhaustive de toutes les branches, PR, archives et corpus historiques. Aucun calcul d'embeddings, scanner DLP/secrets, validation CI ou revue experte indépendante n'a été exécuté dans cette opération. Les cinq autres enregistrements ne sont pas certifiés sémantiquement uniques ni techniquement exacts par cette seule lecture.

## Décision
- CAND-0101 : rejeté temporairement / correction requise.
- CAND-0099, 0100, 0102, 0103, 0104 : candidats en attente, non crédités.
- Aucun lot de 1 000 exemples n'est validé.
- Registre officiel inchangé : 0/700 lots, 0/700 000 exemples crédités.
- Aucune modification du corpus d'entraînement et aucune fusion automatique.
