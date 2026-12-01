# MoovSecurityLab — architecture technique

## Décisions de périmètre

- Application : intégration dans `android-app`, package `com.codemaster.cybersync`.
- Appareil cible : Samsung Galaxy Note 10 Plus, Android 12.
- Interface d'observation prévue : USSD manuel sur une SIM et un compte de test.
- Objectif : audit défensif et recommandations de protection.
- Développement isolé sur `feature/moovsecuritylab-android`, créée depuis `main`.
- Le mini-corpus synthétique est intégré au générateur du corpus pilote ; aucun entraînement n'est lancé automatiquement.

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


## Démonstration synthétique exécutable (tranche 2)

L'application Android présente un bouton de démonstration locale. Il exécute `MoovLabSimulator`, qui compare :
1. un modèle de conception fictif qui fait confiance à une valeur de solde déclarée par le client ;
2. un modèle corrigé qui consulte le solde autoritatif du registre ;
3. un contrôle d'idempotence qui rejette une seconde présentation du même identifiant.

Les montants et comptes sont des constantes fictives. Aucun champ de saisie ne permet de choisir un numéro, un compte, un montant de transfert ou une destination réelle. Aucun code réseau/USSD n'est appelé.

## Intégration au moteur CodeMaster

Le moteur expose `POST /lab/moov/demo`, protégé par la même clé API que le chat lorsque `CODEMASTER_API_KEY` est configurée.

Dans `POST /chat`, une demande qui mentionne Moov/MoovSecurityLab et demande explicitement une démonstration (par exemple « Lance la démonstration MoovSecurityLab ») déclenche le scénario synthétique. Le résultat structuré est fourni au modèle Ollama pour qu'il l'explique. Si aucun modèle n'est connecté, le moteur retourne tout de même le rapport déterministe du simulateur avec un statut distinct.

Modes de réponse :
- `local_moov_lab` : scénario exécuté et explication par le modèle ;
- `synthetic_lab_no_model` : scénario exécuté, modèle conversationnel indisponible ;
- `local` : conversation ordinaire.

Le simulateur est aussi accessible directement via `POST /lab/moov/demo`. L'endpoint ne prend aucun paramètre utilisateur et ne communique avec aucun service externe.

## Tests automatiques

- Android : `MoovLabSimulatorTest` vérifie la détection de création fictive, le rejet d'un transfert excessif par le modèle corrigé et le rejet d'un identifiant rejoué.
- Python : `engine/test_moov_lab.py` vérifie les mêmes invariants et la présence des recommandations.
- GitHub Actions exécute la compilation Android, les tests unitaires Java et les tests Python.

## Limite de preuve

Un test réussi prouve uniquement que CodeMaster sait exécuter et expliquer ce scénario pédagogique synthétique. Il ne prouve pas que Moov Money présente cette vulnérabilité. Tout test réel nécessite un environnement opérateur expressément neutralisé, des comptes et destinations de test, des plafonds, des fenêtres horaires et une procédure d'arrêt validés par Moov.


## État de livraison

- [x] Écran Android de saisie d'observations anonymisées et stockage local privé.
- [x] Démonstration hors ligne de création de valeur fictive et de détection de rejeu.
- [x] Endpoint moteur protégé et déclenchement explicite depuis le chat.
- [x] Tests Android et Python dans GitHub Actions.
- [x] Mini-corpus synthétique raccordé au générateur de corpus pilote, avec séparation train/eval et test de non-chevauchement.
- [ ] Entraînement du modèle sur le corpus mis à jour : à lancer manuellement depuis la branche `feature/moovsecuritylab-android` dans GitHub Actions > CodeMaster private GPU training (Kaggle).
- [ ] Test opérateur : bloqué jusqu'à réception d'un sandbox ou banc de test neutralisé, de comptes/destinations de test et d'un périmètre écrit fourni par Moov.

Aucun test de production Moov Money n'a été exécuté. La version livrée est un laboratoire de formation et d'observation défensive hors ligne, pas un outil d'interaction avec le réseau financier réel.


## Suite complète de contrôles synthétiques (tranche 3)

Le module `engine/moov_security_testing.py` exécute un banc de tests local avec comptes fictifs. Il vérifie notamment le solde autoritatif, l'idempotence, les montants, les plafonds, les rôles, le rollback atomique, les dépenses concurrentes, la signature des notifications, les transitions d'état, le rapprochement, la minimisation des journaux et la conservation de valeur.

- Endpoint protégé : `POST /lab/moov/test-suite`.
- Déclencheur explicite dans le chat : « Lance la suite de tests MoovSecurityLab ».
- Interface Android : bouton « Lancer la suite complète de tests synthétiques ».
- Les résultats sont produits sans accès réseau ni compte réel.
- La suite ne constitue pas un audit de Moov Money Tchad et ne doit pas être présentée comme tel.

Le corpus a été étendu à 25 exemples d'entraînement et 8 exemples d'évaluation distincts. Les sources publiques et les précautions de licence sont consignées dans `training/data/moov_security_lab/sources.md`.


## Observation USSD Android intégrée — extension du 1er décembre 2026

Le service `MoovUssdAccessibilityService` est une extension Android native facultative. L'utilisateur doit l'activer lui-même dans les paramètres d'accessibilité, puis démarrer une session depuis MoovSecurityLab. Chaque session expire au bout de 10 minutes et possède un bouton d'arrêt immédiat.

Limites techniques et de sécurité :
- le service observe uniquement les fenêtres provenant des composants téléphoniques Samsung/AOSP explicitement autorisés dans sa configuration ;
- il ne déclenche aucun code USSD, ne compose aucun numéro, ne clique sur aucun bouton et ne saisit aucune donnée ;
- il ne valide aucune transaction et ne lit/stocke aucun PIN, OTP, numéro, solde ou texte brut ;
- le contenu est analysé temporairement en mémoire pour classer l'écran, puis seul un horodatage, une catégorie et le nom du composant téléphonique sont journalisés ;
- aucun événement n'est transmis au moteur distant ;
- l'utilisateur doit réaliser lui-même les actions USSD dans l'application Téléphone et confirmer le résultat par les moyens opérateur prévus.

La compatibilité réelle dépend de la version Android, du firmware Samsung et de l'application Téléphone. La présence du service et la réussite des tests unitaires ne prouvent pas encore qu'il peut lire chaque dialogue USSD sur le Galaxy Note 10 Plus. Cette vérification nécessite un test manuel sur l'appareil. Les transactions financières ne sont ni initiées ni confirmées par CodeMaster.

Le classificateur local reconnaît aussi les formulations usuelles de confirmation de réussite et d'échec/refus. Il n'enregistre que la classe observée : une « confirmation de réussite observée » est un indice affiché par l'interface USSD, pas une preuve indépendante de règlement ou de crédit effectif. La vérification finale doit être faite par le moyen de confirmation officiel convenu avec l'opérateur, puis la session est arrêtée.
