# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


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
                table_number = order.table_id.name or ""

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
