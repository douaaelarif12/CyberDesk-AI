from datetime import datetime, time

from markupsafe import Markup, escape
import pytz

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError
from odoo.tools import clean_context
from odoo.tools.mail import html2plaintext, is_html_empty

from ..services.gemini_service import (
    DECLARED_RISKS, DEFAULT_MODEL, GeminiError, analyze_request, calculate_priority, effective_risk_level,
)


SERVICE_SELECTION = [
    ("web", "Audit / test d'intrusion Web"),
    ("network", "Audit de sécurité réseau"),
    ("compliance", "Audit de conformité"),
    ("other", "Autre prestation"),
    ("unknown", "À préciser"),
]
SERVICE_PRICES = {
    "web": 15000.0,
    "network": 12000.0,
    "compliance": 10000.0,
    "other": 0.0,
    "unknown": 0.0,
}
STAGE_PROBABILITIES = {
    "Nouvelle demande": 20.0,
    "Qualification": 40.0,
    "Proposition envoyée": 65.0,
    "Demande acceptée": 90.0,
    "Demande refusée": 0.0,
}
PRIORITY_SELECTION = [("normal", "Normale"), ("medium", "Moyenne"), ("high", "Élevée")]
DECLARED_RISK_SELECTION = [(key, label) for key, (label, _level) in DECLARED_RISKS.items()]
# Pipeline milestones reached by the protected actions (forward moves only).
STAGE_AFTER_VALIDATION = "Qualification"
STAGE_AFTER_MISSION = "Demande acceptée"
CYBERDESK_MISSION_SUBTASK_NAMES = (
    "Cadrage et validation du périmètre",
    "Vérification de l’authentification et des contrôles d’accès",
    "Test du formulaire public de demande d’audit",
    "Revue des permissions CRM et Project",
    "Vérification de l’intégration Gemini et de la protection des secrets",
    "Synthèse des résultats et rapport final",
)
CYBERDESK_MISSION_SUBTASK_DESCRIPTIONS = dict(zip(CYBERDESK_MISSION_SUBTASK_NAMES, (
    "Définir avec le client les objectifs, les systèmes concernés et les limites des vérifications. Confirmer les contraintes, les échéances et les autorisations avant toute intervention. Préparer une fiche de cadrage validée qui servira de référence pendant la mission.",
    "Vérifier les parcours de connexion et les autorisations des différents profils dans le périmètre convenu. Contrôler qu’un utilisateur accède uniquement aux fonctions et informations autorisées. Consigner les observations et les corrections proposées dans une fiche de vérification accompagnée de preuves.",
    "Vérifier les champs obligatoires, les messages de validation et la confirmation d’envoi du formulaire. Contrôler que les informations saisies créent correctement une demande dans le CRM. Préparer un compte rendu des scénarios essayés et des éventuels écarts à transmettre au responsable.",
    "Contrôler les droits du consultant et du responsable sur les demandes d’audit, les missions et les sous-tâches. Vérifier la visibilité des dossiers et les actions autorisées pour chaque profil. Documenter les résultats attendus et observés, puis proposer les corrections nécessaires aux accès.",
    "Vérifier le modèle Gemini et l’accès réservé aux paramètres de la clé API. Contrôler une réponse valide ainsi que le traitement des erreurs de connexion ou de quota. Préparer une fiche de contrôle du fonctionnement observé sans inclure de clé ni d’information confidentielle.",
    "Rassembler les observations, les recommandations et les documents de preuve produits pendant la mission. Vérifier leur cohérence avec le périmètre convenu et préciser les points restant à traiter. Préparer le rapport final, puis le soumettre au responsable pour revue avant la clôture.",
)))


def cyberdesk_subtask_description(name, mission):
    """Describe planned work using escaped mission context, without an AI call."""
    instructions = CYBERDESK_MISSION_SUBTASK_DESCRIPTIONS.get(name) or (
        "Réaliser le travail prévu par cette sous-tâche dans le périmètre autorisé de la mission. "
        "Consigner les observations, joindre les preuves utiles et signaler au responsable les points à traiter. "
        "Soumettre le compte rendu pour revue avant de terminer la sous-tâche."
    )
    return Markup(
        "<p><strong>Sous-tâche :</strong> %s</p>"
        "<p><strong>Mission :</strong> %s<br/><strong>Client :</strong> %s</p>"
        "<p><strong>Travail à réaliser</strong></p><p>%s</p>"
    ) % (escape(name or "Sous-tâche"), escape(mission.name),
         escape(cyberdesk_client_name(mission) or "À préciser avec le responsable"), escape(instructions))


def cyberdesk_client_name(mission):
    """Client shown on a mission: linked contact first, else the company named in the request."""
    lead = mission.cyberdesk_lead_id or mission.parent_id.cyberdesk_lead_id
    return mission.partner_id.display_name or (lead and (lead.partner_name or lead.contact_name)) or ""


SOURCE_FIELDS = {
    "description", "cyberdesk_service_type", "cyberdesk_declared_urgency", "cyberdesk_declared_risk",
    "cyberdesk_deadline", "cyberdesk_scope", "cyberdesk_constraints",
}
VALIDATION_INPUT_FIELDS = SOURCE_FIELDS | {"cyberdesk_risk_level", "cyberdesk_validated_priority"}
# A Python-only capability: a public RPC context cannot impersonate an AI write.
_AI_WRITE_TOKEN = object()
_MISSION_WRITE_TOKEN = object()
AI_RESULT_FIELDS = {
    "cyberdesk_summary", "cyberdesk_recommendations", "cyberdesk_missing_info",
    "cyberdesk_risks", "cyberdesk_analysis_date", "cyberdesk_ai_error",
}


class CrmLead(models.Model):
    _inherit = "crm.lead"

    is_cyberdesk = fields.Boolean("Demande CyberDesk", default=False, index=True, copy=False)
    cyberdesk_service_type = fields.Selection(SERVICE_SELECTION, string="Prestation", default="unknown", tracking=True)
    cyberdesk_declared_urgency = fields.Selection(
        [("low", "Faible"), ("medium", "Moyenne"), ("high", "Élevée")],
        string="Urgence déclarée", tracking=True,
    )
    cyberdesk_deadline = fields.Date("Échéance souhaitée", tracking=True)
    cyberdesk_declared_risk = fields.Selection(
        DECLARED_RISK_SELECTION, string="Incident ou risque déclaré", default="unknown", required=True,
        tracking=True, help="Réponse du client : incident en cours, faiblesse soupçonnée ou rien de connu.",
    )
    cyberdesk_scope = fields.Text("Périmètre concerné")
    cyberdesk_constraints = fields.Text("Contraintes exprimées")
    cyberdesk_ai_state = fields.Selection(
        [("pending", "À analyser"), ("processing", "En cours"),
         ("done", "Analysée"), ("error", "En erreur")],
        string="État de l'analyse IA", default="pending", required=True, index=True, copy=False,
    )
    cyberdesk_summary = fields.Text("Résumé IA", copy=False)
    cyberdesk_recommendations = fields.Text("Recommandations préliminaires", copy=False)
    cyberdesk_missing_info = fields.Text("Informations à compléter", copy=False)
    cyberdesk_risks = fields.Text("Risques signalés par le client", copy=False)
    cyberdesk_risk_level = fields.Selection(
        [("unknown", "Inconnu"), ("low", "Faible"), ("medium", "Modéré"), ("high", "Élevé")],
        string="Niveau des risques signalés", default="unknown", copy=False,
    )
    cyberdesk_score = fields.Integer("Score de priorité /100", compute="_compute_cyberdesk_score", store=True, index=True)
    cyberdesk_proposed_priority = fields.Selection(
        PRIORITY_SELECTION, string="Priorité proposée", compute="_compute_cyberdesk_score", store=True, index=True,
    )
    cyberdesk_score_details = fields.Text("Détail du calcul", compute="_compute_cyberdesk_score", store=True)
    cyberdesk_needs_review = fields.Boolean("Informations à vérifier", compute="_compute_cyberdesk_needs_review", store=True)
    cyberdesk_validated_priority = fields.Selection(PRIORITY_SELECTION, string="Priorité validée", tracking=True, copy=False)
    cyberdesk_priority_validated = fields.Boolean("Priorité validée par le responsable", default=False, copy=False, tracking=True)
    cyberdesk_analysis_date = fields.Datetime("Dernière analyse IA", copy=False)
    cyberdesk_ai_error = fields.Text("Erreur d'analyse", copy=False)
    cyberdesk_project_task_id = fields.Many2one("project.task", string="Mission associée", ondelete="set null", copy=False)

    @api.model
    def _read_group_stage_ids(self, stages, domain):
        if not self.env.context.get("cyberdesk_only"):
            return super()._read_group_stage_ids(stages, domain)
        team_id = self.env["ir.config_parameter"].sudo().get_int("cyberdesk_ai.crm_team_id", 0)
        # Search as the caller: a configured team from an inaccessible company
        # must not cause its stages to appear in this pipeline.
        team = self.env["crm.team"].search([("id", "=", team_id)], limit=1)
        stage_domain = [("id", "in", stages.ids)]
        if team:
            stage_domain = ["|", ("id", "in", stages.ids), ("team_ids", "in", team.ids)]
        # Existing groups are retained even if an older request still uses a
        # global stage; expanding empty global columns is CyberDesk-specific.
        return self.env["crm.stage"].search(stage_domain, order=stages._order)

    @api.depends(
        "is_cyberdesk", "cyberdesk_declared_urgency", "cyberdesk_risk_level",
        "cyberdesk_declared_risk", "cyberdesk_deadline",
    )
    def _compute_cyberdesk_score(self):
        for lead in self:
            if lead.is_cyberdesk:
                score, priority, details = calculate_priority(
                    lead.cyberdesk_declared_urgency,
                    effective_risk_level(lead.cyberdesk_risk_level, lead.cyberdesk_declared_risk),
                    lead.cyberdesk_deadline,
                    today=fields.Date.context_today(lead),
                )
                lead.cyberdesk_score = score
                lead.cyberdesk_proposed_priority = priority
                lead.cyberdesk_score_details = details
            else:
                lead.cyberdesk_score = 0
                lead.cyberdesk_proposed_priority = "normal"
                lead.cyberdesk_score_details = False

    @api.depends(
        "is_cyberdesk", "cyberdesk_ai_state", "cyberdesk_risk_level", "cyberdesk_missing_info",
        "cyberdesk_service_type", "cyberdesk_declared_urgency", "cyberdesk_declared_risk",
    )
    def _compute_cyberdesk_needs_review(self):
        for lead in self:
            lead.cyberdesk_needs_review = bool(lead.is_cyberdesk and (
                lead.cyberdesk_ai_state != "done"
                or effective_risk_level(lead.cyberdesk_risk_level, lead.cyberdesk_declared_risk) == "unknown"
                or lead.cyberdesk_service_type == "unknown"
                or not lead.cyberdesk_declared_urgency
                or lead.cyberdesk_missing_info
            ))

    def _cyberdesk_check_protected_values(self, vals, creating=False):
        if "cyberdesk_project_task_id" in vals and (
            not creating or vals["cyberdesk_project_task_id"]
        ) and self.env.context.get("cyberdesk_mission_write") is not _MISSION_WRITE_TOKEN:
            raise AccessError(_("Le lien de mission est géré uniquement par l'action Créer la mission."))
        internal = self.env.context.get("cyberdesk_analysis_write") is _AI_WRITE_TOKEN
        output_change = any(
            key in vals and (not creating or vals[key] not in (None, False, ""))
            for key in AI_RESULT_FIELDS
        )
        state_change = "cyberdesk_ai_state" in vals and not (
            creating and vals["cyberdesk_ai_state"] == "pending"
        )
        risk_change = "cyberdesk_risk_level" in vals and not (
            creating and vals["cyberdesk_risk_level"] in (None, False, "unknown")
        )
        privileged = (
            vals.get("cyberdesk_priority_validated")
            or vals.get("cyberdesk_validated_priority")
            or (not internal and (output_change or state_change or risk_change))
        )
        if privileged and not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_manager"):
            raise AccessError(_("Seul un responsable CyberDesk peut corriger l'analyse, modifier le risque ou valider une priorité."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._cyberdesk_check_protected_values(vals, creating=True)
            if vals.get("is_cyberdesk") and "expected_revenue" not in vals:
                vals["expected_revenue"] = SERVICE_PRICES.get(
                    vals.get("cyberdesk_service_type", "unknown"), 0.0,
                )
        return super().create(vals_list)

    def write(self, vals):
        self._cyberdesk_check_protected_values(vals)
        internal = self.env.context.get("cyberdesk_analysis_write") is _AI_WRITE_TOKEN
        if "stage_id" in vals and "probability" not in vals:
            cyberdesk_leads = self.filtered("is_cyberdesk")
            stage = self.env["crm.stage"].browse(vals["stage_id"]).exists()
            if cyberdesk_leads and stage:
                probability = 100.0 if stage.is_won else STAGE_PROBABILITIES.get(stage.name)
                if probability is not None:
                    super(CrmLead, cyberdesk_leads).write({"probability": probability})
        if "cyberdesk_service_type" in vals and "expected_revenue" not in vals:
            cyberdesk_leads = self.filtered("is_cyberdesk")
            if cyberdesk_leads:
                super(CrmLead, cyberdesk_leads).write({
                    "expected_revenue": SERVICE_PRICES.get(vals["cyberdesk_service_type"], 0.0),
                })
        if VALIDATION_INPUT_FIELDS.intersection(vals) and not internal:
            cyberdesk_leads = self.filtered("is_cyberdesk")
            if cyberdesk_leads:
                reset_vals = {
                    "cyberdesk_priority_validated": False,
                    "cyberdesk_validated_priority": False,
                }
                if SOURCE_FIELDS.intersection(vals):
                    reset_vals.update({"cyberdesk_ai_state": "pending", "cyberdesk_ai_error": False})
                # Keep previous analysis visible for comparison, clearly marked as stale.
                super(CrmLead, cyberdesk_leads).write(reset_vals)
        return super().write(vals)

    def _cyberdesk_check_request(self):
        self.ensure_one()
        self.check_access("write")
        if not self.is_cyberdesk or not self.active:
            raise UserError(_("Cette action nécessite une demande CyberDesk active."))
        if not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_user"):
            raise AccessError(_("Vous devez disposer du rôle utilisateur CyberDesk."))

    def _cyberdesk_check_manager(self):
        self._cyberdesk_check_request()
        if not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_manager"):
            raise AccessError(_("Cette action est réservée au responsable CyberDesk."))

    def _cyberdesk_advance_stage(self, stage_name):
        """Move the request forward to a named pipeline stage of its team.

        Never moves backwards, never leaves a won or refused request and does
        nothing when the pipeline has no stage with that name.
        """
        self.ensure_one()
        current = self.stage_id
        if not self.active or current.is_won or current.name == "Demande refusée":
            return
        domain = [("name", "=", stage_name)]
        if self.team_id:
            domain += ["|", ("team_ids", "=", False), ("team_ids", "in", self.team_id.ids)]
        target = self.env["crm.stage"].search(domain, order="sequence, id", limit=1)
        if target and target != current and (not current or target.sequence > current.sequence):
            self.write({"stage_id": target.id})

    def _cyberdesk_ensure_customer(self):
        """Link the client named in the request: company, then its contact person.

        Runs from the manager's mission action, not from the public form, so
        that unreviewed submissions never create contacts.
        """
        self.ensure_one()
        if self.partner_id or not (self.partner_name or self.contact_name):
            return self.partner_id
        # The CRM form passes defaults such as default_type="opportunity" in the
        # context; they must not leak into the new contacts (res.partner.type).
        Partner = self.env["res.partner"].with_context(clean_context(self.env.context))
        company = Partner
        if self.partner_name:
            company = Partner.search([
                ("parent_id", "=", False), ("name", "=", self.partner_name),
                ("company_id", "in", [False, self.company_id.id]),
            ], limit=1) or Partner.create({
                "name": self.partner_name, "company_id": self.company_id.id or False,
            })
        partner = company
        if self.contact_name:
            partner = Partner.search([
                ("parent_id", "=", company.id), ("name", "=", self.contact_name),
            ], limit=1) if company else Partner
            partner = partner or Partner.create({
                "name": self.contact_name, "parent_id": company.id or False,
                "email": self.email_from or False, "phone": self.phone or False,
                "company_id": self.company_id.id or False, "type": "contact",
            })
        # partner_id is not a protected field; the request keeps its own copy of names.
        self.write({"partner_id": partner.id})
        return partner

    @staticmethod
    def _cyberdesk_notification(title, message, kind="success"):
        return {
            "type": "ir.actions.client", "tag": "display_notification",
            "params": {
                "title": title, "message": message, "type": kind,
                "sticky": kind == "danger", "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def _cyberdesk_analyze_one(self, timeout=40):
        self.ensure_one()
        self = self.with_context(cyberdesk_analysis_write=_AI_WRITE_TOKEN)
        config = self.env["ir.config_parameter"].sudo()
        api_key = config.get_str("cyberdesk_ai.gemini_api_key", "")
        model = config.get_str("cyberdesk_ai.gemini_model", DEFAULT_MODEL)
        if not api_key.strip():
            self.write({
                "cyberdesk_ai_state": "error",
                "cyberdesk_ai_error": _("Configurez la clé Gemini dans les paramètres CyberDesk AI. Aucune donnée n'a été envoyée."),
            })
            return False
        text = html2plaintext(self.description or "").strip()
        if not text and not self.cyberdesk_scope:
            self.write({
                "cyberdesk_ai_state": "error",
                "cyberdesk_ai_error": _("Ajoutez une description du besoin ou un périmètre avant l'analyse."),
            })
            return False
        self.write({
            "cyberdesk_ai_state": "processing", "cyberdesk_ai_error": False,
            "cyberdesk_priority_validated": False, "cyberdesk_validated_priority": False,
        })
        try:
            analysis = analyze_request(api_key, model, {
                "description": text,
                "scope": self.cyberdesk_scope,
                "constraints": self.cyberdesk_constraints,
                "service_type": self.cyberdesk_service_type,
                "urgency": self.cyberdesk_declared_urgency,
                "declared_risk": self.cyberdesk_declared_risk,
                "deadline": fields.Date.to_string(self.cyberdesk_deadline) if self.cyberdesk_deadline else None,
                "today": fields.Date.to_string(fields.Date.context_today(self)),
            }, timeout=timeout)
        except GeminiError as exc:
            self.write({"cyberdesk_ai_state": "error", "cyberdesk_ai_error": str(exc)})
            return False
        values = {
            "cyberdesk_ai_state": "done",
            "cyberdesk_summary": analysis["summary"],
            "cyberdesk_risk_level": analysis["risk_level"],
            "cyberdesk_risks": "\n".join(f"• {item}" for item in analysis["risks"]),
            "cyberdesk_recommendations": "\n".join(f"• {item}" for item in analysis["recommendations"]),
            "cyberdesk_missing_info": "\n".join(f"• {item}" for item in analysis["missing_info"]),
            "cyberdesk_analysis_date": fields.Datetime.now(),
            "cyberdesk_ai_error": False,
        }
        # Explicitly supplied client data always take precedence over AI extraction.
        if self.cyberdesk_service_type in (False, "unknown"):
            values["cyberdesk_service_type"] = analysis["service_type"]
        if not self.cyberdesk_declared_urgency and analysis["declared_urgency"] != "unknown":
            values["cyberdesk_declared_urgency"] = analysis["declared_urgency"]
        if not self.cyberdesk_deadline and analysis["deadline"]:
            values["cyberdesk_deadline"] = analysis["deadline"]
        if not self.cyberdesk_scope:
            values["cyberdesk_scope"] = analysis["scope"] or False
        if not self.cyberdesk_constraints:
            values["cyberdesk_constraints"] = analysis["constraints"] or False
        self.write(values)
        return True

    def action_cyberdesk_analyze(self):
        self._cyberdesk_check_request()
        lead = self.try_lock_for_update()
        if not lead:
            return self._cyberdesk_notification(_("Analyse occupée"), _("Cette demande est déjà en cours de traitement. Réessayez dans quelques instants."), "warning")
        lead.invalidate_recordset()
        success = lead._cyberdesk_analyze_one()
        if success:
            return self._cyberdesk_notification(_("Analyse terminée"), _("Vérifiez les informations extraites et faites valider la priorité par le responsable."))
        return self._cyberdesk_notification(_("Analyse non réalisée"), lead.cyberdesk_ai_error, "danger")

    def action_cyberdesk_validate_priority(self):
        self._cyberdesk_check_manager()
        self = self.try_lock_for_update()
        if not self:
            raise UserError(_("Cette demande est en cours de traitement. Attendez avant de valider sa priorité."))
        self.invalidate_recordset()
        if self.cyberdesk_ai_state == "processing":
            raise UserError(_("Attendez la fin de l'analyse avant de valider la priorité."))
        priority = self.cyberdesk_validated_priority or self.cyberdesk_proposed_priority
        self.write({
            "cyberdesk_validated_priority": priority,
            "cyberdesk_priority_validated": True,
            "priority": {"normal": "0", "medium": "1", "high": "3"}[priority],
        })
        # Internal note only: no followers are added and no external email is sent.
        self.with_context(mail_post_autofollow=False).message_post(
            body=_("Priorité CyberDesk validée par le responsable : %s.", dict(PRIORITY_SELECTION)[priority]),
            subtype_xmlid="mail.mt_note",
            partner_ids=[], notify_skip_followers=True,
        )
        self._cyberdesk_advance_stage(STAGE_AFTER_VALIDATION)
        return self._cyberdesk_notification(_("Priorité validée"), _("La demande peut maintenant être transformée en mission."))

    def _cyberdesk_mission_description(self):
        self.ensure_one()
        def safe(value, fallback="À préciser"):
            return escape(str(value or fallback)).replace("\n", Markup("<br/>"))

        client = self.partner_id.display_name or self.partner_name
        service = dict(SERVICE_SELECTION).get(self.cyberdesk_service_type)
        priority = dict(PRIORITY_SELECTION).get(self.cyberdesk_validated_priority)
        raw_need = html2plaintext(self.description or "")
        need_text = raw_need
        if "*Besoin exprimé*" in raw_need:
            need_text = raw_need.split("*Besoin exprimé*", 1)[1]
        if "*Périmètre concerné*" in need_text:
            need_text = need_text.split("*Périmètre concerné*", 1)[0]
        need_text = need_text.strip()
        output = Markup("""
            <div style="border:1px solid #d8e3e7;border-radius:12px;overflow:hidden;background:#fff">
              <div style="padding:22px 24px;background:#123746;color:#fff">
                <div style="font-size:12px;letter-spacing:1.2px;text-transform:uppercase;color:#9fe3ce">Mission CyberDesk AI</div>
                <h2 style="margin:6px 0 0;color:#fff">%s</h2>
              </div>
              <div style="padding:18px 24px">
                <table style="width:100%%;border-collapse:separate;border-spacing:8px;table-layout:fixed">
                  <tr>
                    <td style="padding:13px;background:#eef8f5;border-radius:8px"><small>Priorité validée</small><br/><strong>%s</strong></td>
                    <td style="padding:13px;background:#eef5fa;border-radius:8px"><small>Score Python</small><br/><strong>%s/100</strong></td>
                    <td style="padding:13px;background:#f4f0fa;border-radius:8px"><small>Analyse Gemini</small><br/><strong>%s</strong></td>
                  </tr>
                </table>
                <table style="width:100%%;margin:12px 0 18px;border-collapse:collapse">
                  <tr><td style="padding:9px;border-bottom:1px solid #e5ecef;width:26%%"><strong>Référence CRM</strong></td><td style="padding:9px;border-bottom:1px solid #e5ecef">CyberDesk #%s</td></tr>
                  <tr><td style="padding:9px;border-bottom:1px solid #e5ecef"><strong>Client</strong></td><td style="padding:9px;border-bottom:1px solid #e5ecef">%s</td></tr>
                  <tr><td style="padding:9px;border-bottom:1px solid #e5ecef"><strong>Prestation</strong></td><td style="padding:9px;border-bottom:1px solid #e5ecef">%s</td></tr>
                </table>
                <h3 style="color:#123746;border-left:4px solid #29a889;padding-left:10px">Besoin et périmètre</h3>
                <p style="line-height:1.65"><strong>Besoin initial</strong><br/>%s</p>
                <p><strong>Périmètre</strong><br/>%s</p>
                <p><strong>Contraintes</strong><br/>%s</p>
                <p style="padding:10px 12px;background:#eef8f5;border-left:4px solid #29a889"><strong>Accord de traitement</strong><br/>Accord recueilli via le formulaire CyberDesk.</p>
        """) % (
            safe(self.name), safe(priority), self.cyberdesk_score,
            "Terminée — à vérifier" if self.cyberdesk_ai_state == "done" else "Non réalisée",
            self.id, safe(client), safe(service),
            safe(need_text), safe(self.cyberdesk_scope), safe(self.cyberdesk_constraints),
        )
        if self.cyberdesk_ai_state == "done":
            output += Markup("""
                <div style="margin-top:18px;padding:16px 18px;background:#f5fafb;border:1px solid #d8e8ec;border-radius:9px">
                  <h3 style="margin-top:0;color:#123746">Résultats structurés de Gemini</h3>
                  <p><strong>Résumé à vérifier</strong><br/>%s</p>
                  <p><strong>Risques signalés</strong><br/>%s</p>
                  <p><strong>Recommandations préliminaires</strong><br/>%s</p>
                  <p><strong>Informations à compléter</strong><br/>%s</p>
                </div>
            """) % (
                safe(self.cyberdesk_summary), safe(self.cyberdesk_risks, "Aucun risque explicite fourni par le client."),
                safe(self.cyberdesk_recommendations), safe(self.cyberdesk_missing_info),
            )
        output += Markup("</div></div>")
        return output

    def _cyberdesk_ensure_mission_subtasks(self, mission):
        """Create missing standard subtasks and describe existing empty ones.

        The CRM relation belongs exclusively to the parent task. Existing child
        tasks keep their manually entered content and progress.
        """
        self.ensure_one()
        mission.ensure_one()
        task_model = self.env["project.task"]
        existing = task_model.search([
            ("parent_id", "=", mission.id),
            ("name", "in", list(CYBERDESK_MISSION_SUBTASK_NAMES)),
        ])
        for subtask in existing:
            if is_html_empty(subtask.description):
                subtask.description = cyberdesk_subtask_description(subtask.name, mission)
        existing_names = set(existing.mapped("name"))
        missing_names = [
            name for name in CYBERDESK_MISSION_SUBTASK_NAMES
            if name not in existing_names
        ]
        if missing_names:
            task_model.create([{
                "name": name,
                "project_id": mission.project_id.id,
                "parent_id": mission.id,
                "description": cyberdesk_subtask_description(name, mission),
            } for name in missing_names])

    def action_cyberdesk_create_mission(self):
        self._cyberdesk_check_manager()
        lead = self.try_lock_for_update()
        if not lead:
            raise UserError(_("Cette demande est en cours de traitement. Réessayez dans quelques instants."))
        lead.invalidate_recordset()
        if lead.cyberdesk_project_task_id:
            # A direct repeat of the protected action can complete a partially
            # prepared mission without duplicating either parent or children.
            if lead.cyberdesk_priority_validated:
                mission = lead.cyberdesk_project_task_id
                partner = lead._cyberdesk_ensure_customer()
                if partner and not mission.partner_id:
                    mission.partner_id = partner
                lead._cyberdesk_ensure_mission_subtasks(mission)
                lead._cyberdesk_advance_stage(STAGE_AFTER_MISSION)
            return lead.action_cyberdesk_open_mission()
        if not lead.cyberdesk_priority_validated:
            raise UserError(_("Le responsable doit valider la priorité avant de créer la mission."))
        project_id = self.env["ir.config_parameter"].sudo().get_int("cyberdesk_ai.project_id", 0)
        project = self.env["project.project"].browse(project_id).exists()
        if not project or not project.active:
            raise UserError(_("Sélectionnez un projet de destination actif dans les paramètres CyberDesk AI."))
        project.check_access("read")
        if project.company_id and lead.company_id and project.company_id != lead.company_id:
            raise UserError(_("Le projet de destination doit appartenir à la même société que la demande."))
        partner = lead._cyberdesk_ensure_customer()
        values = {
            "name": lead.name,
            "project_id": project.id,
            "partner_id": partner.id,
            "description": lead._cyberdesk_mission_description(),
            "priority": {"normal": "0", "medium": "1", "high": "2"}[lead.cyberdesk_validated_priority],
            "cyberdesk_lead_id": lead.id,
            "user_ids": [fields.Command.clear()],
        }
        if lead.cyberdesk_deadline:
            tz = pytz.timezone(self.env.user.tz or "Africa/Casablanca")
            deadline = tz.localize(datetime.combine(lead.cyberdesk_deadline, time(17)))
            values["date_deadline"] = deadline.astimezone(pytz.UTC).replace(tzinfo=None)
        if lead.user_id and lead.user_id.active and lead.user_id.has_group("project.group_project_user"):
            if (
                (not project.company_id or project.company_id in lead.user_id.company_ids)
                and project.with_user(lead.user_id).has_access("read")
            ):
                values["user_ids"] = [fields.Command.set(lead.user_id.ids)]
        task = self.env["project.task"].with_context(cyberdesk_mission_write=_MISSION_WRITE_TOKEN).create(values)
        lead.with_context(cyberdesk_mission_write=_MISSION_WRITE_TOKEN).write({"cyberdesk_project_task_id": task.id})
        lead._cyberdesk_ensure_mission_subtasks(task)
        lead._cyberdesk_advance_stage(STAGE_AFTER_MISSION)
        return lead.action_cyberdesk_open_mission()

    def action_cyberdesk_open_mission(self):
        self.ensure_one()
        self.check_access("read")
        task = self.cyberdesk_project_task_id.exists()
        if not task:
            raise UserError(_("Aucune mission n'est encore associée à cette demande."))
        task.check_access("read")
        return {
            "type": "ir.actions.act_window", "name": _("Mission CyberDesk"),
            "res_model": "project.task", "res_id": task.id, "view_mode": "form",
            "target": "current",
        }

    @api.model
    def get_cyberdesk_dashboard_data(self):
        if not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_user"):
            raise AccessError(_("Le tableau de bord est réservé aux utilisateurs CyberDesk."))
        today = fields.Date.context_today(self)
        base_domain = [("is_cyberdesk", "=", True), ("active", "=", True)]

        def count(extra_domain):
            return self.search_count(base_domain + extra_domain)

        cards = [
            {"key": "all", "label": _("Demandes actives"), "value": count([]), "domain": []},
            {"key": "pending", "label": _("À analyser"), "value": count([("cyberdesk_ai_state", "=", "pending")]), "domain": [["cyberdesk_ai_state", "=", "pending"]]},
            {"key": "review", "label": _("À vérifier"), "value": count([("cyberdesk_needs_review", "=", True)]), "domain": [["cyberdesk_needs_review", "=", True]]},
            {"key": "high", "label": _("Priorité élevée"), "value": count([("cyberdesk_proposed_priority", "=", "high")]), "domain": [["cyberdesk_proposed_priority", "=", "high"]]},
            {"key": "overdue", "label": _("Échéances dépassées"), "value": count([("cyberdesk_deadline", "<", today), ("cyberdesk_project_task_id", "=", False)]), "domain": [["cyberdesk_deadline", "<", fields.Date.to_string(today)], ["cyberdesk_project_task_id", "=", False]]},
            {"key": "errors", "label": _("Analyses en erreur"), "value": count([("cyberdesk_ai_state", "=", "error")]), "domain": [["cyberdesk_ai_state", "=", "error"]]},
        ]
        top_leads = self.search(
            base_domain,
            order="cyberdesk_score desc, cyberdesk_deadline asc, id desc",
            limit=8,
        )
        rows = [{
            "id": lead.id,
            "name": lead.name,
            "client": lead.partner_id.display_name or lead.partner_name or _("À préciser"),
            "score": lead.cyberdesk_score,
            "priority": dict(PRIORITY_SELECTION).get(lead.cyberdesk_proposed_priority, _("Normale")),
            "ai_state": dict(lead._fields["cyberdesk_ai_state"].selection).get(lead.cyberdesk_ai_state),
            "deadline": fields.Date.to_string(lead.cyberdesk_deadline) if lead.cyberdesk_deadline else "",
            "mission_id": lead.cyberdesk_project_task_id.id or False,
        } for lead in top_leads]
        return {
            "cards": cards,
            "rows": rows,
            "mission_count": self.env["project.task"].search_count([
                ("cyberdesk_lead_id", "!=", False),
            ]),
            "evidence_count": self.env["cyberdesk.evidence"].search_count([]),
            "can_manage": self.env.user.has_group("cyberdesk_ai.group_cyberdesk_manager"),
        }

    @api.model
    def cron_analyze_pending_cyberdesk(self):
        """Bound both local score refresh and external API use; never send without a key."""
        if not self.env.su and not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_manager"):
            raise AccessError(_("Le traitement planifié est réservé au responsable CyberDesk."))
        dated_leads = self.search([
            ("is_cyberdesk", "=", True), ("active", "=", True),
            ("cyberdesk_deadline", "!=", False), ("cyberdesk_project_task_id", "=", False),
        ], order="write_date asc, id asc", limit=100)
        for lead in dated_leads.try_lock_for_update():
            previous = (lead.cyberdesk_score, lead.cyberdesk_proposed_priority)
            lead._compute_cyberdesk_score()
            if previous != (lead.cyberdesk_score, lead.cyberdesk_proposed_priority):
                lead.write({"cyberdesk_priority_validated": False, "cyberdesk_validated_priority": False})
        config = self.env["ir.config_parameter"].sudo()
        api_key = config.get_str("cyberdesk_ai.gemini_api_key", "")
        automatic = config.get_bool("cyberdesk_ai.auto_analysis", False)
        if not automatic or not api_key.strip():
            return
        leads = self.search([
            ("is_cyberdesk", "=", True), ("active", "=", True),
            ("cyberdesk_ai_state", "=", "pending"),
        ], order="create_date asc, id asc", limit=5)
        for lead in leads.try_lock_for_update():
            with self.env.cr.savepoint():
                lead._cyberdesk_analyze_one(timeout=20)
