# LOT-0001 — extension candidate audit — 2026-12-20

## Résultat
Six nouveaux exemples candidats ont été préparés, identifiants CMCS-LOT0001-CAND-0123 à CMCS-LOT0001-CAND-0128. Ils restent `train_candidate` et `pending_human_review`. Aucun lot de 1 000 n'est déclaré validé.

## Contrôles structurels exécutés
- 6 objets JSON sérialisés en JSONL, un objet par ligne.
- Identifiants distincts dans le fichier.
- Champs canoniques du plan présents.
- `authorization_scope=defensive_or_explicitly_authorized`, `source_type=original_synthetic`, `split=train_candidate`.
- Messages user puis assistant, non vides.
- Scénarios autonomes dépassant 40 caractères; prompts et réponses dépassant les seuils minimaux du plan.
- Tags sous forme de listes de chaînes, sans répétition interne.
- Provenance synthétique datée du 2026-12-20.

## Sujets
1. Cohérence d'état USSD lors d'une bascule de passerelle.
2. Équité des quotas et isolation de ressources dans une API multi-tenant.
3. Cycle de vie des données KYC, effacement et gel probatoire limité.
4. Cérémonie HSM, séparation des rôles et reprise après sinistre.
5. Exercice DDoS isolé et dégradation maîtrisée des services Mobile Money.
6. Contestation de paiement et gouvernance des corrections manuelles.

## Comparaison historique et limites
- Les candidats 0117–0122 du 2026-12-19 ont été lus sur leur branche distante; ils restent en attente de validation.
- Le registre officiel sur main indique 0/700 lots et 0/700 000 exemples crédités; prochain lot LOT-0001.
- Les branches candidates et PR empilées contiennent des contenus historiques répétés. Cette passe n'a pas récupéré exhaustivement tous les fichiers de toutes les branches/PR.
- Aucun scan embeddings exhaustif, DLP spécialisé, audit de licence, revue experte indépendante ou CI complète n'a été exécuté.
- Les six nouveaux scénarios sont distincts par sujet et structure à l'examen éditorial, mais leur unicité sémantique globale n'est pas certifiée.
- Les candidats restent en attente; aucun compteur officiel n'est modifié.

## Décision
Six candidats structurellement préparés. Zéro lot accepté. Ne pas fusionner avant inventaire complet, déduplication inter-branches, contrôles sécurité/confidentialité et revue humaine.
