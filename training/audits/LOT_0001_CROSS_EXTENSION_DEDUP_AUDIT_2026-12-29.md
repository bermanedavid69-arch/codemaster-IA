# Audit croisé des extensions candidates LOT-0001 — 2026-12-29

## Décision
Aucun lot complet n'est proposé. Le compteur officiel reste à 0/700 lots et 0/700 000 exemples; prochain numéro accepté: LOT-0001.

## Références canoniques relues
- Registre `training/VALIDATED_BATCH_REGISTER.md` sur `main`: 0 lot accepté, LOT-0001 prochain.
- Plan `training/data/CYBERSECURITY_CORPUS_PLAN.md` et allocation sur `plan/cybersecurity-corpus-700k-2026-11-26`: LOT-0001 est affecté à la sécurité du portefeuille Mobile Money.
- Dépôt `main` confirmé comme branche par défaut; permissions de lecture/écriture présentes.

## Inventaire réellement récupéré
Douze fichiers JSONL distants ont été récupérés individuellement depuis leurs branches d'extension:
- 2026-12-02: 30
- 2026-12-03: 12
- 2026-12-04: 12
- 2026-12-05: 12
- 2026-12-12: 8
- 2026-12-13: 6
- 2026-12-17: 6
- 2026-12-18: 6
- 2026-12-19: 6
- 2026-12-20: 6
- 2026-12-22: 6
- 2026-12-28: 6

Total: 116 enregistrements dans 12 fichiers. Identifiants observés: CAND-0025 à CAND-0140.

## Contrôles exécutés sur ces 116 enregistrements
- Parsing JSON ligne par ligne: 116/116.
- Champs canoniques requis: 116/116.
- Énumérations canoniques (difficulté, autorisation, source, split): 116/116.
- Identifiants au format attendu et uniques: 116/116.
- Scénario ≥ 40 caractères: 116/116.
- Provenance synthétique avec méthode: 116/116.
- Tags non vides et sans répétition interne: 116/116.
- Messages alternés user/assistant, contenus non vides et limites par message respectées: 116/116.
- Prompt cumulé ≥ 60 caractères et réponse cumulée ≥ 160 caractères: 116/116.
- Défauts structurels détectés lors de cette passe: 0.
- CAND-0101, signalé dans l'audit du 2026-12-26, est désormais structurellement conforme dans le fichier source récupéré.

## Déduplication exacte et similarité lexicale bornée
Comparaison exhaustive par paires entre les 116 enregistrements (6 670 paires):
- IDs dupliqués: 0.
- Prompts exacts dupliqués après normalisation: 0.
- Réponses exactes dupliquées après normalisation: 0.
- Paires de prompts Jaccard ≥ 0,80: 0.
- Paires de réponses Jaccard ≥ 0,80: 0.
- Similarité Jaccard maximale des prompts observée: 0,6364.
- Similarité Jaccard maximale des réponses observée: 0,3365.

La similarité lexicale est un filtre, pas une preuve d'indépendance sémantique. Ces chiffres ne doivent pas être interprétés comme une validation sémantique.

## Limites explicites
- L'audit couvre les 12 fichiers d'extension énumérés ci-dessus, pas chaque fichier historique de main, chaque tête de PR, ni chaque commit de toutes les branches.
- Aucune comparaison par embeddings/voisins sémantiques n'a été exécutée.
- Aucun scanner DLP spécialisé ni audit de secrets complet n'a été exécuté.
- Aucune revue indépendante par experts Mobile Money, télécom, comptabilité ou cryptographie.
- Aucune validation humaine finale des 116 réponses.
- Aucune CI complète de dépôt n'est revendiquée.
- Les provenances sont déclarées synthétiques; elles restent soumises à confirmation humaine.

## Comptabilisation
- Enregistrements inspectés: 116.
- Structurellement valides dans le périmètre inspecté: 116.
- Rejets structurels dans cette passe: 0.
- Candidats crédités au compteur officiel: 0.
- Lots acceptés: 0/700.
- Prochain lot: LOT-0001.

Aucune fusion automatique, aucune modification de main, aucun entraînement lancé.
