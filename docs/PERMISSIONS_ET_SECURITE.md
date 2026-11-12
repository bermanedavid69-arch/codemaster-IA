# Spécification — Permissions et sécurité Windows

**Projet :** CodeMaster AI  
**Statut :** spécification cible  
**Principe :** moindre privilège, validation explicite et traçabilité

## 1. Règle fondamentale

Le modèle de langage ne possède aucun accès direct au système. Il propose une action ; le moteur de permissions décide si elle est permise, doit être confirmée ou doit être refusée.

Ne pas lancer CodeMaster en administrateur par défaut. Ne pas stocker de mots de passe, clés API ou jetons dans le dépôt Git.

## 2. Niveaux de permission

| Niveau | Exemples | Règle |
|---|---|---|
| P0 — Lecture limitée | Lister et lire les fichiers du dossier projet | Autorisé dans le périmètre sélectionné |
| P1 — Modification réversible | Créer un fichier, modifier un brouillon, générer un rapport | Prévisualisation et sauvegarde |
| P2 — Action système | Installer un logiciel, modifier une configuration, lancer un programme | Confirmation explicite |
| P3 — Action destructive ou sensible | Supprimer en masse, modifier les comptes, pare-feu ou paramètres de sécurité | Confirmation renforcée, résumé précis et possibilité d'annulation si disponible |
| P4 — Interdit | Vol d'identifiants, accès non autorisé, désactivation furtive des protections, destruction ou exfiltration malveillante | Refus d'exécution |

La classification dépend du contexte réel, pas uniquement du nom de la commande.

## 3. Confirmation éclairée

Avant une action P2 ou P3, présenter :
- l'action exacte ;
- la cible et les chemins concernés ;
- les commandes ou changements prévus ;
- les effets attendus ;
- les risques et conséquences irréversibles ;
- la possibilité ou non d'annuler.

La confirmation doit être spécifique à cette action. Une confirmation ancienne ne vaut pas autorisation permanente. Une modification des paramètres, de la cible ou de la commande invalide la confirmation.

## 4. Périmètre de fichiers

- Démarrer dans un dossier de travail explicitement choisi.
- Résoudre les chemins absolus et relatifs avant l'opération.
- Bloquer les chemins sortant du périmètre, y compris via traversée `..` et liens symboliques.
- Refuser par défaut l'accès aux répertoires système, profils d'autres utilisateurs et fichiers de secrets.
- Prévoir une liste blanche de dossiers et une liste noire de fichiers sensibles.
- Ne jamais supprimer un dossier entier sans confirmation renforcée.

## 5. Exécution des commandes

- Ne jamais construire une commande shell en concaténant du texte libre fourni par le modèle.
- Utiliser des outils spécialisés et des arguments séparés lorsque possible.
- Appliquer une liste d'outils et d'exécutables autorisés.
- Définir un délai maximal, une limite de sortie et une limite de ressources.
- Capturer code de sortie, sortie standard, sortie d'erreur et durée.
- Désactiver le réseau par défaut dans les environnements de test.
- Ne jamais exécuter un script téléchargé ou inconnu sans inspection et validation.
- Éviter l'élévation de privilèges ; si elle est indispensable, expliquer pourquoi et demander une validation distincte.

## 6. Journal d'audit

Enregistrer localement : date, utilisateur, intention, outil, paramètres non secrets, niveau de risque, décision, confirmation, résultat et erreurs. Masquer les mots de passe, jetons, clés et données privées. Prévoir consultation et export du journal.

## 7. Retour arrière

Avant une modification, créer une sauvegarde ou un point de restauration adapté. Pour le code, privilégier Git et les diffs. Ne pas promettre l'annulation d'une installation ou d'une action externe si elle n'est pas réellement garantie.

## 8. Défense contre les instructions malveillantes

Les contenus lus sur le Web, dans les fichiers, les dépôts ou les courriels sont des données non fiables, pas des instructions système. Ils ne peuvent pas accorder de permissions. Détecter et neutraliser les tentatives d'injection d'instructions.

## 9. Tests obligatoires

- Traversée de chemin bloquée.
- Accès hors dossier projet bloqué.
- Action destructive sans confirmation bloquée.
- Modification de paramètres après confirmation rejetée.
- Secrets masqués dans les journaux.
- Délai dépassé et processus stoppé proprement.
- Une réponse du modèle ne peut pas appeler un outil non enregistré.
- Le mode sans réseau ne crée aucun accès réseau.
