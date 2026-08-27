/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

/**
 * Fixed-position banner stack for restaurant.order.aging escalations.
 * Registered in "main_components" (not patched into an internal POS
 * screen component) so it survives POS screen navigation and doesn't
 * depend on any single internal component's file path - which is the
 * thing that broke across version bumps before.
 */
export class OrderAgingBanner extends Component {
    static template = "restaurant_order_aging.OrderAgingBanner";
    static props = {};

    setup() {
        this.alertsService = useService("order_aging_alerts");
        // useState here just makes the component re-render on mutation;
        // the actual source of truth is the reactive state living in
        // the service, so it's fine that other components could read
        // the same service state too.
        this.state = useState(this.alertsService.state);
    }

    get visibleAlerts() {
        // Most recent first.
        return [...this.state.alerts].sort((a, b) => b.createdAt - a.createdAt);
    }

    levelLabel(level) {
        return {
            kitchen: "Kitchen",
            waiter: "Waiter",
            manager: "Manager",
        }[level] || level;
    }

    onAcknowledge(alert) {
        this.alertsService.acknowledge(alert.id);
    }

    onDismiss(alert) {
        this.alertsService.dismiss(alert.id);
    }
}

registry.category("main_components").add("OrderAgingBanner", {
    Component: OrderAgingBanner,
});
