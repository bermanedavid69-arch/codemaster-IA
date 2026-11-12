# Cybersécurité défensive — CodeMaster AI v0.8

## Fonctions incluses

- Audit local Windows en lecture seule : ports TCP en écoute et sockets UDP liés via `netstat`, profils du pare-feu Windows via `netsh`, état Microsoft Defender via PowerShell lorsque disponible.
- Empreinte SHA-256 d'un fichier existant du workspace, avec refus des chemins hors workspace, des emplacements protégés et des fichiers de plus de 50 Mo.
- Outils conversationnels : `audit_local_cybersecurity` et `hash_workspace_file`.
- API : `GET /cybersecurity/audit` et `POST /cybersecurity/hash`.
- Événements consignés dans le journal local.

## Limites et sécurité

Cette première version est volontairement défensive et non intrusive. Elle ne scanne aucun autre appareil, ne réalise aucun test d'exploitation, ne lit aucun mot de passe ou secret, ne tue aucun processus et ne modifie aucun réglage Windows. La présence d'un port en écoute ne prouve pas une vulnérabilité. Les informations Defender peuvent être indisponibles selon l'édition de Windows ou les droits du processus.

Les résultats sont des indicateurs à vérifier, pas un verdict de sécurité ni un remplacement d'un antivirus ou d'un audit professionnel. Toute future action de correction devra passer par le mécanisme de proposition et d'approbation explicite de CodeMaster.

## Tests

Les tests unitaires vérifient le calcul SHA-256, le confinement au workspace, le refus des fichiers absents et le comportement sur une plateforme non Windows. L'audit Windows réel doit encore être validé sur le PC cible.
