# CodeMaster AI Engine — hybride local/cloud

Le moteur expose une API de conversation réelle. Chaque message est transmis à un modèle configuré : Ollama en local ou une API distante compatible avec le format Chat Completions. Aucun texte de réponse fictif n'est généré par le serveur.

## Lancement Windows en une étape

Dans l'explorateur Windows, ouvre le dossier `engine` et double-clique sur `start-desktop.cmd`. Le script crée l'environnement Python si nécessaire, installe les dépendances, démarre la fenêtre CodeMaster et lance automatiquement FastAPI si le moteur n'est pas déjà actif.

La fenêtre propose les modes `auto`, `local` et `cloud`, conserve l'identifiant de conversation pendant l'échange et affiche le fournisseur ainsi que le modèle réellement utilisés. Les requêtes réseau s'exécutent en arrière-plan pour éviter de bloquer la fenêtre.

## Lancement du moteur seul

Depuis CMD :

```cmd
cd /d "%USERPROFILE%\\Documents\\codemaster-IA\\engine"
start.cmd
```

Le serveur FastAPI écoute sur `http://127.0.0.1:8000`.

## Modèle local

Installe Ollama et télécharge le modèle configuré, par défaut :

```cmd
ollama pull qwen2.5:1.5b
```

Le PC doit disposer de suffisamment de mémoire pour le modèle choisi. Sur une machine à 4 Go de RAM, privilégie un petit modèle quantifié et ferme les applications lourdes.

## Configuration cloud facultative

Les variables d'environnement suivantes permettent d'utiliser un fournisseur distant compatible :
- `CODEMASTER_CLOUD_BASE_URL`
- `CODEMASTER_CLOUD_API_KEY`
- `CODEMASTER_CLOUD_MODEL`

Ne publie jamais une clé API dans GitHub. Le mode `auto` tente Ollama en premier, puis le cloud si celui-ci est configuré. Les restrictions éventuelles du fournisseur cloud restent applicables.

## API

- `GET /health` : état du moteur et configuration des fournisseurs.
- `POST /chat` : conversation réelle avec le modèle.
- Documentation : `http://127.0.0.1:8000/docs`.

Exemple de requête :

```json
{
  "message": "Bonjour CodeMaster, présente-toi.",
  "mode": "local"
}
```

Réutilise `conversation_id` au message suivant pour conserver le contexte SQLite. Les échanges sont enregistrés localement dans `data/codemaster.db`.

## Sécurité et limites

Cette version est conversationnelle : elle ne donne pas automatiquement au modèle le droit d'exécuter des commandes, d'installer des logiciels ou de modifier les fichiers. Toute capacité d'action devra passer par un gestionnaire de permissions distinct. La liberté de discussion ne signifie pas que chaque modèle ou fournisseur répondra sans aucune restriction.

Les tests automatisés vérifient le contrat de l'API avec un fournisseur simulé. Ils ne remplacent pas un test réel avec Ollama, un éventuel fournisseur cloud et le PC cible. L'interface de bureau légère ajoutée ici doit encore être lancée sur le PC pour confirmer le dialogue réel de bout en bout.
