# Entraînement GPU distant gratuit — état et plan

## Objectif configuré

- Cible souhaitée : 3 heures par jour (21 heures par semaine).
- Dépense maximale autorisée par défaut : 0.
- Fournisseurs à étudier : Kaggle et Google Colab gratuit.
- Aucun basculement automatique vers une offre payante.
- Arrêt à la limite quotidienne et sauvegarde de checkpoints.

## État actuel

`engine/gpu_training.py` expose un diagnostic local de préparation : présence du CLI Kaggle, présence de ses identifiants sans lire ni afficher leur contenu, disponibilité d'un GPU CUDA local et configuration de durée. Ce contrôle n'interroge pas encore les quotas en direct. L'API locale `GET /training/gpu/status` rend ces informations accessibles à une future interface.

**Cette version ne recherche pas encore la disponibilité GPU en direct, ne soumet aucun notebook et ne démarre aucun entraînement distant.** Le lancement automatique est volontairement désactivé jusqu'à ce qu'un adaptateur fournisseur soit développé et testé avec le compte du propriétaire.

## Ce que permettent les offres gratuites connues

- Kaggle publie une allocation GPU hebdomadaire (souvent 30 heures) et des sessions de notebook limitées. La disponibilité GPU peut être limitée et une file d'attente peut apparaître. Une cible de 3 h/jour représente 21 h/semaine : elle peut entrer dans le quota publié, mais elle n'est pas garantie.
- Google Colab gratuit fournit parfois un GPU, mais ses limites sont dynamiques, non garanties et peuvent changer. Les sessions peuvent être interrompues ; l'accès gratuit est orienté vers l'utilisation interactive des notebooks.

Références officielles à revérifier avant chaque cycle : [quota GPU Kaggle](https://www.kaggle.com/docs/efficient-gpu-usage), [notebooks Kaggle et disponibilité des accélérateurs](https://www.kaggle.com/docs/notebooks), [annonce Kaggle sur le passage au T4x2 en septembre 2026](https://www.kaggle.com/product-announcements/735239), [FAQ officielle Google Colab](https://research.google.com/colaboratory/faq.html). Les conditions peuvent évoluer.

## Architecture à terminer

1. Adapter Kaggle CLI/API pour créer ou mettre à jour un notebook d'entraînement avec accélérateur GPU.
2. Vérifier le quota restant et la disponibilité effective avant de soumettre.
3. Envoyer le code et les données via un dépôt/dataset privé autorisé, sans intégrer de secrets dans le dépôt.
4. Lancer uniquement si l'utilisateur a activé l'option et si le coût est nul.
5. Arrêter au plus tard après 180 minutes, enregistrer les checkpoints et les journaux.
6. Reprendre au prochain créneau disponible, sans dépasser le plafond hebdomadaire.
7. Télécharger l'adaptateur, vérifier son intégrité et lancer les évaluations avant toute fusion/export.

Colab n'est pas automatisé ici : son offre gratuite n'expose pas de mécanisme pris en charge pour provisionner sans interaction un GPU notebook à heure fixe.

## Configuration

Copier `cloud_gpu.example.json` vers `cloud_gpu.settings.json` pour personnaliser les paramètres. Ce dernier fichier doit rester local et être ajouté au .gitignore si des données de compte y sont ajoutées. Les secrets Kaggle doivent rester dans le profil utilisateur local, jamais dans Git, les logs ou l'API de statut.

## Limite importante

Un planificateur ne peut pas fabriquer une disponibilité GPU gratuite. Si Kaggle n'a plus de quota ou ne propose aucun accélérateur, le cycle doit être reporté. Aucun service payant ne doit être lancé automatiquement.
