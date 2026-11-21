# CyberDesk AI — Scénario de démonstration

Durée indicative : 10 à 15 minutes. Utiliser la base locale préparée et le compte administrateur existant. Les exemples livrés comprennent quatre clients fictifs, quatre demandes et deux missions, Alpha et Delta. Les trois demandes initiales portent l’étiquette « Démonstration CyberDesk » ; Delta provient du parcours réel du formulaire puis d’une qualification manuelle. Depuis le 6 novembre 2026, Beta possède une analyse Gemini réelle enregistrée.

## 1. Présenter le cabinet et le besoin

Montrer la société CyberDesk Consulting, puis expliquer : « Le cabinet reçoit des demandes d’audit. CyberDesk centralise les besoins, propose une priorité explicable et prépare les missions après validation humaine. »

Ouvrir l’accueil `/cyberdesk` sur l’adresse locale d’Odoo, puis le formulaire `/demander-un-audit`.

## 2. Montrer les quatre demandes de démonstration

Dans l’application CyberDesk AI, ouvrir « Demandes d’audit ». Les scores ci-dessous ont été vérifiés à la préparation et à la qualification le 5 novembre 2026 ; celui de Beta a également été constaté après l’analyse réelle du 6 novembre. Ils peuvent évoluer avec la proximité des échéances.

| Demande fictive | Données et provenance | Score vérifié | Point à expliquer |
|---|---|---:|---|
| Alpha — Test d’intrusion Web | Urgence élevée, risque signalé élevé, échéance à 7 jours | 95/100 | 30 + 40 + 25 ; priorité élevée validée humainement |
| Beta — Audit réseau | Scénario initial saisi manuellement, puis analyse Gemini réelle enregistrée le 6 novembre | 30/100 | Résumé et recommandations réels à montrer ; score produit par les règles Python |
| Gamma — Conformité à préciser | Urgence moyenne, risque inconnu, échéance à 14 jours | 30/100 | 15 + 0 + 15 ; référentiel et périmètre à clarifier |
| Delta — Audit réseau reçu par le site | Urgence moyenne, appréciation manuelle d’un risque modéré, échéance au 20 novembre 2026 | 55/100 | 15 + 25 + 15 ; priorité moyenne validée, mission « En cours » |

Ouvrir l’onglet « CyberDesk AI » et montrer le détail du calcul. La demande Gamma illustre la différence entre urgence déclarée et priorité calculée : les informations inconnues ne sont pas inventées pour produire des points.

Sur Beta, montrer l’état « Analysée », le résumé et les recommandations réellement reçus. Distinguer ces résultats des informations saisies manuellement dans les scénarios et des scores calculés en Python. Les missions Alpha et Delta illustrent la validation humaine ; elles n’ont pas été créées à partir d’un résultat IA fictif.

## 3. Envoyer une nouvelle demande depuis le site

Pour rejouer la réception sans confondre la demande Delta déjà qualifiée, renseigner le formulaire avec un exemple supplémentaire :

| Champ | Exemple |
|---|---|
| Entreprise | Epsilon Démonstration |
| Contact | Nadia Exemple |
| E-mail | audit@epsilon.cyberdesk.example |
| Prestation | Test d’intrusion d’une application Web |
| Besoin | Nous souhaitons tester notre portail de démonstration avant sa mise en production. Aucun incident n’a été signalé. |
| Urgence | À organiser prochainement |
| Échéance | Une date future choisie dans le formulaire |
| Périmètre | Portail Web en préproduction |
| Contraintes | Tests non destructifs, en soirée |

Cocher l’accord de traitement, envoyer, puis montrer la confirmation. Revenir dans le CRM et retrouver Epsilon. Vérifier les informations reçues, l’absence de responsable imposé par le visiteur et l’état « À analyser ».

Pour rejouer cette partie, changer le nom de l’entreprise de démonstration. La limitation par session peut imposer une attente de 30 secondes entre deux envois et autorise au maximum cinq demandes par heure.

## 4. Montrer la validation et la mission

Ouvrir Alpha, dont la priorité élevée a été validée manuellement pendant la préparation, puis Delta, dont le parcours complet formulaire → qualification → mission a été vérifié. Utiliser « Ouvrir la mission » pour retrouver chaque tâche dans le projet « Missions de cybersécurité ». La mission Delta est affectée à l’administrateur, placée « En cours » et prévue pour le 20 novembre 2026.

Montrer le client, la description, le responsable, l’échéance et le lien vers la demande d’origine. Présenter les colonnes « À planifier », « En cours », « Rapport à préparer » et « Terminée ».

Ouvrir l'onglet des sous-tâches et présenter les six étapes standard : cadrage du périmètre, authentification et contrôles d'accès, formulaire public, permissions CRM/Project, intégration Gemini et protection des secrets, puis synthèse et rapport final. Expliquer que chaque sous-tâche possède le même `project_id` que la mission et un `parent_id` pointant vers la tâche parente. Une nouvelle synchronisation complète uniquement les étapes manquantes et conserve les tâches créées manuellement.

Pour montrer les boutons de création en direct, utiliser la nouvelle demande Epsilon : relire le besoin, créer ou sélectionner sa fiche client, lier celle-ci à la demande et affecter un consultant. Compléter les données métier nécessaires, choisir une priorité dans « Priorité validée », cliquer sur « Valider la priorité », puis sur « Créer la mission ». Cette validation peut être entièrement manuelle. Une fois la tâche créée, le formulaire affiche « Ouvrir la mission ». L’absence de doublon a déjà été vérifiée par deux appels métier sur Delta, qui ont retourné la même tâche.

Si une information de la demande est modifiée après validation, montrer que celle-ci doit être réexaminée. La mission existante reste liée à la demande.

## 5. Présenter l’IA selon sa configuration réelle

### Résultat réel disponible dans cette base

Ouvrir Beta et expliquer : « Le 6 novembre, cette demande fictive a été analysée avec `gemini-3.1-flash-lite`. La réponse a été enregistrée en 2,78 secondes pour cet essai, avec un résumé et des recommandations. Le score de 30/100 vient ensuite des règles métier. »

Un essai antérieur avec `gemini-3.8-flash` avait reçu une erreur HTTP 503. Présenter cet épisode comme une indisponibilité observée, sans prétendre que toute erreur provient de la clé. Le modèle actuellement configuré a fonctionné sur Beta.

### Rejouer une analyse manuelle

Utiliser uniquement une demande fictive relue et tenir compte du fait qu’un nouvel appel utilise le compte Gemini configuré. Cliquer sur « Analyser avec Gemini », puis contrôler le résumé, les risques explicitement mentionnés, les informations manquantes et les recommandations préliminaires. Comparer le résultat au texte initial avant de valider la priorité. Le résultat enregistré de Beta peut être montré sans relancer l’appel.

En cas d’erreur de quota, de modèle ou de connexion, montrer le message réel et conserver la demande. L’analyse automatique reste désactivée sur la base principale. Son comportement a été testé sur une base QA avec Gemini simulé : elle est volontaire, bornée à cinq demandes et ne justifie pas son activation pendant la soutenance. L’évaluation réelle séparée sur les 12 cas a obtenu 47 champs exacts sur 48 ; ce résultat ponctuel ne remplace pas la validation humaine.

## 7. Questions probables pendant la soutenance

**Pourquoi utiliser un ERP/CRM ?** Une même demande relie le client, la qualification commerciale, la priorité, la mission et son suivi sans ressaisir les informations dans plusieurs outils.

**Quelle est la contribution développée ?** Le module ajoute le site, le formulaire contrôlé, les champs CRM, le connecteur Gemini, le score Python, les rôles, la validation humaine, la liaison Project, les sous-tâches et les tests. CRM et Project restent des applications standard d'Odoo étendues par le module.

**Pourquoi séparer Gemini, Python et le responsable ?** Gemini structure un texte probabiliste, Python applique un barème reproductible, et le responsable vérifie les informations puis prend la décision métier.

**Que se passe-t-il si Gemini est indisponible ?** La demande reste enregistrée, l'état passe en erreur avec un message visible et la qualification peut continuer manuellement. Une erreur HTTP 503 n'est jamais présentée comme une réussite.

**Comment évitez-vous les doublons ?** La relation demande-mission est protégée par une contrainte d'unicité et l'action réouvre la mission existante. La synchronisation des six sous-tâches ne crée que celles qui manquent.

Sur une autre instance dépourvue de clé, la qualification manuelle reste possible et le bouton d’analyse affiche une erreur de configuration sans envoyer les données.

## 6. Captures utiles au rapport

Conserver une capture du formulaire, de la liste des demandes et scores, du détail d’une demande, de la validation humaine et de la mission Project. Beta permet désormais d’ajouter une capture de résultat Gemini réel. Masquer les identifiants personnels et tout secret avant de partager les images.

Pour la soutenance, distinguer clairement les éléments configurés manuellement dans Odoo, les règles métier développées en Python et les informations produites par Gemini après configuration.
