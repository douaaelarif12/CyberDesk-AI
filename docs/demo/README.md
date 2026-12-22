# Vidéo de démonstration CyberDesk AI

| Fichier | Contenu |
|---|---|
| `CyberDesk_AI_demo.mp4` | Vidéo LinkedIn : 1920×1080, H.264, 30 images/s, 83 s, 19,8 Mo, piste audio silencieuse |
| `CyberDesk_AI_miniature.png` | Miniature 1920×1080, à partir d’une capture réelle des résultats Gemini |
| `controle/` | Une image par étape, extraite de la vidéo finale pour relecture |
| `CyberDesk_AI_demo_narree.mp4` | Version commentée : écran entier sans zoom ni texte, voix française à la première personne, 1920×1080, H.264, 30 images/s, 2 min 09, 9,4 Mo |
| `controle_narree/` | Une image par passage de la version commentée |

## Version commentée

Même histoire, racontée par Douaa EL ARIF en voix off (voix de synthèse française « Microsoft Julie », générée en local par Windows). Elle va plus loin que la version courte : Douaa s’assigne la mission, la passe en cours, coche les six sous-tâches, la passe en revue puis « Terminée », et génère le rapport de mission PDF avec le bouton « Rapport CyberDesk ». Elle se termine sur la page d’accueil `/cyberdesk`.

| Temps | Voix off |
|---|---|
| 0–24 s | Présentation, puis Salma remplit le formulaire |
| 24–30 s | Envoi et confirmation |
| 30–41 s | La demande arrive dans la liste et s’ouvre |
| 41–57 s | Analyse Gemini : résumé, risques, recommandations, informations manquantes |
| 57–72 s | Score Python 45/100, priorité moyenne |
| 72–81 s | Validation humaine, tracée dans l’historique |
| 81–89 s | Création de la mission et des six sous-tâches |
| 89–104 s | Assignation, mise en cours, sous-tâches cochées |
| 104–109 s | En revue, puis Terminée |
| 109–119 s | Rapport de mission PDF |
| 119–129 s | Conclusion sur la page d’accueil |

## L’histoire

Salma Bennani est la responsable informatique de la Clinique Horizon. Elle demande un test d’intrusion de son futur portail patients. Douaa EL ARIF, responsable CyberDesk, relit l’analyse, valide la priorité et crée la mission. Hormis Douaa EL ARIF, les personnes et les sociétés sont fictives.

| Étape | Temps | Contenu filmé |
|---|---|---|
| Accroche | 0–4 s | « Et si une demande d’audit se qualifiait en quelques clics ? » |
| 1/6 Le client fait sa demande | 4–21 s | Formulaire `/demander-un-audit` rempli par Salma, puis confirmation |
| 2/6 La demande arrive dans Odoo | 21–32 s | Liste « Demandes d’audit », recherche, puis fiche Clinique Horizon |
| 3/6 Gemini prépare l’analyse | 32–47 s | Clic « Analyser avec Gemini », puis résumé, risques, recommandations et informations à compléter |
| 4/6 Python calcule la priorité | 47–56 s | Score 45/100, priorité « Moyenne », détail du calcul (30 + 0 + 15) |
| 5/6 Douaa EL ARIF valide | 56–66 s | Choix de la priorité, validation, trace dans l’historique |
| 6/6 La mission est créée | 66–78 s | Mission liée à la demande et six sous-tâches |
| Fin | 78–83 s | CyberDesk AI – Douaa EL ARIF – github.com/douaaelarif12/CyberDesk-AI |

## Tournage

- Enregistré le 22 décembre 2026 sur l’instance locale (base `CyberDesk`), avec Playwright et Chrome en 1920×1080, puis monté avec FFmpeg.
- L’analyse Gemini est un appel réel (`gemini-3.5-flash-lite`, 15 h 26). Un premier essai, quelques minutes plus tôt, avait reçu une erreur HTTP 503 ; il n’apparaît pas dans le montage.
- Préparation des données : le nom affiché du compte administrateur est devenu « Douaa EL ARIF », et neuf demandes de test ont reçu des noms fictifs (Groupe Orvane, Transports Nordiva, etc.). Une sauvegarde de la base a été faite juste avant.
- La connexion n’est pas filmée. Le pied de page du site, qui contient une adresse de contact, reste hors champ.
