from odoo import fields, models, _
from odoo.exceptions import UserError

from ..services.gemini_service import DEFAULT_MODEL


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    cyberdesk_gemini_api_key = fields.Char(
        string="Clé API Gemini", config_parameter="cyberdesk_ai.gemini_api_key",
        groups="base.group_system", copy=False,
    )
    cyberdesk_gemini_model = fields.Char(
        string="Modèle Gemini", config_parameter="cyberdesk_ai.gemini_model",
        default=DEFAULT_MODEL, groups="base.group_system",
    )
    cyberdesk_project_id = fields.Many2one(
        "project.project", string="Projet des missions",
        config_parameter="cyberdesk_ai.project_id", groups="base.group_system",
    )
    cyberdesk_crm_team_id = fields.Many2one(
        "crm.team", string="Équipe des demandes",
        config_parameter="cyberdesk_ai.crm_team_id", groups="base.group_system",
    )
    cyberdesk_auto_analysis = fields.Boolean(
        string="Analyser automatiquement les nouvelles demandes",
        config_parameter="cyberdesk_ai.auto_analysis", default=False,
        groups="base.group_system",
    )

    def set_values(self):
        self.ensure_one()
        if self.cyberdesk_auto_analysis and not (self.cyberdesk_gemini_api_key or "").strip():
            raise UserError(_("Renseignez la clé Gemini avant d'activer l'analyse automatique."))
        result = super().set_values()
        cron = self.env.ref("cyberdesk_ai.ir_cron_analyze_cyberdesk", raise_if_not_found=False)
        if cron:
            # Local score refresh stays active; the job checks the separate API opt-in.
            cron.sudo().active = True
        return result
