/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { Component, useState, onWillStart } from "@odoo/owl";

/**
 * Systray widget shown only to users with more than one allowed branch.
 *
 * Deliberately does NOT use useService("user") - that frontend service
 * name/shape has shifted across Odoo versions and isn't worth chasing.
 * Instead, both branch reads and the branch switch itself go through
 * self-scoped res.users methods (see models/res_users.py), so this
 * component only ever needs the "orm" service, which is stable.
 *
 * Scope note: this only updates the user's `default_branch_id`
 * preference (a convenience shortcut for what's already editable on the
 * user form) and reloads. It does NOT implement a single "active branch"
 * session filter across backend views - record rules in this module
 * scope by the full `branch_ids` set, not a single active branch. True
 * per-session active-branch filtering (like Odoo's multi-company
 * switcher) is a possible future enhancement, not implemented here.
 */
export class BranchSwitcher extends Component {
    static template = "restaurant_branch_core.BranchSwitcher";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            branches: [],
            currentBranchId: false,
        });

        onWillStart(async () => {
            const data = await this.orm.call(
                "res.users",
                "get_my_branch_switcher_data",
                []
            );
            if (data.branch_ids.length > 1) {
                this.state.branches = await this.orm.searchRead(
                    "restaurant.branch",
                    [["id", "in", data.branch_ids]],
                    ["id", "name", "code"]
                );
                this.state.currentBranchId = data.default_branch_id;
            }
        });
    }

    get currentBranchName() {
        const branch = this.state.branches.find(
            (b) => b.id === this.state.currentBranchId
        );
        return branch ? branch.name : _t("Select branch");
    }

    async selectBranch(branchId) {
        await this.orm.call("res.users", "set_my_default_branch", [branchId]);
        this.state.currentBranchId = branchId;
        this.notification.add(_t("Default branch updated. Reloading..."), {
            type: "success",
        });
        browser.setTimeout(() => browser.location.reload(), 800);
    }
}

registry.category("systray").add(
    "restaurant_branch_core.BranchSwitcher",
    { Component: BranchSwitcher },
    { sequence: 1 }
);
