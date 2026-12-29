# Design

`delete_template` keeps its signature and the built-in check. Instead of
repointing referencing projects to the built-in template, it counts projects with
`cbs_template_id == template_id` and raises
`ValidationError(tr("CBS template is used by projects and cannot be deleted"))`
when the count is positive. Both delete paths in `CbsManagerScreen`
(toolbar Delete and the detail panel's Delete button, both after the
Yes/Cancel confirmation) already catch `ValidationError` and show it in the
screen's error label, so no UI change is needed. Because the exception
propagates before any write, `UndoableStorage` records no undo step for a
rejected delete.
