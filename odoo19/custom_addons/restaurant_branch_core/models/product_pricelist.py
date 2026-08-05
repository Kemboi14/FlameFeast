from odoo import fields, models


class ProductPricelist(models.Model):
    _inherit = "product.pricelist"

    branch_id = fields.Many2one(
        comodel_name="restaurant.branch",
        string="Branch",
        help="Branch this pricelist belongs to. Leave empty for the "
        "restaurant-wide default pricelist that applies when a branch has "
        "no dedicated pricelist of its own (see restaurant.branch."
        "pricelist_id).",
    )
