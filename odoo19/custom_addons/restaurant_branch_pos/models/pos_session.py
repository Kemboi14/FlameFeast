from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PosSession(models.Model):
    _inherit = "pos.session"

    branch_id = fields.Many2one(
        related="config_id.branch_id",
        string="Branch",
        store=True,
        readonly=True,
    )

    @api.constrains("config_id", "user_id")
    def _check_branch_access(self):
        """Defense-in-depth alongside the pos.config/pos.session record
        rules in security.xml: this fires on session creation - i.e.
        exactly when someone opens a new POS session - regardless of
        which internal code path triggers it, so it can't be silently
        bypassed by an sudo() call inside POS's own session-opening logic
        the way a pure ir.rule could be. Model constraints still run
        under sudo(); record rules do not."""
        for session in self:
            branch = session.config_id.branch_id
            opener = session.user_id or self.env.user
            if not branch:
                raise ValidationError(_(
                    "%(config)s has no Branch set. Assign it a branch "
                    "under Point of Sale > Configuration > Point of Sales "
                    "before opening a session on it."
                ) % {"config": session.config_id.name})
            if opener.has_all_branches_access():
                continue
            if branch not in opener.branch_ids:
                raise ValidationError(_(
                    "%(user)s is not authorised to open a POS session for "
                    "%(branch)s."
                ) % {"user": opener.name, "branch": branch.name})
