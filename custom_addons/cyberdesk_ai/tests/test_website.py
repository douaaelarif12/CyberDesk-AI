"""Intake boundaries: public submissions cannot choose privileged CRM fields."""

from datetime import date, timedelta
import time

from lxml import html

from odoo.tests import HttpCase, tagged

from ..controllers.website import validate_intake


@tagged('post_install', '-at_install')
class TestCyberdeskWebsite(HttpCase):

    def setUp(self):
        super().setUp()
        self.authenticate(None, None)

    def _payload(self, **overrides):
        values = {
            'company': 'Entreprise fictive HTTP',
            'contact': 'Contact démonstration',
            'email': 'cyberdesk-http@example.com',
            'need': 'Nous souhaitons un audit du portail client avant sa mise en production.',
            'scope': 'Application Web de démonstration',
            'constraints': 'Tests hors des horaires de travail',
            'service': 'web',
            'urgency': 'medium',
            'deadline': (date.today() + timedelta(days=14)).isoformat(),
            'consent': 'yes',
        }
        values.update(overrides)
        return values

    def _post_form(self, **overrides):
        page = self.url_open('/demander-un-audit')
        self.assertEqual(page.status_code, 200)
        token = html.fromstring(page.content).xpath('//input[@name="csrf_token"]/@value')[0]
        return self.url_open('/demander-un-audit', data={
            **self._payload(**overrides), 'csrf_token': token,
        }, allow_redirects=False)

    def test_public_intake_and_privileged_values_ignored(self):
        team = self.env['crm.team'].create({
            'name': 'CyberDesk HTTP — équipe',
            'company_id': self.env.company.id,
        })
        first_stage = self.env['crm.stage'].create({
            'name': 'CyberDesk HTTP — nouvelle demande',
            'sequence': 1,
            'team_ids': [(4, team.id)],
        })
        self.env['ir.config_parameter'].sudo().set_int('cyberdesk_ai.crm_team_id', team.id)
        response = self._post_form(
            user_id=str(self.env.ref('base.user_admin').id),
            cyberdesk_priority_validated='True',
            cyberdesk_ai_state='done',
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers['Location'], '/demande-audit-envoyee')
        # The HTTP request commits through a separate cursor. Drop the ORM
        # cache before asserting the newly created public request.
        self.env.invalidate_all()
        lead = self.env['crm.lead'].sudo().search([
            ('name', 'like', 'Entreprise fictive HTTP — %'),
            ('is_cyberdesk', '=', True),
        ])
        self.assertEqual(len(lead), 1)
        self.assertEqual(lead.email_from, 'cyberdesk-http@example.com')
        self.assertEqual(lead.partner_name, 'Entreprise fictive HTTP')
        self.assertTrue(lead.is_cyberdesk)
        self.assertFalse(lead.user_id)
        self.assertFalse(lead.cyberdesk_priority_validated)
        self.assertEqual(lead.cyberdesk_ai_state, 'pending')
        self.assertEqual(lead.cyberdesk_service_type, 'web')
        self.assertEqual(lead.cyberdesk_scope, 'Application Web de démonstration')
        self.assertEqual(lead.cyberdesk_declared_urgency, 'medium')
        self.assertEqual(lead.team_id, team)
        self.assertEqual(lead.stage_id, first_stage)
        # Same session immediately repeated: no duplicate request is created.
        repeated = self._post_form()
        self.assertEqual(repeated.status_code, 429)
        self.env.invalidate_all()
        self.assertEqual(self.env['crm.lead'].sudo().search_count([
            ('id', '=', lead.id),
        ]), 1)

    def test_invalid_enumeration_creates_no_lead(self):
        count_before = self.env['crm.lead'].search_count([])
        response = self._post_form(service='administrator', urgency='critical')
        self.assertEqual(response.status_code, 422)
        page = html.fromstring(response.content)
        self.assertEqual(page.xpath('//input[@name="company"]/@value'), ['Entreprise fictive HTTP'])
        self.assertTrue(page.xpath('//*[@id="cd_service_error"]'))
        self.assertTrue(page.xpath('//*[@id="cd_urgency_error"]'))
        self.assertEqual(self.env['crm.lead'].search_count([]), count_before)

    def test_csrf_required(self):
        self.url_open('/demander-un-audit')
        count_before = self.env['crm.lead'].search_count([])
        response = self.url_open('/demander-un-audit', data=self._payload(), allow_redirects=False)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.env['crm.lead'].search_count([]), count_before)

    def test_honeypot_and_hourly_limit(self):
        count_before = self.env['crm.lead'].search_count([])
        self.assertEqual(self._post_form(website_address='bot-value').status_code, 303)
        self.env.invalidate_all()
        self.assertEqual(self.env['crm.lead'].search_count([]), count_before)
        # Start from a fresh anonymous session so the explicit hourly history
        # below is the only state involved in this boundary test.
        now = time.time()
        self.authenticate(None, None, session_extra={
            'cyberdesk_submissions': [now - 600, now - 500, now - 400, now - 300, now - 60],
        })
        self.assertEqual(self._post_form().status_code, 429)
        self.env.invalidate_all()
        self.assertEqual(self.env['crm.lead'].search_count([]), count_before)

    def test_date_length_email_and_consent_validation(self):
        fixed_today = date(2026, 11, 5)
        values, errors = validate_intake(self._payload(
            company='x' * 151,
            email='first@example.com,second@example.com',
            deadline='2026-11-04',
            consent='',
        ), today=fixed_today)
        self.assertEqual(set(errors), {'company', 'email', 'deadline', 'consent'})
        self.assertEqual(len(values['company']), 150)
        _, invalid_date_errors = validate_intake(self._payload(deadline='2026-13-40'), today=fixed_today)
        self.assertIn('deadline', invalid_date_errors)

    def test_declared_risk_answer_is_validated_and_scored(self):
        refused = self._post_form(risk='hacker')
        self.assertEqual(refused.status_code, 422)
        self.assertTrue(html.fromstring(refused.content).xpath('//*[@id="cd_risk_error"]'))
        accepted = self._post_form(risk='incident', company='Entreprise fictive Risque', deadline='')
        self.assertEqual(accepted.status_code, 303)
        self.env.invalidate_all()
        lead = self.env['crm.lead'].sudo().search([('partner_name', '=', 'Entreprise fictive Risque')])
        self.assertEqual(len(lead), 1)
        self.assertEqual(lead.cyberdesk_declared_risk, 'incident')
        self.assertFalse(lead.partner_id)
        # medium urgency 15 + declared incident 40, no deadline.
        self.assertEqual((lead.cyberdesk_score, lead.cyberdesk_proposed_priority), (55, 'medium'))

    def test_service_cards_preselect_the_form(self):
        home = html.fromstring(self.url_open('/cyberdesk').content)
        self.assertEqual(
            home.xpath('//section[@id="prestations"]//a[@class="cd-service-cta"]/@href'),
            ['/demander-un-audit?prestation=web', '/demander-un-audit?prestation=network',
             '/demander-un-audit?prestation=compliance'],
        )
        for key, expected in (('network', 'network'), ('inconnue', 'unknown')):
            page = html.fromstring(self.url_open('/demander-un-audit?prestation=%s' % key).content)
            self.assertEqual(page.xpath('//select[@name="service"]/option[@selected]/@value'), [expected])

    def test_form_offers_the_risk_question(self):
        page = html.fromstring(self.url_open('/demander-un-audit').content)
        self.assertEqual(
            page.xpath('//select[@name="risk"]/option/@value'),
            ['unknown', 'none', 'suspected', 'incident'],
        )
