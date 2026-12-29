# Design

In `Storage.update_project`, when the new `cbs_template_id` differs from the
row's current one, count the project's line items; if any exist, raise
`ValidationError(tr("CBS template cannot be changed while the project has
line items"))` before any write. Same-template saves (the common case) are
unaffected and stay cheap. The overview's `_save_panel` already catches
`ValidationError` and shows it in the panel's error label, so no view change
is needed. `create_project` is unaffected (a new project has no items);
`storage_portability._apply_project` writes the row directly and replaces the
whole aggregate (items included), so it intentionally bypasses the guard.
Undo records nothing for a rejected save (exception before write).
