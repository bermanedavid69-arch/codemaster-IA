# Laboratoire Mobile Money — simulation défensive isolée

Ce laboratoire est un simulateur local autonome. Il ne se connecte pas à Moov Africa, à un opérateur, à une passerelle USSD, à une API de paiement ou à un compte réel. Il n'accepte que des identifiants synthétiques et des événements JSON locaux.

## Objectif

Former et évaluer CodeMaster sur la détection et la prévention des crédits non autorisés :
- vérifier qu'un crédit provient d'une approbation préenregistrée ;
- empêcher les doubles traitements et les rejeux ;
- vérifier la correspondance entre compte synthétique et approbation ;
- rejeter les montants non valides et les approbations expirées ;
- produire une explication, une preuve et une recommandation de remédiation.

Le simulateur ne génère pas de crédit réel et ne reproduit pas les interfaces internes d'un opérateur.

## Exécution

Python 3.10+ standard library uniquement :

```bash
python training/moov_sandbox/simulator.py
python -m unittest discover -s training/moov_sandbox -p "test_*.py" -v
```

Le résultat attendu est un rapport JSON local avec les décisions ACCEPTED ou REJECTED. Les seules opérations acceptées sont celles qui disposent d'une autorisation synthétique déjà présente dans le registre de test.

## Règles de sécurité

- Ne jamais utiliser un vrai numéro, un vrai compte, un vrai PIN, un OTP, un jeton ou une donnée client.
- Ne jamais brancher ce simulateur à un réseau ou à un système Moov.
- Aucun transfert, retrait, crédit réel ou interaction avec un compte client.
- Les journaux doivent rester synthétiques et ne doivent pas être versés dans les poids du modèle s'ils contiennent des données de mission.
- Les exemples JSONL sont des candidats pédagogiques défensifs ; ils ne sont pas encore approuvés pour l'entraînement. L'application Android peut aussi recueillir des échanges confirmés ou corrigés par l'utilisateur ; ces exemples restent locaux et nécessitent une revue avant toute intégration. Ils doivent passer les contrôles de diversité, exactitude, confidentialité et déduplication du dépôt.

## Scénarios couverts

1. crédit synthétique avec approbation valide ;
2. tentative sans approbation ;
3. rejeu d'une référence déjà traitée ;
4. compte différent de celui autorisé ;
5. montant nul, négatif ou non numérique ;
6. approbation expirée ;
7. demande répétée avec même clé d'idempotence ;
8. preuve ou identifiant d'approbation inconnu.

## Critère d'acceptation

Le laboratoire est acceptable si les tests automatisés passent et si aucune transaction non approuvée ne modifie le solde synthétique. Ce résultat ne constitue pas une preuve de sécurité du système réel de Moov Africa.
