"""Prepare a local CyberDesk demonstration through an existing Odoo-shell ``env``.

Run only after installing cyberdesk_ai. The caller owns the transaction and must
call env.cr.commit() after success; this script never commits, sends email or
calls Gemini. Re-running preserves the progress of existing demonstration leads.
"""

import json
from collections import Counter
from datetime import timedelta

from odoo import fields


NAMESPACE = "cyberdesk_setup"
# Safety guard for this delivered demonstration. Change this constant explicitly
# only when preparing a named copy of the project on another instance.
EXPECTED_DATABASE = "CyberDesk"
SILENT_CONTEXT = {
    "tracking_disable": True,
    "mail_notrack": True,
    "mail_create_nosubscribe": True,
    "mail_create_nolog": True,
    "mail_auto_subscribe_no_notify": True,
    "mail_post_autofollow_author_skip": True,
    "mail_notify_force_send": False,
}


def bootstrap(shell_env):
    if shell_env.cr.dbname != EXPECTED_DATABASE:
        raise RuntimeError(
            f"Base active incorrecte : {shell_env.cr.dbname!r}. "
            f"Ouvrez un shell sur {EXPECTED_DATABASE!r} avant d'exécuter le bootstrap."
        )
    if "is_cyberdesk" not in shell_env["crm.lead"]._fields:
        raise RuntimeError("Installez le module cyberdesk_ai avant cette préparation.")

    setup_env = shell_env(su=True, context=dict(shell_env.context, **SILENT_CONTEXT))
    created = Counter()
    reused = Counter()
    notes = []
    data_model = setup_env["ir.model.data"]

    def bind(key, record):
        record.ensure_one()
        values = {"module": NAMESPACE, "name": key, "model": record._name,
                  "res_id": record.id, "noupdate": True}
        external_id = data_model.search([
            ("module", "=", NAMESPACE), ("name", "=", key),
        ], limit=1)
        if external_id:
            external_id.write(values)
        else:
            data_model.create(values)
        return record

    def ensure(key, model_name, values, domain=None, refresh=False):
        record = setup_env.ref(f"{NAMESPACE}.{key}", raise_if_not_found=False)
        if record:
            if record._name != model_name:
                raise RuntimeError(f"Identifiant {NAMESPACE}.{key} associé à un autre modèle.")
            record = record.exists()
        if not record and domain:
            record = setup_env[model_name].with_context(active_test=False).search(domain, limit=1)
        if not record:
            record = setup_env[model_name].create(values)
            created[model_name] += 1
        else:
            reused[model_name] += 1
            if refresh:
                record.write(values)
        return bind(key, record)

    company = setup_env["res.company"].browse(1).exists()
    if not company:
        raise RuntimeError("La société de développement n° 1 est introuvable.")
    country = setup_env["res.country"].search([("code", "=", "MA")], limit=1)
    company_values = {
        "name": "CyberDesk Consulting", "city": "Casablanca",
        "email": "contact@cyberdesk.example",
        "phone": False,
    }
    if country:
        company_values["country_id"] = country.id
    mad = setup_env["res.currency"].with_context(active_test=False).search([
        ("name", "=", "MAD"),
    ], limit=1)
    has_account_moves = (
        "account.move" in setup_env.registry
        and setup_env["account.move"].search_count([("company_id", "=", company.id)], limit=1)
    )
    if mad and not has_account_moves:
        if not mad.active:
            mad.write({"active": True})
        company_values["currency_id"] = mad.id
    elif mad and company.currency_id != mad:
        notes.append("Devise existante conservée : écritures comptables présentes.")
    company.write(company_values)
    bind("company", company)

    admin = setup_env.ref("base.user_admin").exists()
    if not admin or not admin.active:
        raise RuntimeError("Le compte administrateur existant doit être actif.")
    group_ids = []
    for xmlid in ("cyberdesk_ai.group_cyberdesk_user", "cyberdesk_ai.group_cyberdesk_manager",
                  "project.group_project_manager", "website.group_website_designer"):
        group = setup_env.ref(xmlid, raise_if_not_found=False)
        if not group:
            raise RuntimeError(f"Groupe requis introuvable : {xmlid}.")
        if group not in admin.group_ids:
            group_ids.append(fields.Command.link(group.id))
    french = setup_env["res.lang"].search([("code", "=", "fr_FR"), ("active", "=", True)], limit=1)
    admin_values = {"tz": "Africa/Casablanca"}
    if "action_id" in admin._fields:
        admin_values["action_id"] = setup_env.ref("cyberdesk_ai.action_cyberdesk_requests").id
    if group_ids:
        admin_values["group_ids"] = group_ids
    if company not in admin.company_ids:
        admin_values["company_ids"] = [fields.Command.link(company.id)]
    if french:
        admin_values["lang"] = french.code
    else:
        notes.append("Français non installé : langue actuelle conservée.")
    admin.write(admin_values)
    # Neither the administrator login nor its password is modified.
    setup_env = setup_env(user=admin, su=True,
                          context=dict(setup_env.context, lang=admin.lang, tz=admin.tz,
                                       allowed_company_ids=[company.id]))

    team_name = "Demandes d’audit CyberDesk"
    team = ensure("crm_team", "crm.team", {
        "name": team_name, "company_id": company.id, "user_id": admin.id,
        "use_leads": False, "use_opportunities": True,
    }, [("name", "=", team_name), ("company_id", "=", company.id)])
    crm_stages = []
    for sequence, (key, name, won) in enumerate((
        ("new", "Nouvelle demande", False), ("qualification", "Qualification", False),
        ("proposal", "Proposition envoyée", False), ("won", "Gagnée", True),
    ), start=1):
        crm_stages.append(ensure(f"crm_stage_{key}", "crm.stage", {
            "name": name, "sequence": sequence * 10, "is_won": won,
            "team_ids": [fields.Command.link(team.id)], "fold": False,
        }, [("name", "=", name), ("team_ids", "in", team.ids)]))

    project_name = "Missions de cybersécurité"
    project = ensure("missions_project", "project.project", {
        "name": project_name, "company_id": company.id,
        "user_id": admin.id, "privacy_visibility": "employees",
    }, [("name", "=", project_name), ("company_id", "=", company.id)])
    task_stages = []
    for sequence, (key, name, fold) in enumerate((
        ("planning", "À planifier", False), ("progress", "En cours", False),
        ("review", "En revue", False), ("done", "Terminée", True),
    ), start=1):
        task_stages.append(ensure(f"task_stage_{key}", "project.task.type", {
            "name": name, "sequence": sequence * 10, "fold": fold,
            "project_ids": [fields.Command.link(project.id)], "user_id": False,
        }, [("name", "=", name), ("project_ids", "in", project.ids)]))

    # Use the four agreed stages in this dedicated project; preserve stage records elsewhere.
    for sequence, stage in enumerate(task_stages, start=1):
        stage.sequence = sequence * 10
    project.type_ids = [fields.Command.set([stage.id for stage in task_stages])]

    parameters = setup_env["ir.config_parameter"]
    parameters.set_int("cyberdesk_ai.crm_team_id", team.id)
    parameters.set_int("cyberdesk_ai.project_id", project.id)
    if not parameters.get_str("cyberdesk_ai.gemini_model"):
        from odoo.addons.cyberdesk_ai.services.gemini_service import DEFAULT_MODEL
        parameters.set_str("cyberdesk_ai.gemini_model", DEFAULT_MODEL)
    # Do not change the key, an existing automation preference, or the cron.

    today = fields.Date.context_today(admin)
    scenarios = (
        {
            "key": "alpha", "company": "Client Alpha",
            "email": "audit@alpha.cyberdesk.example", "contact": "Amine Exemple",
            "title": "Client Alpha — Test d’intrusion Web",
            "service": "web", "urgency": "high", "days": 7, "risk": "high",
            "scope": "Application Web de démonstration, espace client et API de préproduction.",
            "constraints": "Intervention sur préproduction uniquement ; aucun test destructif ; rapport avant la mise en production.",
            "need": "Le client fictif prépare une mise en production dans sept jours. Il signale un soupçon d’accès non autorisé à un compte de test et souhaite un test d’intrusion Web. Ces éléments sont des données de scénario saisies manuellement, pas des conclusions d’IA.",
        },
        {
            "key": "beta", "company": "Client Beta",
            "email": "audit@beta.cyberdesk.example", "contact": "Salma Exemple",
            "title": "Client Beta — Audit réseau planifié",
            "service": "network", "urgency": "low", "days": 30, "risk": "low",
            "scope": "Réseau fictif de vingt postes, un pare-feu et deux points d’accès Wi-Fi.",
            "constraints": "Collecte et entretiens à planifier en dehors des heures de pointe.",
            "need": "Le client fictif souhaite une revue préventive de sa segmentation réseau et de ses configurations. Aucun incident n’est signalé ; le risque faible est une hypothèse métier de démonstration renseignée manuellement.",
        },
        {
            "key": "gamma", "company": "Client Gamma",
            "email": "audit@gamma.cyberdesk.example", "contact": "Youssef Exemple",
            "title": "Client Gamma — Audit de conformité à préciser",
            "service": "compliance", "urgency": "medium", "days": 14, "risk": "unknown",
            "scope": "À préciser avec le client : référentiel et systèmes concernés non communiqués.",
            "constraints": "Le référentiel demandé, le périmètre exact et les disponibilités restent à confirmer.",
            "need": "Le client fictif demande un audit de conformité avant une échéance dans quatorze jours, sans indiquer le référentiel ni le périmètre. La demande est volontairement incomplète et doit être qualifiée par le responsable.",
        },
    )
    leads = []
    for scenario in scenarios:
        partner = ensure(f"partner_{scenario['key']}", "res.partner", {
            "name": scenario["company"], "is_company": True, "email": scenario["email"],
            "city": "Casablanca", "country_id": country.id if country else False,
            "company_id": company.id,
        }, [("email", "=", scenario["email"]), ("company_id", "=", company.id)])
        lead = ensure(f"lead_{scenario['key']}", "crm.lead", {
            "name": scenario["title"], "type": "opportunity", "company_id": company.id,
            "partner_id": partner.id, "partner_name": partner.name,
            "contact_name": scenario["contact"], "email_from": scenario["email"],
            "user_id": admin.id, "team_id": team.id, "stage_id": crm_stages[0].id,
            "description": "<p><strong>DÉMONSTRATION — demande fictive, saisie manuelle.</strong></p><p>" + scenario["need"] + "</p>",
            "is_cyberdesk": True, "cyberdesk_service_type": scenario["service"],
            "cyberdesk_declared_urgency": scenario["urgency"],
            "cyberdesk_deadline": today + timedelta(days=scenario["days"]),
            "cyberdesk_scope": scenario["scope"], "cyberdesk_constraints": scenario["constraints"],
            "cyberdesk_risk_level": scenario["risk"], "cyberdesk_ai_state": "pending",
        }, [("name", "=", scenario["title"]), ("company_id", "=", company.id)])
        leads.append(lead)

    manual_lead = leads[0].with_user(admin).with_context(**SILENT_CONTEXT)
    mission = manual_lead.cyberdesk_project_task_id.exists()
    if not mission:
        # Genuine human validation from the administrator, never a fabricated AI result.
        manual_lead.write({"cyberdesk_validated_priority": "high"})
        manual_lead.action_cyberdesk_validate_priority()
        manual_lead.action_cyberdesk_create_mission()
        mission = manual_lead.cyberdesk_project_task_id
        mission.write({"stage_id": task_stages[0].id})
        created["project.task"] += 1
    else:
        reused["project.task"] += 1
    bind("manual_demo_mission", mission)

    website = setup_env.ref(f"{NAMESPACE}.website", raise_if_not_found=False)
    website = website.exists() if website else setup_env["website"]
    if not website:
        website = setup_env["website"].search([("company_id", "=", company.id)], order="id", limit=1)
    if not website:
        raise RuntimeError("Installez Website et créez le site de la société avant cette préparation.")
    website_values = {"name": "CyberDesk", "company_id": company.id}
    if "homepage_url" in website._fields:
        website_values["homepage_url"] = "/cyberdesk"
    if french:
        website_values.update({"language_ids": [fields.Command.link(french.id)], "default_lang_id": french.id})
    website.write(website_values)
    layout_view = setup_env.ref("cyberdesk_ai.website_cyberdesk_layout", raise_if_not_found=False)
    if layout_view:
        layout_view.website_id = website.id
    bind("website", website)
    root_menu = website.menu_id
    if not root_menu:
        root_menu = ensure("website_root_menu", "website.menu", {
            "name": "CyberDesk", "url": "/", "website_id": website.id,
        })
    for key, name, url, sequence in (
        ("home", "Accueil CyberDesk", "/cyberdesk", 5),
        ("request", "Demander un audit", "/demander-un-audit", 10),
    ):
        ensure(f"website_menu_{key}", "website.menu", {
            "name": name, "url": url, "parent_id": root_menu.id,
            "website_id": website.id, "sequence": sequence,
        }, [("website_id", "=", website.id), ("url", "=", url), ("parent_id", "=", root_menu.id)])

    result = {
        "database": setup_env.cr.dbname, "company_id": company.id,
        "admin_user_id": admin.id, "crm_team_id": team.id, "project_id": project.id,
        "crm_stage_ids": [stage.id for stage in crm_stages],
        "task_stage_ids": [stage.id for stage in task_stages],
        "demo_lead_ids": [lead.id for lead in leads], "manual_mission_id": mission.id,
        "website_id": website.id, "created": dict(created), "reused": dict(reused),
        "gemini_called": False, "transaction": "commit requis par le shell appelant", "notes": notes,
    }
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return result


BOOTSTRAP_RESULT = bootstrap(env)
