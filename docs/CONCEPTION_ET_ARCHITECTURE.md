# CyberDesk AI - Conception et architecture

Ce document complète le cahier des charges avec une vue de conception directement reliée au code du module `cyberdesk_ai`. Il distingue les fonctions effectivement implémentées des évolutions seulement recommandées.

## 1. Acteurs et responsabilités

| Acteur | Accès et responsabilités |
|---|---|
| Visiteur public | Consulter le site, envoyer une demande d'audit et lire la confirmation. Il ne peut ni choisir un responsable, ni valider une priorité, ni déclarer une analyse réussie. |
| Consultant CyberDesk | Consulter les demandes accessibles, lancer une analyse et suivre les missions auxquelles les droits Odoo lui donnent accès. |
| Responsable CyberDesk | Corriger la qualification, apprécier les risques signalés, valider la priorité et créer ou resynchroniser une mission. |
| Administrateur Odoo | Installer et mettre à jour le module, attribuer les rôles, choisir l'équipe CRM et le projet de destination, puis configurer Gemini. |
| API Gemini | Fournisseur externe optionnel. Elle retourne une structure contrôlée ; elle ne calcule pas le score et ne prend pas la décision finale. |

Les groupes `Consultant` et `Responsable` sont déclarés dans `security/cyberdesk_security.xml`. Le rôle Responsable implique le rôle Consultant. Les méthodes Python contrôlent de nouveau les opérations sensibles, même si un appel contourne l'affichage normal des boutons.

## 2. Besoins fonctionnels

| Référence | Besoin | État vérifiable dans le code |
|---|---|---|
| BF01 | Présenter le cabinet et ses prestations | Routes publiques `/cyberdesk` et `/demander-un-audit` |
| BF02 | Enregistrer une demande dans CRM avant toute analyse | Contrôleur Web avec liste blanche de champs |
| BF03 | Qualifier la prestation, l'urgence, le périmètre et les contraintes | Champs `cyberdesk_*` sur `crm.lead` |
| BF04 | Obtenir une synthèse structurée facultative | Connecteur Gemini avec schéma JSON contrôlé |
| BF05 | Calculer un score explicable | Règles Python indépendantes de Gemini |
| BF06 | Faire valider la priorité par un responsable | Action métier protégée et validation invalidée si les entrées changent |
| BF07 | Créer une mission Project liée à la demande | Relation protégée entre `crm.lead` et `project.task` |
| BF08 | Éviter les doublons | Contrainte SQL et action idempotente |
| BF09 | Préparer six sous-tâches standard | Création des seules sous-tâches manquantes, sans écraser les tâches manuelles |
| BF10 | Traiter automatiquement un petit lot après activation explicite | Cron optionnel, limité à cinq demandes par passage |
| BF11 | Piloter les demandes et missions | Tableau de bord OWL avec indicateurs, échéances et accès directs |
| BF12 | Produire un livrable de mission | Rapport PDF QWeb généré depuis la mission liée au CRM |
| BF13 | Conserver des preuves techniques | Registre dédié, formats et taille bornés, droits par mission et empreinte SHA-256 |

## 3. Besoins non fonctionnels

| Catégorie | Exigence appliquée |
|---|---|
| Sécurité | CSRF actif, honeypot, liste blanche, validation serveur, échappement du texte libre, clé API côté serveur, actions sensibles protégées par rôle et preuves bornées avec contrôle de signature |
| Confidentialité | Les coordonnées structurées ne sont pas ajoutées à la requête Gemini ; le texte libre doit néanmoins être relu avant envoi |
| Fiabilité | Une erreur HTTP, réseau ou JSON place l'analyse en erreur et ne crée jamais un faux succès |
| Explicabilité | Le détail du score Python est conservé séparément du résumé Gemini |
| Maintenabilité | Extension de modèles Odoo standard sans modification de leur code source ; contrôleur, modèles, service, vues et tests séparés |
| Compatibilité | Module préparé pour Odoo 20 Community avec CRM, Project, Website CRM et Contacts |
| Ergonomie | Formulaire avec erreurs par champ, navigation publique cohérente et présentation responsive |
| Testabilité | Suite Odoo sur base QA jetable et tests autonomes du connecteur avec Gemini simulé |

## 4. Modèle conceptuel

```mermaid
classDiagram
    class VisiteurPublic
    class CrmLead {
      bool is_cyberdesk
      string service_type
      string declared_urgency
      date deadline
      string ai_state
      int score
      string proposed_priority
      string validated_priority
    }
    class ResPartner {
      string name
      string email
    }
    class CrmTeam
    class ProjectProject
    class ProjectTask {
      string name
      datetime deadline
      int priority
      int cyberdesk_lead_id
      int parent_id
    }
    class CyberdeskEvidence {
      string name
      string evidence_type
      string filename
      int file_size
      string checksum
    }

    VisiteurPublic --> CrmLead : soumet une demande
    CrmLead --> ResPartner : client facultatif puis confirmé
    CrmLead --> CrmTeam : équipe configurée
    CrmLead "1" --> "0..1" ProjectTask : mission liée
    ProjectProject "1" --> "0..*" ProjectTask : contient
    ProjectTask "1" --> "0..*" ProjectTask : sous-tâches
    ProjectTask "1" --> "0..*" CyberdeskEvidence : preuves techniques
```

La demande CRM reste l'origine commerciale. La mission est la tâche parente dans Project. Seule cette tâche parente porte `cyberdesk_lead_id`; les six sous-tâches héritent du même `project_id` et utilisent `parent_id` pour conserver la hiérarchie.

## 5. Parcours de bout en bout

```mermaid
sequenceDiagram
    actor Client
    participant Web as Site CyberDesk
    participant CRM as Odoo CRM
    participant IA as API Gemini
    participant Score as Règles Python
    actor Responsable
    participant Projet as Odoo Project

    Client->>Web: Envoie le besoin et son accord
    Web->>Web: CSRF, honeypot et validations
    Web->>CRM: Crée la demande avec les champs autorisés
    opt Analyse demandée et clé configurée
        Responsable->>CRM: Lance l'analyse
        CRM->>IA: Texte métier relu et borné
        IA-->>CRM: JSON structuré
        CRM->>CRM: Valide la structure ou conserve l'erreur
    end
    CRM->>Score: Calcule urgence + risque + échéance
    Score-->>CRM: Score, priorité proposée et détail
    Responsable->>CRM: Vérifie et valide la priorité
    Responsable->>CRM: Crée la mission
    CRM->>Projet: Crée une tâche parente liée
    CRM->>Projet: Ajoute uniquement les sous-tâches standard manquantes
    Projet-->>Responsable: Ouvre la même mission aux appels suivants
```

## 6. États indépendants

CyberDesk utilise plusieurs axes d'état. Ils ne doivent pas être confondus.

```mermaid
flowchart LR
    subgraph CRM[Pipeline commercial CRM]
      C1[Nouvelle demande] --> C2[Qualification]
      C2 --> C3[Proposition envoyée]
      C3 --> C4[Demande acceptée]
      C3 --> C5[Demande refusée]
    end

    subgraph IA[État de l'analyse]
      I1[À analyser] --> I2[En cours]
      I2 --> I3[Analysée]
      I2 --> I4[En erreur]
      I4 --> I1
    end

    subgraph Project[Avancement de la mission]
      P1[À planifier] --> P2[En cours]
      P2 --> P3[En revue]
      P3 --> P4[Terminée]
    end
```

Le pipeline CRM suit la relation commerciale. L'état IA indique uniquement si la structuration a fonctionné. Les colonnes Project décrivent l'exécution de la mission.

## 7. Règles de gestion essentielles

1. Le formulaire public crée la demande avant tout appel externe.
2. Un visiteur ne peut écrire que les champs explicitement autorisés.
3. L'analyse Gemini est facultative ; une qualification manuelle reste possible.
4. Un HTTP 503, une coupure réseau ou une réponse invalide reste une erreur visible.
5. Gemini structure le texte, Python calcule le score et le responsable décide.
6. Toute modification d'une entrée métier pertinente retire la validation précédente.
7. La mission ne peut être créée qu'après validation de la priorité.
8. Une demande ne peut être liée qu'à une seule mission.
9. Relancer l'action retrouve la mission existante et complète seulement les sous-tâches standard manquantes.
10. Une sous-tâche manuelle existante n'est ni supprimée, ni renommée, ni écrasée.
11. Le cron Gemini est désactivé par défaut et traite au maximum cinq demandes lorsqu'il est explicitement activé.
12. Une preuve est limitée à 5 Mio et à PDF, PNG, JPEG, TXT ou LOG ; sa signature ou son encodage est contrôlé côté serveur.
13. Les métadonnées d'intégrité d'une preuve ne peuvent pas être falsifiées par RPC ; la suppression est réservée au responsable.
14. Le rapport QWeb n'est disponible que pour une mission réellement liée à une demande CRM.

## 8. Frontières de sécurité

- Le navigateur affiche et soumet ; le contrôleur serveur valide.
- Les vues masquent les actions non disponibles ; les méthodes Python imposent réellement les droits.
- L'ORM écrit dans PostgreSQL ; aucune requête SQL métier directe n'est nécessaire.
- La clé Gemini est lue depuis `ir.config_parameter` et ne doit apparaître ni dans Git, ni dans les captures, ni dans les journaux.
- La réponse Gemini est considérée comme non fiable jusqu'à validation de son schéma.
- La mission conserve une synthèse au moment de sa création ; une modification ultérieure de la demande ne réécrit pas silencieusement son contenu.

## 9. Évolutions recommandées, non implémentées

Les idées suivantes sont pertinentes pour une version ultérieure mais ne doivent pas être présentées comme réalisées :

- portail client pour suivre l'avancement sans accès au back-office ;
- règles d'enregistrement plus fines par portefeuille de consultants ;
- mesures de charge, concurrence et disponibilité pour un déploiement de production.

Ces extensions exigent un cahier des charges, des droits, des tests et une validation de sécurité propres. Elles ne doivent pas être ajoutées en copiant un autre projet métier.
