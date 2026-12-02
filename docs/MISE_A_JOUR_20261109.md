# Mise à jour locale CyberDesk — réalisée le 9 novembre 2026

**Statut : déploiement réussi et contrôlé sur la base locale `CyberDesk`, version `20.0.1.1.1`.** Le bootstrap complet n’a pas été exécuté et aucune base de l’archive reçue n’a remplacé les données locales.

## Résultats constatés

- **QA : 23 tests Odoo, 0 échec et 0 erreur**, sur `CyberDesk_Upgrade_QA_20261109_153956`. Le journal privé `qa-tests-clean.log`, ligne 144, confirme le résultat du 9 novembre. Les **4 tests autonomes du connecteur** ont également réussi, séparément.
- **Déploiement principal :** mise à jour du module avec code de sortie 0 ; service Odoo redémarré et en fonctionnement. Les 23 fichiers du module actif correspondent aux fichiers validés du stage.
- **Préservation :** les champs contrôlés de 6 demandes CyberDesk et 3 missions liées, identifiants et liaisons inclus, sont inchangés. Les comparaisons des identifiants de connexion et des paramètres Gemini sont conformes ; aucune valeur de clé ni empreinte n’est reproduite ici.
- **Étape Project :** l’étape n° 20 a été renommée de « Rapport à préparer » en « En revue », en conservant son identifiant. Aucune tâche n’a été déplacée pour ce renommage.
- **HTTP :** `/`, `/cyberdesk`, `/demander-un-audit` et `/web/login?db=CyberDesk` répondent 200 ; les champs de connexion sont présents. Ce contrôle HTTP ne constitue pas une inspection visuelle dans un navigateur.
- Une sauvegarde complète privée a été réalisée avant la mise à jour. Les preuves restent dans `.odoo-repair/upgrade_20261109/` : `deployment-result.json`, `verification-result.json`, `deployment-console.log` et `qa-tests-clean.log`. La sauvegarde de base reste hors des livrables de code à partager.

La première exécution QA avait rencontré des erreurs de nettoyage liées à d’anciens marqueurs de fichiers importés avec la copie. Leur traitement est resté limité à la base QA ; la suite complète a ensuite été relancée avec succès. Le résultat vert ci-dessus correspond à cette dernière exécution.

**Historique :** la suite de ce document conserve le plan préparatoire. Le statut et les preuves ci-dessus décrivent l’exécution effectivement réalisée.

## Périmètre

Mettre à jour le module existant sur `CyberDesk`, en conservant tous les clients, demandes, projets, missions et sous-tâches, ainsi que leurs identifiants, leurs liaisons et la clé Gemini. L’archive reçue apporte du code et de la documentation ; elle ne remplace pas la base locale.

Le script `scripts/bootstrap_cyberdesk.py` prépare une démonstration initiale. **Il ne doit pas être exécuté pour cette mise à jour** : il réécrit la société n° 1, les préférences administrateur, les paramètres de destination et le site, et remplace les colonnes du projet. Il peut aussi créer des données d’exemple inutiles dans une base déjà renseignée.

Les actions, menus, vues, groupes et le traitement planifié conservent leurs identifiants externes. Le manifeste charge des éléments techniques ; il ne charge pas de nouveaux clients ni de nouvelles demandes. Leur mise à jour passe par celle du module, sans recréer les données de démonstration.

## Contrôles avant déploiement

1. Sauvegarder la base et son filestore, puis travailler d’abord sur une copie QA.
2. Relever les ensembles d’identifiants des clients, demandes, projets et tâches, sans se limiter à leurs nombres. Inclure les tâches archivées et les sous-tâches.
3. Relever les liaisons CRM–mission, les parents des sous-tâches, les projets, responsables, états, échéances et étapes des missions. Aucune donnée personnelle ne doit être recopiée dans un journal public.
4. Conserver pour comparaison interne les paramètres existants : équipe CRM, projet, modèle Gemini, activation automatique et clé. Ne journaliser ni la valeur ni une empreinte de la clé.
5. Rechercher les demandes liées à plusieurs tâches avant l’ajout de la contrainte SQL `unique(cyberdesk_lead_id)`. En présence d’un doublon, ne supprimer ni mission ni liaison automatiquement ; la situation doit être résolue explicitement avant l’installation de la contrainte.
6. Vérifier le manifeste final : la version installée cible doit être `20.0.1.1.1`, distincte de la version `20.0.1.1.0` de l’archive reçue.

## Migration ciblée de « Rapport à préparer » vers « En revue »

Identifier le projet de destination par le paramètre existant `cyberdesk_ai.project_id`, puis vérifier sa société et son identité. Ne pas supposer un identifiant numérique de projet. Relever les étapes liées et les tâches utilisant l’ancienne étape, y compris les tâches archivées.

| Situation constatée | Traitement proposé |
|---|---|
| Une ancienne étape dédiée au projet, sans étape « En revue » distincte | **Renommer l’étape existante en place.** Conserver son ID, ses relations, son ordre et son état de repli. Aucune tâche n’a besoin d’être déplacée. |
| Les deux identifiants externes désignent déjà la même étape | Vérifier le libellé et les relations ; aucune fusion nécessaire. |
| Ancienne et nouvelle étapes distinctes | Choisir explicitement l’étape canonique après inventaire. Si un déplacement est nécessaire, ne modifier que les tâches du projet cible utilisant l’ancienne étape. Ne supprimer aucune étape. |
| L’ancienne étape appartient à plusieurs projets | Ne pas la renommer globalement. Réutiliser ou créer une étape « En revue » pour le projet cible, puis traiter seulement les tâches et relations de ce projet. |
| Identifiants externes absents ou plusieurs correspondances | Utiliser les noms uniquement dans le projet cible pour le diagnostic ; ne pas choisir arbitrairement le premier résultat global. |

Le renommage en place est préférable : les missions conservent leur `stage_id`, leur historique et leur date de dernier changement d’étape. Le libellé doit être vérifié dans la langue française installée et dans le libellé source.

L’ancien identifiant externe `cyberdesk_setup.task_stage_report` peut être conservé. Le nouvel alias `cyberdesk_setup.task_stage_review` peut pointer vers le même enregistrement, après vérification qu’il ne désigne pas déjà une autre étape utile.

Ne pas appliquer `project.type_ids = [Command.set(...)]` avec quatre étapes imposées : cette opération retirerait aussi les éventuelles colonnes ajoutées par l’utilisateur. Ajouter ou retirer uniquement les relations nécessaires au remplacement de l’étape concernée. Avant de retirer l’association de l’ancienne étape au projet, vérifier qu’aucune tâche de ce projet ne l’utilise encore.

Si un déplacement de tâches est indispensable, tenir compte des effets métier de `project.task.write(stage_id=...)` : mise à jour de dates, éventuel changement d’état, suivi et automatisations de messagerie ou de notation. Conserver les champs existants non concernés et contrôler ces effets avant toute écriture. Un changement de libellé en place évite ces effets.

## Paramètres et données historiques

- Conserver la clé Gemini, le modèle choisi et les destinations CRM et Project ; le changement de version du code ne justifie pas leur réinitialisation.
- Conserver l’état d’activation automatique ; ne pas déclencher d’appel Gemini pendant l’installation ou les tests QA.
- Ne pas créer de clients, missions, sous-tâches ou résultats IA pour compléter la démonstration.
- Ne pas déduire un accord de traitement ou un prix validé à partir du seul contenu historique d’une demande. Les nouveaux champs doivent conserver une provenance explicite et ne pas transformer une absence d’information en accord.
- Ne pas exécuter l’évaluation Gemini réelle pendant l’installation : elle constitue une opération distincte avec des appels externes.

## Vérifications après QA et après migration principale

Comparer les ensembles d’identifiants avant et après : aucun client, demande, projet ou tâche existant ne doit avoir disparu ni avoir été recréé. Vérifier aussi les relations bidirectionnelles CRM–mission, les parents des sous-tâches, responsables, échéances et états.

Contrôler séparément les changements autorisés : nouvelle version du module, vues et actions actualisées, libellé « En revue » et éventuelles relations de cette étape. Vérifier qu’aucune mission du projet cible ne pointe vers une étape désormais absente de ses colonnes.

Comparer les paramètres en mémoire et n’émettre qu’un résultat de conformité, sans afficher de secret. Vérifier le maintien de la configuration automatique existante et l’absence d’appel Gemini pendant la migration.

Les nombres de tests, journaux, résultats et dates de déploiement devront être renseignés après leur exécution réelle. Les résultats annoncés dans les documents historiques de l’archive ne sont pas une preuve de validation de cette migration locale.

## Documentation de la livraison locale

Les documents de l’archive mêlent des états des 6, 7 et 8 novembre : certains annoncent une évaluation terminée, d’autres la disent encore en attente. Le total annoncé de 23 tests doit être distingué des 19 méthodes d’intégration et des 4 tests autonomes identifiés lors de la revue du code reçu.

La livraison locale devra indiquer les résultats réellement obtenus après les correctifs `20.0.1.1.1`, sans reprendre automatiquement ces annonces. Le parcours utilisateur doit employer le libellé final « En revue ». Conserver les résultats historiques avec leurs dates et leur environnement, en les distinguant des vérifications du 9 novembre.
