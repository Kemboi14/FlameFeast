# Restaurant Order Aging (Ticket Watch) — Install / Upgrade Notes

This module targets **Odoo 19**, which shipped a large number of breaking
changes to the security/groups system, search views, and cron. If you're
pulling this repo fresh, or upgrading an older copy you had installed
before these notes existed, read this first — it'll save you from
re-hitting six separate install failures one at a time.

## For a fresh clone / new machine

```bash
cd <your odoo19 checkout>/custom_addons
git pull   # or clone this repo into custom_addons/restaurant_order_aging

cd <your odoo19 checkout>
python odoo/odoo-bin -c odoo.conf -d <your_db> --init restaurant_order_aging --stop-after-init
```

A fresh `--init` runs the module's `post_init_hook`, which automatically
grants the base admin user (`base.user_admin`) full access to the module
(Kitchen Staff → Waiter → Branch Manager → Administrator groups), so the
"Ticket Watch" app shows up in your app switcher immediately with no
manual group setup.

Then start the server normally and log in:
```bash
python odoo/odoo-bin -c odoo.conf -d <your_db>
```

## If you already had an older copy installed

If your DB has an older version of this module installed (from before
these fixes), you need `--update`, not `--init`:

```bash
cd <your odoo19 checkout>/custom_addons
rm -rf restaurant_order_aging
git pull   # get latest code into custom_addons/restaurant_order_aging (or re-clone)

cd <your odoo19 checkout>
python odoo/odoo-bin -c odoo.conf -d <your_db> --update restaurant_order_aging --stop-after-init
```

**Important:** `post_init_hook` only runs on a *fresh* `--init`, not on
`--update` of an already-installed module. If the app doesn't show up
in your app switcher after an update, run this once via shell to
manually trigger the admin group grant:

```bash
python odoo/odoo-bin shell -c odoo.conf -d <your_db>
```
```python
from odoo.addons.restaurant_order_aging import _assign_admin_groups
_assign_admin_groups(env)
env.cr.commit()
exit()
```

Then restart the server and hard-refresh your browser (Ctrl+Shift+R) —
the app menu list is cached client-side.

## Odoo 19 breaking changes this module already accounts for

If you're extending this module or copying patterns from it into a new
one, be aware Odoo 19 changed the following (all already fixed here):

| What changed | Where it bit us |
|---|---|
| `category_id` removed from `res.groups` (replaced by a separate `res.groups.privilege` model) | `security/restaurant_order_aging_security.xml` — groups no longer set `category_id` directly |
| `numbercall` removed from `ir.cron` | `data/ir_cron_data.xml` |
| `_sql_constraints` deprecated in favor of `models.Constraint` class attributes | `models/restaurant_order_aging_config.py` |
| `expand` / `string` attributes removed from `<group>` in search views (group-by wrapper) | `views/restaurant_order_aging_views.xml` — search view now uses a bare `<group><filter .../></group>` |
| `res.users.groups_id` renamed to `group_ids` | `__init__.py` (`_assign_admin_groups`) |
| `base.user_admin` (and other core records) are `noupdate="1"` — any `<record>` in a module's XML data trying to write to them is **silently skipped**, no error | Solved via `post_init_hook` in `__init__.py` instead of XML data — hooks run as plain Python and aren't subject to `noupdate` |

The `res.groups.privilege` categorization (the thing that makes a
module's groups show up nicely labeled on Settings → Users → Access
Rights) is **not** implemented yet — it's cosmetic only and doesn't
affect functionality. Can be added later if the team wants a cleaner
Access Rights view for handing accounts to real branch managers.

## Known assumptions / dependencies

- Assumes a `restaurant.branch` model exists (from `restaurant_branch_core`)
  and `res.users` has a `branch_ids` Many2many field. If your branch
  model/field names differ, update `security/*` and
  `models/restaurant_order_aging.py` accordingly.
- `restaurant_branch_core` must be **activated** in your DB (Apps →
  Restaurant Branch - Core → Activate) and at least one branch record
  created before tickets are meaningful — otherwise the kanban view's
  default branch grouping shows an empty "no stages" state instead of
  your ticket list.
- Manager SMS/WhatsApp push is a stubbed TODO (`_notify_manager_external`)
  for Phase 2. MVP uses in-app bus notifications + activities + chatter.

## Quick sanity check after any install/update

```bash
python odoo/odoo-bin shell -c odoo.conf -d <your_db>
```
```python
admin = env.ref('base.user_admin')
kitchen = env.ref('restaurant_order_aging.group_order_aging_kitchen')
print('admin has kitchen group:', kitchen in admin.group_ids)
exit()
```
Should print `True`. If not, run the manual `_assign_admin_groups(env)`
step above.
