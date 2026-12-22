"""Public intake: create only an allowlisted CRM request, never call an AI API."""

import re
import time
from datetime import date
from html import escape

from odoo import http, tools
from odoo.http import request


SERVICE_OPTIONS = (
    ('unknown', 'Je souhaite être conseillé'),
    ('web', 'Test d’intrusion d’une application Web'),
    ('network', 'Audit de sécurité réseau'),
    ('compliance', 'Audit de conformité'),
    ('other', 'Autre besoin de cybersécurité'),
)
RISK_OPTIONS = (
    ('unknown', 'Je ne sais pas'),
    ('none', 'Non, aucun incident ni risque connu'),
    ('suspected', 'Oui, une faiblesse ou un risque est soupçonné'),
    ('incident', 'Oui, un incident de sécurité est en cours ou récent'),
)
URGENCY_OPTIONS = (
    ('low', 'Planifiée — sans urgence particulière'),
    ('medium', 'À organiser prochainement'),
    ('high', 'Urgente — délai court ou risque signalé'),
)


def validate_intake(submitted, today=None):
    """Validate independently of the request, keeping only the permitted inputs."""
    today = today or date.today()
    limits = {
        'company': 150, 'contact': 150, 'email': 254, 'need': 6000,
        'scope': 3000, 'constraints': 2000, 'service': 30,
        'urgency': 20, 'risk': 20, 'deadline': 10, 'consent': 10,
    }
    values, errors = {}, {}
    for key, limit in limits.items():
        raw = submitted.get(key, '')
        value = raw.strip() if isinstance(raw, str) else ''
        if len(value) > limit:
            errors[key] = 'Ce champ dépasse la longueur autorisée.'
        # Bound reflected values too, even when the original submission is invalid.
        values[key] = value[:limit]
    for key, message in (
        ('company', 'Indiquez le nom de votre entreprise.'),
        ('contact', 'Indiquez votre nom.'),
        ('email', 'Indiquez une adresse e-mail valide.'),
        ('need', 'Décrivez votre besoin en au moins 20 caractères.'),
    ):
        if not values[key] or (key == 'need' and len(values[key]) < 20):
            errors[key] = message
    # A single address is expected; refuse display names, lists and control characters.
    if not re.fullmatch(r'[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+', values['email']):
        errors['email'] = 'Indiquez une seule adresse e-mail valide.'
    elif not tools.email_normalize(values['email']):
        errors['email'] = 'Cette adresse e-mail n’est pas valide.'
    if values['service'] not in dict(SERVICE_OPTIONS):
        errors['service'] = 'Choisissez une prestation dans la liste.'
    if values['urgency'] not in dict(URGENCY_OPTIONS):
        errors['urgency'] = 'Choisissez un niveau d’urgence dans la liste.'
    # Older forms did not send this optional answer: it then stays unknown.
    values['risk'] = values['risk'] or 'unknown'
    if values['risk'] not in dict(RISK_OPTIONS):
        errors['risk'] = 'Choisissez une réponse dans la liste.'
    if values['deadline']:
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', values['deadline']):
                raise ValueError('invalid ISO date')
            deadline = date.fromisoformat(values['deadline'])
            if deadline < today:
                errors['deadline'] = 'La date souhaitée ne peut pas être dans le passé.'
        except ValueError:
            errors['deadline'] = 'Indiquez une date valide.'
    if values['consent'] != 'yes':
        errors['consent'] = 'Votre accord est nécessaire pour traiter votre demande.'
    return values, errors


class CyberdeskWebsite(http.Controller):

    @http.route('/cyberdesk', type='http', auth='public', website=True, sitemap=True)
    def landing(self, **kwargs):
        return request.render('cyberdesk_ai.website_home', {})

    def _render_form(self, values=None, errors=None, status=200):
        return request.render('cyberdesk_ai.website_audit_form', {
            'cd_values': values or {'service': 'unknown', 'urgency': 'low', 'risk': 'unknown'},
            'cd_errors': errors or {},
            'cd_services': SERVICE_OPTIONS,
            'cd_urgencies': URGENCY_OPTIONS,
            'cd_risks': RISK_OPTIONS,
            'cd_today': date.today().isoformat(),
        }, status=status)

    @http.route('/demander-un-audit', type='http', auth='public', website=True,
                methods=['GET', 'POST'], csrf=True, sitemap=True)
    def audit_request(self, **submitted):
        if request.httprequest.method == 'GET':
            # The home page service cards link here with ?prestation=<service key>.
            service = submitted.get('prestation')
            if service in dict(SERVICE_OPTIONS):
                return self._render_form({'service': service, 'urgency': 'low', 'risk': 'unknown'})
            return self._render_form()

        # The field is hidden to people but remains visible to simple form bots.
        if submitted.get('website_address'):
            return request.redirect('/demande-audit-envoyee', code=303)

        values, errors = validate_intake(submitted)
        if errors:
            return self._render_form(values, errors, status=422)

        now = time.time()
        recent = [float(stamp) for stamp in request.session.get('cyberdesk_submissions', [])
                  if isinstance(stamp, (int, float)) and 0 <= now - stamp < 3600]
        if recent and now - recent[-1] < 30:
            errors['_form'] = 'Votre précédente demande a été reçue. Patientez 30 secondes avant un nouvel envoi.'
        elif len(recent) >= 5:
            errors['_form'] = 'La limite de cinq demandes par heure est atteinte. Réessayez plus tard.'
        if errors:
            return self._render_form(values, errors, status=429)

        service_label = dict(SERVICE_OPTIONS)[values['service']]
        # Plain user text is escaped before entering the HTML description field.
        parts = [
            ('Besoin exprimé', values['need']),
            ('Périmètre concerné', values['scope'] or 'Non précisé'),
            ('Contraintes', values['constraints'] or 'Non précisées'),
        ]
        description = ''.join(
            '<h3>%s</h3><p>%s</p>' % (escape(title), escape(text).replace('\n', '<br/>'))
            for title, text in parts
        )
        description += '<p>Accord de traitement recueilli via le formulaire CyberDesk.</p>'
        # Odoo 20 keeps the routed website on the environment, not the HTTP request.
        website = request.env.website
        lead_values = {
            'name': '%s — %s' % (values['company'], service_label),
            'type': 'opportunity',
            'partner_name': values['company'],
            'contact_name': values['contact'],
            'email_from': values['email'],
            'description': description,
            'company_id': website.company_id.id,
            'user_id': False,
            'is_cyberdesk': True,
            'cyberdesk_service_type': values['service'],
            'expected_revenue': {
                'web': 15000.0,
                'network': 12000.0,
                'compliance': 10000.0,
            }.get(values['service'], 0.0),
            'probability': 20.0,
            'cyberdesk_declared_urgency': values['urgency'],
            'cyberdesk_declared_risk': values['risk'],
            'cyberdesk_deadline': values['deadline'] or False,
            'cyberdesk_scope': values['scope'],
            'cyberdesk_constraints': values['constraints'],
            'cyberdesk_ai_state': 'pending',
        }
        team_parameter = request.env['ir.config_parameter'].sudo().get_int('cyberdesk_ai.crm_team_id', 0)
        if team_parameter:
            team = request.env['crm.team'].sudo().browse(team_parameter).exists()
            if team and (not team.company_id or team.company_id == website.company_id):
                lead_values['team_id'] = team.id
                initial_stage = request.env['crm.stage'].sudo().search([
                    ('team_ids', 'in', team.ids), ('is_won', '=', False),
                ], order='sequence, id', limit=1)
                if initial_stage:
                    lead_values['stage_id'] = initial_stage.id
        request.env['crm.lead'].sudo().with_context(
            mail_create_nosubscribe=True,
            mail_create_nolog=True,
            tracking_disable=True,
            mail_notify_force_send=False,
        ).create(lead_values)
        request.session['cyberdesk_submissions'] = recent + [now]
        return request.redirect('/demande-audit-envoyee', code=303)

    @http.route('/demande-audit-envoyee', type='http', auth='public', website=True,
                methods=['GET'], sitemap=False)
    def audit_confirmation(self, **kwargs):
        # No request identifier is exposed, and no public lookup of CRM records exists.
        return request.render('cyberdesk_ai.website_audit_thanks', {})
