from odoo import _, api, fields, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    branch_id = fields.Many2one(
        comodel_name="restaurant.branch",
        string="Branch",
        help="Branch this POS operates for. Products, pricing, and session "
        "access are all scoped from this field - see pos_session.py and "
        "product_product.py in this module for the enforcement logic. "
        "Deliberately NOT required at the field level: forcing that would "
        "break installation on any database that already has POS configs "
        "in use. Instead, pos.session blocks opening a session on a "
        "branch-less config with a clear message, so existing "
        "installations degrade gracefully rather than breaking on update.",
    )

    @api.onchange("branch_id")
    def _onchange_branch_id_suggest_warehouse_and_pricelist(self):
        """Bridge behaviour: when a branch is picked, pre-fill this POS's
        pricelist and stock operation type from the branch's own settings
        (restaurant.branch.pricelist_id / warehouse_id) so a manager
        doesn't have to re-enter data that already lives on the branch.

        Deliberately a SUGGESTION (onchange, still editable, with a
        warning rather than a hard block) and not a stored compute that
        silently overrides whatever is saved: POS deducting stock from
        the wrong warehouse because of a wrong picking_type_id is a real,
        documented Odoo 19 footgun, not something safe to force blindly -
        see e.g. the "Odoo 19 POS Multi Warehouse Inventory Fix Guide"
        (silentinfotech.com), which explicitly recommends manually
        verifying the operation type's source location after assigning
        it. This onchange gets you most of the way there and flags the
        one case worth double-checking; it isn't a substitute for that
        manual verification pass before going live on a new branch.
        """
        for config in self:
            branch = config.branch_id
            if not branch:
                continue
            if branch.pricelist_id:
                config.pricelist_id = branch.pricelist_id
                if branch.pricelist_id not in config.available_pricelist_ids:
                    config.available_pricelist_ids = [(4, branch.pricelist_id.id)]
            if branch.warehouse_id and branch.warehouse_id.out_type_id:
                config.picking_type_id = branch.warehouse_id.out_type_id

        if (
            len(self) == 1
            and self.branch_id
            and self.picking_type_id
            and self.picking_type_id.warehouse_id != self.branch_id.warehouse_id
        ):
            return {
                "warning": {
                    "title": _("Check the operation type"),
                    "message": _(
                        "This POS's operation type belongs to a different "
                        "warehouse than %(branch)s. Stock would be "
                        "deducted from the wrong branch's inventory "
                        "unless this is corrected before going live."
                    )
                    % {"branch": self.branch_id.name},
                }
            }
