/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class TicketWatchSystray extends Component {
    static template = "restaurant_order_aging.TicketWatchSystray";

    setup() {
        this.orderAgingAlerts = useService("order_aging_alerts");
        this.state = useState(this.orderAgingAlerts.state);
    }

    get alertCount() {
        return this.state.alerts.length;
    }

    get hasAlerts() {
        return this.state.alerts.filter((a) => !a.acknowledged).length;
    }

    get highestLevel() {
        const alerts = this.state.alerts;
        if (alerts.some((a) => a.level === "manager")) {
            return "manager";
        }
        if (alerts.some((a) => a.level === "waiter")) {
            return "waiter";
        }
        if (alerts.some((a) => a.level === "kitchen")) {
            return "kitchen";
        }
        return null;
    }

    get highestLevelClass() {
        const level = this.highestLevel;
        return level ? `ticket_watch_systray--${level}` : "";
    }

    get sortedAlerts() {
        // Manager first, then waiter, then kitchen; newest first within a level.
        const order = { manager: 0, waiter: 1, kitchen: 2 };
        return [...this.state.alerts].sort((a, b) => {
            const levelDiff = order[a.level] - order[b.level];
            if (levelDiff !== 0) return levelDiff;
            return b.createdAt - a.createdAt;
        });
    }

    formatElapsed(createdAt) {
        const minutes = Math.floor((Date.now() - createdAt) / 60000);
        if (minutes < 1) return "just now";
        return `${minutes} min ago`;
    }

    onAcknowledge(alertId) {
        this.orderAgingAlerts.acknowledge(alertId);
    }

    onDismiss(alertId) {
        this.orderAgingAlerts.dismiss(alertId);
    }
}

registry.category("pos_systray").add(
    "TicketWatchSystray",
    { Component: TicketWatchSystray },
    { sequence: 5 }
);