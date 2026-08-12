from odoo import models
from odoo.fields import Domain


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _load_pos_data_domain(self, data, config):
        """Restrict the shared product catalogue to what's tagged as
        available at this session's branch, reusing the branch_ids mixin
        field added to product.template in restaurant_branch_core (empty
        branch_ids on a product means "available everywhere" - see that
        mixin's docstring for the same convention).

        Signature verified against Odoo 19.0 core source directly (the
        traceback in odoo/odoo GitHub issue #227799, which is a live bug
        report about a THIRD-PARTY module's outdated override of this
        exact method): pos_load_mixin.py calls
        self._load_pos_data_domain(data, config) - two positional args
        after self, not the config-only signature used by older Odoo
        versions' _loader_params_* methods.

        If the config has no branch set at all, fall back to the
        unfiltered domain rather than hiding every product - pos.session.
        _check_branch_access already blocks opening a session on a
        branch-less config with a clear error, so this fallback should
        only ever be hit while a config is mid-setup, not during real use.
        """
        domain = super()._load_pos_data_domain(data, config)
        branch = config.branch_id
        if not branch:
            return domain
        branch_domain = Domain("product_tmpl_id.branch_ids", "=", False) | Domain(
            "product_tmpl_id.branch_ids", "in", [branch.id]
        )
        return Domain(domain) & branch_domain
