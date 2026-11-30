# MoovSecurityLab — architecture technique

## Décisions de périmètre

- Application : intégration dans `android-app`, package `com.codemaster.cybersync`.
- Appareil cible : Samsung Galaxy Note 10 Plus, Android 12.
- Interface d'observation prévue : USSD manuel sur une SIM et un compte de test.
- Objectif : audit défensif et recommandations de protection.
- Développement isolé sur `feature/moovsecuritylab-android`, créée depuis `main`.
- Aucun entraînement et aucune modification des corpus pendant cette phase.

## Limite de la première version

La première tranche est strictement locale et passive :
- aucune permission téléphonique ajoutée ;
- aucune requête USSD envoyée par l'application ;
- aucune lecture ou automatisation des dialogues USSD système ;
- aucune transaction, aucun crédit, transfert ou retrait ;
- aucun accès réseau depuis le module ;
- les observations sont saisies manuellement et stockées dans le stockage privé de l'application.

Android ne fournit pas à une application ordinaire un accès général et fiable au contenu des dialogues USSD d'autres applications. L'utilisateur réalise donc les observations manuellement dans cette première version. L'intégration d'une interface opérateur ou d'un environnement de test ne sera étudiée qu'après documentation des interfaces et limites officiellement fournies par Moov.

## Modules et responsabilités

### Android
- `MoovSecurityActivity` : tableau de bord d'observation.
- `MoovAuditLog` : journal JSONL local, privé à l'application.
- `MainActivity` : point d'entrée vers le laboratoire.
- `EmergencyStop` : à ajouter avant toute extension qui déclencherait des actions externes.

### Analyse
- `transaction_analyzer` : comparaison des données de référence fournies par le système de test avec les observations anonymisées.
- `fraud_detector` : règles de détection défensives, sans action corrective automatique.
- `report_generator` : rapport de constat, preuve anonymisée, impact et recommandation.

### Tests
- intégrité et cohérence des soldes de référence ;
- contrôles d'authentification, décrits à partir de scénarios autorisés ;
- détection des doublons et incohérences ;
- concurrence et reprise après erreur, uniquement dans un simulateur ou un banc de test neutralisé ;
- qualité et complétude des journaux.

## Données et confidentialité

Ne jamais enregistrer dans les journaux ou corpus :
- numéros de téléphone ou de compte réels ;
- PIN, OTP, mots de passe, jetons ou clés ;
- noms ou données personnelles de clients ;
- captures ou réponses USSD contenant des informations confidentielles.

Le journal local ne doit pas être synchronisé ni intégré automatiquement au corpus d'entraînement. Toute exportation future devra être explicitement demandée, anonymisée et revue.

## Conditions avant tout test sur le réseau opérateur

Consigner l'autorisation écrite et le périmètre technique : SIM/compte de test, numéros de destination de test, plages horaires, opérations permises, plafonds, environnement, contacts d'urgence et mécanisme de neutralisation des flux vers des comptes réels.

Les tests pouvant créer, modifier, transférer ou retirer de la valeur doivent être simulés ou exécutés uniquement dans un mécanisme de test explicitement fourni et neutralisé par l'opérateur. La possession d'un compte de test ne suffit pas à autoriser une opération financière réelle.

## Critères de validation de la première tranche

- l'activité est accessible depuis l'écran principal ;
- aucune permission téléphonique ou d'accessibilité n'est ajoutée ;
- aucune opération USSD ou financière n'est déclenchée ;
- les observations anonymisées sont stockées localement ;
- les chaînes contenant des secrets ou longues séquences numériques sont refusées ;
- le journal n'est pas transmis au moteur distant ;
- l'application existante conserve ses fonctions de chat et de synchronisation.
