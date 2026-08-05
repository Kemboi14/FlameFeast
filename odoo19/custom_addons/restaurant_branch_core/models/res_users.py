from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    branch_ids = fields.Many2many(
        comodel_name="restaurant.branch",
        relation="restaurant_branch_res_users_rel",
        column1="user_id",
        column2="branch_id",
        string="Allowed Branches",
        help="Branches this user is permitted to work on. Head Office "
        "Administrators bypass this restriction entirely regardless of "
        "what is set here (see has_all_branches_access()).",
    )
    default_branch_id = fields.Many2one(
        comodel_name="restaurant.branch",
        string="Default Branch",
        help="Branch selected automatically when this user logs in. Must "
        "be one of the Allowed Branches below.",
    )

    @api.constrains("default_branch_id", "branch_ids")
    def _check_default_branch_in_allowed(self):
        for user in self:
            if (
                user.default_branch_id
                and user.branch_ids
                and user.default_branch_id not in user.branch_ids
            ):
                raise ValidationError(
                    _(
                        "%(user)s's default branch (%(branch)s) must be one "
                        "of their allowed branches."
                    )
                    % {
                        "user": user.name,
                        "branch": user.default_branch_id.name,
                    }
                )

    @api.onchange("branch_ids")
    def _onchange_branch_ids_default(self):
        for user in self:
            if user.branch_ids and user.default_branch_id not in user.branch_ids:
                user.default_branch_id = (
                    user.branch_ids[0] if len(user.branch_ids) == 1 else False
                )

    def has_all_branches_access(self):
        """Head Office Administrators, and any user with no branch
        restriction at all, can see/act across every branch."""
        self.ensure_one()
        return (
            self.has_group("restaurant_branch_core.group_branch_hq_admin")
            or not self.branch_ids
        )

    def get_allowed_branch_ids(self):
        """IDs of branches this user may see. Returns every branch id when
        has_all_branches_access() is True - callers should not treat an
        empty branch_ids as 'no access', it means 'no restriction'."""
        self.ensure_one()
        if self.has_all_branches_access():
            return self.env["restaurant.branch"].search([]).ids
        return self.branch_ids.ids

    @api.model
    def get_my_branch_switcher_data(self):
        """RPC-callable summary of the current user's branch access, used
        by the systray branch switcher widget. Deliberately takes no id
        argument: it always reports on self.env.user (the session's own
        user), so the JS side never needs to resolve or pass its own user
        id - it just calls this with no arguments."""
        me = self.env.user
        return {
            "branch_ids": me.branch_ids.ids,
            "default_branch_id": (
                me.default_branch_id.id if me.default_branch_id else False
            ),
        }

    @api.model
    def set_my_default_branch(self, branch_id):
        """RPC-callable, deliberately self-scoped: a user may only change
        their OWN default branch (self.env.user), never someone else's,
        and only to a branch they are actually allowed to use."""
        me = self.env.user
        branch = self.env["restaurant.branch"].browse(branch_id)
        if not branch.exists():
            raise ValidationError(_("That branch no longer exists."))
        if me.branch_ids and branch not in me.branch_ids:
            raise ValidationError(_("You are not allowed to switch to that branch."))
        me.default_branch_id = branch
        return True
