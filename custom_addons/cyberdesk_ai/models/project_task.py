from odoo import api, fields, models, _
from odoo.exceptions import AccessError
from odoo.tools.mail import is_html_empty

from .crm_lead import _MISSION_WRITE_TOKEN, cyberdesk_subtask_description


class ProjectTask(models.Model):
    _inherit = "project.task"

    _cyberdesk_unique_mission_per_lead = models.Constraint(
        "unique(cyberdesk_lead_id)",
        "Une demande CyberDesk ne peut être liée qu'à une seule mission.",
    )

    cyberdesk_lead_id = fields.Many2one(
        "crm.lead", string="Demande d'audit d'origine", readonly=True,
        copy=False, index=True, ondelete="set null",
    )
    cyberdesk_evidence_ids = fields.One2many(
        "cyberdesk.evidence", "task_id", string="Preuves techniques",
    )
    cyberdesk_evidence_count = fields.Integer(
        "Nombre de preuves", compute="_compute_cyberdesk_evidence_count",
    )

    @api.depends("cyberdesk_evidence_ids")
    def _compute_cyberdesk_evidence_count(self):
        for task in self:
            task.cyberdesk_evidence_count = len(task.cyberdesk_evidence_ids)

    def _cyberdesk_check_origin_values(self, vals, creating=False):
        if "cyberdesk_lead_id" in vals and (
            not creating or vals["cyberdesk_lead_id"]
        ) and self.env.context.get("cyberdesk_mission_write") is not _MISSION_WRITE_TOKEN:
            raise AccessError(_("La demande d'origine est liée uniquement par l'action Créer la mission."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._cyberdesk_check_origin_values(vals, creating=True)
            parent_id = vals.get("parent_id", self.env.context.get("default_parent_id"))
            description = vals.get("description", self.env.context.get("default_description"))
            if parent_id and is_html_empty(description):
                parent = self.browse(parent_id)
                if parent.cyberdesk_lead_id:
                    vals["description"] = cyberdesk_subtask_description(vals.get("name"), parent)
        return super().create(vals_list)

    def write(self, vals):
        self._cyberdesk_check_origin_values(vals)
        return super().write(vals)

    def action_cyberdesk_print_report(self):
        self.ensure_one()
        self.check_access("read")
        if not self.cyberdesk_lead_id:
            raise AccessError(_("Le rapport est réservé aux missions CyberDesk liées au CRM."))
        return self.env.ref("cyberdesk_ai.action_report_cyberdesk_mission").report_action(self)
