"""Input validation shared by the UI and the storage layer."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pinke.cbs import CbsTemplate


class ValidationError(ValueError):
    """Raised when user input does not satisfy a validity rule."""


def require_non_empty(value: str, field_name: str) -> str:
    if value is None or not value.strip():
        raise ValidationError(f"{field_name} must not be empty")
    return value.strip()


def require_positive_quantity(quantity: float) -> float:
    if quantity <= 0:
        raise ValidationError("quantity must be greater than zero")
    return quantity


def require_non_negative_price(price: float) -> float:
    if price < 0:
        raise ValidationError("unit price must not be negative")
    return price


def parse_number(text: str, field_name: str) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a number") from None


def require_template_name(name: str) -> str:
    """A CBS template name must be non-empty."""
    if name is None or not name.strip():
        raise ValidationError("template name must not be empty")
    return name.strip()


def require_entry_code(code: str) -> str:
    """A CBS entry code must be non-empty."""
    if code is None or not code.strip():
        raise ValidationError("CBS code must not be empty")
    return code.strip()


def require_cbs_code(code: str, template: CbsTemplate) -> str:
    """A line-item CBS code must be a non-empty code of the template's entries."""
    code = require_entry_code(code)
    if code not in template.codes():
        raise ValidationError(f"CBS code {code!r} is not an entry of the project's template")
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
        raise ValidationError("CBS entry cannot be its own parent")
    parent = template.entry_by_id(parent_id)
    if parent is None:
        raise ValidationError("CBS parent entry does not exist in this template")
    seen = {parent_id}
    current = parent
    while current.parent_id is not None:
        if current.parent_id == self_id:
            raise ValidationError("CBS parent reference would create a cycle")
        if current.parent_id in seen:
            break
        seen.add(current.parent_id)
        current = template.entry_by_id(current.parent_id)
        if current is None:
            break
    return parent_id
