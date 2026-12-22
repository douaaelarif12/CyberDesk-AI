<p align="center">
  <img src="docs/screenshots/cyberdesk-logo.png" alt="Logo CyberDesk AI" width="120">
</p>

<h1 align="center">CyberDesk AI</h1>

<p align="center">
  Qualification des demandes d’audit cybersécurité et organisation des missions dans Odoo 20.
</p>

<p align="center">
  <strong>Odoo 20</strong> · <strong>Python</strong> · <strong>PostgreSQL</strong> · <strong>QWeb</strong> · <strong>Gemini API</strong>
</p>

## Présentation

CyberDesk AI est un module ERP/CRM réalisé pour centraliser le traitement des demandes d’audit cybersécurité dans Odoo. Il couvre le parcours depuis le formulaire public jusqu’à la création d’une mission Project, en passant par la qualification du besoin, le calcul d’une priorité explicable et la validation humaine.

L’intelligence artificielle ne réalise pas l’audit et ne prend pas la décision finale. Gemini produit uniquement une synthèse préliminaire structurée ; le score est calculé séparément par Python et la priorité reste validée par un responsable.

> **Version du module :** `20.0.1.3.0`<br>
> **Licence :** LGPL-3<br>
> **Usage :** projet d’examen et de portfolio avec données de démonstration

## Fonctionnalités principales

| Domaine | Fonctionnalités implémentées |
|---|---|
| Site public | Page d’accueil responsive, présentation des prestations et formulaire de demande d’audit |
| CRM | Création automatique d’une opportunité, conservation du besoin, du périmètre, des contraintes, de l’urgence et de l’échéance |
| Qualification IA | Appel Gemini côté serveur, sortie JSON contrôlée, résumé, risques signalés, recommandations préliminaires et informations manquantes |
| Priorisation | Score Python déterministe sur 100, détail du calcul et priorité proposée |
| Validation humaine | Validation réservée au groupe Responsable CyberDesk avant la création de mission |
| Project | Création idempotente d’une mission liée au CRM et génération de six sous-tâches standard |
| Preuves | Registre de fichiers autorisés avec type MIME, taille, auteur, date et empreinte SHA-256 |
| Pilotage | Tableau de bord des demandes, analyses, validations, missions et échéances |
| Rapport | Rapport de mission PDF généré avec le moteur QWeb natif d’Odoo |
| Sécurité | Groupes Consultant/Responsable, contrôles d’accès, CSRF, honeypot, validation serveur et protection des liens CRM–Project |

## Parcours fonctionnel

```mermaid
flowchart LR
    A[Formulaire public] --> B[Demande CRM]
    B --> C[Qualification Gemini préliminaire]
    B --> D[Score Python explicable]
    C --> E[Contrôle du responsable]
    D --> E
    E --> F[Priorité validée]
    F --> G[Mission Odoo Project]
    G --> H[Six sous-tâches]
    G --> I[Registre de preuves]
    H --> J[Rapport QWeb PDF]
    I --> J
```

Le traitement suit quatre principes :

1. la demande est enregistrée avant toute analyse externe ;
2. Gemini structure les informations mais ne produit aucun résultat d’audit ;
3. Python calcule le score selon des règles visibles et reproductibles ;
4. un responsable conserve la décision finale et autorise la création de la mission.

## Aperçu de l’interface

### Accueil

![Accueil CyberDesk AI sur ordinateur](docs/screenshots/cyberdesk-home-desktop.png)

### Formulaire de demande

![Formulaire CyberDesk AI sur ordinateur](docs/screenshots/cyberdesk-form-desktop.png)

<details>
<summary>Afficher les versions mobiles</summary>

![Accueil CyberDesk AI sur mobile](docs/screenshots/cyberdesk-home-mobile.png)

![Formulaire CyberDesk AI sur mobile](docs/screenshots/cyberdesk-form-mobile.png)

</details>

## Prestations prises en charge

- test d’intrusion ou audit d’application Web ;
- audit de sécurité réseau ;
- audit de conformité ;
- autre prestation à qualifier manuellement.

## Score de priorité

Le score ne dépend pas de Gemini. Il est calculé par Python à partir de trois dimensions :

| Critère | Barème |
|---|---:|
| Urgence déclarée | 0, 15 ou 30 points |
| Risques explicitement signalés (réponse du client dans le formulaire ou risques relevés par Gemini, le plus élevé des deux) | 0, 15, 25 ou 40 points |
| Proximité de l’échéance | 0, 15, 25 ou 30 points |

Le total est borné à 100 :

- **Normale** : moins de 40 ;
- **Moyenne** : de 40 à 69 ;
- **Élevée** : 70 ou plus.

Une information inconnue n’ajoute aucun point et déclenche un besoin de vérification. Un score faible ne signifie donc pas que le système audité est sûr.

Le formulaire demande au client s’il a déjà constaté un incident ou un risque : « aucun » vaut 0 point, une faiblesse soupçonnée 25 points et un incident en cours ou récent 40 points.

## Suivi dans le CRM

La demande avance d’elle-même dans le pipeline CyberDesk, jamais en arrière : « Qualification » (40 %) après la validation de la priorité, puis « Demande acceptée » (90 %) à la création de la mission. Une demande refusée ou gagnée n’est pas déplacée. À la création de la mission, la société et la personne de contact indiquées dans le formulaire deviennent des fiches contact liées à la demande et à la mission ; elles ne sont jamais créées directement depuis le site public.

## Missions et sous-tâches

Après validation de la priorité, CyberDesk crée une mission dans Odoo Project et la relie à la demande CRM. L’action est idempotente : une nouvelle exécution complète la mission existante sans créer de doublon.

Les six sous-tâches standard sont :

1. cadrage et validation du périmètre ;
2. vérification de l’authentification et des contrôles d’accès ;
3. test du formulaire public de demande d’audit ;
4. revue des permissions CRM et Project ;
5. vérification de l’intégration Gemini et de la protection des secrets ;
6. synthèse des résultats et rapport final.

Le module complète les descriptions vides sans écraser les contenus déjà renseignés et conserve les tâches manuelles ajoutées par les consultants.

## Registre de preuves

Une preuve est obligatoirement rattachée à une mission CyberDesk. Le module accepte les formats PDF, PNG, JPEG, TXT et LOG, avec une taille maximale de 5 Mio.

Pour chaque preuve, le système conserve :

- le titre et la catégorie ;
- le fichier et son type MIME réel ;
- la taille ;
- l’auteur et la date d’ajout ;
- une empreinte SHA-256 ;
- une note facultative.

Les consultants gèrent les preuves des missions auxquelles ils sont affectés. La suppression est réservée aux responsables.

## Gemini : rôle et protection des données

La clé Gemini est enregistrée dans les paramètres administrateur d’Odoo et n’est jamais incluse dans le dépôt. Le modèle reste configurable par installation.

Les données structurées de contact ne sont pas envoyées à Gemini. La requête contient uniquement le besoin, le périmètre, les contraintes, la prestation, l’urgence et l’échéance. Les e-mails et numéros de téléphone présents dans le texte libre font l’objet d’un masquage de précaution, sans constituer une garantie d’anonymisation complète.

Le connecteur applique notamment :

- une instruction système restrictive ;
- un schéma JSON fermé ;
- des limites de taille et de délai ;
- une validation stricte des catégories et des dates ;
- des messages distincts pour les erreurs réseau, quotas et modèles indisponibles ;
- l’absence de résultat simulé en cas d’échec.

## Architecture du dépôt

```text
CyberDesk-AI/
├── custom_addons/
│   └── cyberdesk_ai/
│       ├── controllers/       # Routes publiques et formulaire
│       ├── data/              # Tâche planifiée optionnelle
│       ├── models/            # CRM, Project, preuves et paramètres
│       ├── reports/           # Rapport QWeb PDF
│       ├── security/          # Groupes, ACL et règles d’accès
│       ├── services/          # Connecteur Gemini et score Python
│       ├── static/            # CSS, logo et tableau de bord OWL
│       ├── tests/             # Tests backend, Web et connecteur
│       └── views/             # Vues Odoo et modèles Website
├── docs/                      # Conception, validation et démonstration
├── scripts/
│   ├── bootstrap_cyberdesk.py
│   └── evaluate_gemini_cases.py
└── README.md
```

## Installation

### Prérequis

- Odoo 20 ;
- PostgreSQL ;
- Python fourni avec l’installation Odoo ;
- applications CRM, Project, Website CRM, Contacts et Website ;
- une clé Gemini uniquement si l’analyse assistée doit être activée.

### Déploiement du module

1. Cloner le dépôt :

```bash
git clone https://github.com/douaaelarif12/CyberDesk-AI.git
cd CyberDesk-AI
```

2. Ajouter `custom_addons` au paramètre `addons_path` de la configuration Odoo.
3. Sauvegarder la base et le filestore.
4. Redémarrer Odoo et mettre à jour le module :

```bash
odoo-bin -c /chemin/odoo.conf -d CyberDesk -u cyberdesk_ai --stop-after-init
```

5. Relancer Odoo normalement puis ouvrir l’application **CyberDesk AI**.

### Préparation des données de démonstration

Le script de préparation est idempotent. Depuis un shell Odoo :

```python
exec(
    compile(
        open("scripts/bootstrap_cyberdesk.py", encoding="utf-8").read(),
        "bootstrap_cyberdesk.py",
        "exec",
    )
)
env.cr.commit()
```

Les enregistrements créés par ce script sont identifiés comme données de démonstration. Il faut adapter la société et les exemples avant une utilisation réelle.

## Accès local

| Interface | URL |
|---|---|
| Site CyberDesk | [http://localhost:8069/cyberdesk](http://localhost:8069/cyberdesk) |
| Demande d’audit | [http://localhost:8069/demander-un-audit](http://localhost:8069/demander-un-audit) |
| Gestion Odoo | [http://localhost:8069/odoo?db=CyberDesk](http://localhost:8069/odoo?db=CyberDesk) |

Les identifiants, mots de passe et clés API restent locaux et ne doivent jamais être ajoutés au dépôt.

## Démonstration conseillée

1. envoyer une demande fictive depuis le formulaire public ;
2. retrouver la demande dans le tableau de bord et le CRM ;
3. lancer l’analyse Gemini si une clé est configurée ;
4. vérifier séparément le résumé Gemini et le détail du score Python ;
5. valider la priorité avec un compte Responsable ;
6. créer puis ouvrir la mission Project ;
7. contrôler les six sous-tâches et leur absence de doublons ;
8. ajouter une preuve de test autorisée ;
9. générer le rapport de mission QWeb PDF.

## Tests

La suite contient actuellement 28 scénarios automatisés répartis entre :

- les règles métier CRM et Project ;
- les permissions Consultant/Responsable ;
- l’idempotence de la mission et des sous-tâches ;
- le formulaire public, CSRF, honeypot et validations ;
- les erreurs et réponses structurées Gemini simulées ;
- le registre de preuves ;
- l’action et le rendu HTML du rapport QWeb.

Exécution du connecteur sans appel réseau :

```bash
python -m unittest custom_addons.cyberdesk_ai.tests.test_gemini_connector
```

Exécution de la suite Odoo sur une base de test jetable :

```bash
odoo-bin -c /chemin/odoo.conf -d CyberDesk_QA \
  -u cyberdesk_ai --stop-after-init --test-enable \
  --test-tags /cyberdesk_ai
```

Les résultats déjà établis et leurs limites sont conservés dans [docs/VALIDATION.md](docs/VALIDATION.md) et [docs/VALIDATION_20261107.md](docs/VALIDATION_20261107.md).

## Limites connues

- CyberDesk qualifie et organise une demande ; il ne remplace pas les outils ni le travail d’un auditeur cybersécurité.
- Les recommandations Gemini sont préliminaires et doivent être relues.
- Le formulaire public ne constitue pas un canal d’urgence.
- La disponibilité, les quotas et les coûts Gemini dépendent du compte associé à la clé.
- Le rapport reprend les informations enregistrées dans Odoo ; il ne doit pas être présenté comme une preuve de tests non réalisés.
- La compatibilité a été développée pour Odoo 20 et doit être validée avant tout changement de version majeure.

## Documentation

- [Cahier des charges](docs/CAHIER_DES_CHARGES.md)
- [Conception et architecture](docs/CONCEPTION_ET_ARCHITECTURE.md)
- [Scénario de démonstration](docs/SCENARIO_DEMONSTRATION.md)
- [Guide de dépannage](docs/GUIDE_DEPANNAGE.md)
- [Progression du projet](docs/PROGRESSION.md)
- [Validation technique](docs/VALIDATION.md)
- [Validation finale](docs/VALIDATION_20261107.md)

## Auteur

Projet CyberDesk AI — Douaa EL ARIF<br>
Module Odoo 20 destiné à la démonstration, à l’examen et au portfolio.

---

Ce dépôt ne contient aucun secret, mot de passe, clé API ni donnée d’audit réelle.
