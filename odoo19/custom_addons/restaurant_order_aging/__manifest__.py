# -*- coding: utf-8 -*-
{
    "name": "Restaurant Order Aging (Ticket Watch)",
    "version": "19.0.1.0.0",
    "category": "Point of Sale/Restaurant",
    "summary": "Tiered escalation for aging kitchen tickets (kitchen -> waiter -> manager)",
    "description": """
Restaurant Order Aging / Ticket Watch
======================================
Watches how long a ticket has been sitting with the kitchen and escalates
in tiers when it crosses configurable thresholds:

  1. Kitchen alert  (default 10 min)  - on-screen nudge for kitchen staff
  2. Waiter alert    (default 15 min) - lets the waiter get ahead of the guest
  3. Manager alert   (default 20 min) - manager intervenes before it becomes
                                        a complaint

Also logs resolution time (how long it actually took once flagged), so
branches/dishes/shifts that consistently breach thresholds become visible
over time instead of anecdotal.

NOTE / ASSUMPTIONS:
  - This module assumes a `restaurant.branch` model already exists,
    provided by your `restaurant_branch_core` module, and that
    `res.users` carries a `branch_ids` (Many2many) field for
    branch-scoped access. Adjust `depends` and the field names in
    `models/restaurant_order_aging.py` / `security/*` if your actual
    field/model names differ.
  - Kitchen-received time is captured explicitly (via the "Send to
    Kitchen" button on the POS order, or manually on the ticket) rather
    than assumed to equal order-placed time, per the workflow discussion
    (waiters may batch orders during rush).
    - Manager SMS/WhatsApp push is stubbed as a TODO hook
    (`_notify_manager_external`) for Phase 2 - MVP uses in-app
    bus notifications + activities + chatter only.
""",
    "author": "John Otieno",
    "website": "",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "point_of_sale",
        "pos_restaurant",
        # restaurant_branch_pos (not just restaurant_branch_core) - it's the
        # module that actually supplies pos.order.branch_id, which
        # _get_branch_managers()'s fallback logic depends on. Pulls in
        # restaurant_branch_core and point_of_sale transitively.
        "restaurant_branch_pos",
    ],
    "data": [
        "security/restaurant_order_aging_security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "data/ir_sequence_data.xml",
        "views/restaurant_order_aging_views.xml",
        "views/restaurant_order_aging_config_views.xml",
        "views/pos_order_views.xml",
        "views/restaurant_order_aging_menus.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "restaurant_order_aging/static/src/app/services/order_aging_alerts_service.js",
            "restaurant_order_aging/static/src/app/components/order_aging_banner/order_aging_banner.js",
            "restaurant_order_aging/static/src/app/components/order_aging_banner/order_aging_banner.xml",
            "restaurant_order_aging/static/src/app/components/order_aging_banner/order_aging_banner.scss",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
    "post_init_hook": "_assign_admin_groups",
}
