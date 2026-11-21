/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class CyberdeskDashboard extends Component {
    static template = "cyberdesk_ai.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ loading: true, data: null });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        try {
            this.state.data = await this.orm.call(
                "crm.lead",
                "get_cyberdesk_dashboard_data",
                []
            );
        } catch (error) {
            this.notification.add(
                "Le tableau de bord CyberDesk n’a pas pu être chargé.",
                { type: "danger" }
            );
            throw error;
        } finally {
            this.state.loading = false;
        }
    }

    openRequests(domain = []) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Demandes d’audit",
            res_model: "crm.lead",
            views: [[false, "list"], [false, "kanban"], [false, "form"]],
            domain: [["is_cyberdesk", "=", true], ...domain],
            context: { cyberdesk_only: true, default_is_cyberdesk: true },
        });
    }

    openLead(leadId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Demande d’audit",
            res_model: "crm.lead",
            res_id: leadId,
            views: [[false, "form"]],
        });
    }

    openMissions() {
        this.action.doAction("cyberdesk_ai.action_cyberdesk_missions");
    }

    openEvidence() {
        this.action.doAction("cyberdesk_ai.action_cyberdesk_evidence");
    }
}

registry.category("actions").add("cyberdesk_ai.dashboard", CyberdeskDashboard);
