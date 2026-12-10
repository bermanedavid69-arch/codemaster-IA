# Exécution Kaggle — Cours CodeMaster

1. Créer un notebook Kaggle et activer Internet.
2. Pour un dépôt privé, ajouter un secret Kaggle nommé GITHUB_TOKEN avec un jeton GitHub à portée minimale (Contents: read-only). Ne jamais écrire le jeton dans une cellule.
3. Ajouter run_course_library.py au notebook puis exécuter :

```python
!python /kaggle/working/run_course_library.py
```

Le script clone exclusivement feature/university-course-library, installe les dépendances, initialise l’arborescence, audite le manifeste, télécharge uniquement les ressources HTTPS dont training_use=ALLOWED, extrait les PDF/texte et produit /kaggle/working/Cours_CodeMaster_Kaggle.zip.

## Limites actuelles

- Le manifeste initial contient des pages de cours, pas encore de liens directs de fichiers vérifiés. Le premier lancement validera surtout l’environnement, la structure et le rapport d’audit.
- MIT OCW et CS50 sont en CC BY-NC-SA : ne pas intégrer leurs contenus à un produit commercial ni au fine-tuning commercial sans analyse juridique ou autorisation appropriée.
- Aucun contournement de connexion, paywall, robots.txt ou limite de débit.
- Cette procédure ne lance aucun entraînement et ne modifie aucun poids du modèle.

Récupérer l’archive depuis l’onglet Output du notebook Kaggle et conserver les rapports d’audit et d’extraction.