# LOT-0001 — extension candidate audit — 2026-12-18

## Résultat
Six nouveaux exemples candidats ont été ajoutés, identifiants `CMCS-LOT0001-CAND-0111` à `CMCS-LOT0001-CAND-0116`. Ils restent `train_candidate` et `pending_human_review`. Aucun lot de 1 000 n'est déclaré validé.

## Inventaire et vérifications effectuées
- Plan canonique et allocation relus depuis `plan/cybersecurity-corpus-700k-2026-11-26`.
- Registre officiel relu depuis `main` : 0/700 lots acceptés, 0/700 000 exemples crédités, prochain lot LOT-0001.
- Branches de corpus et PR existantes consultées; les PR #59, #61, #63, #65, #67, #69, #73, #75, #78, #79, #80, #81 et #83 montrent que LOT-0001 est déjà fragmenté entre plusieurs branches et audits.
- Six nouveaux enregistrements reparsés individuellement en JSON.
- Champs canoniques du plan présents : id, domain, difficulty, task, authorization_scope, source_type, split, scenario, provenance, tags, messages.
- Valeurs de contrôle : authorization_scope=`defensive_or_explicitly_authorized`, source_type=`original_synthetic`, split=`train_candidate`.
- Rôles user puis assistant; deux messages non vides; seuils de longueur du plan respectés (prompt >=60, réponse >=160, scénario >=40 caractères).
- Six identifiants distincts; aucune répétition exacte interne de scénario, question ou réponse après normalisation.
- Aucune clé, OTP, PIN, jeton ou donnée personnelle réelle intentionnellement incluse.

## Nouveaux sujets
1. USSD : preuve de la version linguistique et tarifaire effectivement présentée avant consentement.
2. STK : dérive de version des profils SIM et cohérence entre libellé et autorisation serveur.
3. Webhooks : rotation coordonnée des clés de signature et traitement borné des événements retardés.
4. Enrôlement marchand : séparation des tâches dans les agences à effectif réduit.
5. Résilience Mobile Money : quotas et priorisation des consultations et opérations pendant une surcharge.
6. Grand livre distribué : reprise après partition réseau et écritures divergentes entre sites.

## Défauts et limites connus
- Le registre historique signale des répétitions massives dans certaines séries anciennes, notamment les shards advanced et mobile_money historiques; ils restent à exclure tant qu'ils ne sont pas assainis.
- Le candidat 0101 du fichier du 13 décembre est réellement mal formé : tags transformés en caractères, contenu de réponse placé dans le message user et message assistant vide. Il ne doit pas être compté.
- Le registre indique que l'audit transversal complet le plus récent disponible couvre 16 commits et 75 contenus de fichiers, mais il ne valide pas la qualité technique ni la diversité sémantique.
- Cette exécution n'a pas réalisé de scan embeddings sur l'ensemble des branches et PR, de scan DLP spécialisé, de contrôle exhaustif des licences ni de revue humaine experte.
- Les comparaisons exactes inter-branches sont partielles : les six candidats ne peuvent pas encore être déclarés sémantiquement uniques vis-à-vis de tout l'historique.
- Aucun workflow CI n'a été lancé dans cette exécution.

## Décision
Six candidats ajoutés et contrôles structurels ciblés réussis; six restent en attente de revue technique, sémantique et confidentialité. Aucun rejet nouveau parmi les six. Aucun remplacement par paraphrase. LOT-0001 demeure incomplet et le registre officiel n'est pas modifié.
