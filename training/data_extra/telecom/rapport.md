# Rapport d'enrichissement du corpus télécoms et SIM

Date : 2026-12-20. Enseignant : local:Qwen/Qwen2.5-7B-Instruct.

Exemples d'entraînement : 664. Exemples d'évaluation : 43.

| Domaine | Extraits | Exemples acceptés | Rejets |
| --- | --- | --- | --- |
| python_automatisation | 25 | 66 | doublon : 1, copie de la source (12 mots d'affilée) : 1, sortie illisible : 1 |
| apdu_iso7816 | 25 | 66 | doublon : 2, sortie illisible : 2, copie de la source (12 mots d'affilée) : 1 |
| architecture_sim_usim | 25 | 62 | copie de la source (12 mots d'affilée) : 4, doublon : 1 |
| gsm_gprs_umts | 25 | 60 | copie de la source (12 mots d'affilée) : 4, sortie illisible : 1 |
| lte_5g | 25 | 72 | réponse trop courte ou trop longue : 1 |
| cryptographie_sim | 25 | 66 | aucun |
| authentification_aka | 25 | 60 | copie de la source (12 mots d'affilée) : 5, doublon : 2 |
| securite_reseaux_mobiles | 25 | 69 | copie de la source (12 mots d'affilée) : 1, sortie illisible : 1 |
| vulnerabilites_sim | 25 | 60 | sortie illisible : 3 |
| automatisation_tests | 24 | 64 | copie de la source (12 mots d'affilée) : 3, sortie illisible : 1 |
| analyse_rapports_techniques | 25 | 62 | sortie illisible : 3, doublon : 1, copie de la source (12 mots d'affilée) : 1 |

## Sources utilisées

- Get Started - pytest documentation — https://docs.pytest.org/en/stable/getting-started.html (voir la source (docs.pytest.org))
- argparse â Parser for command-line options, arguments and subcommands &#8212; Python 3.15.3 documentation — https://docs.python.org/3/library/argparse.html (voir la source (docs.python.org))
- subprocess â Subprocess management &#8212; Python 3.15.3 documentation — https://docs.python.org/3/library/subprocess.html (voir la source (docs.python.org))
- 5G — https://en.wikipedia.org/wiki/5G (CC BY-SA 4.0 (Wikipédia))
- 5G NR — https://en.wikipedia.org/wiki/5G_NR (CC BY-SA 4.0 (Wikipédia))
- 5G network slicing — https://en.wikipedia.org/wiki/5G_network_slicing (CC BY-SA 4.0 (Wikipédia))
- A5/1 — https://en.wikipedia.org/wiki/A5/1 (CC BY-SA 4.0 (Wikipédia))
- A5/2 — https://en.wikipedia.org/wiki/A5/2 (CC BY-SA 4.0 (Wikipédia))
- Advanced Encryption Standard — https://en.wikipedia.org/wiki/Advanced_Encryption_Standard (CC BY-SA 4.0 (Wikipédia))
- Android Debug Bridge — https://en.wikipedia.org/wiki/Android_Debug_Bridge (CC BY-SA 4.0 (Wikipédia))
- Answer to reset — https://en.wikipedia.org/wiki/Answer_to_reset (CC BY-SA 4.0 (Wikipédia))
- COMP128 — https://en.wikipedia.org/wiki/COMP128 (CC BY-SA 4.0 (Wikipédia))
- Common Vulnerabilities and Exposures — https://en.wikipedia.org/wiki/Common_Vulnerabilities_and_Exposures (CC BY-SA 4.0 (Wikipédia))
- Common Vulnerability Scoring System — https://en.wikipedia.org/wiki/Common_Vulnerability_Scoring_System (CC BY-SA 4.0 (Wikipédia))
- Conformance testing — https://en.wikipedia.org/wiki/Conformance_testing (CC BY-SA 4.0 (Wikipédia))
- Diameter (protocol) — https://en.wikipedia.org/wiki/Diameter_(protocol) (CC BY-SA 4.0 (Wikipédia))
- EDGE (telecommunication) — https://en.wikipedia.org/wiki/EDGE_(telecommunication) (CC BY-SA 4.0 (Wikipédia))
- EMV — https://en.wikipedia.org/wiki/EMV (CC BY-SA 4.0 (Wikipédia))
- Fault injection — https://en.wikipedia.org/wiki/Fault_injection (CC BY-SA 4.0 (Wikipédia))
- Fuzzing — https://en.wikipedia.org/wiki/Fuzzing (CC BY-SA 4.0 (Wikipédia))
- GPRS — https://en.wikipedia.org/wiki/GPRS (CC BY-SA 4.0 (Wikipédia))
- GSM — https://en.wikipedia.org/wiki/GSM (CC BY-SA 4.0 (Wikipédia))
- IMSI-catcher — https://en.wikipedia.org/wiki/IMSI-catcher (CC BY-SA 4.0 (Wikipédia))
- ISO/IEC 7816 — https://en.wikipedia.org/wiki/ISO/IEC_7816 (CC BY-SA 4.0 (Wikipédia))
- Java Card — https://en.wikipedia.org/wiki/Java_Card (CC BY-SA 4.0 (Wikipédia))
- KASUMI — https://en.wikipedia.org/wiki/KASUMI (CC BY-SA 4.0 (Wikipédia))
- Key derivation function — https://en.wikipedia.org/wiki/Key_derivation_function (CC BY-SA 4.0 (Wikipédia))
- LTE (telecommunication) — https://en.wikipedia.org/wiki/LTE_(telecommunication) (CC BY-SA 4.0 (Wikipédia))
- Mobile security — https://en.wikipedia.org/wiki/Mobile_security (CC BY-SA 4.0 (Wikipédia))
- Network security — https://en.wikipedia.org/wiki/Network_security (CC BY-SA 4.0 (Wikipédia))
- Network switching subsystem — https://en.wikipedia.org/wiki/Network_switching_subsystem (CC BY-SA 4.0 (Wikipédia))
- Orthogonal frequency-division multiplexing — https://en.wikipedia.org/wiki/Orthogonal_frequency-division_multiplexing (CC BY-SA 4.0 (Wikipédia))
- Penetration test — https://en.wikipedia.org/wiki/Penetration_test (CC BY-SA 4.0 (Wikipédia))
- Pytest — https://en.wikipedia.org/wiki/Pytest (CC BY-SA 4.0 (Wikipédia))
- Replay attack — https://en.wikipedia.org/wiki/Replay_attack (CC BY-SA 4.0 (Wikipédia))
- SIM card — https://en.wikipedia.org/wiki/SIM_card (CC BY-SA 4.0 (Wikipédia))
- SIM swap attack — https://en.wikipedia.org/wiki/SIM_swap_attack (CC BY-SA 4.0 (Wikipédia))
- SNOW — https://en.wikipedia.org/wiki/SNOW (CC BY-SA 4.0 (Wikipédia))
- Side-channel attack — https://en.wikipedia.org/wiki/Side-channel_attack (CC BY-SA 4.0 (Wikipédia))
- Signalling System No. 7 — https://en.wikipedia.org/wiki/Signalling_System_No._7 (CC BY-SA 4.0 (Wikipédia))
- Simjacker — https://en.wikipedia.org/wiki/Simjacker (CC BY-SA 4.0 (Wikipédia))
- System Architecture Evolution — https://en.wikipedia.org/wiki/System_Architecture_Evolution (CC BY-SA 4.0 (Wikipédia))
- Test automation — https://en.wikipedia.org/wiki/Test_automation (CC BY-SA 4.0 (Wikipédia))
- Threat model — https://en.wikipedia.org/wiki/Threat_model (CC BY-SA 4.0 (Wikipédia))
- UMTS — https://en.wikipedia.org/wiki/UMTS (CC BY-SA 4.0 (Wikipédia))
- Universal integrated circuit card — https://en.wikipedia.org/wiki/Universal_integrated_circuit_card (CC BY-SA 4.0 (Wikipédia))
- Voice over LTE — https://en.wikipedia.org/wiki/Voice_over_LTE (CC BY-SA 4.0 (Wikipédia))
- Vulnerability disclosure — https://en.wikipedia.org/wiki/Vulnerability_disclosure (CC BY-SA 4.0 (Wikipédia))
- ATR — https://fr.wikipedia.org/wiki/ATR (CC BY-SA 4.0 (Wikipédia))
- Automatisation de test — https://fr.wikipedia.org/wiki/Automatisation_de_test (CC BY-SA 4.0 (Wikipédia))
- Carte à puce — https://fr.wikipedia.org/wiki/Carte_%C3%A0_puce (CC BY-SA 4.0 (Wikipédia))
- Carte SIM — https://fr.wikipedia.org/wiki/Carte_SIM (CC BY-SA 4.0 (Wikipédia))
- Common Vulnerability Scoring System — https://fr.wikipedia.org/wiki/Common_Vulnerability_Scoring_System (CC BY-SA 4.0 (Wikipédia))
- ESIM — https://fr.wikipedia.org/wiki/ESIM (CC BY-SA 4.0 (Wikipédia))
- Extensible Authentication Protocol — https://fr.wikipedia.org/wiki/Extensible_Authentication_Protocol (CC BY-SA 4.0 (Wikipédia))
- General Packet Radio Service — https://fr.wikipedia.org/wiki/General_Packet_Radio_Service (CC BY-SA 4.0 (Wikipédia))
- Global System for Mobile Communications — https://fr.wikipedia.org/wiki/Global_System_for_Mobile_Communications (CC BY-SA 4.0 (Wikipédia))
- Intégration continue — https://fr.wikipedia.org/wiki/Int%C3%A9gration_continue (CC BY-SA 4.0 (Wikipédia))
- International Mobile Subscriber Identity — https://fr.wikipedia.org/wiki/International_Mobile_Subscriber_Identity (CC BY-SA 4.0 (Wikipédia))
- Test (informatique) — https://fr.wikipedia.org/wiki/Test_(informatique) (CC BY-SA 4.0 (Wikipédia))
- Universal Mobile Telecommunications System — https://fr.wikipedia.org/wiki/Universal_Mobile_Telecommunications_System (CC BY-SA 4.0 (Wikipédia))
- RFC 4187 — https://www.rfc-editor.org/rfc/rfc4187.txt (voir la source (www.rfc-editor.org))
- RFC 5448 — https://www.rfc-editor.org/rfc/rfc5448.txt (voir la source (www.rfc-editor.org))

## Erreurs de récupération

- wikipedia en:Smart card : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Contact smart card : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:SIM Application Toolkit : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:International mobile subscriber identity : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Mobile country code : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:ESIM : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Over-the-air programming : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Base station subsystem : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Handover : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Home location register : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:SMS : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Time-division multiple access : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Mobility management entity : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Massive MIMO : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Open RAN : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia fr:Long Term Evolution : HTTP 429 (https://fr.wikipedia.org/w/api.php)
- wikipedia fr:5G : HTTP 429 (https://fr.wikipedia.org/w/api.php)
- wikipedia en:Message authentication code : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia fr:Advanced Encryption Standard : HTTP 429 (https://fr.wikipedia.org/w/api.php)
- wikipedia en:Extensible Authentication Protocol : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Challenge–response authentication : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Mutual authentication : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Intrusion detection system : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia fr:Sécurité des téléphones mobiles : HTTP 429 (https://fr.wikipedia.org/w/api.php)
- wikipedia fr:Système de signalisation 7 : HTTP 429 (https://fr.wikipedia.org/w/api.php)
- wikipedia en:Regression testing : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Continuous integration : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Hardware-in-the-loop simulation : HTTP 429 (https://en.wikipedia.org/w/api.php)
- wikipedia en:Software testing : HTTP 429 (https://en.wikipedia.org/w/api.php)

## Utilisation

Les fichiers `telecom_train.jsonl` et `telecom_eval.jsonl` sont au format {"messages": [...]}. Ils sont destinés au dossier `training/data_extra/telecom/` du dépôt.
