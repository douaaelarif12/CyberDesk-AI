# CyberDesk AI — Corrections des limites du 7 novembre 2026

Ces changements ont été réalisés dans une copie de travail. Ils doivent être installés et validés sur une base QA avant toute mise à jour de la base principale.

## Limites corrigées dans le code

- Le bootstrap refuse désormais de s'exécuter si `env.cr.dbname` n'est pas exactement `CyberDesk`. Cette protection évite une exécution accidentelle sur `Atlas_tech` ou une autre base.
- Une contrainte SQL Odoo 20 garantit qu'une demande CyberDesk ne peut être liée qu'à une seule tâche Project.
- Un test d'intégration supplémentaire vérifie que l'analyse automatique reste volontaire et traite au maximum cinq demandes par passage.
- `scripts/evaluate_gemini_cases.py` prépare l'évaluation reproductible des douze cas. Le mode `--dry-run` vérifie le jeu sans réseau. Les appels réels exigent une clé fournie par variable d'environnement et l'option explicite `--confirm-real-calls`.
- La version du module passe à `20.0.1.1.0`.

## Contrôles exécutés dans la copie

- Compilation Python du module et des scripts : réussie.
- Quatre tests autonomes du connecteur Gemini : réussis.
- Lecture du jeu d'évaluation : douze cas E01 à E12 reconnus en mode `--dry-run`.

## Contrôles encore nécessaires

L'installation Odoo 20 et PostgreSQL utilisée par le binôme ne sont pas disponibles dans l'environnement actuel. Les actions suivantes n'ont donc pas été présentées comme réussies :

1. sauvegarder la base et le filestore actuels ;
2. vérifier que la base QA ne contient pas déjà plusieurs tâches pour une même demande ;
3. mettre à jour `cyberdesk_ai` sur la base QA ;
4. exécuter toute la suite Odoo, y compris le nouveau test du cron ;
5. vérifier manuellement le parcours Web, CRM et Project ;
6. exécuter les douze appels Gemini avec l'accord du propriétaire de la clé ;
7. tester une seule demande automatique contrôlée, puis désactiver l'option ;
8. seulement après ces contrôles, mettre à jour la base principale.

## Précontrôle de l'unicité

Avant la mise à jour du module, rechercher les doublons dans un shell Odoo :

```python
from collections import Counter
tasks = env['project.task'].search([('cyberdesk_lead_id', '!=', False)])
counts = Counter(task.cyberdesk_lead_id.id for task in tasks)
print({lead_id: count for lead_id, count in counts.items() if count > 1})
```

Le résultat doit être vide. Ne supprimer aucune mission automatiquement : tout doublon doit être examiné et résolu avec le responsable.

## Commandes d'évaluation Gemini

Validation locale sans réseau :

```powershell
python scripts/evaluate_gemini_cases.py --dry-run
```

Évaluation réelle après validation humaine des douze textes :

```powershell
$env:GEMINI_API_KEY = Read-Host 'Clé Gemini temporaire'
python scripts/evaluate_gemini_cases.py --confirm-real-calls --output tmp/gemini_evaluation_results.json
Remove-Item Env:GEMINI_API_KEY
```

La clé ne doit jamais être ajoutée au dépôt, au rapport ou aux captures.
