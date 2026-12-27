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
    ``currency_code`` is the code of the project's primary currency, used to
    render all of the project's cost figures.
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
    currency_code: str | None = None
    """Code of the project's primary currency (None = no currency)."""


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


PREFIX = "prefix"
"""Symbol position: the currency token is placed before the amount."""

SUFFIX = "suffix"
"""Symbol position: the currency token is placed after the amount."""


@dataclass
class Currency:
    """A configurable currency: 3-letter code, optional symbol, placement.

    ``symbol`` may be empty, in which case amounts are rendered with the
    code instead. ``symbol_position`` is ``PREFIX`` or ``SUFFIX`` and says
    where the symbol (or the code fallback) is placed relative to the
    amount.
    """

    code: str
    symbol: str = ""
    symbol_position: str = SUFFIX
    id: int | None = None


def line_total(item: LineItem) -> float:
    """Extended price of a single line item."""
    return item.quantity * item.unit_price


def project_total(items: list[LineItem]) -> float:
    """Project total: sum of quantity x unit price over all line items."""
    return sum(line_total(item) for item in items)


def manual_order_key(obj) -> tuple:
    """Sort key for the manual order of a project or folder within its group.

    Works for the domain models and the storage rows alike (both carry
    ``position``, ``name``, ``id``). Entries with an explicit ``position``
    sort before entries without one (None sorts last), then by position,
    name, and id.
    """
    position = obj.position
    return (position is None, position, obj.name, obj.id)


def format_amount(value: float, currency: Currency | None = None) -> str:
    """Format a money amount with two decimals in the active UI language.

    The decimal separator follows the interface language (dot for English,
    comma for German); no group separator is used, matching the previous
    display. When a ``currency`` is given, its symbol is placed before or
    after the amount as recorded in ``symbol_position``; a currency without
    a symbol falls back to its 3-letter code. A symbol before the amount is
    written without a space ("$100.00"), everything else with one
    ("100.00 €", "100.00 CHF", "CHF 100.00").
    """
    amount = amount_locale().toString(float(value), "f", 2)
    if currency is None:
        return amount
    token = currency.symbol or currency.code
    if currency.symbol_position == PREFIX:
        separator = "" if currency.symbol else " "
        return f"{token}{separator}{amount}"
    return f"{amount} {token}"
