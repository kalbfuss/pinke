# Design

## Context

`models.format_amount` renders money amounts. For a prefix currency it
currently joins symbol and amount without a space ("$100") and only the
code fallback gets a space ("CHF 100"); the suffix branch always uses a
space ("100 €"). All displayed cost figures (overview Total, line-item
prices/totals, project total, grand-total cells) go through this one
function.

## Decision

Join the prefix token with a space unconditionally: `f"{token} {amount}"`.
The symbol/code distinction in the separator disappears — one uniform rule:
the currency token is always separated from the amount by a space, whether
it stands before or after it. The suffix branch is unchanged.

## Non-applicable qt-ui-design sections

Not a layout change — a one-character text fix; no skill sections apply beyond
locale-aware formatting, which is already in place (the space is not
locale-dependent).
