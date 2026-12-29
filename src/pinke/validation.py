"""Input validation shared by the UI and the storage layer.

All message texts are English source strings translated via ``pinke.i18n``;
``field_name`` arguments are English message keys and are translated too.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from pinke.i18n import tr, trf
from pinke.cbs import CBS_ENTRY_TYPES, leaf_entry_codes
from pinke.models import PREFIX, SUFFIX

if TYPE_CHECKING:
    from pinke.cbs import CbsTemplate


class ValidationError(ValueError):
    """Raised when user input does not satisfy a validity rule."""


def require_non_empty(value: str, field_name: str) -> str:
    if value is None or not value.strip():
        raise ValidationError(trf("{field} must not be empty", field=tr(field_name)))
    return value.strip()


def require_positive_quantity(quantity: float) -> float:
    if quantity <= 0:
        raise ValidationError(tr("quantity must be greater than zero"))
    return quantity


def require_unique_allocation_keys(keys: list[tuple[int | None, int | None]]) -> None:
    """Each (phase, subproject) combination may be allocated only once per line item."""
    seen: set[tuple[int | None, int | None]] = set()
    for key in keys:
        if key in seen:
            raise ValidationError(
                tr("each project phase and subproject combination may be assigned only once")
            )
        seen.add(key)


def require_price(price: float) -> float:
    """A unit price may have any sign: negative prices are credits (Gutschriften)."""
    return float(price)


def require_positive_rate(rate: float, field_name: str) -> float:
    """An exchange rate (buy/sell price) must be greater than zero."""
    rate = float(rate)
    if rate <= 0:
        raise ValidationError(trf("{field} must be greater than zero", field=tr(field_name)))
    return rate


def parse_number(text: str, field_name: str) -> float:
    """Parse numeric input, accepting dot or comma as decimal separator.

    The comma fallback lets fields prefilled in a comma-decimal language
    (e.g. German "50,00") round-trip; group separators are not accepted.
    """
    try:
        return float(text)
    except (TypeError, ValueError):
        try:
            return float(text.replace(",", "."))
        except (TypeError, ValueError, AttributeError):
            raise ValidationError(
                trf("{field} must be a number", field=tr(field_name))
            ) from None


def require_separator(text: str, field_name: str) -> str:
    """A custom separator override must be exactly one character.

    The empty string is not valid here — an empty override means "follow the
    locale" and is handled by the caller, not by this rule.
    """
    if text is None or len(text) != 1:
        raise ValidationError(
            trf("{field} must be a single character", field=tr(field_name))
        )
    return text


def require_distinct_separators(decimal_separator: str, group_separator: str) -> None:
    """The decimal and group separator overrides must differ."""
    if decimal_separator == group_separator:
        raise ValidationError(tr("decimal separator and group separator must differ"))


def require_template_name(name: str) -> str:
    """A CBS template name must be non-empty."""
    if name is None or not name.strip():
        raise ValidationError(tr("template name must not be empty"))
    return name.strip()


def require_entry_code(code: str) -> str:
    """A CBS entry code must be non-empty."""
    if code is None or not code.strip():
        raise ValidationError(tr("CBS code must not be empty"))
    return code.strip()


def require_entry_type(entry_type: object) -> str | None:
    """Return a supported CBS entry type key or None for an unassigned entry."""
    if entry_type is None:
        return None
    if not isinstance(entry_type, str) or entry_type not in CBS_ENTRY_TYPES:
        raise ValidationError(
            tr("CBS entry type must be direct, indirect, reserves, or unassigned")
        )
    return entry_type


def require_currency_code(code: str) -> str:
    """A currency code must be exactly 3 uppercase letters (A–Z)."""
    code = (code or "").strip().upper()
    if len(code) != 3 or not code.isascii() or not code.isalpha():
        raise ValidationError(tr("currency code must consist of 3 uppercase letters"))
    return code


def require_symbol_position(position: str) -> str:
    """A currency's symbol position must be "prefix" or "suffix"."""
    if position not in (PREFIX, SUFFIX):
        raise ValidationError(tr("symbol position must be prefix or suffix"))
    return position


UNIT_CODE_MAX_LENGTH = 16
"""Maximum length of a unit-of-measure code (allows symbols like "m²")."""


def require_unit_code(code: str) -> str:
    """A unit-of-measure code must be non-empty and at most 16 characters."""
    code = (code or "").strip()
    if not code:
        raise ValidationError(tr("unit code must not be empty"))
    if len(code) > UNIT_CODE_MAX_LENGTH:
        raise ValidationError(
            trf("unit code must be at most {max} characters", max=UNIT_CODE_MAX_LENGTH)
        )
    return code


def require_cbs_code(code: str, template: CbsTemplate) -> str:
    """A line-item CBS code must be a lowest-level entry of the template.

    The code must belong to the template and the entry must be childless
    (a lowest level); entries with children are rejected so costs are
    always assigned to the deepest level of the hierarchy.
    """
    code = require_entry_code(code)
    if code not in template.codes():
        raise ValidationError(
            trf(
                "CBS code {code!r} is not an entry of the project's template",
                code=code,
            )
        )
    if code not in leaf_entry_codes(template.entries):
        raise ValidationError(
            trf(
                "CBS code {code!r} is not a lowest-level entry of the project's template",
                code=code,
            )
        )
    return code


def require_entry_parent(
    parent_id: int | None, template: CbsTemplate, self_id: int | None = None
) -> int | None:
    """Validate a CBS entry's parent reference.

    The parent must be None (top-level) or an entry of the same template. It
    must not be the entry itself or one of its descendants, so entries always
    form a tree (no cycles).
    """
    if parent_id is None:
        return None
    if self_id is not None and parent_id == self_id:
        raise ValidationError(tr("CBS entry cannot be its own parent"))
    parent = template.entry_by_id(parent_id)
    if parent is None:
        raise ValidationError(tr("CBS parent entry does not exist in this template"))
    seen = {parent_id}
    current = parent
    while current.parent_id is not None:
        if current.parent_id == self_id:
            raise ValidationError(tr("CBS parent reference would create a cycle"))
        if current.parent_id in seen:
            break
        seen.add(current.parent_id)
        current = template.entry_by_id(current.parent_id)
        if current is None:
            break
    return parent_id
