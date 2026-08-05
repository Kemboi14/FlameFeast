from odoo import fields, models


class RestaurantBranchMultiMixin(models.AbstractModel):
    """Reusable scoping mixin: adds a `branch_ids` field to any model whose
    records should be limited to one, several, or all branches.

    Convention used everywhere this mixin is applied: an EMPTY branch_ids
    means "available at every branch" (opt-out, not opt-in), matching the
    SRS wording for menu/product availability. Callers should filter with
    `not record.branch_ids or branch in record.branch_ids`, i.e. use
    `is_available_at_branch()` below rather than a bare domain, so the
    "empty = all branches" rule is applied consistently everywhere.
    """

    _name = "restaurant.branch.multi.mixin"
    _description = "Branch Availability Mixin"

    branch_ids = fields.Many2many(
        comodel_name="restaurant.branch",
        string="Available At Branches",
        help="Branches where this record is available. Leave empty to make "
        "it available at every branch.",
    )

    def is_available_at_branch(self, branch):
        """Return True if `self` (a single record) is available at `branch`
        (a single restaurant.branch record), applying the
        empty-means-all-branches convention."""
        self.ensure_one()
        branch.ensure_one()
        return not self.branch_ids or branch in self.branch_ids
