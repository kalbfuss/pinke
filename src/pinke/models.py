"""Domain models for pinke."""
from __future__ import annotations

from dataclasses import dataclass

from pinke.i18n import amount_locale


@dataclass
class Project:
    """A cost-estimation project with its metadata.

    ``description`` is the short description; the four metadata fields are
    optional free text and default to empty strings. ``folder_id`` references
    the containing folder (None = top level of the overview tree).
    """

    name: str
    id: int | None = None
    cbs_template_id: int | None = None
    sponsor: str = ""
    project_manager: str = ""
    location: str = ""
    description: str = ""
    folder_id: int | None = None
    position: int | None = None
    """Manual order within the containing folder's project group."""


@dataclass
class Folder:
    """A folder grouping projects and further folders in the overview tree.

    ``parent_id`` references the parent folder (None = top level);
    ``description`` is the optional short description.
    """

    name: str
    id: int | None = None
    description: str = ""
    parent_id: int | None = None
    position: int | None = None
    """Manual order within the parent folder's folder group."""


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
    """Format a money amount with two decimals in the active UI language.

    The decimal separator follows the interface language (dot for English,
    comma for German); no group separator is used, matching the previous
    display.
    """
    return amount_locale().toString(float(value), "f", 2)
