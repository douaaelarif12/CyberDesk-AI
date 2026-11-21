# CyberDesk AI — Contrôles exécutés

## Validation finale du 8 novembre 2026

La suite complète a été relancée après les dernières corrections sur la base QA séparée `CyberDesk_QA_20261107_180821`, avec Odoo `20.0.20260930` et le serveur de test `127.0.0.1:8073`. Résultat final : **23 tests exécutés, 0 échec et 0 erreur**, code de sortie 0. Le journal conservé est `work/cyberdesk-tests-20261108-clean.log` et sa ligne finale de résultat indique `0 failed, 0 error(s)`.

Cette exécution couvre les tests métier, les droits, le connecteur Gemini simulé, le cron borné à cinq demandes et les routes Web. Les appels réseau Gemini restent simulés dans la suite automatisée. La base active `CyberDesk` n'a pas été utilisée pour les tests.

L'évaluation réelle séparée de `gemini-3.1-flash-lite` sur les **12 cas** du jeu d'évaluation a produit **12 réponses valides** et **47 champs exacts sur 48 (97,9 %)**. Onze cas ont les quatre champs attendus exacts ; sur E11, le niveau de risque attendu `medium` a été classé `high`. Ces mesures concernent ce jeu et cette exécution, pas une garantie générale de qualité.

Un essai réel confirmé existe sur **Beta**. Alpha et les autres démonstrations manuelles ne doivent pas être présentées comme analysées réellement par Gemini. La clé est configurée côté serveur et sa valeur n'est jamais reproduite dans les sources ou la documentation.

## Résultat automatisé

Le **5 novembre 2026**, la suite complète du module a terminé avec **18 tests réussis, 0 échec et 0 erreur**, dans la base QA séparée `CyberDesk_QA_20261105_191040`. Elle comprend treize tests métier et cinq tests Web.

| Élément | Valeur vérifiée |
|---|---|
| Version locale | Odoo 20.0.20261007 |
| Module | `cyberdesk_ai` |
| Base testée | `CyberDesk_QA_20261105_191040` |
| Adresse du serveur de test | `127.0.0.1:8071` |
| Journal conservé | `.odoo-repair/cyberdesk-tests-release.log` |
| Résumé final | Ligne 131 : `0 failed, 0 error(s) of 18 tests` |
| Horodatage final du journal | `2026-11-05 23:24:44,645`, tel qu’enregistré |
| Fin du processus | Code de sortie 0 |

Les appels Gemini sont simulés pendant ces 18 tests du 5 novembre. Ces résultats précèdent l’essai réel du 6 novembre et ne constituent pas une mesure de la qualité d’un modèle réel.

## Tests unitaires du connecteur du 6 novembre

Après les ajustements de diagnostic des erreurs Gemini et la centralisation du modèle par défaut, **4 tests unitaires autonomes ont réussi**. Ils utilisent des réponses simulées et ne font aucun appel réseau ni accès à Odoo ou à sa base.

- Erreurs HTTP, notamment 408 et 5xx : message explicite et absence de nouvelle tentative automatique.
- Catégories d’erreurs réseau, notamment DNS, TLS et délais : messages distincts sans exposition de la clé.
- Coupure pendant la lecture : erreur maîtrisée et absence de nouvelle tentative automatique.
- Réponse valide : maintien de la clé dans l’en-tête et de la demande de sortie JSON structurée.

Commande PowerShell de ces tests autonomes :

```powershell
& 'C:\Program Files\Odoo 20.0.20261007\python\python.exe' `
  'C:\Users\pc dell\Documents\ChatGPT\odoo\custom_addons\cyberdesk_ai\tests\test_gemini_connector.py' -v
```

Ces 4 tests sont distincts de la suite d’intégration Odoo de 18 tests du 5 novembre. Cette dernière n’a pas été relancée après les ajustements du connecteur du 6 novembre ; les schémas de données et les routes n’ont pas été modifiés par ces ajustements.

## Périmètre de la suite Odoo du 5 novembre

Les treize tests métier vérifient :

- Les points et seuils de priorité, notamment les limites d’échéance.
- Les colonnes CRM correspondant à l’équipe CyberDesk.
- L’absence d’envoi à Gemini sans clé et les erreurs de réponse.
- L’extraction simulée et la conservation des données explicitement fournies par le client.
- La validation du JSON et le maintien d’un risque inconnu si aucun risque n’est décrit.
- Les droits du consultant, la validation humaine, la création idempotente de mission et la protection des résultats.
- L’échappement du texte non fiable dans la description de mission.
- Le refus de falsifier ou d’effacer les liens entre demande et mission par un appel RPC direct, même avec le rôle responsable.
- La remise à vide des liens après suppression d’une mission ou de sa demande, ainsi que la recréation d’une mission supprimée par l’action métier.
- Le retrait de la validation après modification du besoin, du risque ou de la priorité manuelle.
- L’absence d’appel externe du cron sans activation explicite et clé.

Les cinq tests Web vérifient :

- Une soumission publique valide et le rejet des champs privilégiés injectés.
- Les choix de catégorie et d’urgence autorisés.
- La protection CSRF.
- Le champ anti-robot et les limites d’envoi.
- La date, les longueurs, l’e-mail et l’accord de traitement.

## Commande de relance des tests Odoo

Cette commande relance les tests sur **la base QA déjà créée**, avec le service de test sur le port 8071. Elle écrit un nouveau journal pour conserver intact le résultat final précédent. L’exécuter depuis PowerShell, en s’assurant que ce port est libre et que la base QA existe.

```powershell
& 'C:\Program Files\Odoo 20.0.20261007\python\python.exe' `
  'C:\Program Files\Odoo 20.0.20261007\server\odoo-bin' `
  -c 'C:\Program Files\Odoo 20.0.20261007\server\odoo.conf' `
  -d 'CyberDesk_QA_20261105_191040' `
  -u cyberdesk_ai `
  --test-enable --test-tags '/cyberdesk_ai' --stop-after-init `
  --http-interface=127.0.0.1 --http-port=8071 `
  --db-filter='^CyberDesk_QA_20261105_191040$' `
  --workers=0 --max-cron-threads=0 `
  --logfile='C:\Users\pc dell\Documents\ChatGPT\odoo\.odoo-repair\cyberdesk-tests-replay.log'
```

Les paramètres de connexion à PostgreSQL sont lus dans la configuration locale et ne sont pas reproduits dans ce document. La base principale `CyberDesk` reste distincte de cette cible de test. Le répertoire de données local `.odoo-data` est configuré dans `[options]`.

## Contrôles dans la base principale

Le module est installé dans `CyberDesk` avec CRM, Project et Website. Les données de démonstration comprennent **quatre clients fictifs, quatre demandes et deux missions** : les trois scénarios initiaux et la mission Alpha, puis Delta reçue depuis le navigateur et qualifiée manuellement. Ces nombres concernent uniquement les exemples CyberDesk.

| Vérification Delta | Résultat constaté |
|---|---|
| Réception publique | Envoi depuis le navigateur ; confirmation `/demande-audit-envoyee` ; demande CRM créée |
| Qualification | Fiche client liée ; risque modéré renseigné manuellement |
| Priorité | Score 55/100 ; priorité moyenne validée par le responsable |
| Mission | Mission liée, affectée à l’administrateur et placée « En cours » |
| Échéance | 20 novembre 2026 |
| Création répétée | Deux appels retournent le même identifiant de mission ; une seule tâche est liée à Delta |
| Analyse IA | État « À analyser » ; résumé IA vide ; aucun appel Gemini réel |

Les modifications de qualification et la mission Delta ont été validées dans la transaction de la base. Dans l’interface, le bouton « Ouvrir la mission » remplace la création lorsqu’une tâche est déjà liée.

L’analyse automatique Gemini est désactivée. Le cron est actif pour l’actualisation locale des priorités. Le parcours Delta décrit ici a été validé manuellement, indépendamment de l’essai Gemini sur Beta.

## Essai Gemini réel du 6 novembre 2026

Une clé a été renseignée dans les paramètres Odoo. Un premier essai de génération avec `gemini-3.8-flash` a renvoyé **HTTP 503 — UNAVAILABLE** après 31,62 s. La lecture des métadonnées du modèle avait répondu HTTP 200 en 0,48 s ; l’indisponibilité de la génération ne suffit donc pas à conclure à une clé refusée. La cause exacte de cette indisponibilité n’a pas été établie.

Le modèle a ensuite été configuré sur `gemini-3.1-flash-lite`, avec un essai réel réussi sur la demande fictive Beta :

| Mesure | Résultat constaté |
|---|---|
| Demande | Beta — audit réseau, demande n° 2 |
| Modèle utilisé | `gemini-3.1-flash-lite` |
| Durée de cet appel | 2,78 s |
| État enregistré | « Analysée » (`done`) |
| Catégorie | Réseau (`network`) |
| Résumé | 92 caractères |
| Recommandations | 208 caractères |
| Score après traitement | 30/100, calculé par les règles Python |
| Enregistrement | Résultat validé dans la transaction de la base principale |
| Analyse automatique | Toujours désactivée |

Ce contrôle prouve qu’un appel réel et l’enregistrement d’une réponse structurée ont fonctionné sur un exemple. La durée observée concerne uniquement cet appel. Ce contrôle ne démontre ni une disponibilité permanente, ni la qualité sur les 12 cas du jeu d’évaluation. Les valeurs de clé, empreintes de clé et identifiants du projet Google ne sont pas reproduits.

## Limites et vérifications à maintenir

L'évaluation des douze cas décrits dans [JEU_EVALUATION.md](JEU_EVALUATION.md) a été exécutée : 12 réponses JSON ont été exploitables et 47 champs sur 48 ont correspondu aux étiquettes attendues. L'écart E11 et le caractère limité du jeu imposent de conserver la validation humaine ; ce résultat n'est pas une garantie générale de qualité.

Les quatre tests autonomes vérifient les diagnostics d'erreur sur des situations simulées ; ils ne garantissent pas la disponibilité du service. Le succès réel de Beta et l'erreur 503 observée restent des contrôles ponctuels. L'analyse automatique et sa limite de cinq demandes ont été vérifiées sur une base QA avec Gemini simulé. Elle demeure désactivée par défaut et ne doit être activée sur une instance réelle qu'après revue des données, du coût, des quotas et des règles de confidentialité.

Les validations futures doivent continuer à utiliser une base QA jetable, conserver les erreurs Odoo core de teardown dans les journaux et distinguer ces erreurs d'environnement des assertions du module. Toute nouvelle capture ou documentation doit être vérifiée pour éviter l'exposition d'une clé API.
