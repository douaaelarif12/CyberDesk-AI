# Sauvegarde locale CyberDesk

Une sauvegarde Odoo au format ZIP a été créée après la démonstration Delta.
Elle contient `dump.sql`, `manifest.json` et les fichiers `filestore/`.

Cette sauvegarde date du **5 novembre 2026**. Elle précède la configuration de la clé Gemini et les analyses réelles du 6 novembre : ces changements ne sont donc pas inclus dans ce ZIP. Une nouvelle sauvegarde de la base actuelle inclurait aussi la clé enregistrée dans ses paramètres ; elle doit rester privée.

- Fichier privé : `C:\Users\pc dell\Documents\ChatGPT\odoo\.odoo-repair\CyberDesk-functional-20261105-232130.zip`
- Taille : 7176708 octets
- SHA-256 : `e47bc3372fdd13457c31c497790882ed56b0c82da59455ccccb75bec998ce4bf`
- Pièces du filestore : 87 fichiers
- Contrôle : intégrité de l’archive, présence du SQL et du module dans le manifeste vérifiées.

Cette archive contient les données et comptes de la base. Elle reste dans `.odoo-repair`, exclue de Git et de l’archive de code à partager. Les fichiers Python du module se trouvent dans l’archive de code séparée ; ils doivent être disponibles sur l’instance de restauration.

Pour restaurer, utiliser le gestionnaire de bases d’une instance Odoo20 de test, sélectionner ce ZIP et donner **un nouveau nom de base**. Ne pas remplacer la base de travail. Sur cette installation, `db_name = CyberDesk` limite le site principal à sa base ; la base restaurée doit être ouverte par une configuration ou un processus de test distinct.

La vérification effectuée porte sur le contenu et l’intégrité de l’archive. Cette sauvegarde ZIP finale n’a pas été restaurée dans une nouvelle base ; les tests automatisés ont utilisé une base QA restaurée depuis une sauvegarde antérieure.
