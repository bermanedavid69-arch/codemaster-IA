# CodeMaster AI — spécialité cybersécurité

La priorité fonctionnelle du projet est désormais :
1. conversation générale naturelle et suivie ;
2. expertise en cybersécurité, compétence technique principale ;
3. les autres domaines et outils viendront ensuite.

## Domaines couverts

Réseaux et protocoles, Linux, Windows, Active Directory, sécurité Web/API et OWASP, cryptographie, sécurité cloud/mobile, SOC/SIEM, détection, forensic, réponse à incident, audits, gestion des vulnérabilités, DevSecOps et gouvernance.

## Méthode attendue

CodeMaster clarifie le contexte, définit le périmètre autorisé d'un audit, distingue les observations des hypothèses, documente les preuves, explique les risques, propose des mesures correctives et aide à vérifier les corrections. Les exercices pratiques sont orientés vers les systèmes appartenant à l'utilisateur, les environnements explicitement autorisés et les laboratoires isolés.

## Fonctions présentes dans le moteur

- `GET /cybersecurity/profile` : profil et domaines de compétence.
- `GET /cybersecurity/roadmap` : parcours progressif d'apprentissage.
- `POST /cybersecurity/analyze-log` : analyse heuristique locale de journaux texte.
- Le prompt spécialisé est ajouté au contexte du modèle pour chaque conversation.
- La recherche documentaire en arrière-plan démarre avec des thèmes cyber prioritaires.

L'analyse de journaux est une première fonction défensive locale. Elle utilise des motifs textuels et peut produire des faux positifs/faux négatifs. Elle ne prouve pas une compromission.

## Données d'entraînement

`training/data/cybersecurity.jsonl` contient des exemples de questions/réponses techniques destinés à compléter le corpus conversationnel général. Le validateur et le pipeline QLoRA chargent désormais les deux fichiers d'entraînement. Le jeu d'évaluation reste séparé.

Le corpus est un jeu de départ et non une certification de compétence experte. Il doit être enrichi, relu par des spécialistes et évalué sur des cas pratiques avant de considérer le modèle comme expert.

## Limites actuelles

- Aucun scanner réseau actif, exploit, fuzzing ou test d'intrusion distant n'est intégré.
- Aucun outil n'a été exécuté contre un réseau ou une machine.
- Les endpoints sont prévus pour le serveur local. Garde le serveur lié à `127.0.0.1`.
- Le prompt spécialisé améliore l'orientation des réponses mais ne remplace pas un entraînement ni une évaluation sérieuse.
