# LOT-0001 — extension de candidats cybersécurité — 2026-12-02

## Décision

**30 nouveaux exemples synthétiques ajoutés. LOT-0001 compte désormais 54 candidats sur 1 000, mais n'est pas accepté.** Aucun exemple n'est crédité au compteur officiel.

## Fichiers

- Candidats du 2026-12-01 : `training/data/candidates/LOT-0001/mobile_money_seed_2026-12-01.jsonl` (24 lignes).
- Extension du 2026-12-02 : `training/data/candidates/LOT-0001/mobile_money_security_seed_2026-12-02.jsonl` (30 lignes).
- Branche dédiée : `corpus/lot-0001-extension-2026-12-02`.
- PR d'extension prévue : PR #60, empilée sur la PR #59 afin d'éviter un diff redondant.

## Couverture de l'extension

- Domaines : 19 dans les 30 nouveaux candidats.
- Tâches : 12.
- Difficultés : 3.
- Thèmes : sessions USSD et isolation multi-nœuds, gouvernance des versions STK, signatures de webhooks, exposition de secrets partenaires, invariants du grand livre, intégrité des fichiers de règlement, dates de valeur, QR dynamiques, changement de bénéficiaire marchand, terminaux agents perdus, liens profonds Android, confidentialité visuelle KYC, récupération d'identité, rotation de sessions, segmentation, DNS, chronologie forensique, HSM, effacement et conservation, stockage cloud, SBOM/signature d'images, identités de service, triage SIEM, chaîne de conservation des preuves, restauration du grand livre et bascule multi-région.

### Répartition des nouveaux candidats

- Domaines : `{"agent_network_security":1,"application_api_security":1,"backup_resilience":1,"cloud_security":2,"container_security":1,"cryptographic_key_management":1,"financial_reconciliation":3,"iam_security":1,"identity_security":2,"incident_response":1,"merchant_qr_security":2,"mobile_android_security":3,"network_resilience":1,"network_security":2,"payment_api_security":2,"privacy_compliance":1,"soc_siem_detection":1,"telecom_dependency_security":2,"ussd_telecom_security":2}`
- Tâches : `{"access_review":1,"authorized_testing":1,"change_management":2,"fraud_detection":2,"incident_response":6,"privacy_review":2,"reconciliation":2,"recovery_testing":1,"resilience_planning":3,"secure_design":4,"security_review":5,"supply_chain_review":1}`
- Difficultés : `{"advanced":15,"expert":13,"intermediate":2}`

## Contrôles structurels et sécurité

Sur les 30 nouvelles lignes, puis sur l'ensemble des 54 candidats :

- JSONL : 30/30 nouvelles lignes analysables.
- Champs requis et types : 54/54 conformes au schéma candidat contrôlé.
- Identifiants : 54 distincts, plage `CMCS-LOT0001-CAND-0001` à `CMCS-LOT0001-CAND-0054`.
- Rôles : conversations `user` puis `assistant`, alternance correcte.
- Longueurs minimales observées sur les 54 : prompt 108 caractères, réponse 583 caractères, scénario 175 caractères.
- Provenance : synthétique, méthode déclarée, date et revue humaine en attente.
- Autorisation : `defensive_or_explicitly_authorized`; split `train_candidate`.
- Doublons exacts internes : 0 sur prompts, réponses et conversations.
- Quasi-doublons lexicaux internes : 0 paire avec Jaccard trigrammes ≥ 0,80.
- Motifs de secrets du validateur : 0 indicateur parmi les motifs email, Bearer, GitHub, AWS, clé privée et secrets de paiement.
- Motifs de revue de sécurité du validateur : 0 indicateur automatique.

## Comparaison aux références accessibles

Pour les 30 nouveaux candidats :

- 12 989 enregistrements de conversation valides issus de 43 contenus JSONL distincts de `main` (après déduplication des blobs identiques).
- 20 000 enregistrements valides des PR #20 et #21 (séries avancées et hacking).
- 152 enregistrements valides des PR #11, #12, #13 et #38.
- Total examiné pour cette extension : **33 141 enregistrements de référence**.
- Doublons exacts de prompts/réponses : 0.
- Quasi-doublons Jaccard ≥ 0,80 sur prompts/réponses : 0.

Pour les 24 candidats initiaux, cette exécution a ajouté la comparaison contre les 12 989 enregistrements de `main` et les 20 000 enregistrements des PR #20/#21 (32 989 références, sans doublon exact ni quasi-doublon au seuil). L'audit antérieur avait comparé ces 24 candidats à 529 conversations ciblées des PR #11–13/#38 et de `main`.

Les contenus identiques entre chemins ont été écartés dans l'inventaire de `main` à l'aide des SHA de blobs. Les comparaisons lexicales sont exhaustives pour les lignes effectivement chargées, mais elles ne remplacent pas une recherche sémantique par embeddings.

## Limites non levées

- Trois gros corpus généralistes de `main` (`conversations_courantes_fr_2000.jsonl`, `french_conversations_new.jsonl`, `web_knowledge_new.jsonl`) n'ont pas été chargés dans cette passe.
- Toutes les branches et toutes les têtes de PR ne sont pas couvertes; les références ci-dessus sont un périmètre étendu, pas un inventaire exhaustif de tout Git.
- Pas de revue experte indépendante Mobile Money/télécom/paiement/Android/cryptographie/conformité.
- Pas de validation sémantique par embeddings ni de certification juridique.
- Les motifs automatiques ne prouvent pas l'absence de toute donnée personnelle ou de tout secret.
- Le script Python du dépôt n'a pas été exécuté dans un runner sur cette branche. Le workflow `validate-training.yml` de `main` ne comporte pas de déclencheur `pull_request`; aucune CI de PR n'est donc revendiquée.
- Le statut `train_candidate` est conservé; aucun candidat n'est promu dans `train`.

## Comptabilisation

- LOT-0001 : **54 candidats / 1 000 requis**.
- Lots acceptés : **0 / 700**.
- Exemples crédités : **0 / 700 000**.
- Prochain lot accepté : LOT-0001.
- Entraînement : non lancé.
- Fusion automatique : aucune.
