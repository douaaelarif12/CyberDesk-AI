"""Technical evidence attached to a CyberDesk mission with bounded uploads."""

import base64
import binascii
import hashlib
import os

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError
from odoo.tools.binary import BinaryBytes, BinaryValue


MAX_EVIDENCE_BYTES = 5 * 1024 * 1024
ALLOWED_EVIDENCE_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
    ".log": "text/plain",
}


class CyberdeskEvidence(models.Model):
    _name = "cyberdesk.evidence"
    _description = "Preuve technique CyberDesk"
    _order = "upload_date desc, id desc"

    name = fields.Char("Titre", required=True)
    task_id = fields.Many2one(
        "project.task", string="Mission", required=True, index=True,
        ondelete="cascade", domain="[('cyberdesk_lead_id', '!=', False)]",
    )
    lead_id = fields.Many2one(
        "crm.lead", string="Demande d'origine",
        related="task_id.cyberdesk_lead_id", store=True, readonly=True, index=True,
    )
    evidence_type = fields.Selection([
        ("scope", "Cadrage et périmètre"),
        ("analysis", "Analyse et qualification"),
        ("execution", "Exécution de la mission"),
        ("retest", "Vérification / retest"),
        ("report", "Rapport final"),
    ], string="Type de preuve", required=True, default="execution", index=True)
    note = fields.Text("Note")
    file_data = fields.Binary("Fichier", required=True, attachment=False)
    filename = fields.Char("Nom du fichier", required=True)
    mimetype = fields.Char("Type MIME", readonly=True)
    file_size = fields.Integer("Taille en octets", readonly=True)
    checksum = fields.Char("Empreinte SHA-256", readonly=True, copy=False)
    uploaded_by = fields.Many2one(
        "res.users", string="Ajoutée par", required=True,
        default=lambda self: self.env.user, readonly=True,
    )
    upload_date = fields.Datetime(
        "Date d'ajout", required=True, default=fields.Datetime.now, readonly=True,
    )
    active = fields.Boolean(default=True)

    _INTEGRITY_FIELDS = {
        "lead_id", "mimetype", "file_size", "checksum", "uploaded_by", "upload_date",
    }

    @staticmethod
    def _validated_payload(filename, encoded):
        if not filename or filename != os.path.basename(filename.replace("\\", "/")):
            raise ValidationError(_("Le nom du fichier n'est pas valide."))
        extension = os.path.splitext(filename)[1].lower()
        mimetype = ALLOWED_EVIDENCE_TYPES.get(extension)
        if not mimetype:
            raise ValidationError(_("Formats autorisés : PDF, PNG, JPEG, TXT et LOG."))
        try:
            if isinstance(encoded, BinaryValue):
                payload = encoded.content
            elif isinstance(encoded, dict):
                content = encoded.get("content")
                payload = content.content if isinstance(content, BinaryValue) else base64.b64decode(
                    content or b"", validate=True
                )
            else:
                payload = base64.b64decode(encoded or b"", validate=True)
        except (binascii.Error, ValueError, TypeError, AttributeError):
            raise ValidationError(_("Le fichier transmis n'est pas un contenu Base64 valide."))
        if not payload:
            raise ValidationError(_("Le fichier ne peut pas être vide."))
        if len(payload) > MAX_EVIDENCE_BYTES:
            raise ValidationError(_("Le fichier dépasse la limite de 5 Mio."))
        if extension == ".pdf" and not payload.startswith(b"%PDF-"):
            raise ValidationError(_("La signature du fichier PDF est invalide."))
        if extension == ".png" and not payload.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValidationError(_("La signature du fichier PNG est invalide."))
        if extension in (".jpg", ".jpeg") and not payload.startswith(b"\xff\xd8\xff"):
            raise ValidationError(_("La signature du fichier JPEG est invalide."))
        if extension in (".txt", ".log"):
            try:
                payload.decode("utf-8")
            except UnicodeDecodeError:
                raise ValidationError(_("Les fichiers TXT et LOG doivent être encodés en UTF-8."))
            if b"\x00" in payload:
                raise ValidationError(_("Le fichier texte contient des octets interdits."))
        return {
            "file_data": BinaryBytes(payload, filename=filename),
            "mimetype": mimetype,
            "file_size": len(payload),
            "checksum": hashlib.sha256(payload).hexdigest(),
        }

    @staticmethod
    def _check_mission(task):
        task.check_access("read")
        if not task.cyberdesk_lead_id:
            raise ValidationError(_("Une preuve CyberDesk doit appartenir à une mission liée au CRM."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            for field_name in self._INTEGRITY_FIELDS:
                vals.pop(field_name, None)
            task = self.env["project.task"].browse(vals.get("task_id")).exists()
            if not task:
                raise ValidationError(_("Sélectionnez une mission CyberDesk existante."))
            self._check_mission(task)
            vals.update(self._validated_payload(vals.get("filename"), vals.get("file_data")))
            vals.update({
                "uploaded_by": self.env.user.id,
                "upload_date": fields.Datetime.now(),
            })
        return super().create(vals_list)

    def write(self, vals):
        forbidden = self._INTEGRITY_FIELDS.intersection(vals)
        if forbidden:
            raise AccessError(_("Les métadonnées d'intégrité d'une preuve ne sont pas modifiables."))
        if {"task_id", "filename", "file_data"}.intersection(vals):
            for evidence in self:
                updated = dict(vals)
                task = self.env["project.task"].browse(
                    updated.get("task_id", evidence.task_id.id)
                ).exists()
                if not task:
                    raise ValidationError(_("Sélectionnez une mission CyberDesk existante."))
                self._check_mission(task)
                filename = updated.get("filename", evidence.filename)
                encoded = updated.get("file_data", evidence.file_data)
                updated.update(self._validated_payload(filename, encoded))
                super(CyberdeskEvidence, evidence).write(updated)
            return True
        return super().write(vals)

    def unlink(self):
        if not self.env.user.has_group("cyberdesk_ai.group_cyberdesk_manager"):
            raise AccessError(_("Seul un responsable CyberDesk peut supprimer une preuve."))
        return super().unlink()
