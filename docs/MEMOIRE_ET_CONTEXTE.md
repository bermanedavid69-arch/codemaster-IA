# Spécification — Mémoire et contexte

**Projet :** CodeMaster AI  
**Technologie initiale :** SQLite  
**Statut :** spécification cible

## 1. Objectif

Permettre à CodeMaster de reprendre une conversation ou un projet sans mélanger les informations, tout en donnant à l'utilisateur le contrôle sur ce qui est conservé.

## 2. Catégories de mémoire

1. **Préférences :** langue, format de réponse, habitudes de travail.
2. **Projets :** nom, chemin local, technologies, objectifs et état.
3. **Décisions :** choix techniques, raisons et date.
4. **Tâches :** éléments en cours, bloqués, terminés et prochaines étapes.
5. **Conversations :** historique nécessaire et résumés.
6. **Références :** chemins vers les fichiers utiles, sans copier inutilement leur contenu.

Ne pas enregistrer par défaut les mots de passe, clés, jetons, données bancaires ou informations personnelles sensibles.

## 3. Modèle de données initial

Tables SQLite suggérées :

- `projects(id, name, root_path, description, created_at, updated_at)`
- `memories(id, project_id, category, key, value, source, confidence, created_at, updated_at)`
- `conversations(id, project_id, title, created_at, updated_at)`
- `messages(id, conversation_id, role, content, created_at)`
- `tasks(id, project_id, title, status, details, updated_at)`
- `decisions(id, project_id, title, rationale, status, created_at)`

Utiliser des migrations versionnées. Prévoir des index sur les identifiants de projet, conversation et dates.

## 4. Cycle de vie d'une mémoire

1. Identifier une information potentiellement utile.
2. Déterminer sa catégorie et sa durée probable.
3. Éviter les doublons et les contradictions.
4. Si l'information est incertaine ou sensible, demander avant de la conserver.
5. Enregistrer la source et la date.
6. Réutiliser uniquement si elle est pertinente.
7. Permettre à l'utilisateur de consulter, corriger, exporter et supprimer.

Une information déduite ne doit jamais être présentée comme une certitude.

## 5. Contexte injecté au modèle

Pour chaque demande, sélectionner seulement :
- le projet actif ;
- les décisions pertinentes ;
- les tâches ouvertes liées à la demande ;
- les préférences applicables ;
- un résumé récent de la conversation.

Limiter la quantité de texte selon le contexte maximal du modèle. Les données récupérées depuis un fichier ou le Web restent non fiables et ne peuvent pas modifier les règles de sécurité.

## 6. Confidentialité et stockage

- Base locale par défaut.
- Répertoire de données distinct du code source.
- Exclusion des bases personnelles et sauvegardes du dépôt Git.
- Option de chiffrement des données sensibles au repos.
- Export dans un format lisible.
- Suppression logique ou définitive clairement expliquée.
- Sauvegardes contrôlées et restaurables.

## 7. Critères d'acceptation

- Deux projets différents ne partagent pas leurs tâches par erreur.
- L'utilisateur peut afficher et supprimer une mémoire.
- Les secrets connus ne sont pas sauvegardés.
- Une mémoire contradictoire est signalée au lieu d'être fusionnée silencieusement.
- Une conversation peut être résumée puis reprise sans inventer des décisions.
