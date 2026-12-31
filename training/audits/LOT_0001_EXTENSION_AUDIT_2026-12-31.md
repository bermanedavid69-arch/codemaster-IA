# LOT-0001 — extension candidate audit (2026-12-31)

Six scénarios originaux synthétiques sont proposés comme candidats CAND-0141 à CAND-0146. Ce n'est pas un lot de 1 000 exemples; le compteur reste à 0/700 lots et 0/700 000 exemples.

## Référence
- Registre canonique relu : training/VALIDATED_BATCH_REGISTER.md; prochain lot LOT-0001.
- Plan et allocation canoniques relus depuis la branche plan/cybersecurity-corpus-700k-2026-11-26.
- Branche candidate du 28 décembre et son JSONL récupérés; recherche des branches corpus paginée, 27 résultats puis aucune page suivante.
- PR ouvertes inventoriées; les extensions antérieures restent en attente et non comptabilisées.

## Candidats
- 0141 : intégrité des QR marchands et confirmation du bénéficiaire.
- 0142 : cohérence de versions HSM au basculement intersite.
- 0143 : cycle de vie des preuves KYC après correction et changement de prestataire.
- 0144 : distinction entre accusé SMS et preuve comptable.
- 0145 : sauvegardes Android et protection des données locales.
- 0146 : saturation applicative et priorité de capacité aux opérations critiques.

## Contrôles exécutés
- JSONL sérialisé : 6 lignes; champs canoniques : 6/6.
- IDs valides et uniques dans le fichier : 6/6; énumérations et valeurs fixes : 6/6.
- Scénario, rôles user/assistant, contenus non vides et longueurs : 6/6.
- Provenance synthétique et tags non vides : 6/6; rejets structurels : 0.

## Limites
- Pas de déduplication exacte exhaustive contre tous les fichiers de toutes les branches et PR.
- Pas d'embeddings ni de revue sémantique globale; indépendance historique non certifiée.
- Pas de scanner DLP spécialisé, de revue humaine indépendante ou de CI complète.
- Candidats en attente de revue humaine; aucune certification externe.

## Comptabilisation
- Candidats ajoutés : 6; structurellement valides : 6; rejets : 0.
- Exemples crédités : 0; lots acceptés : 0/700; prochain lot : LOT-0001.
Aucune fusion automatique, aucun changement de main, aucun entraînement lancé.