# LOT-0001 — extension candidate audit — 2026-12-19

## Résultat
Six nouveaux exemples candidats ont été préparés, identifiants CMCS-LOT0001-CAND-0117 à CMCS-LOT0001-CAND-0122. Ils restent train_candidate et pending_human_review. Aucun lot de 1 000 n'est déclaré validé.

## Contrôles exécutés avant publication
- 6 lignes JSONL produites et reparsées individuellement.
- 6 identifiants distincts dans ce fichier.
- Champs canoniques du plan présents.
- Rôles user puis assistant, deux contenus non vides par conversation.
- Seuils de longueur du plan respectés : scénario >=40 caractères, prompt >=60, réponse >=160; aucun message >20 000 caractères.
- Tags non vides et sans répétition interne.
- authorization_scope=defensive_or_explicitly_authorized, source_type=original_synthetic, split=train_candidate.
- Scénarios et preuves entièrement fictifs; aucun secret, OTP, PIN, jeton ou donnée personnelle réelle intentionnellement inclus.

## Sujets
1. Décision de récupération après signal SIM swap retardé et contradictoire.
2. Intégrité des QR marchands et preuve du bénéficiaire crédité.
3. Autorisation objet multi-tenant dans les API d'agrégateur, y compris exports différés.
4. Attestation de terminaux Android partagés et reprise contrôlée de files hors ligne.
5. Rapprochement des frais agrégés et gestion des exceptions de règlement.
6. Chaîne de conservation et chronologie forensique avec horloges désynchronisées.

## Limites
- Le registre officiel indique toujours 0/700 lots et 0/700 000 exemples crédités; prochain lot LOT-0001.
- Les branches/PR existantes contiennent des candidats partiels et des séries historiques très répétitives. Leur inventaire exhaustif et la comparaison complète de chaque référence ne sont pas terminés.
- Aucun scan d'embeddings exhaustif, scanner DLP spécialisé, audit de licence, revue humaine experte ni workflow CI n'a été exécuté dans cette passe.
- Les six exemples ne peuvent donc pas être déclarés sémantiquement uniques par rapport à tout l'historique ni techniquement approuvés.
- Le candidat historique 0101 demeure exclu jusqu'à correction et revue.

## Décision
Six candidats structurellement conformes au contrôle local ciblé; zéro rejet structurel dans ce fichier. Tous restent en attente de revue sémantique, technique, confidentialité et validation humaine. Aucun remplacement par paraphrase. Registre officiel inchangé.
