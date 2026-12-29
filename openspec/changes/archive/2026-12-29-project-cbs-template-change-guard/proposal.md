# Proposal: Guard the project's CBS template change once it has line items

## Problem

The project detail panel lets the user switch the project's CBS template at
any time. Once the project has line items, those items carry CBS codes of the
old template; switching silently orphans them (codes no longer resolve in
the new template).

## Change

`Storage.update_project` SHALL reject changing `cbs_template_id` with a
validation error when the project already has line items. While the project
is empty, switching the template stays allowed. The panel shows the error
like any other validation error. Creation and full aggregate imports
(portability) are unaffected.

## Scope

- In scope: `update_project` guard, error message (EN/DE), tests, spec.
- Out of scope: migrating existing codes, the portability import path
  (replaces the whole aggregate atomically), deleting line items to re-enable
  switching is a deliberate user action and stays possible.
