from odoo import fields, models


class PosOrder(models.Model):
    _inherit = "pos.order"

    branch_id = fields.Many2one(
        related="session_id.branch_id",
        string="Branch",
        store=True,
        readonly=True,
        help="Stored and related, so any pivot/graph/list view can group "
        "or filter by branch immediately via Odoo's generic 'Add Custom "
        "Group' - no extra reporting view needed just for this.",
    )
