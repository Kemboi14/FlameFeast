from odoo import api, fields, models


class RestaurantBranch(models.Model):
    _name = "restaurant.branch"
    _description = "Restaurant Branch"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True, tracking=True)
    code = fields.Char(
        required=True,
        size=8,
        tracking=True,
        help="Short code used in reports and record names, e.g. NBO, MSA, KSM.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    warehouse_id = fields.Many2one(
        comodel_name="stock.warehouse",
        string="Warehouse",
        required=True,
        tracking=True,
        help="Stock warehouse that represents this branch's independent "
        "inventory. No stock moves are allowed between two branches' "
        "warehouses (enforced in restaurant_branch_inventory).",
    )
    pricelist_id = fields.Many2one(
        comodel_name="product.pricelist",
        string="Default Pricelist",
        tracking=True,
        help="Pricelist automatically applied for this branch's POS "
        "sessions and online orders. Leave empty to fall back to the "
        "restaurant-wide default pricelist (the pricelist with no branch "
        "set).",
    )
    phone = fields.Char()
    address = fields.Text()
    user_ids = fields.Many2many(
        comodel_name="res.users",
        relation="restaurant_branch_res_users_rel",
        column1="branch_id",
        column2="user_id",
        string="Assigned Users",
        copy=False,
        help="Users authorised to work on this branch. This is the same "
        "relation shown as 'Allowed Branches' on the user form - editing "
        "either side updates both.",
    )

    _sql_constraints = [
        (
            "code_uniq",
            "unique(code)",
            "A branch with this code already exists.",
        ),
        (
            "warehouse_uniq",
            "unique(warehouse_id)",
            "This warehouse is already linked to another branch. Each "
            "branch must have its own dedicated warehouse.",
        ),
    ]

    def _compute_display_name(self):
        for branch in self:
            branch.display_name = (
                f"[{branch.code}] {branch.name}" if branch.code else branch.name
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("code"):
                vals["code"] = vals["code"].upper()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("code"):
            vals["code"] = vals["code"].upper()
        return super().write(vals)
