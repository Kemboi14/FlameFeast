# Restaurant Branch Core

## Overview

`restaurant_branch_core` is the foundational Odoo 19 Community module for managing a multi-branch restaurant environment.

The module introduces a shared **Branch** concept that allows the restaurant's Odoo implementation to organize users, warehouses, products, product categories, and pricelists around individual restaurant branches.

It provides the core branch-management and branch-access functionality used by other restaurant modules, including:

* `restaurant_branch_pos`
* `restaurant_branch_inventory`
* `restaurant_branch_website`
* `restaurant_table_reservation`
* `restaurant_delivery`
* `restaurant_hq_dashboard`

The module is designed to provide the common branch infrastructure that these modules can build upon.

---

## Key Features

### 1. Branch Management

The module introduces the `restaurant.branch` model for creating and managing restaurant branches.

Each branch can contain:

* Branch name
* Unique branch code
* Sequence/order
* Active/archived status
* Dedicated warehouse
* Default pricelist
* Phone number
* Address
* Assigned users

Branch codes are automatically converted to uppercase.

Example branch codes include:

```text
NBO - Nairobi
MSA - Mombasa
KSM - Kisumu
```

Branches are displayed using the format:

```text
[NBO] Nairobi
```

when a branch code is available.

### 2. Warehouse Association

Each restaurant branch is linked to its own Odoo warehouse.

The module prevents the same warehouse from being assigned to multiple branches.

This provides the foundation for branch-specific inventory management.

Stock movement restrictions between branch warehouses are handled by the downstream `restaurant_branch_inventory` module.

### 3. Branch-Specific Pricelists

A branch can have a dedicated default pricelist through the `pricelist_id` field.

Pricelists can also be configured without a branch association. Such pricelists represent restaurant-wide pricing and can act as the fallback when a branch does not have its own dedicated pricelist.

The module also adds a `branch_id` field to Odoo's `product.pricelist` model.

---

## User Branch Access

The module extends Odoo users with two fields:

### Allowed Branches

`branch_ids` defines the branches that a user is permitted to work with.

### Default Branch

`default_branch_id` specifies the branch selected as the user's default branch.

The default branch must be one of the user's allowed branches.

If the allowed branches are changed, the module automatically checks the default branch and clears or adjusts it when necessary.

---

## Branch Access Rules

The module supports branch-level access control using Odoo security groups and record rules.

### Cashier / POS User

Designed for users who work with POS operations for their assigned branch or branches.

### Inventory / Purchasing User

Designed for users responsible for stock, wastage, and purchasing activities within their assigned branch or branches.

### Branch Manager

Provides the combined branch-scoping roles of:

* Cashier / POS User
* Inventory / Purchasing User

A Branch Manager is intended to have control over the sales, inventory, and purchasing activities of their assigned branch or branches.

### Head Office Administrator

The Head Office Administrator role provides unrestricted visibility and control across all branches.

---

## Security Model

The security groups defined by `restaurant_branch_core` are intentionally focused on **branch scoping**.

They do not directly provide native Odoo application permissions for applications such as POS or Inventory.

Application-specific restaurant modules should add their own Odoo application groups to the appropriate branch roles.

For example, a POS module can associate its POS user group with the Cashier / POS User role.

This design keeps the core branch module independent of application-specific permissions.

### Record Rules

Restricted branch users can only access branch records associated with their permitted branches.

Head Office Administrators can access all branches.

Normal internal users have read access to branch records, while Head Office Administrators have full create, read, write, and delete access.

---

## Branch Availability Mixin

The module provides a reusable abstract model:

```text
restaurant.branch.multi.mixin
```

This mixin adds:

```text
branch_ids
```

to models that need branch-specific availability.

The field represents the branches where a record is available.

### Empty Branch List

An important design convention is:

> An empty `branch_ids` means the record is available at every branch.

Therefore, branch selection is treated as an optional restriction rather than a mandatory assignment.

The mixin also provides:

```text
is_available_at_branch()
```

which can be used to consistently determine whether a record is available at a particular branch.

---

## Branch-Aware Products

The module applies the branch availability mixin to Odoo's:

* `product.template`
* `product.category`

This allows products and product categories to be restricted to selected branches or made available to all branches by leaving the branch list empty.

---

## Branch Switcher

The module provides a systray branch switcher in the Odoo backend.

The switcher is displayed to users who have more than one allowed branch.

A user can use it to select their own default branch.

The switch operation is securely scoped to the logged-in user:

* A user can only change their own default branch.
* A user cannot switch to a branch they are not allowed to access.
* The selected branch becomes the user's `default_branch_id`.
* The interface reloads after the default branch is updated.

### Important Design Note

The branch switcher changes the user's **default branch preference**.

It does not implement a single active-branch session filter across all Odoo backend views.

Branch access is instead controlled using the user's complete `branch_ids` set and the relevant record rules.

A true per-session active-branch filtering mechanism can be implemented as a future enhancement if required.

---

## Installation

`restaurant_branch_core` is an Odoo 19 Community custom module.

### Dependencies

The module depends on:

```text
base
mail
product
stock
```

### Installation Steps

1. Copy the `restaurant_branch_core` module into the Odoo custom addons directory.
2. Ensure the custom addons directory is included in the Odoo addons path.
3. Restart the Odoo server.
4. Activate developer mode if required.
5. Update the Apps list.
6. Search for `Restaurant Branch Core`.
7. Install the module.

---

## Configuration

After installation, configure the module in the following order.

### 1. Create Warehouses

Create or confirm the warehouses that will represent the restaurant branches.

For the current restaurant implementation, the expected branches are:

* Nairobi
* Mombasa
* Kisumu

Each branch should have its own dedicated warehouse.

### 2. Create Branches

Create the corresponding restaurant branches and configure:

* Branch name
* Branch code
* Warehouse
* Default pricelist, if required
* Contact information

Example:

| Branch  | Code | Warehouse         |
| ------- | ---- | ----------------- |
| Nairobi | NBO  | Nairobi Warehouse |
| Mombasa | MSA  | Mombasa Warehouse |
| Kisumu  | KSM  | Kisumu Warehouse  |

### 3. Assign Users

Open an Odoo user and configure:

* Allowed Branches
* Default Branch
* Appropriate Branch Role

The default branch must belong to the user's allowed branches.

### 4. Configure Products and Categories

For products or categories that should only be available at specific branches, select the appropriate branches.

Leave the branch list empty when the product or category should be available across all branches.

### 5. Configure Pricelists

Create branch-specific pricelists when different branches require different pricing.

Assign the relevant pricelist to the corresponding branch.

A pricelist without a branch association can be used as the restaurant-wide default.

---

## Technical Information

| Item         | Value                    |
| ------------ | ------------------------ |
| Module       | `restaurant_branch_core` |
| Version      | `19.0.1.0.0`             |
| Odoo Version | Odoo 19 Community        |
| Category     | Point of Sale            |
| License      | LGPL-3                   |
| Application  | Yes                      |
| Installable  | Yes                      |

### Main Models

```text
restaurant.branch
restaurant.branch.multi.mixin
res.users
product.template
product.category
product.pricelist
```

### Main Components

```text
models/
├── restaurant_branch.py
├── restaurant_branch_mixin.py
├── res_users.py
├── product_template.py
├── product_category.py
└── product_pricelist.py

security/
├── security.xml
└── ir.model.access.csv

views/
├── restaurant_branch_views.xml
├── res_users_views.xml
└── product_views.xml

static/src/
├── js/
│   ├── branch_switcher.js
│   └── branch_switcher.xml
└── scss/
    └── branch_switcher.scss
```

---

## Developer Notes

`restaurant_branch_core` should be installed before the other restaurant branch modules that depend on it.

Downstream modules should reuse the branch models and mixin provided by this module instead of implementing separate branch logic.

Application-specific security permissions should be defined in the downstream modules while `restaurant_branch_core` remains responsible for the common branch-scoping roles and infrastructure.

The branch availability convention should also be respected:

```text
empty branch_ids = available at all branches
```

Developers should use the provided availability logic rather than implementing conflicting branch-availability rules in individual modules.

---

## Related Modules

The core branch functionality is intended to support the following restaurant modules:

```text
restaurant_branch_pos
restaurant_branch_inventory
restaurant_branch_website
restaurant_table_reservation
restaurant_delivery
restaurant_hq_dashboard
```

These modules can build on the branch definitions, user access controls, branch availability mixin, and pricelist configuration provided by `restaurant_branch_core`.

---

## Purpose

The primary purpose of `restaurant_branch_core` is to provide a **single, reusable foundation for multi-branch restaurant operations in Odoo 19 Community**.

By centralizing branch management, user branch access, branch availability, pricing relationships, and branch-scoping security, the module allows the other restaurant modules to implement their specific business functions without duplicating the core branch infrastructure.
