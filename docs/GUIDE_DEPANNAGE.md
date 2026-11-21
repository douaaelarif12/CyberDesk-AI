# CyberDesk AI - Guide de dépannage

Ce guide aide à diagnostiquer l'instance locale sans modifier la base principale à l'aveugle. Commencer par identifier la base, la version du module, le compte connecté et l'action qui échoue.

## 1. L'application ne s'ouvre pas

1. Vérifier que PostgreSQL et Odoo sont démarrés.
2. Vérifier que `http://localhost:8069/cyberdesk` répond.
3. Consulter les journaux Odoo avant de redémarrer plusieurs fois.
4. Confirmer que le port 8069 n'est pas occupé par une autre instance.
5. Confirmer que l'URL de gestion cible bien `http://localhost:8069/odoo?db=CyberDesk`.

Un test automatisé ne doit jamais utiliser la base `CyberDesk`. Créer ou restaurer une base QA jetable et utiliser un port distinct.

## 2. Le module n'apparaît pas dans Applications

La recherche Odoo peut conserver les filtres `Apps` et `Module`. Supprimer les filtres inutiles, rechercher `CyberDesk AI`, puis mettre à jour la liste des applications si nécessaire.

Vérifier ensuite :

- que `custom_addons` est présent dans `addons_path` ;
- que le dossier s'appelle `cyberdesk_ai` ;
- que `__manifest__.py` contient `"installable": True` ;
- que les dépendances CRM, Project, Website CRM et Contacts sont disponibles ;
- que le journal ne signale pas une erreur Python ou XML pendant le chargement.

## 3. Le code est modifié mais l'écran reste ancien

Une modification de fichiers ne met pas automatiquement à jour une base Odoo.

1. Sauvegarder la base et le filestore concernés.
2. Mettre à jour le module sur la base prévue avec `-u cyberdesk_ai`.
3. Redémarrer Odoo si des fichiers Python ont changé.
4. Actualiser Chrome sans réutiliser d'anciens filtres de vue.
5. Pour les ressources CSS, contrôler la reconstruction des assets avant de modifier encore le style.

Toujours vérifier le nom exact de la base avant une commande de mise à jour.

## 4. Le formulaire refuse l'envoi

Contrôler le message affiché pour chaque champ :

- entreprise, contact, e-mail et besoin sont obligatoires ;
- le besoin doit contenir au moins 20 caractères ;
- la prestation et l'urgence doivent provenir des listes proposées ;
- l'échéance doit être une date ISO valide et non passée ;
- l'accord de traitement doit être coché ;
- une session doit attendre 30 secondes entre deux envois et ne peut dépasser cinq envois par heure.

Un échec CSRF doit rester un refus serveur. Ne pas désactiver CSRF pour faire passer un test.

## 5. Gemini ne fonctionne pas

| Symptôme | Interprétation et action |
|---|---|
| « Configurez la clé » | Aucune requête n'a été envoyée. Configurer une clé valide côté serveur ou poursuivre manuellement. |
| HTTP 503 | Service ou modèle indisponible pour cet appel. Conserver l'erreur ; ne pas présenter l'analyse comme réussie. |
| Délai ou coupure réseau | Vérifier la connexion et réessayer uniquement avec une demande fictive relue. |
| Réponse invalide | Conserver l'état « En erreur ». Le schéma ne doit pas être contourné. |
| Résultat discutable | Comparer au texte initial, corriger la qualification comme responsable et conserver la validation humaine. |

Ne jamais écrire la clé dans le code, une commande partagée, une capture ou un journal. Une clé déjà exposée doit rester révoquée et être remplacée.

## 6. La priorité semble incorrecte

Le score dépend de trois entrées : urgence déclarée, niveau des risques signalés et proximité de l'échéance. Ouvrir le détail du calcul avant de corriger une valeur.

- Gemini ne calcule pas le score.
- Un risque inconnu vaut provisoirement zéro point mais déclenche une information à vérifier.
- La proximité de l'échéance évolue avec la date courante.
- Modifier le besoin, le risque ou la priorité manuelle retire la validation précédente.

## 7. La mission ou les sous-tâches posent problème

Avant toute correction en base, vérifier :

- que la priorité a été validée ;
- qu'un projet actif est configuré ;
- que le projet et la demande appartiennent à des sociétés compatibles ;
- que `cyberdesk_project_task_id` pointe vers la tâche parente ;
- que la tâche parente porte le même `project_id` que ses sous-tâches ;
- que les sous-tâches portent `parent_id` égal à l'identifiant de la mission.

Relancer l'action métier ne doit pas créer une seconde mission. Elle ajoute seulement les sous-tâches standard manquantes. Les tâches ajoutées manuellement doivent rester intactes.

## 8. Un bouton manque ou une action est refusée

Comparer le rôle et l'état courant :

- le Consultant peut lancer l'analyse mais ne peut pas valider la priorité ni créer la mission ;
- le Responsable peut qualifier, valider et créer la mission ;
- l'analyse ne peut pas être déclarée réussie par une écriture RPC ordinaire ;
- les liens entre CRM et Project ne peuvent pas être forgés ou effacés directement.

L'affichage d'un bouton ne remplace jamais le contrôle Python. Une erreur d'accès peut donc être le comportement attendu.

## 9. Lire les journaux correctement

Séparer trois catégories :

1. erreurs du module `cyberdesk_ai` ;
2. erreurs de configuration locale, de dépendance ou de connexion ;
3. erreurs Odoo core de teardown après la fin des tests.

Ne pas supprimer ou masquer les erreurs de teardown. Les conserver dans le journal et expliquer si les assertions du module ont terminé avec succès avant l'erreur d'environnement.

## 10. Vérification minimale après correction

Sur une base QA jetable uniquement :

1. mettre à jour le module ;
2. exécuter les tests avec Gemini simulé ;
3. vérifier le résumé final et le code de sortie ;
4. tester les trois routes publiques dans Chrome ;
5. confirmer la création d'une seule mission, les six sous-tâches et la conservation d'une tâche manuelle ;
6. archiver les journaux sans secret ;
7. documenter tout test non exécuté.
