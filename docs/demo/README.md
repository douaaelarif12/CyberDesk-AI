# Vidéo de démonstration CyberDesk AI

| Fichier | Contenu |
|---|---|
| `CyberDesk_AI_demo.mp4` | Vidéo LinkedIn : 1920×1080, H.264, 30 images/s, 71 s, 16,4 Mo, piste audio silencieuse |
| `CyberDesk_AI_miniature.png` | Miniature 1920×1080 (capture réelle des résultats Gemini) |
| `controle/` | Une image par plan, extraite de la vidéo finale pour relecture |

## Déroulé

| Plan | Temps | Contenu filmé |
|---|---|---|
| 1 | 0–4 s | Accroche « Et si une demande d’audit se qualifiait en quelques clics ? » |
| 2 | 4–10 s | Accueil `/cyberdesk` |
| 3 | 10–24 s | Formulaire `/demander-un-audit` rempli (Epsilon Démonstration) puis confirmation |
| 4 | 24–32 s | La demande dans « Demandes d’audit », état « À analyser » |
| 5 | 32–46 s | Clic « Analyser avec Gemini », résumé, risques, recommandations, informations à compléter |
| 6 | 46–54 s | Score 30/100, priorité « Normale », détail du calcul Python |
| 7 | 54–66 s | Priorité validée, mission créée, six sous-tâches |
| 8 | 66–71 s | CyberDesk AI – Douaa EL ARIF – github.com/douaaelarif12/CyberDesk-AI |

## Tournage

- Enregistré le 22 décembre 2026 sur l’instance locale (base `CyberDesk`), avec Playwright et Chrome en 1920×1080, puis monté avec FFmpeg.
- L’analyse Gemini est un appel réel (`gemini-3.5-flash-lite`, 14 h 55). L’attente de la réponse, environ 12 s, est coupée au montage.
- L’onglet « Sub-tasks » vient d’une seconde prise, filmée quelques minutes après la création de la mission. Cette prise est en lecture seule.
- Données fictives uniquement : Epsilon Démonstration, Nadia Exemple, `audit@epsilon.cyberdesk.example`.
- La connexion n’est pas filmée. Le pied de page du site, qui contient une adresse de contact, reste hors champ.
