# CyberDesk AI pour Odoo 20

Module local de gestion des demandes de prestations de cybersécurité. Le projet étend le CRM et Project et ajoute un formulaire Web, une analyse Gemini structurée, un score de priorité explicable, un tableau de bord, un registre sécurisé de preuves et un rapport de mission QWeb.

## Aperçu de l’interface

### Accueil CyberDesk AI

![Accueil CyberDesk AI sur ordinateur](docs/screenshots/cyberdesk-home-desktop.png)

### Formulaire de demande d’audit

![Formulaire CyberDesk AI sur ordinateur](docs/screenshots/cyberdesk-form-desktop.png)

<details>
<summary>Voir les captures mobiles</summary>

![Accueil CyberDesk AI sur mobile](docs/screenshots/cyberdesk-home-mobile.png)

![Formulaire CyberDesk AI sur mobile](docs/screenshots/cyberdesk-form-mobile.png)

</details>

## Accès local

- Cabinet : http://localhost:8069/cyberdesk
- Formulaire : http://localhost:8069/demander-un-audit
- Gestion : http://localhost:8069/odoo?db=CyberDesk
- Base de développement : `CyberDesk`
- Application : **CyberDesk AI** dans le lanceur Odoo.

Les identifiants restent ceux du compte administrateur local. Aucun mot de passe ni clé API n'est conservé dans le code.

## Parcours de démonstration

1. Ouvrir le formulaire et envoyer une demande fictive.
2. Ouvrir **CyberDesk AI → Tableau de bord**, puis la liste **Demandes d'audit**. La demande est enregistrée même si Gemini n'est pas configuré.
3. Vérifier le besoin, le périmètre, les contraintes et l'échéance.
4. Cliquer sur **Analyser avec Gemini** après configuration d'une clé dans **CyberDesk AI → Paramètres**.
5. Vérifier le résumé, les risques signalés, les informations manquantes et le détail du score.
6. Le responsable choisit la priorité puis clique sur **Valider la priorité**.
7. Associer un client et un responsable, puis cliquer sur **Créer la mission**. Une fois créée, utiliser **Ouvrir la mission** ; la protection contre les doublons est également vérifiée côté serveur.
8. Dans la mission, ajouter seulement des preuves de test autorisées (PDF, PNG, JPEG, TXT ou LOG, 5 Mio maximum). L'auteur, la date, la taille, le type MIME et l'empreinte SHA-256 sont calculés côté serveur.
9. Utiliser **Rapport CyberDesk** pour générer le rapport PDF QWeb avec le cadrage, le plan de travail et le registre des preuves.
10. Dans Project, déplacer la tâche de **À planifier** à **En cours**, puis **Rapport à préparer** et **Terminée**.

Sans clé Gemini, la qualification et la validation manuelles restent possibles. Aucun résultat IA n'est simulé dans les données de démonstration.

## Priorité

Le score est calculé par Python : urgence 0/15/30 points, risques signalés 0/15/25/40 points, échéance 0/15/25/30 points. Une échéance dans deux jours ou dépassée ajoute 30 points ; dans sept jours 25 ; dans trente jours 15. Le total est borné à 100. La priorité est normale sous 40, moyenne de 40 à 69, élevée à partir de 70. Les inconnues déclenchent un signalement de qualification : un faible score provisoire ne signifie pas que le risque réel est faible.

Dans la liste des demandes d'audit, la couleur du score est orange de 60 à 79 et rouge de 80 à 100. Ces seuils visuels sont distincts des catégories de priorité ci-dessus.

## Gemini et données

La clé se renseigne dans les paramètres administrateur et reste côté serveur. Le modèle est configurable. Le code utilise un seul appel REST borné, une sortie JSON contrôlée et des erreurs lisibles pour les quotas, délais et réponses invalides. Aucun entraînement de modèle n'est nécessaire.

Le **2 décembre 2026**, l'installation locale utilise `gemini-3.5-flash-lite`, après des réponses HTTP 503 du modèle précédent. Une analyse réelle de NexaShield a réussi et les demandes actives en erreur ont été retraitées. La clé est restée inchangée. Le modèle et la clé restent des paramètres locaux à configurer sur chaque installation ; ils ne sont pas importés depuis ce dépôt. Les validations antérieures sont détaillées dans la section Validation.

Les coordonnées structurées du client ne sont pas envoyées à Gemini. Le texte libre peut toutefois contenir des informations sensibles : vérifier le contenu et les règles du cabinet avant d'activer l'analyse. Le masquage automatique d'e-mails et de téléphones est une aide et ne garantit pas une anonymisation complète.

L'analyse automatique est désactivée par défaut et reste désactivée sur cette installation. Elle peut être activée dans les paramètres après un essai contrôlé du traitement planifié ; celui-ci analyse au maximum cinq demandes par passage de cinq minutes. La priorité et la création de mission restent sous contrôle humain. Les appels réels utilisent le compte Gemini du propriétaire de la clé.

## Structure

- `custom_addons/cyberdesk_ai/` : module Odoo installable.
- `scripts/bootstrap_cyberdesk.py` : préparation idempotente du cabinet, des étapes et des données fictives via un shell Odoo.
- `docs/PROGRESSION.md` : état des chapitres et points restant à terminer.
- `docs/CONCEPTION_ET_ARCHITECTURE.md` : acteurs, besoins, modèle conceptuel, séquences, règles métier et frontières de sécurité.
- `docs/GUIDE_DEPANNAGE.md` : diagnostic du démarrage, du formulaire, de Gemini, des missions et des tests.
- `.odoo-repair/` : sauvegardes et journaux locaux, exclus de Git.
- `.odoo-data/` : données Odoo et pièces jointes locales, exclues de Git.

Les exemples préparés sont identifiés par **Démonstration CyberDesk** et par les références externes `cyberdesk_setup.*`. Une demande saisie ensuite par le formulaire ne reçoit pas automatiquement ces marqueurs. Ces exemples sont distincts d'une évaluation réelle du modèle.

Une mission reprend les informations au moment de sa création. Si le besoin change ensuite, le responsable doit mettre à jour la mission existante : le bouton évite les doublons et ne remplace pas automatiquement son contenu. Il crée ou complète six sous-tâches standard sans supprimer, renommer ou écraser les tâches ajoutées manuellement.

Les sous-tâches reçoivent automatiquement une description du travail à réaliser avec le nom de la mission et du client. Les descriptions vides peuvent être complétées sans remplacer les consignes déjà saisies. Cette génération utilise des modèles de texte locaux et ne nécessite pas Gemini.

Les preuves sont stockées dans le modèle `cyberdesk.evidence`, rattachées uniquement à une mission issue du CRM. Un consultant peut gérer les preuves des missions auxquelles il est affecté ; la suppression reste réservée au responsable. Le rapport n'embarque pas le contenu binaire : il référence le titre, le fichier, l'auteur et l'empreinte de chaque preuve.

## Installation sur une autre instance

Utiliser une instance **Odoo 20** et PostgreSQL. Ajouter le dossier `custom_addons` à `addons_path`, redémarrer Odoo, mettre à jour la liste des modules et installer **CyberDesk AI**. Ses dépendances CRM, Project, Website CRM et Contacts sont installées par Odoo. Le module OCA évoqué initialement n'est pas requis.

Depuis la racine du projet, le script de préparation s'exécute dans `odoo-bin shell -c CONFIG -d BASE --no-http` avec :

```python
exec(compile(open("scripts/bootstrap_cyberdesk.py", encoding="utf-8").read(), "bootstrap_cyberdesk.py", "exec"))
env.cr.commit()
```

Adapter la société n° 1 et les informations d'exemple avant d'utiliser ce script sur une autre base. Toujours sauvegarder la base et le filestore avant une mise à jour.

## Validation

La validation finale du **8 novembre 2026** confirme le formulaire Web, le CRM, le score Python, la validation humaine, la création idempotente des missions et la liaison Project. Beta est le seul scénario de démonstration dont l'appel Gemini réel est confirmé ; Alpha et Gamma restent des données saisies manuellement.

Le connecteur autonome compte **4 tests réussis sur 4**. L'évaluation réelle sur douze cas a produit **12 appels réussis** et **47 champs conformes sur 48 (97,9 %)**. La suite Odoo installée a été relancée sur la base QA `CyberDesk_QA_20261107_180821` : **23 tests, 0 échec et 0 erreur**. Le test du cron est isolé des données historiques de la base QA et confirme une limite de cinq analyses par passage.

Voir [la validation initiale](docs/VALIDATION.md), [la validation finale](docs/VALIDATION_20261107.md), [le scénario de démonstration](docs/SCENARIO_DEMONSTRATION.md), [la conception](docs/CONCEPTION_ET_ARCHITECTURE.md) et [le guide de dépannage](docs/GUIDE_DEPANNAGE.md).

## Sources techniques

- Architecture Odoo : https://www.odoo.com/documentation/19.0/developer.html
- Référence Gemini : https://ai.google.dev/gemini-api/docs/structured-output
- Modèles Gemini : https://ai.google.dev/gemini-api/docs/models

La compatibilité du module a été travaillée sur le code local Odoo 20.0.20261007. La documentation en ligne peut décrire une autre version ; une migration doit être validée avant de changer de version majeure.
