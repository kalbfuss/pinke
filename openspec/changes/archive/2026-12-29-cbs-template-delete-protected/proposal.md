# Proposal: Protect CBS templates referenced by projects from deletion

## Problem

`Storage.delete_template` currently repoints every project that uses the
template to the built-in template and then deletes it. The user loses the
template assignment silently — a project can end up on the wrong CBS
structure without noticing.

## Change

Deleting a CBS template that any project still references SHALL be rejected
with a validation error (shown in the CBS overview's error label). The
built-in template stays non-deletable as before. Unreferenced user templates
delete as before. Projects are never silently repointed.

## Scope

- In scope: `Storage.delete_template`, the error surfaced in the CBS overview
  (toolbar and detail-panel delete both go through it), tests, spec.
- Out of scope: changing how projects reference templates (still by row id);
  undo semantics are unchanged (a rejected delete records no undo step).
