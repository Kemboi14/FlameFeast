{
    "name": "Restaurant Branch - Core",
    "summary": "Foundational multi-branch model, user access, and product/pricelist "
                "branch scoping for the fast-food restaurant ERP.",
    "description": """
Restaurant Branch - Core
=========================
Adds the shared "Branch" concept used across the restaurant's Odoo 19
Community implementation:

* A ``restaurant.branch`` model linking a branch to its own warehouse and
  default pricelist.
* Per-user branch access (``branch_ids``, ``default_branch_id``) enforced
  through record rules, plus a systray branch switcher.
* A reusable ``restaurant.branch.multi.mixin`` for scoping any model to
  one, several, or all branches - applied here to products and product
  categories.
* A ``branch_id`` field on pricelists to distinguish branch-specific
  pricelists from the restaurant-wide default.

This module is the foundation other restaurant modules build on:
restaurant_branch_pos, restaurant_branch_inventory,
restaurant_branch_website, restaurant_table_reservation,
restaurant_delivery, restaurant_hq_dashboard.

Design note for developers of those later modules: the security groups
defined here (Cashier / Inventory / Branch Manager / HQ Administrator) are
intentionally *pure branch-scoping* groups with no native Odoo app
permissions attached. Each app-specific module should add its own native
group (e.g. point_of_sale.group_pos_user) to these groups' implied_ids so
that assigning one branch role also grants the underlying app access.
""",
    "version": "19.0.1.0.0",
    "category": "Point of Sale",
    "author": "Your Company",
    "license": "LGPL-3",
    "depends": ["base", "mail", "product", "stock"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/restaurant_branch_views.xml",
        "views/res_users_views.xml",
        "views/product_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "restaurant_branch_core/static/src/js/branch_switcher.js",
            "restaurant_branch_core/static/src/js/branch_switcher.xml",
            "restaurant_branch_core/static/src/scss/branch_switcher.scss",
        ],
    },
    "installable": True,
    "application": True,
}
