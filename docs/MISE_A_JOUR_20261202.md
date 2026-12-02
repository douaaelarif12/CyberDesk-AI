# Mise à jour du 2 décembre 2026

## Modifications du module

- Ajout automatique de descriptions aux six sous-tâches standard d'une mission, avec les consignes de travail, le nom de la mission et du client.
- Génération d'une description pour une sous-tâche ajoutée manuellement à une mission CyberDesk, y compris lorsque la mission parente provient du contexte Odoo.
- Conservation des descriptions personnalisées et de l'avancement. Les champs HTML visuellement vides peuvent être complétés sans recréer de sous-tâche.
- Liste des demandes : orange pour un score de 60 à 79 et rouge à partir de 80. Les catégories de priorité métier gardent leurs seuils existants.
- Adaptation du tableau de bord à l'API réactive d'Odoo 20 et aux accès explicites à l'état du composant.

Les descriptions utilisent des textes locaux. Leur génération ne consomme pas le quota Gemini et ne constitue pas un résultat d'audit.

## Vérifications réalisées

Une vérification transactionnelle dans un shell Odoo a confirmé la création des six descriptions, la conservation d'un texte manuel, la prise en charge d'un champ HTML vide et l'absence de doublons. La création manuelle depuis une mission, les valeurs du contexte et l'échappement des noms ont également été contrôlés. Les enregistrements de ces essais ont été annulés.

Sur l'installation de démonstration, six descriptions manquantes ont été ajoutées et dix-neuf descriptions existantes ont été conservées. La liste des demandes et ses conditions de couleur ont été contrôlées par l'interface HTTP Odoo.

## Installation de la mise à jour

Mettre à jour les fichiers du module, redémarrer Odoo pour charger le code Python, puis mettre à jour le module `cyberdesk_ai` pour charger les vues et les ressources. La configuration Gemini se renseigne dans les paramètres de chaque instance.

Ce dépôt contient le code et la documentation. Les comptes, mots de passe, clés API, demandes, affectations et fichiers de preuve de l'instance locale restent dans la base PostgreSQL et le stockage Odoo. Les scripts temporaires d'intervention et les sauvegardes ne font pas partie de la publication.
