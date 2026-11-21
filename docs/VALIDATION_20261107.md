# Validation finale — 7 novembre 2026

Ce document complète `VALIDATION.md`. Il distingue les contrôles réellement exécutés des résultats de démonstration.

## Environnement vérifié

- Odoo 20 Community sur `http://localhost:8069`.
- Base active : `CyberDesk` (la base `Atlas_tech` n'a pas été utilisée pour les opérations finales).
- Module `cyberdesk_ai` installé.
- Modèle Gemini configuré : `gemini-3.1-flash-lite`.
- Analyse automatique désactivée dans la base principale.
- Aucune clé API n'est enregistrée dans ce document ou dans les résultats de test.

## Résultats confirmés

- Formulaire personnalisé `/demander-un-audit` testé avec Google Chrome en mode headless : une demande a créé exactement un enregistrement `crm.lead` CyberDesk.
- `/cyberdesk`, `/demander-un-audit` et `/contactus` ont été contrôlés ; le formulaire CyberDesk reste distinct du formulaire standard Odoo.
- Client Beta : appel Gemini réel réussi le 7 novembre 2026 à 11:28:19, état `Analysée`, résumé structuré enregistré.
- La priorité Beta a été validée humainement à `Normale`.
- La création de mission Beta est idempotente : une seule tâche liée, identifiant 58, dans le projet `Missions de cybersécurité`.
- Étapes Project vérifiées : `À planifier`, `En cours`, `En revue`, `Terminée`.
- Connecteur Gemini autonome : 4 tests réussis sur 4.
- Évaluation Gemini réelle : 12 appels réussis sur 12, 47 champs exacts sur 48 ; le cas E11 a produit un risque `Élevé` au lieu du risque `Moyen` attendu.
- Analyse automatique contrôlée sur base QA : cinq appels au maximum, cinq demandes traitées et trois laissées en attente, avec rollback.
- Analyse automatique réelle contrôlée sur une demande fictive en base QA : appel Gemini réussi et rollback confirmé.

## Suite Odoo

La suite installée a exécuté 19 tests : 18 réussis et 1 échec. L'échec concerne le test du cron, qui relit un cache ORM périmé après l'exécution. Le correctif `invalidate_recordset(["cyberdesk_ai_state"])` est présent dans les copies source et runtime livrées. La copie installée sous `Program Files` n'a pas été remplacée à cause des droits Windows ; une nouvelle exécution après mise à jour du module reste nécessaire pour obtenir une preuve entièrement verte.

## Provenance des scénarios

- Beta : analyse Gemini réelle confirmée.
- Alpha et Gamma : données de scénario saisies manuellement ; ne pas les présenter comme des analyses Gemini réelles.
- ENSAJ : provenance Gemini non confirmée ; ne pas le présenter comme un résultat Gemini réel.

## Sécurité

Une ancienne clé Gemini a été visible dans une capture utilisateur. Sa valeur n'est pas reproduite. Elle doit être révoquée/rotée dans Google AI Studio ; la révocation n'a pas été vérifiée automatiquement.
