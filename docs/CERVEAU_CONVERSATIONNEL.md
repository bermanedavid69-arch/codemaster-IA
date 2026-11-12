# Spécification — Cerveau conversationnel

**Projet :** CodeMaster AI  
**Statut :** spécification cible, non encore implémentée  
**Priorité :** critique

## 1. Objectif

Fournir une conversation naturelle en français et en anglais, capable de suivre le contexte, de raisonner sur des tâches informatiques et de transmettre des demandes structurées à l'orchestrateur. Le modèle ne doit pas exécuter lui-même des commandes système : il propose des intentions et l'orchestrateur décide des actions autorisées.

## 2. Architecture du fournisseur

Créer une interface de fournisseur indépendante du modèle, par exemple `LLMProvider`, avec les opérations suivantes :

- `generate(messages, options)` : produire une réponse ;
- `stream(messages, options)` : transmettre progressivement la réponse si le fournisseur le permet ;
- `health()` : vérifier la disponibilité ;
- `capabilities()` : annoncer les capacités réellement prises en charge.

Un adaptateur Ollama sera le premier fournisseur local. Qwen 2.5 1.5B et Qwen2.5-Coder 1.5B peuvent servir de modèles de départ, en tenant compte de leurs limites de mémoire et de raisonnement. Le modèle conversationnel et le modèle spécialisé code doivent être configurables séparément. Un fournisseur en ligne pourra être ajouté plus tard, de façon facultative.

Ne jamais annoncer qu'un modèle est connecté sans avoir vérifié son état et réussi une requête de test.

## 3. Rôles des composants

- **Interface :** affiche les messages et les demandes de confirmation.
- **Orchestrateur :** interprète l'intention, consulte la mémoire, sélectionne les outils permis et suit leur résultat.
- **Modèle :** comprend, raisonne, formule une réponse ou propose un appel d'outil structuré.
- **Passerelle d'outils :** valide les paramètres et les permissions avant toute action.
- **Mémoire :** fournit uniquement les éléments utiles et autorisés.

Le modèle n'obtient jamais un accès direct au terminal, au système de fichiers ou aux secrets.

## 4. Liberté conversationnelle et limites

Le système doit permettre l'étude et la discussion de sujets variés, y compris programmation, administration système, cybersécurité et techniques de sécurité offensive dans un cadre autorisé.

La décision de répondre à une question et la décision d'exécuter une action sont deux décisions séparées. Une discussion théorique ne doit pas déclencher une action. Une demande d'action doit être évaluée selon sa cible, l'autorisation, l'impact et les permissions.

Ne pas promettre une absence totale de filtres : les modèles peuvent avoir des limites intégrées et l'application doit respecter les lois et les protections nécessaires. Ne pas tenter de contourner les protections intrinsèques du modèle. Préférer une politique claire et cohérente au filtrage automatique par mots-clés.

## 5. Format des intentions d'outil

Quand le modèle propose une action, il doit produire un objet structuré validé par un schéma, comprenant au minimum :

- identifiant de l'outil ;
- objectif en langage clair ;
- paramètres ;
- fichiers ou ressources concernés ;
- niveau de risque estimé ;
- justification et résultat attendu.

L'orchestrateur rejette tout outil inconnu, paramètre non conforme ou chemin hors périmètre. Le texte libre du modèle n'est jamais interprété comme une commande exécutable.

## 6. Gestion du contexte

Construire le contexte à partir de :
1. instructions système versionnées ;
2. derniers messages utiles ;
3. résumé de conversation si le fil est long ;
4. mémoire pertinente du projet actif ;
5. description des outils disponibles.

Limiter la taille du contexte selon les capacités du modèle. Ne pas injecter toutes les données mémorisées à chaque requête.

## 7. Gestion des erreurs

Prévoir les états distincts : modèle indisponible, délai dépassé, réponse vide, format invalide, outil refusé, outil échoué et réponse partielle. Afficher une explication utile et ne jamais inventer une réussite.

## 8. Critères d'acceptation

- Le modèle configuré est détecté et testé au démarrage.
- Une conversation en français conserve le contexte sur plusieurs échanges.
- Le changement de fournisseur ne nécessite pas de modifier l'orchestrateur.
- Une proposition d'outil reste inerte tant qu'elle n'a pas été validée.
- Une panne du modèle n'entraîne pas l'exécution d'une commande de secours non autorisée.
- Les limites du modèle sont clairement signalées.
