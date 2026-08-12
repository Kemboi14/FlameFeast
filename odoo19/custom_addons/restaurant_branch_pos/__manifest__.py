{
    "name": "Restaurant Branch - Point of Sale",
    "summary": "Links POS configurations, sessions, and orders to a branch; "
                "automatically filters the shared product catalogue per "
                "branch at the till.",
    "description": """
Restaurant Branch - Point of Sale
===================================
Builds on restaurant_branch_core to make Point of Sale branch-aware:

* ``pos.config.branch_id`` - which branch a given POS operates for.
* ``pos.session.branch_id`` and ``pos.order.branch_id`` - related/stored
  from the config, so sales reporting can group by branch with zero extra
  configuration (Odoo's "Add Custom Group" already picks up any stored
  field).
* Automatic product filtering: overrides ``product.product.
  _load_pos_data_domain`` so a branch's POS only loads products tagged
  for it via the ``branch_ids`` mixin field added in restaurant_branch_core
  (empty branch_ids = available everywhere, same convention as before).
* Hard access control: a Cashier/Inventory/Branch Manager can only open
  or see POS configs, sessions, and orders for their own allowed
  branch(es); enforced both via record rules and a model-level
  constraint so it can't be bypassed by an internal sudo() call.
* Extends the branch-role groups from restaurant_branch_core with the
  matching native POS groups (Cashier -> POS User, Branch Manager -> POS
  Manager), per the design note left in that module.
* Picking a branch on a POS config suggests (does not silently force)
  that branch's pricelist and stock operation type, via an onchange with
  a warning if they end up mismatched. Not a hard override, since a
  wrong stock operation type on POS is a documented Odoo 19 footgun -
  see pos_config.py for the reasoning and the source that flagged it.

This module is intentionally a BRIDGE, not a replacement: it never
touches the POS receipt, payment, or order screens, and adds no new
models of its own. Everything it does is either a field connecting an
existing Odoo model to restaurant.branch, or a narrow override at the
one or two exact points (product loading, session access) where native
POS has no branch concept at all. Every other POS feature - refunds,
split payments, table orders, session closing - is 100% stock Odoo,
untouched, so POS improvements in future Odoo releases apply here for
free.

Known, deliberate scope limits (documented, not silent gaps):

* POS category TABS (the point_of_sale.category model driving the
  product grid's left-hand tabs) are not branch-filtered here - only the
  underlying products are. A branch may see an empty tab for a category
  with no products available to it. Cosmetic, not functional: the
  products themselves are correctly hidden and unorderable.
* No branch column was added to the POS Orders list/kanban views, since
  their current external view ids couldn't be confirmed with the same
  confidence as the ones this module does touch. Branch-based grouping
  and filtering still work via Odoo's generic "Add Custom Group" /
  "Add Custom Filter" on the stored branch_id field, and via the search
  view field added here.
* A dedicated "Sales by Branch" reporting action is deferred to
  restaurant_hq_dashboard, which consolidates reporting across modules
  rather than each module building its own.
""",
    "version": "19.0.1.0.0",
    "category": "Point of Sale",
    "author": "Your Company",
    "license": "LGPL-3",
    "depends": ["restaurant_branch_core", "point_of_sale"],
    "data": [
        "security/security.xml",
        "views/pos_config_views.xml",
        "views/pos_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
