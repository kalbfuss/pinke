"""Domain models for pinke."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Project:
    """A cost-estimation project with its metadata.

    ``description`` is the short description; the four metadata fields are
    optional free text and default to empty strings.
    """

    name: str
    id: int | None = None
    cbs_template_id: int | None = None
    sponsor: str = ""
    project_manager: str = ""
    location: str = ""
    description: str = ""


@dataclass
class LineItem:
    project_id: int
    description: str
    quantity: float
    unit_price: float
    cbs_code: str = ""
    id: int | None = None


def line_total(item: LineItem) -> float:
    """Extended price of a single line item."""
    return item.quantity * item.unit_price


def project_total(items: list[LineItem]) -> float:
    """Project total: sum of quantity x unit price over all line items."""
    return sum(line_total(item) for item in items)


def format_amount(value: float) -> str:
    """Format a money amount with two decimal places (e.g. 131.50)."""
    return f"{value:.2f}"
