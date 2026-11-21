# CyberDesk AI — Cahier des charges du prototype

## 1. Objectif

CyberDesk AI aide un cabinet de cybersécurité à recevoir les demandes d’audit, comprendre les besoins exprimés, classer les demandes et préparer les missions dans Odoo. Le prototype réunit un formulaire Web, le CRM, un module Python, une analyse Gemini et l’application Project.

L’analyse porte sur le texte d’une demande commerciale. Les constats techniques d’un audit sont établis ensuite par les consultants pendant la mission.

## 2. Acteurs

| Acteur | Responsabilités |
|---|---|
| Client | Décrire son besoin, son périmètre, son urgence et ses contraintes dans le formulaire |
| Consultant | Consulter les demandes accessibles, lancer l’analyse et suivre ses missions |
| Responsable CyberDesk | Qualifier les informations, apprécier les risques signalés, valider la priorité et créer la mission |
| Administrateur | Installer le module, gérer les droits et configurer Gemini ainsi que les destinations CRM et Project |

La démonstration utilise le compte administrateur existant. Les rôles de consultant et de responsable sont définis dans le module ; aucun utilisateur supplémentaire n’est nécessaire pour une première visite.

## 3. Parcours et architecture

```mermaid
flowchart LR
    A[Formulaire Web] --> B[Demande dans le CRM]
    B -->|Analyse autorisée| C[API Gemini]
    C --> D[Réponse JSON vérifiée]
    D --> B
    B --> E[Score calculé en Python]
    E --> F[Validation du responsable]
    F --> G[Mission dans Project]
```

Le formulaire enregistre la demande avant tout appel à Gemini. Le responsable peut aussi qualifier et valider une demande manuellement. Une mission correspond à une tâche du projet « Missions de cybersécurité ».

## 4. Fonctions attendues

| Référence | Fonction | Contenu |
|---|---|---|
| F01 | Recevoir une demande | Entreprise, contact, e-mail, besoin, prestation, urgence, échéance facultative, périmètre et contraintes |
| F02 | Contrôler le formulaire | Champs requis, adresse e-mail, choix autorisés, date et accord de traitement ; limitation des envois par session |
| F03 | Suivre dans le CRM | Demande identifiée CyberDesk, équipe dédiée et étapes commerciales |
| F04 | Extraire avec Gemini | Catégorie, résumé, risques mentionnés, urgence, échéance, contraintes, recommandations et informations manquantes |
| F05 | Vérifier la réponse IA | Structure JSON, types, catégories, longueurs, dates et cohérence minimale |
| F06 | Expliquer la priorité | Score calculé par des règles Python, détail des points et signalement des informations à compléter |
| F07 | Valider humainement | Priorité modifiable puis validée par un responsable ; une modification des entrées pertinentes impose une nouvelle validation |
| F08 | Créer la mission | Client, besoin, contraintes, priorité, responsable et échéance repris dans une tâche liée au CRM |
| F09 | Éviter les doublons de mission | Une nouvelle action ouvre la mission déjà associée à la demande |
| F10 | Automatiser après configuration | Actualisation locale des scores ; analyse des demandes en attente si clé et autorisation d’analyse automatique sont configurées |

Prestations proposées : Web, réseau, conformité, autre et « À préciser ». Les étapes commerciales du CRM (« Nouvelle demande », « Qualification », « Proposition envoyée », « Gagnée ») sont distinctes des états IA (« À analyser », « En cours », « Analysée », « En erreur »).

## 5. Barème métier initial

| Critère | Valeurs et points |
|---|---|
| Urgence déclarée | Faible : 0 ; moyenne : 15 ; élevée : 30 ; absente : 0 |
| Risques signalés | Inconnus : 0 ; faibles : 15 ; modérés : 25 ; élevés : 40 |
| Échéance | Dépassée ou dans 2 jours au plus : 30 ; dans 3 à 7 jours : 25 ; dans 8 à 30 jours : 15 ; au-delà ou absente : 0 |

Le total donne une priorité normale de 0 à 39, moyenne de 40 à 69 et élevée de 70 à 100. Ce barème doit être discuté avec l’encadrant et adapté aux pratiques du cabinet. Un score faible avec des informations inconnues appelle une qualification ; il ne prouve pas l’absence de risque.

Le score fonctionne sans Gemini à partir des informations disponibles. Les scénarios initiaux contiennent des valeurs métier saisies manuellement, présentées comme telles. Lorsqu’une analyse réelle est effectuée, sa provenance doit être distinguée : Beta possède désormais un résultat Gemini reçu le 6 novembre 2026.

## 6. Données et accès

La demande est stockée dans le modèle CRM existant ; les champs ajoutés portent le préfixe `cyberdesk_`. La mission est une tâche Project liée à cette demande. L’administrateur configure l’équipe CRM, le projet des missions, le modèle Gemini et l’activation de l’analyse automatique.

La clé Gemini reste dans la configuration côté serveur, accessible aux administrateurs. Le connecteur transmet le texte du besoin, le périmètre, les contraintes, la prestation, l’urgence et l’échéance. Il n’ajoute pas les champs dédiés aux coordonnées du client. Le texte libre doit être relu : un masquage automatique de certains e-mails et téléphones ne garantit pas l’anonymisation de tout le contenu.

Les actions métier contrôlent les droits côté Python. Le formulaire public ne permet pas de choisir le responsable, de valider une priorité ou de déclarer une analyse IA réussie.

## 7. Critères de réception

| Test | Résultat attendu |
|---|---|
| Envoyer un formulaire valide | Une demande CyberDesk apparaît dans le CRM avec ses données |
| Envoyer un formulaire incomplet ou une valeur interdite | Des erreurs lisibles sont affichées ; aucune demande n’est créée |
| Injecter des champs de validation dans le formulaire public | Les champs supplémentaires sont ignorés |
| Lancer Gemini sans clé | Aucun envoi externe ; erreur explicite et demande conservée |
| Recevoir une réponse IA invalide | État « En erreur », sans prétendre à une analyse réussie |
| Calculer les scores des scénarios | Totaux conformes au barème et détail du calcul visible |
| Créer une mission sans priorité validée | Opération refusée avec une explication |
| Valider puis créer la mission comme responsable | Une tâche liée est créée ; une nouvelle action retrouve la même tâche |
| Modifier les informations pertinentes après validation | La validation est retirée jusqu’à réexamen |
| Utiliser un rôle consultant | Validation des priorités et modification des résultats protégés refusées |

Ces critères définissent les vérifications à effectuer ; les résultats réellement exécutés sont consignés dans le suivi de progression. La réception complète de l’intégration IA nécessite une clé de l’utilisateur, un appel Gemini réel réussi et une évaluation sur un jeu de demandes fictives.
