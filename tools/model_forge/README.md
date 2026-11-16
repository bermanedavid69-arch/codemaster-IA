# CodeMaster Model Forge

Outil indépendant pour préparer, fusionner un adaptateur LoRA, convertir un modèle fusionné en GGUF et vérifier les artefacts. Il orchestre les projets amont Hugging Face PEFT/Transformers et llama.cpp ; il ne remplace pas leurs moteurs de calcul.

## Commandes

Depuis la racine du dépôt :

\`\`\`bash
python -m pip install -r tools/model_forge/requirements.txt
python tools/model_forge/forge.py preflight --adapter /chemin/vers/codemaster-lora
python tools/model_forge/forge.py merge --adapter /chemin/vers/codemaster-lora --output /chemin/vers/codemaster-merged
python tools/model_forge/forge.py convert --merged /chemin/vers/codemaster-merged --output /chemin/vers/export --llama-cpp /chemin/vers/llama.cpp --quant Q4_K_M
python tools/model_forge/forge.py verify --merged /chemin/vers/codemaster-merged --gguf /chemin/vers/export/codemaster-q4_k_m.gguf
\`\`\`

Pour conserver également le GGUF F16, ajouter \`--keep-f16\` à la commande \`convert\`. Les quantifications prises en charge par l'interface sont Q4_K_M, Q5_K_M et Q8_0.

## Préparer llama.cpp

Cloner le dépôt officiel puis compiler les deux exécutables nécessaires :

\`\`\`bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
cmake -S llama.cpp -B llama.cpp/build -DGGML_NATIVE=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build llama.cpp/build --config Release --target llama-quantize llama-cli -j2
\`\`\`

## Tests automatisés

\`\`\`bash
python -m unittest discover -s tools/model_forge/tests -v
python -m py_compile tools/model_forge/forge.py tools/model_forge/tests/test_forge.py
\`\`\`

Les tests unitaires valident les contrôles de pré-vol, la compatibilité du modèle de base, la détection des poids manquants, la signature GGUF et les erreurs d'artefacts. Ils ne remplacent pas une fusion réelle sur GPU.

## Exigences et limites

- La fusion du Qwen2.5-1.5B nécessite une machine disposant d'une mémoire suffisante. Par défaut, le programme exige CUDA ; \`--allow-cpu\` est réservé à une machine avec suffisamment de RAM et de mémoire d'échange.
- Le PC Windows 4 Go du projet ne doit pas être utilisé pour fusionner ce modèle.
- Le dossier adaptateur doit contenir \`adapter_config.json\` et \`adapter_model.safetensors\` ou \`adapter_model.bin\`.
- Le modèle de base demandé doit correspondre à \`base_model_name_or_path\` de l'adaptateur.
- La commande \`convert\` exige le script officiel \`convert_hf_to_gguf.py\`, \`llama-quantize\` et \`llama-cli\` compilés.
- La conversion vérifie la signature GGUF, la taille, le SHA-256 et lance un test réel de chargement/génération avec llama.cpp.
- Le manifeste JSON enregistre le fichier quantifié et son empreinte. Conserver séparément l'adaptateur LoRA et le modèle de base comme sources immuables.

## Statut

La présence de l'outil et la réussite de ses tests unitaires ne signifient pas qu'un modèle a déjà été fusionné ou converti. La validation finale exige l'exécution des commandes \`merge\` et \`convert\` sur une machine adaptée et la production effective des fichiers.
