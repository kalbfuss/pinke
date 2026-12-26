"""Input validation shared by the UI and the storage layer."""
from __future__ import annotations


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
