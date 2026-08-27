# -*- coding: utf-8 -*-
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = "pos.order"

    aging_ticket_id = fields.Many2one(
        "restaurant.order.aging",
        string="Aging Ticket",
        copy=False,
        readonly=True,
    )
    aging_escalation_level = fields.Selection(
        related="aging_ticket_id.escalation_level",
        string="Aging Status",
        readonly=True,
    )

    # ------------------------------------------------------------------
    # Auto-trigger on send-to-kitchen
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        """The POS frontend doesn't always create a draft order and then
        `write()` the kitchen-send state onto it separately - for a
        table order taken and sent in one go, the synced order arrives
        as a single `create()` call that already carries
        `last_order_preparation_change` in vals. If we only hook
        `write()` (below), that case never creates/advances an aging
        ticket at all, even though the order genuinely went to the
        kitchen. So we mirror the same check here, on the vals dict
        for each record about to be created, since `self` doesn't
        exist yet for the new orders at this point."""
        orders = super().create(vals_list)
        for order, vals in zip(orders, vals_list):
            if vals.get("last_order_preparation_change"):
                order._auto_create_or_advance_aging_ticket()
        return orders

    def write(self, vals):
        """`last_order_preparation_change` is the field the POS frontend's
        sendOrderInPreparation() -> updateLastOrderChange() actually
        writes when an order is sent to the kitchen printer / prep
        display - this fires on every send, independent of payment state
        (draft orders get sent to the kitchen before checkout in a
        restaurant flow). That write is therefore the real "customer's
        order reached the kitchen" signal, NOT order.state turning
        'paid' - so we hook here instead of _process_order/write on
        state, which would fire far too late (or never, for dine-in
        orders that sit open for a while)."""
        res = super().write(vals)
        if vals.get("last_order_preparation_change"):
            for order in self:
                order._auto_create_or_advance_aging_ticket()
        return res

    def _auto_create_or_advance_aging_ticket(self):
        """Best-effort: never let aging-ticket bookkeeping break the
        actual kitchen send. Missing branch config, etc. gets logged,
        not raised, so a misconfigured POS config doesn't block service."""
        self.ensure_one()
        try:
            if not self.aging_ticket_id:
                self.action_create_aging_ticket()
            if self.aging_ticket_id and self.aging_ticket_id.state == "new":
                self.aging_ticket_id.action_send_to_kitchen()
        except UserError as exc:
            _logger.warning(
                "Order aging: could not auto-create/advance ticket for "
                "POS order %s: %s",
                self.id,
                exc,
            )

    def action_create_aging_ticket(self):
        """Manual trigger button on the POS backend order form (also
        callable from a POS frontend button if you extend the frontend
        later). ASSUMPTION: `branch_id` exists on pos.order/pos.config via
        your restaurant_branch_core module - adjust the lookup below if
        the branch is derived differently (e.g. from `self.config_id`)."""
        aging_model = self.env["restaurant.order.aging"]
        for order in self:
            if order.aging_ticket_id:
                continue
            branch_id = False
            if "branch_id" in order._fields and order.branch_id:
                branch_id = order.branch_id.id
            elif "branch_id" in order.config_id._fields and order.config_id.branch_id:
                branch_id = order.config_id.branch_id.id

            if not branch_id:
                raise UserError(
                    _(
                        "Could not determine the branch for this order. "
                        "Make sure branch_id is set on the POS order or "
                        "its POS config."
                    )
                )

            table_number = ""
            if order.table_id:
                # `restaurant.table` has no `name` field in Odoo 19 - the
                # display identifier is the integer `table_number` field.
                table_number = str(order.table_id.table_number or "")

            ticket = aging_model.create(
                {
                    "branch_id": branch_id,
                    "table_number": table_number,
                    "pos_order_id": order.id,
                    "waiter_id": order.user_id.id if order.user_id else False,
                    "dish_summary": ", ".join(
                        order.lines.mapped("product_id.name")
                    ),
                    "placed_time": order.date_order or fields.Datetime.now(),
                }
            )
            order.aging_ticket_id = ticket.id
        return True

    def action_send_aging_ticket_to_kitchen(self):
        for order in self:
            if not order.aging_ticket_id:
                order.action_create_aging_ticket()
            order.aging_ticket_id.action_send_to_kitchen()
        return True

    def action_open_aging_ticket(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "restaurant.order.aging",
            "view_mode": "form",
            "res_id": self.aging_ticket_id.id,
            "target": "current",
        }