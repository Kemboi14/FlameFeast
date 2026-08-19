from . import models


def _assign_admin_groups(env):
    """Grant the base admin user this module's full group hierarchy so the
    app is immediately visible/usable after install or upgrade.

    This can't be done via XML data (see security/restaurant_order_aging_
    security.xml) because base.user_admin is noupdate="1" in Odoo's core
    data - any <record> here trying to write to it is silently skipped by
    the module loader. A post_init_hook runs as plain Python and isn't
    subject to that restriction.
    """
    admin = env.ref('base.user_admin', raise_if_not_found=False)
    if not admin:
        return
    group_xml_ids = [
        'restaurant_order_aging.group_order_aging_kitchen',
        'restaurant_order_aging.group_order_aging_waiter',
        'restaurant_order_aging.group_order_aging_manager',
        'restaurant_order_aging.group_order_aging_admin',
    ]
    groups = env['res.groups']
    for xml_id in group_xml_ids:
        group = env.ref(xml_id, raise_if_not_found=False)
        if group:
            groups |= group
    if groups:
        admin.write({'group_ids': [(4, g.id) for g in groups]})
