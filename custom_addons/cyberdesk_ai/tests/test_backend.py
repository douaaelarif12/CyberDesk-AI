"""Business boundaries: explainable scores, explicit approval and no fake AI."""

import base64
from datetime import date, timedelta
from unittest.mock import patch

from lxml import html

from odoo import fields
from odoo.tools import html2plaintext
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user

from ..models.crm_lead import CYBERDESK_MISSION_SUBTASK_NAMES
from ..services.gemini_service import GeminiError, calculate_priority, effective_risk_level, validate_analysis


@tagged("post_install", "-at_install")
class TestCyberdeskBackend(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(
            cls.env, login="cyberdesk_test_manager",
            groups="cyberdesk_ai.group_cyberdesk_manager",
        )
        cls.consultant = new_test_user(
            cls.env, login="cyberdesk_test_consultant",
            groups="cyberdesk_ai.group_cyberdesk_user",
        )
        cls.project = cls.env["project.project"].create({
            "name": "CyberDesk — test missions",
            "privacy_visibility": "employees",
            "company_id": cls.env.company.id,
        })

    def setUp(self):
        super().setUp()
        self.config = self.env["ir.config_parameter"].sudo()
        self.config.set_str("cyberdesk_ai.gemini_api_key", "")
        self.config.set_bool("cyberdesk_ai.auto_analysis", False)
        self.config.set_int("cyberdesk_ai.project_id", self.project.id)
        self.lead = self.env["crm.lead"].with_user(self.manager).create({
            "name": "Audit Web — client fictif",
            "is_cyberdesk": True,
            "type": "opportunity",
            "description": "<p>Audit du portail avant sa mise en production.</p>",
            "cyberdesk_service_type": "web",
            "cyberdesk_declared_urgency": "high",
            "cyberdesk_scope": "Portail Web de démonstration",
            "user_id": self.consultant.id,
            "team_id": False,
            "company_id": self.env.company.id,
        })

    def test_priority_rules_and_deadline_boundaries(self):
        today = date(2026, 11, 5)
        score, priority, detail = calculate_priority("high", "high", today, today)
        self.assertEqual((score, priority), (100, "high"))
        self.assertIn("2026-11-05", detail)
        self.assertEqual(calculate_priority("medium", "medium", None, today)[:2], (40, "medium"))
        self.assertEqual(calculate_priority(False, "unknown", None, today)[:2], (0, "normal"))
        for days, expected in ((-1, 30), (2, 30), (3, 25), (7, 25), (8, 15), (30, 15), (31, 0)):
            with self.subTest(days=days):
                self.assertEqual(
                    calculate_priority("low", "unknown", today + timedelta(days=days), today)[0],
                    expected,
                )

    def test_cyberdesk_pipeline_expands_only_its_team_stages(self):
        team = self.env["crm.team"].create({"name": "CyberDesk pipeline test", "company_id": self.env.company.id})
        another_team = self.env["crm.team"].create({"name": "Other pipeline test", "company_id": self.env.company.id})
        stage_model = self.env["crm.stage"]
        global_stage = stage_model.create({"name": "Global test stage"})
        cyberdesk_stage = stage_model.create({
            "name": "CyberDesk test stage", "team_ids": [(6, 0, team.ids)],
        })
        other_stage = stage_model.create({
            "name": "Other team test stage", "team_ids": [(6, 0, another_team.ids)],
        })
        self.config.set_int("cyberdesk_ai.crm_team_id", team.id)
        leads = self.env["crm.lead"].with_user(self.manager)
        expanded = leads.with_context(cyberdesk_only=True)._read_group_stage_ids(stage_model.browse(), [])
        self.assertIn(cyberdesk_stage, expanded)
        self.assertNotIn(global_stage, expanded)
        self.assertNotIn(other_stage, expanded)
        existing = leads.with_context(cyberdesk_only=True)._read_group_stage_ids(global_stage, [])
        self.assertIn(global_stage, existing)
        self.assertIn(cyberdesk_stage, existing)
        native = leads.with_context(default_team_id=team.id)._read_group_stage_ids(stage_model.browse(), [])
        self.assertIn(global_stage, native)
        self.assertIn(cyberdesk_stage, native)
        self.assertNotIn(other_stage, native)

    def test_no_api_key_is_actionable_and_sends_nothing(self):
        with patch("odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request") as analyze:
            action = self.lead.with_user(self.consultant).action_cyberdesk_analyze()
        analyze.assert_not_called()
        self.assertEqual(action["params"]["type"], "danger")
        self.assertEqual(self.lead.cyberdesk_ai_state, "error")
        self.assertIn("clé Gemini", self.lead.cyberdesk_ai_error)
        self.assertFalse(self.lead.cyberdesk_summary)
        self.assertFalse(self.lead.cyberdesk_analysis_date)
        self.assertFalse(self.lead.cyberdesk_priority_validated)

    def test_invalid_response_records_error_without_fabricated_analysis(self):
        self.config.set_str("cyberdesk_ai.gemini_api_key", "mock-key-no-network")
        with patch(
            "odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request",
            side_effect=GeminiError("Réponse structurée invalide."),
        ) as analyze:
            self.lead.with_user(self.consultant).action_cyberdesk_analyze()
        analyze.assert_called_once()
        self.assertEqual(self.lead.cyberdesk_ai_state, "error")
        self.assertEqual(self.lead.cyberdesk_ai_error, "Réponse structurée invalide.")
        self.assertFalse(self.lead.cyberdesk_summary)
        self.assertFalse(self.lead.cyberdesk_analysis_date)
        self.assertEqual(self.lead.cyberdesk_risk_level, "unknown")

    def test_successful_analysis_extracts_missing_fields_and_preserves_client_data(self):
        today = date.today()
        explicit_deadline = today + timedelta(days=10)
        self.lead.write({
            "cyberdesk_deadline": explicit_deadline,
            "cyberdesk_constraints": "Créneau explicitement confirmé par le client",
        })
        sparse_lead = self.env["crm.lead"].with_user(self.manager).create({
            "name": "Besoin à classifier", "is_cyberdesk": True,
            "description": "<p>Audit réseau, périmètre et délai décrits dans le message.</p>",
            "user_id": self.consultant.id, "team_id": False,
        })
        analysis = {
            "service_type": "network", "summary": "Résumé structuré du besoin.",
            "risk_level": "medium", "risks": ["Anomalies d'accès signalées par le client."],
            "declared_urgency": "low", "deadline": (today + timedelta(days=1)).isoformat(),
            "scope": "Réseau interne", "constraints": "Intervention hors production",
            "recommendations": ["Confirmer les autorisations et le périmètre."], "missing_info": [],
        }
        self.config.set_str("cyberdesk_ai.gemini_api_key", "mock-key-no-network")
        with patch(
            "odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request",
            return_value=analysis,
        ) as analyze:
            self.lead.with_user(self.consultant).action_cyberdesk_analyze()
            sparse_lead.with_user(self.consultant).action_cyberdesk_analyze()
        self.assertEqual(analyze.call_count, 2)
        self.assertEqual(self.lead.cyberdesk_ai_state, "done")
        self.assertEqual(self.lead.cyberdesk_summary, analysis["summary"])
        self.assertTrue(self.lead.cyberdesk_analysis_date)
        self.assertEqual(self.lead.cyberdesk_risk_level, "medium")
        self.assertIn("Anomalies d'accès", self.lead.cyberdesk_risks)
        self.assertEqual(self.lead.cyberdesk_service_type, "web")
        self.assertEqual(self.lead.cyberdesk_declared_urgency, "high")
        self.assertEqual(self.lead.cyberdesk_deadline, explicit_deadline)
        self.assertEqual(self.lead.cyberdesk_scope, "Portail Web de démonstration")
        self.assertEqual(self.lead.cyberdesk_constraints, "Créneau explicitement confirmé par le client")
        self.assertEqual((self.lead.cyberdesk_score, self.lead.cyberdesk_proposed_priority), (70, "high"))
        self.assertFalse(self.lead.cyberdesk_priority_validated)
        self.assertEqual(sparse_lead.cyberdesk_service_type, "network")
        self.assertEqual(sparse_lead.cyberdesk_declared_urgency, "low")
        self.assertEqual(sparse_lead.cyberdesk_deadline, today + timedelta(days=1))
        self.assertEqual(sparse_lead.cyberdesk_scope, "Réseau interne")
        self.assertEqual(sparse_lead.cyberdesk_constraints, "Intervention hors production")
        self.assertEqual((sparse_lead.cyberdesk_score, sparse_lead.cyberdesk_proposed_priority), (55, "medium"))

    def test_model_output_schema_and_unknown_risk(self):
        valid = {
            "service_type": "web", "summary": "Audit demandé.", "risk_level": "high",
            "risks": [], "declared_urgency": "unknown", "deadline": None,
            "scope": "Portail", "constraints": "", "recommendations": [], "missing_info": [],
        }
        result = validate_analysis(dict(valid))
        self.assertEqual(result["risk_level"], "unknown")
        self.assertTrue(result["missing_info"])
        for changes in ({"deadline": "2026-02-30"}, {"service_type": "admin"}, {"recommendations": "bad"}):
            with self.subTest(changes=changes), self.assertRaises(GeminiError):
                validate_analysis(dict(valid, **changes))

    def test_consultant_cannot_validate_or_create_mission_or_forge_approval(self):
        own_lead = self.lead.with_user(self.consultant)
        with self.assertRaises(AccessError):
            own_lead.action_cyberdesk_validate_priority()
        with self.assertRaises(AccessError):
            own_lead.action_cyberdesk_create_mission()
        with self.assertRaises(AccessError):
            own_lead.write({"cyberdesk_priority_validated": True})
        with self.assertRaises(AccessError):
            own_lead.write({"cyberdesk_validated_priority": "high"})
        with self.assertRaises(AccessError):
            own_lead.with_context(cyberdesk_analysis_write=True).write({"cyberdesk_risk_level": "high"})
        for vals in (
            {"cyberdesk_ai_state": "done"},
            {"cyberdesk_summary": "Faux résultat"},
            {"cyberdesk_risk_level": "unknown"},
        ):
            with self.subTest(vals=vals), self.assertRaises(AccessError):
                own_lead.with_context(cyberdesk_analysis_write=True).write(vals)
        with self.assertRaises(AccessError):
            self.env["crm.lead"].with_user(self.consultant).create({
                "name": "Forged approval", "is_cyberdesk": True,
                "user_id": self.consultant.id, "cyberdesk_priority_validated": True,
            })
        with self.assertRaises(AccessError):
            self.env["crm.lead"].with_user(self.consultant).create({
                "name": "Forged analysis", "is_cyberdesk": True,
                "user_id": self.consultant.id, "cyberdesk_ai_state": "done",
            })
        self.assertFalse(self.lead.cyberdesk_priority_validated)

    def test_human_approval_required_and_mission_creation_is_idempotent(self):
        with self.assertRaises(UserError):
            self.lead.action_cyberdesk_create_mission()
        self.lead.action_cyberdesk_validate_priority()
        self.assertTrue(self.lead.cyberdesk_priority_validated)
        # Manual validation is possible while the AI is pending; no fake result.
        self.assertEqual(self.lead.cyberdesk_ai_state, "pending")
        first = self.lead.action_cyberdesk_create_mission()
        second = self.lead.action_cyberdesk_create_mission()
        task = self.lead.cyberdesk_project_task_id
        self.assertEqual(first["res_id"], second["res_id"])
        self.assertEqual(task.cyberdesk_lead_id, self.lead)
        self.assertEqual(task.project_id, self.project)
        self.assertEqual(self.env["project.task"].search_count([("cyberdesk_lead_id", "=", self.lead.id)]), 1)

    def test_dashboard_respects_roles_and_returns_operational_counts(self):
        data = self.env["crm.lead"].with_user(self.consultant).get_cyberdesk_dashboard_data()
        card_values = {card["key"]: card["value"] for card in data["cards"]}
        self.assertGreaterEqual(card_values["all"], 1)
        self.assertGreaterEqual(card_values["pending"], 1)
        self.assertTrue(any(row["id"] == self.lead.id for row in data["rows"]))
        self.assertFalse(data["can_manage"])
        self.assertTrue(
            self.env["crm.lead"].with_user(self.manager).get_cyberdesk_dashboard_data()["can_manage"]
        )

        outsider = new_test_user(
            self.env, login="cyberdesk_test_outsider",
            groups="base.group_user",
        )
        with self.assertRaises(AccessError):
            self.env["crm.lead"].with_user(outsider).get_cyberdesk_dashboard_data()

    def test_secure_evidence_validation_access_and_checksum(self):
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        payload = b"Test CyberDesk non destructif\nResultat: conforme\n"
        evidence = self.env["cyberdesk.evidence"].with_user(self.consultant).create({
            "name": "Journal de vérification",
            "task_id": mission.id,
            "evidence_type": "execution",
            "filename": "verification.log",
            "file_data": base64.b64encode(payload).decode(),
            "note": "Donnée de test sans secret.",
        })
        self.assertEqual(evidence.file_size, len(payload))
        self.assertEqual(len(evidence.checksum), 64)
        self.assertEqual(evidence.mimetype, "text/plain")
        self.assertEqual(evidence.uploaded_by, self.consultant)
        self.assertEqual(evidence.lead_id, self.lead)
        with self.assertRaises(AccessError):
            evidence.with_user(self.consultant).write({"checksum": "0" * 64})
        with self.assertRaises(AccessError):
            evidence.with_user(self.consultant).write({"uploaded_by": self.manager.id})
        with self.assertRaises(AccessError):
            evidence.with_user(self.consultant).unlink()

        for filename, content in (
            ("preuve.pdf", b"pas un pdf"),
            ("preuve.exe", b"executable interdit"),
            ("../preuve.txt", b"nom dangereux"),
        ):
            with self.subTest(filename=filename), self.assertRaises(ValidationError):
                self.env["cyberdesk.evidence"].with_user(self.manager).create({
                    "name": "Preuve invalide",
                    "task_id": mission.id,
                    "filename": filename,
                    "file_data": base64.b64encode(content).decode(),
                })
        evidence.with_user(self.manager).unlink()
        self.assertFalse(evidence.exists())

    def test_mission_report_action_and_qweb_html_rendering(self):
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        action = mission.with_user(self.consultant).action_cyberdesk_print_report()
        self.assertEqual(action["type"], "ir.actions.report")
        self.assertEqual(action["report_name"], "cyberdesk_ai.report_cyberdesk_mission_document")

        report = self.env.ref("cyberdesk_ai.action_report_cyberdesk_mission")
        rendered, _report_type = report._render_qweb_html(
            "cyberdesk_ai.report_cyberdesk_mission_document", mission.ids
        )
        self.assertIn(b"Rapport de mission CyberDesk", rendered)
        self.assertIn(mission.name.encode(), rendered)

    def test_mission_creation_adds_missing_standard_subtasks_without_touching_manual_ones(self):
        self.lead.action_cyberdesk_validate_priority()
        with patch("odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request") as analyze:
            self.lead.action_cyberdesk_create_mission()
        analyze.assert_not_called()
        mission = self.lead.cyberdesk_project_task_id
        standard_subtasks = self.env["project.task"].search([
            ("parent_id", "=", mission.id),
            ("name", "in", list(CYBERDESK_MISSION_SUBTASK_NAMES)),
        ])
        self.assertEqual(set(standard_subtasks.mapped("name")), set(CYBERDESK_MISSION_SUBTASK_NAMES))
        self.assertTrue(all(subtask.project_id == mission.project_id for subtask in standard_subtasks))

        # Simulate a partially prepared mission and preserve an unrelated manual child.
        standard_subtasks.filtered(lambda subtask: subtask.name != CYBERDESK_MISSION_SUBTASK_NAMES[0]).unlink()
        manual_subtask = self.env["project.task"].with_user(self.manager).create({
            "name": "Sous-tâche manuelle conservée",
            "project_id": mission.project_id.id,
            "parent_id": mission.id,
        })

        self.lead.action_cyberdesk_create_mission()
        refreshed_subtasks = self.env["project.task"].search([("parent_id", "=", mission.id)])
        self.assertEqual(
            set(refreshed_subtasks.filtered(lambda subtask: subtask.name in CYBERDESK_MISSION_SUBTASK_NAMES).mapped("name")),
            set(CYBERDESK_MISSION_SUBTASK_NAMES),
        )
        self.assertEqual(manual_subtask.exists().parent_id, mission)
        self.assertEqual(self.env["project.task"].search_count([("cyberdesk_lead_id", "=", self.lead.id)]), 1)

    def test_existing_manual_standard_subtask_is_not_duplicated_or_overwritten(self):
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        standard_name = CYBERDESK_MISSION_SUBTASK_NAMES[0]
        self.env["project.task"].search([
            ("parent_id", "=", mission.id),
            ("name", "=", standard_name),
        ]).unlink()
        manual_subtask = self.env["project.task"].with_user(self.manager).create({
            "name": standard_name,
            "project_id": mission.project_id.id,
            "parent_id": mission.id,
            "description": "Contenu manuel à préserver.",
            "priority": "2",
            "user_ids": [fields.Command.set(self.manager.ids)],
        })

        with patch("odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request") as analyze:
            self.lead.action_cyberdesk_create_mission()
        analyze.assert_not_called()

        matching_subtasks = self.env["project.task"].search([
            ("parent_id", "=", mission.id),
            ("name", "=", standard_name),
        ])
        self.assertEqual(matching_subtasks, manual_subtask)
        self.assertEqual(
            html2plaintext(manual_subtask.description).strip(),
            "Contenu manuel à préserver.",
        )
        self.assertEqual(manual_subtask.priority, "2")
        self.assertEqual(manual_subtask.user_ids, self.manager)

    def test_mission_description_escapes_untrusted_plain_text(self):
        untrusted = '<img src="bad" onerror="alert(1)"> & client <script>bad()</script>'
        self.lead.write({"cyberdesk_scope": untrusted})
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        document = html.fromstring(self.lead.cyberdesk_project_task_id.description)
        self.assertFalse(document.xpath(".//img | .//script"))
        self.assertIn(untrusted, document.text_content())

    def test_mission_links_cannot_be_forged_or_cleared_by_rpc(self):
        self.lead.action_cyberdesk_validate_priority()
        first_action = self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        unrelated_task = self.env["project.task"].with_user(self.manager).create({
            "name": "Tâche sans origine CyberDesk", "project_id": self.project.id,
        })
        for user in (self.manager, self.consultant):
            for replacement in (False, unrelated_task.id):
                with self.subTest(user=user.login, replacement=replacement), self.assertRaises(AccessError):
                    self.lead.with_user(user).with_context(cyberdesk_mission_write=True).write({
                        "cyberdesk_project_task_id": replacement,
                    })
            with self.subTest(user=user.login, target="task"), self.assertRaises(AccessError):
                mission.with_user(user).with_context(cyberdesk_mission_write=True).write({
                    "cyberdesk_lead_id": False,
                })
            with self.subTest(user=user.login, target="create_lead"), self.assertRaises(AccessError):
                self.env["crm.lead"].with_user(user).create({
                    "name": "Origine falsifiée", "user_id": user.id,
                    "cyberdesk_project_task_id": unrelated_task.id,
                })
            with self.subTest(user=user.login, target="create_task"), self.assertRaises(AccessError):
                self.env["project.task"].with_user(user).create({
                    "name": "Mission falsifiée", "project_id": self.project.id,
                    "cyberdesk_lead_id": self.lead.id,
                })
        self.assertEqual(self.lead.cyberdesk_project_task_id, mission)
        self.assertEqual(mission.cyberdesk_lead_id, self.lead)
        self.assertEqual(self.lead.action_cyberdesk_create_mission()["res_id"], first_action["res_id"])
        self.assertEqual(self.env["project.task"].search_count([("cyberdesk_lead_id", "=", self.lead.id)]), 1)

    def test_deleting_mission_or_source_keeps_ondelete_set_null_working(self):
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        self.lead.cyberdesk_project_task_id.with_user(self.manager).unlink()
        self.lead.invalidate_recordset(["cyberdesk_project_task_id"])
        self.assertFalse(self.lead.cyberdesk_project_task_id)
        # A deliberately deleted mission can be recreated through the approved action.
        self.lead.action_cyberdesk_create_mission()
        recreated = self.lead.cyberdesk_project_task_id
        self.assertTrue(recreated.exists())
        self.lead.with_user(self.manager).unlink()
        recreated.invalidate_recordset(["cyberdesk_lead_id"])
        self.assertFalse(recreated.cyberdesk_lead_id)

    def test_input_risk_and_manual_priority_changes_invalidate_approval(self):
        self.lead.action_cyberdesk_validate_priority()
        self.lead.write({"cyberdesk_constraints": "Tests après 18h"})
        self.assertFalse(self.lead.cyberdesk_priority_validated)
        self.assertEqual(self.lead.cyberdesk_ai_state, "pending")
        self.lead.action_cyberdesk_validate_priority()
        self.lead.write({"cyberdesk_risk_level": "high"})
        self.assertFalse(self.lead.cyberdesk_priority_validated)
        self.assertFalse(self.lead.cyberdesk_validated_priority)
        self.lead.action_cyberdesk_validate_priority()
        self.lead.write({"cyberdesk_validated_priority": "normal"})
        self.assertFalse(self.lead.cyberdesk_priority_validated)
        self.assertEqual(self.lead.cyberdesk_validated_priority, "normal")
        self.lead.action_cyberdesk_validate_priority()
        self.assertTrue(self.lead.cyberdesk_priority_validated)

    def test_cron_has_no_external_call_without_explicit_activation_and_key(self):
        with patch("odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request") as analyze:
            self.env["crm.lead"].with_user(self.manager).cron_analyze_pending_cyberdesk()
            self.config.set_str("cyberdesk_ai.gemini_api_key", "mock-key-no-network")
            self.env["crm.lead"].with_user(self.manager).cron_analyze_pending_cyberdesk()
        analyze.assert_not_called()
        self.assertEqual(self.lead.cyberdesk_ai_state, "pending")

    def test_cron_automatic_analysis_is_opt_in_and_bounded_to_five(self):
        analysis = {
            "service_type": "network", "summary": "Demande réseau à qualifier.",
            "risk_level": "unknown", "risks": [], "declared_urgency": "low",
            "deadline": None, "scope": "Réseau interne", "constraints": "",
            "recommendations": ["Confirmer le périmètre."],
            "missing_info": ["Risques signalés à préciser avec le client."],
        }
        leads = self.lead
        for index in range(7):
            leads |= self.env["crm.lead"].with_user(self.manager).create({
                "name": f"Demande automatique {index}",
                "is_cyberdesk": True,
                "description": "Audit réseau fictif pour le test contrôlé du cron.",
                "cyberdesk_service_type": "network",
                "cyberdesk_declared_urgency": "low",
                "user_id": self.manager.id,
            })
        # The QA database may be cloned from a populated demonstration
        # database.  Keep this bounded-cron test deterministic by moving
        # unrelated pending requests out of the selection for the duration
        # of the test transaction (the savepoint rollback restores them).
        self.env.cr.execute(
            """
                UPDATE crm_lead
                   SET cyberdesk_ai_state = 'done'
                 WHERE is_cyberdesk = TRUE
                   AND cyberdesk_ai_state = 'pending'
                   AND id NOT IN %s
            """,
            [tuple(leads.ids)],
        )
        self.env["crm.lead"].invalidate_model(["cyberdesk_ai_state"])
        self.config.set_str("cyberdesk_ai.gemini_api_key", "mock-key-no-network")
        self.config.set_bool("cyberdesk_ai.auto_analysis", True)
        with patch(
            "odoo.addons.cyberdesk_ai.models.crm_lead.analyze_request",
            return_value=analysis,
        ) as analyze:
            self.env["crm.lead"].with_user(self.manager).cron_analyze_pending_cyberdesk()
        # ``leads`` is a union of records created through different user
        # environments.  Re-read the states from the database instead of
        # relying on the union recordset cache after the cron writes.
        self.env["crm.lead"].flush_model(["cyberdesk_ai_state"])
        states = self.env["crm.lead"].search_read(
            [("id", "in", leads.ids)], ["cyberdesk_ai_state"]
        )
        self.assertEqual(analyze.call_count, 5)
        self.assertEqual(sum(row["cyberdesk_ai_state"] == "done" for row in states), 5)
        self.assertEqual(sum(row["cyberdesk_ai_state"] == "pending" for row in states), 3)

    def test_declared_risk_feeds_score_and_review(self):
        self.assertEqual(effective_risk_level("unknown", "unknown"), "unknown")
        self.assertEqual(effective_risk_level("unknown", "none"), "none")
        self.assertEqual(effective_risk_level("unknown", "incident"), "high")
        self.assertEqual(effective_risk_level("low", "suspected"), "medium")
        self.assertEqual(effective_risk_level("high", "none"), "high")
        lead = self.lead
        lead.cyberdesk_deadline = False
        self.assertEqual(lead.cyberdesk_score, 30)
        self.assertTrue(lead.cyberdesk_needs_review)
        lead.cyberdesk_declared_risk = "incident"
        self.assertEqual((lead.cyberdesk_score, lead.cyberdesk_proposed_priority), (70, "high"))
        self.assertIn("risques signalés : 40/40", lead.cyberdesk_score_details)
        lead.cyberdesk_declared_risk = "none"
        self.assertEqual(lead.cyberdesk_score, 30)
        # Changing the client's answer invalidates an earlier approval.
        lead.action_cyberdesk_validate_priority()
        lead.cyberdesk_declared_risk = "suspected"
        self.assertFalse(lead.cyberdesk_priority_validated)
        self.assertEqual(lead.cyberdesk_score, 55)

    def test_declared_risk_avoids_asking_again_for_risks(self):
        valid = {
            "service_type": "web", "summary": "Audit demandé.", "risk_level": "unknown",
            "risks": [], "declared_urgency": "unknown", "deadline": None,
            "scope": "Portail", "constraints": "", "recommendations": [], "missing_info": [],
        }
        self.assertFalse(validate_analysis(dict(valid, missing_info=[]), "none")["missing_info"])
        self.assertTrue(validate_analysis(dict(valid, missing_info=[]), "unknown")["missing_info"])

    def _pipeline(self):
        team = self.env["crm.team"].create({"name": "CyberDesk étapes test", "company_id": self.env.company.id})
        names = ("Nouvelle demande", "Qualification", "Proposition envoyée", "Demande acceptée", "Demande refusée")
        stages = self.env["crm.stage"].create([
            {"name": name, "sequence": 500 + index * 10, "team_ids": [(6, 0, team.ids)]}
            for index, name in enumerate(names)
        ])
        self.lead.write({"team_id": team.id, "stage_id": stages[0].id})
        return dict(zip(names, stages))

    def test_validation_and_mission_move_request_forward_in_pipeline(self):
        stages = self._pipeline()
        self.lead.action_cyberdesk_validate_priority()
        self.assertEqual(self.lead.stage_id, stages["Qualification"])
        self.assertEqual(self.lead.probability, 40.0)
        self.lead.action_cyberdesk_create_mission()
        self.assertEqual(self.lead.stage_id, stages["Demande acceptée"])
        self.assertEqual(self.lead.probability, 90.0)
        # Never moved backwards: a second validation keeps the accepted stage.
        self.lead.action_cyberdesk_validate_priority()
        self.assertEqual(self.lead.stage_id, stages["Demande acceptée"])

    def test_refused_request_is_not_moved_by_validation(self):
        stages = self._pipeline()
        self.lead.stage_id = stages["Demande refusée"]
        self.lead.action_cyberdesk_validate_priority()
        self.assertEqual(self.lead.stage_id, stages["Demande refusée"])

    def test_mission_links_client_company_and_contact(self):
        self.lead.write({
            "partner_name": "Clinique fictive Test", "contact_name": "Salma Test",
            "email_from": "salma.test@clinique-fictive.example",
        })
        self.assertFalse(self.lead.partner_id)
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        contact = self.lead.partner_id
        self.assertEqual(mission.partner_id, contact)
        self.assertEqual(contact.name, "Salma Test")
        self.assertEqual(contact.parent_id.name, "Clinique fictive Test")
        self.assertFalse(contact.parent_id.parent_id)
        self.assertEqual(contact.email, "salma.test@clinique-fictive.example")
        for subtask in mission.child_ids:
            self.assertIn("Clinique fictive Test", html2plaintext(subtask.description))
            self.assertNotIn("À préciser avec le responsable", html2plaintext(subtask.description))
        # A second request from the same company reuses the company record.
        other = self.lead.copy({"name": "Deuxième demande", "contact_name": "Autre Contact"})
        other.write({"partner_id": False, "partner_name": "Clinique fictive Test", "contact_name": "Autre Contact"})
        other._cyberdesk_ensure_customer()
        self.assertEqual(other.partner_id.parent_id, contact.parent_id)

    def test_mission_button_from_crm_form_context_creates_contacts(self):
        """The real button carries CRM defaults (default_type) that must not reach res.partner."""
        self.lead.write({"partner_name": "Pharmacie fictive Contexte", "contact_name": "Imane Contexte"})
        self.lead.action_cyberdesk_validate_priority()
        crm_context = {"default_type": "opportunity", "search_default_assigned_to_me": 1}
        self.lead.with_context(**crm_context).action_cyberdesk_create_mission()
        contact = self.lead.partner_id
        self.assertEqual(contact.name, "Imane Contexte")
        self.assertEqual(contact.type, "contact")
        self.assertEqual(contact.parent_id.name, "Pharmacie fictive Contexte")
        self.assertEqual(self.lead.cyberdesk_project_task_id.partner_id, contact)

    def test_mission_report_lists_subtasks_in_order_with_state_and_client(self):
        self.lead.write({"partner_name": "Clinique fictive Rapport", "contact_name": "Contact Rapport"})
        self.lead.action_cyberdesk_validate_priority()
        self.lead.action_cyberdesk_create_mission()
        mission = self.lead.cyberdesk_project_task_id
        first = mission.child_ids.sorted(lambda t: (t.sequence, t.id))[0]
        first.state = "1_done"
        report = self.env.ref("cyberdesk_ai.action_report_cyberdesk_mission")
        rendered = report._render_qweb_html("cyberdesk_ai.report_cyberdesk_mission_document", mission.ids)[0].decode()
        text = html2plaintext(rendered)
        positions = [text.find(name) for name in CYBERDESK_MISSION_SUBTASK_NAMES]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Clinique fictive Rapport", text)
        self.assertIn("Aucun risque explicite fourni par le client.", text)
        row = text[positions[0]:positions[1]]
        self.assertIn("Terminée", row)
