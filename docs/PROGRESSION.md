# Progression CyberDesk AI

> **Mise à jour finale du 8 novembre 2026 :** la suite Odoo complète est verte (**23 tests, 0 échec, 0 erreur**) sur la base QA séparée. L'évaluation réelle Gemini des 12 cas est terminée : 12 réponses valides et 47 champs exacts sur 48. Le parcours portfolio NexaShield comprend le formulaire Web, le CRM, l'analyse structurée, le score Python, la validation humaine, la mission Project et six sous-tâches. Beta demeure le seul scénario historique dont l'appel Gemini réel est explicitement confirmé.

État actualisé le **6 novembre 2026** sur la base locale `CyberDesk`, avec Odoo 20. Les dix chapitres reprennent le parcours du projet : préparation manuelle, développement, puis validation. Les données de démonstration sont fictives. La suite complète de 18 tests date du 5 novembre ; un premier appel Gemini réel a réussi le 6 novembre.

| Chapitre | Travail réalisé | État et suite |
|---|---|---|
| 1. Cabinet | Société CyberDesk Consulting à Casablanca, préférences et rôles | Préparé dans Odoo ; compte administrateur existant conservé |
| 2. Clients | Quatre entreprises fictives Alpha, Beta, Gamma et Delta | Trois fiches initiales et fiche Delta créée pendant la qualification |
| 3. CRM | Équipe dédiée, quatre étapes commerciales et quatre demandes de démonstration | Trois demandes initiales puis Delta reçue par le formulaire ; filtrage des étapes couvert par les tests |
| 4. Missions | Projet « Missions de cybersécurité », quatre colonnes et deux missions de démonstration | Alpha créée pendant la préparation ; Delta créée puis placée « En cours » |
| 5. Site Web | Accueil, formulaire et confirmation | Vérifiés ; un envoi Delta réel depuis le navigateur a abouti à la confirmation |
| 6. Parcours manuel | Formulaire → CRM → qualification → validation → mission | Vérifié avec Delta : contact lié, risque apprécié manuellement, priorité moyenne validée et mission affectée |
| 7. Module Python | Module `cyberdesk_ai` installé et applications CRM, Project et Website disponibles | Installation effectuée ; suite automatisée exécutée avec succès |
| 8. Gemini | Clé renseignée dans Odoo et modèle configuré `gemini-3.1-flash-lite` | **Analyse réelle de Beta réussie le 6 novembre en 2,78 s**, enregistrée avec résumé, recommandations et état « Analysée » ; qualité sur les 12 cas encore à évaluer |
| 9. Priorité et missions | Score expliqué, validation du responsable et création liée sans doublon | Delta : 55/100 ; deux appels de création retrouvent la même mission, avec une seule tâche liée |
| 10. Automatisation et validation | Cron local actif, protections du formulaire, des rôles et des liens CRM–mission, tests et documentation | **18 tests Odoo réussis le 5 novembre** ; **4 tests unitaires du connecteur réussis le 6 novembre**, séparément ; un essai réel réussi ; analyse automatique désactivée et encore à tester |

Le détail des contrôles exécutés et leurs limites figure dans [VALIDATION.md](VALIDATION.md). Les douze textes d’évaluation Gemini et leurs étiquettes proposées sont dans [JEU_EVALUATION.md](JEU_EVALUATION.md).

## État concret de la base

- Les données de démonstration comprennent **quatre clients, quatre demandes et deux missions**, Alpha et Delta. Ces nombres décrivent uniquement les exemples CyberDesk.
- Delta a été envoyée par le formulaire depuis le navigateur, puis qualifiée : contact client lié, risque modéré renseigné manuellement, score de 55/100 et priorité moyenne validée.
- La mission Delta est affectée à l’administrateur, placée « En cours » et assortie d’une échéance au 20 novembre 2026. Deux appels de création ont retourné la même mission et une seule tâche est liée à la demande.
- Beta a désormais l’état « Analysée » après un appel réel à `gemini-3.1-flash-lite` : catégorie réseau, résumé de 92 caractères, recommandations de 208 caractères et score de 30/100. Le résultat a été enregistré dans la base.
- Les autres démonstrations de qualification et de mission restent fondées sur des décisions humaines ; aucun résultat IA fictif n’a été ajouté pour les compléter.
- Le cron actualise localement les scores. `cyberdesk_ai.auto_analysis` reste faux : aucune analyse externe automatique n’est activée.
- Le service principal utilise `db_name = CyberDesk`. Son `data_dir` pointe vers le dossier local `.odoo-data`, dans la section `[options]` de la configuration Odoo.

## Préparation de la base

Après installation de `cyberdesk_ai`, ouvrir un shell Odoo sur la base de développement et exécuter :

```python
exec(compile(open(r"C:\Users\pc dell\Documents\ChatGPT\odoo\scripts\bootstrap_cyberdesk.py", encoding="utf-8").read(), "bootstrap_cyberdesk.py", "exec"))
env.cr.commit()
```

En cas d’erreur, ne pas valider la transaction : `env.cr.rollback()`. Le script ne crée aucun utilisateur supplémentaire et ne change ni le login ni le mot de passe administrateur. Il ne configure pas de messagerie et n’appelle jamais Gemini. Les données créées ont des identifiants externes `cyberdesk_setup.*` : une nouvelle exécution réutilise les objets et conserve l’avancement des demandes. Elle remet à jour la société et l’accueil du site ; les autres sites et menus existants sont conservés.

## Parcours à montrer

1. Ouvrir les demandes portant l’étiquette « Démonstration CyberDesk ».
2. Distinguer les informations initiales saisies manuellement, les résultats réellement reçus sur Beta et le score calculé par les règles métier Python.
3. Ouvrir Beta pour montrer son analyse réelle enregistrée, puis Gamma pour illustrer une demande volontairement incomplète. Un essai réel réussi ne constitue pas une évaluation générale de la qualité de l’IA.
4. Ouvrir Alpha : sa priorité élevée a été validée manuellement par l’administrateur, puis la mission a été créée avec le bouton métier. Cette opération ne constitue pas une analyse IA.
5. Utiliser « Ouvrir la mission » pour retrouver le client, le besoin, le responsable et l’échéance. L’absence de doublon a été vérifiée par les tests et les deux appels métier sur Delta.
6. Ouvrir Delta pour voir le parcours formulaire → mission déjà vérifié ; pour rejouer un envoi, utiliser un nouveau nom de démonstration, relire le contenu avant une analyse, puis lier sa fiche client et affecter un consultant avant de créer sa mission.

## Pour terminer la validation IA

La clé et un modèle fonctionnel sont configurés. Il reste à faire valider les étiquettes proposées par l’encadrant, exécuter les 12 cas d’évaluation, mesurer les résultats et contrôler la qualité des résumés, risques et recommandations. Le traitement automatique doit faire l’objet d’un essai contrôlé distinct ; il reste désactivé. La clé n’est pas incluse dans les fichiers du projet.
