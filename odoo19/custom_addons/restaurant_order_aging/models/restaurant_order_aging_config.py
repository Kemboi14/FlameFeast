# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class RestaurantOrderAgingConfig(models.Model):
    """One threshold-configuration record per branch.

    MVP note: thresholds here are flat per branch (not per dish), per the
    agreed MVP scope. `avg_prep_minutes` on the ticket line is provided as
    an optional override hook for Phase 2 (per-dish thresholds) without
    requiring a schema change later.
    """

    _name = "restaurant.order.aging.config"
    _description = "Order Aging Threshold Configuration"
    _rec_name = "branch_id"

    branch_id = fields.Many2one(
        "restaurant.branch",
        string="Branch",
        required=True,
        ondelete="cascade",
        index=True,
    )
    active = fields.Boolean(default=True)

    threshold_kitchen_minutes = fields.Integer(
        string="Kitchen Alert (min)",
        default=10,
        required=True,
        help="Minutes after kitchen receives the ticket before the kitchen "
        "screen shows a nudge.",
    )
    threshold_waiter_minutes = fields.Integer(
        string="Waiter Alert (min)",
        default=15,
        required=True,
        help="Minutes after kitchen receipt before the assigned waiter is "
        "notified.",
    )
    threshold_manager_minutes = fields.Integer(
        string="Manager Alert (min)",
        default=20,
        required=True,
        help="Minutes after kitchen receipt before the branch manager is "
        "escalated to.",
    )

    notify_manager_externally = fields.Boolean(
        string="Push Manager Alerts Externally (SMS/WhatsApp)",
        default=False,
        help="Phase 2: if enabled, and the manager is not actively logged "
        "in, an external push is attempted via _notify_manager_external(). "
        "Left off by default in the MVP.",
    )

    _branch_uniq = models.Constraint(
        "unique(branch_id)",
        "There is already a threshold configuration for this branch.",
    )

    @api.constrains(
        "threshold_kitchen_minutes",
        "threshold_waiter_minutes",
        "threshold_manager_minutes",
    )
    def _check_threshold_order(self):
        for rec in self:
            if not (
                0
                < rec.threshold_kitchen_minutes
                < rec.threshold_waiter_minutes
                < rec.threshold_manager_minutes
            ):
                raise ValidationError(
                    "Thresholds must be positive and strictly increasing: "
                    "Kitchen < Waiter < Manager "
                    "(got %s < %s < %s)."
                    % (
                        rec.threshold_kitchen_minutes,
                        rec.threshold_waiter_minutes,
                        rec.threshold_manager_minutes,
                    )
                )

    @api.model
    def get_thresholds_for_branch(self, branch_id):
        """Return (kitchen, waiter, manager) threshold minutes for a branch,
        falling back to sane defaults if no config row exists yet."""
        config = self.search([("branch_id", "=", branch_id)], limit=1)
        if config:
            return (
                config.threshold_kitchen_minutes,
                config.threshold_waiter_minutes,
                config.threshold_manager_minutes,
            )
        return (10, 15, 20)
