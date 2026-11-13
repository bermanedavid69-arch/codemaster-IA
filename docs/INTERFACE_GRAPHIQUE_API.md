# Contrat d'intégration de la fenêtre Windows

## État constaté

Le dépôt GitHub ne contient actuellement aucun fichier de fenêtre graphique Windows (Tkinter, PySide/PyQt ou autre). Le moteur et ses routes peuvent être préparés ici, mais modifier une interface absente serait inventer son architecture. Ce document définit les appels à connecter lorsque les fichiers UI seront ajoutés au dépôt.

Base locale : `http://127.0.0.1:8000`.

## Écrans et composants à intégrer

### Dialogue
Conserver l'appel existant :
- `POST /chat` avec `{"message":"...", "conversation_id":null}`.
- Réutiliser le `conversation_id` reçu pour garder le fil de discussion.

### Expertise cybersécurité
- Au chargement du panneau : `GET /cybersecurity/expertise`.
- Recherche manuelle ou automatique : `GET /cybersecurity/expertise/search?query=...&limit=3`.
- Afficher le moteur, le nombre de cas, le modèle multilingue MiniLM, la présence de FastEmbed et le mode de repli lexical.
- FastEmbed est installé avec les dépendances du moteur. La première recherche peut télécharger le modèle d'embeddings (environ 0,22 Go) et retarder cette requête ; afficher un état « préparation du moteur ».

### Entraînement GPU
- Charger l'état avec `GET /training/gpu/status`.
- Afficher une cible de 1 à 3 heures par jour, 0 coût autorisé, fournisseurs envisagés, état du CLI Kaggle et présence d'identifiants (jamais leur valeur).
- Enregistrer les préférences avec `PUT /training/gpu/settings`, par exemple :

```json
{
  "daily_target_hours": 3,
  "provider_readiness_checks": true,
  "automatic_launch": false,
  "automatic_paid_fallback": false,
  "providers": ["kaggle", "google_colab"]
}
```

- L'interface doit afficher explicitement « lancement distant non disponible dans cette version ». Ne pas afficher de progression d'entraînement tant qu'un vrai job distant n'existe pas.

### Diagnostic local
- Déclencher uniquement après action de l'utilisateur : `GET /diagnostics/local`.
- Présenter OS, architecture, Python, CPU, espace disque et état Ollama.
- Le diagnostic est en lecture seule ; il ne lance pas de scan réseau et ne lit pas les fichiers personnels.

## Protection de l'interface

Le serveur doit rester sur `127.0.0.1`. Ne pas exposer ces routes sur le réseau public sans authentification et protection CSRF adaptées. Ne jamais transmettre les secrets Kaggle à l'interface, au modèle ou aux logs.
