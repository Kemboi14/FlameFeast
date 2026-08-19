# -*- coding: utf-8 -*-
import logging
from datetime import datetime, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

ESCALATION_LEVELS = [
    ("none", "None"),
    ("kitchen", "Kitchen Alert"),
    ("waiter", "Waiter Alert"),
    ("manager", "Manager Alert"),
]

# order matters: index = severity rank, used to decide "did this get worse"
ESCALATION_ORDER = ["none", "kitchen", "waiter", "manager"]

STATE_SELECTION = [
    ("new", "New"),
    ("in_progress", "In Progress"),
    ("ready", "Ready"),
    ("served", "Served"),
    ("cancelled", "Cancelled"),
]

CLOSED_STATES = ("ready", "served", "cancelled")


class RestaurantOrderAging(models.Model):
    """A single kitchen ticket being watched for aging / escalation.

    Lifecycle:
      new -> in_progress -> ready -> served
                                  \\-> cancelled

    The escalation clock starts at `kitchen_received_time` (NOT
    `placed_time`) - see module description for why: a waiter can take an
    order and only submit it to the kitchen a few minutes later during a
    rush, and that gap shouldn't count against the kitchen.
    """

    _name = "restaurant.order.aging"
    _description = "Restaurant Order Aging Ticket"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "kitchen_received_time desc"
    _rec_name = "name"

    name = fields.Char(
        string="Ticket",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )

    branch_id = fields.Many2one(
        "restaurant.branch",
        string="Branch",
        required=True,
        index=True,
        tracking=True,
    )
    table_number = fields.Char(string="Table")

    pos_order_id = fields.Many2one(
        "pos.order",
        string="POS Order",
        ondelete="cascade",
        index=True,
    )
    pos_order_ref = fields.Char(
        related="pos_order_id.pos_reference",
        string="Order Ref",
        store=True,
        readonly=True,
    )

    waiter_id = fields.Many2one("res.users", string="Waiter", tracking=True)

    dish_summary = fields.Char(
        string="Dish(es)",
        help="Free-text summary of items on this ticket, for quick "
        "reference on the kanban/list. Detailed per-dish aging is a "
        "Phase 2 feature.",
    )

    placed_time = fields.Datetime(
        string="Order Placed",
        default=fields.Datetime.now,
        help="When the waiter took the order.",
    )
    kitchen_received_time = fields.Datetime(
        string="Kitchen Received",
        tracking=True,
        help="When the ticket actually reached the kitchen. The "
        "escalation clock starts here, not at Order Placed.",
    )
    resolved_time = fields.Datetime(
        string="Resolved At",
        readonly=True,
        help="Timestamp when the ticket left an escalated state "
        "(marked Ready) - used to compute how long it actually took "
        "once flagged.",
    )

    state = fields.Selection(
        STATE_SELECTION,
        string="Status",
        default="new",
        required=True,
        tracking=True,
    )
    escalation_level = fields.Selection(
        ESCALATION_LEVELS,
        string="Escalation",
        default="none",
        required=True,
        tracking=True,
    )

    threshold_kitchen_minutes = fields.Integer(
        string="Kitchen Threshold (min)", compute="_compute_thresholds"
    )
    threshold_waiter_minutes = fields.Integer(
        string="Waiter Threshold (min)", compute="_compute_thresholds"
    )
    threshold_manager_minutes = fields.Integer(
        string="Manager Threshold (min)", compute="_compute_thresholds"
    )

    elapsed_minutes = fields.Float(
        string="Elapsed (min)",
        compute="_compute_elapsed_minutes",
    )
    resolution_minutes = fields.Float(
        string="Resolution Time (min)",
        compute="_compute_resolution_minutes",
        store=True,
        help="Minutes between Kitchen Received and Resolved At. Populated "
        "once the ticket is marked Ready. This is the dataset that "
        "eventually shows which branch/dish/shift consistently breaches "
        "thresholds.",
    )

    color = fields.Integer(string="Kanban Color", compute="_compute_color")
    active = fields.Boolean(default=True)

    manager_notified = fields.Boolean(
        string="Manager Notified", default=False, readonly=True
    )

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends("branch_id")
    def _compute_thresholds(self):
        config_model = self.env["restaurant.order.aging.config"]
        for rec in self:
            k, w, m = config_model.get_thresholds_for_branch(rec.branch_id.id)
            rec.threshold_kitchen_minutes = k
            rec.threshold_waiter_minutes = w
            rec.threshold_manager_minutes = m

    def _compute_elapsed_minutes(self):
        now = fields.Datetime.now()
        for rec in self:
            if rec.kitchen_received_time and rec.state not in CLOSED_STATES:
                delta = now - rec.kitchen_received_time
                rec.elapsed_minutes = round(delta.total_seconds() / 60.0, 1)
            elif rec.kitchen_received_time and rec.resolved_time:
                delta = rec.resolved_time - rec.kitchen_received_time
                rec.elapsed_minutes = round(delta.total_seconds() / 60.0, 1)
            else:
                rec.elapsed_minutes = 0.0

    @api.depends("kitchen_received_time", "resolved_time")
    def _compute_resolution_minutes(self):
        for rec in self:
            if rec.kitchen_received_time and rec.resolved_time:
                delta = rec.resolved_time - rec.kitchen_received_time
                rec.resolution_minutes = round(delta.total_seconds() / 60.0, 1)
            else:
                rec.resolution_minutes = 0.0

    @api.depends("escalation_level", "state")
    def _compute_color(self):
        # Odoo kanban standard colour indices
        color_map = {"none": 10, "kitchen": 3, "waiter": 2, "manager": 1}
        for rec in self:
            if rec.state in ("served", "cancelled"):
                rec.color = 10  # green/neutral - closed
            else:
                rec.color = color_map.get(rec.escalation_level, 10)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "restaurant.order.aging"
                ) or _("New")
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Actions (buttons)
    # ------------------------------------------------------------------
    def action_send_to_kitchen(self):
        """Marks the clock start. Idempotent - calling again just resets
        state to in_progress without re-stamping the time, to avoid
        accidentally resetting an aging clock by mis-click."""
        for rec in self:
            if not rec.kitchen_received_time:
                rec.kitchen_received_time = fields.Datetime.now()
            if rec.state == "new":
                rec.state = "in_progress"
        return True

    def action_mark_ready(self):
        for rec in self:
            rec.write(
                {
                    "state": "ready",
                    "resolved_time": fields.Datetime.now(),
                }
            )
            rec.message_post(
                body=_(
                    "Ticket marked Ready. Resolution time: %.1f min "
                    "(escalation level reached: %s)."
                )
                % (rec.resolution_minutes, rec.escalation_level)
            )
        return True

    def action_mark_served(self):
        self.write({"state": "served"})
        return True

    def action_cancel(self):
        self.write({"state": "cancelled"})
        return True

    def action_reset_escalation(self):
        """Manual override if a manager wants to clear a false alarm."""
        self.write({"escalation_level": "none", "manager_notified": False})
        return True

    # ------------------------------------------------------------------
    # Escalation engine - called by ir.cron every minute
    # ------------------------------------------------------------------
    @api.model
    def cron_check_escalations(self):
        open_tickets = self.search(
            [("state", "not in", list(CLOSED_STATES)), ("kitchen_received_time", "!=", False)]
        )
        _logger.debug("Order aging cron: checking %d open ticket(s)", len(open_tickets))
        for ticket in open_tickets:
            ticket._evaluate_escalation()

    def _evaluate_escalation(self):
        self.ensure_one()
        if not self.kitchen_received_time:
            return
        elapsed = (
            fields.Datetime.now() - self.kitchen_received_time
        ).total_seconds() / 60.0

        target_level = "none"
        if elapsed >= self.threshold_manager_minutes:
            target_level = "manager"
        elif elapsed >= self.threshold_waiter_minutes:
            target_level = "waiter"
        elif elapsed >= self.threshold_kitchen_minutes:
            target_level = "kitchen"

        current_rank = ESCALATION_ORDER.index(self.escalation_level)
        target_rank = ESCALATION_ORDER.index(target_level)

        if target_rank > current_rank:
            self.write({"escalation_level": target_level})
            self._fire_escalation_notification(target_level, elapsed)

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    def _fire_escalation_notification(self, level, elapsed_minutes):
        self.ensure_one()
        messages = {
            "kitchen": _(
                "Ticket %(name)s (table %(table)s) has been in the kitchen "
                "for %(mins).0f min - past the %(threshold)d min kitchen "
                "threshold."
            )
            % {
                "name": self.name,
                "table": self.table_number or "-",
                "mins": elapsed_minutes,
                "threshold": self.threshold_kitchen_minutes,
            },
            "waiter": _(
                "Ticket %(name)s (table %(table)s) is now %(mins).0f min "
                "old. Please check in with the table."
            )
            % {"name": self.name, "table": self.table_number or "-", "mins": elapsed_minutes},
            "manager": _(
                "ESCALATION: Ticket %(name)s (table %(table)s) has "
                "breached the manager threshold at %(mins).0f min. "
                "Immediate attention needed."
            )
            % {"name": self.name, "table": self.table_number or "-", "mins": elapsed_minutes},
        }
        body = messages.get(level, _("Ticket %s escalated.") % self.name)

        # 1. Chatter log - always, so there is an audit trail regardless of
        #    who was online to see the live notification.
        self.message_post(body=body)

        # 2. Live bus notification to a per-branch channel. A lightweight
        #    OWL widget on the kitchen/POS screen would subscribe to this
        #    channel to show a banner/sound in real time - that frontend
        #    piece is out of scope for this backend module and is a
        #    natural Phase 2 addition.
        channel = "restaurant_order_aging_branch_%s" % self.branch_id.id
        notif_type = "warning" if level in ("kitchen", "waiter") else "danger"
        self.env["bus.bus"]._sendone(
            channel,
            "restaurant_order_aging_notification",
            {
                "ticket_id": self.id,
                "name": self.name,
                "branch_id": self.branch_id.id,
                "level": level,
                "message": body,
                "type": notif_type,
            },
        )

        # 3. Waiter alert -> Odoo activity assigned to the waiter, so it
        #    shows in their activity list even if they're not staring at
        #    a screen right now.
        if level == "waiter" and self.waiter_id:
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                summary=_("Ticket %s is aging") % self.name,
                note=body,
                user_id=self.waiter_id.id,
            )

        # 4. Manager alert -> activity to branch manager(s) + optional
        #    external push (SMS/WhatsApp) if they're not actively logged
        #    in. External push is a stub in the MVP.
        if level == "manager":
            self.manager_notified = True
            managers = self._get_branch_managers()
            for manager in managers:
                self.activity_schedule(
                    "mail.mail_activity_data_todo",
                    summary=_("ESCALATED: Ticket %s needs attention") % self.name,
                    note=body,
                    user_id=manager.id,
                )
                if not self._user_is_present(manager) and self._should_push_externally():
                    self._notify_manager_external(manager, body)

    def _get_branch_managers(self):
        """Returns res.users recordset of managers for this ticket's
        branch. ASSUMPTION: managers are identified via membership in the
        'restaurant_order_aging.group_order_aging_manager' group AND a
        branch_ids field on res.users (provided by restaurant_branch_core
        in your existing setup). Adjust the domain below if your actual
        branch-user relationship is modeled differently."""
        self.ensure_one()
        group = self.env.ref(
            "restaurant_order_aging.group_order_aging_manager", raise_if_not_found=False
        )
        if not group:
            return self.env["res.users"]
        users = group.users
        if "branch_ids" in self.env["res.users"]._fields:
            users = users.filtered(lambda u: self.branch_id in u.branch_ids)
        return users

    def _user_is_present(self, user):
        """Checks Odoo's bus presence to decide if the manager is actively
        logged in right now (im_status 'online'/'away' vs 'offline')."""
        presence = self.env["bus.presence"].search(
            [("user_id", "=", user.id)], limit=1
        )
        return bool(presence and presence.status == "online")

    def _should_push_externally(self):
        self.ensure_one()
        config = self.env["restaurant.order.aging.config"].search(
            [("branch_id", "=", self.branch_id.id)], limit=1
        )
        return bool(config and config.notify_manager_externally)

    def _notify_manager_external(self, manager, message):
        """Phase 2 stub: wire this to Twilio / Africa's Talking (SMS) or
        the WhatsApp Business API. Left as a logged no-op in the MVP so
        the escalation flow is testable end-to-end without a paid API
        dependency."""
        self.ensure_one()
        _logger.info(
            "[order_aging] Would push external notification to %s: %s",
            manager.login,
            message,
        )
        self.message_post(
            body=_(
                "(Phase 2 stub) External push to manager %s was skipped - "
                "no SMS/WhatsApp provider configured yet."
            )
            % manager.name
        )
