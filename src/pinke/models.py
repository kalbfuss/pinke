"""Domain models for pinke."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from pinke.i18n import format_number


def generate_uuid4() -> str:
    """Return a canonical random UUID version 4 string."""
    return str(uuid.uuid4())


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
    uuid: str = field(default_factory=generate_uuid4)
    """Persistent identity assigned at creation and preserved by later edits."""
    created_at: datetime | None = None
    """UTC creation time; set once at creation and never changed."""
    last_modified: datetime | None = None
    """UTC time of the last change to the project or its line items."""


@dataclass
class Subproject:
    """A subproject of a project, defined by name and description.

    ``project_id`` references the owning project. ``position`` is the
    manual order within the project (auto-assigned on create and on
    reorder/delete); the displayed number is position + 1.
    """

    project_id: int
    name: str
    id: int | None = None
    description: str = ""
    position: int | None = None
    """Manual order within the project, dense 0-based; None sorts last."""


@dataclass
class Phase:
    """A project phase of a project, defined by id, position, name, description.

    ``project_id`` references the owning project. ``position`` is the
    manual order within the project (auto-assigned on create and on
    reorder/delete); the displayed number is position + 1.
    """

    project_id: int
    name: str
    id: int | None = None
    description: str = ""
    position: int | None = None
    """Manual order within the project, dense 0-based; None sorts last."""


@dataclass
class Folder:
    """A folder grouping projects or CBS templates in an overview tree.

    ``parent_id`` references the parent folder (None = top level);
    ``description`` is the optional short description; ``kind`` is "project"
    or "template" and scopes the hierarchy (the two never mix).
    """

    name: str
    id: int | None = None
    description: str = ""
    parent_id: int | None = None
    position: int | None = None
    """Manual order within the parent folder's folder group."""
    kind: str = "project"
    """The folder's owner: "project" or "template"."""


@dataclass
class LineItem:
    """One line item of a project.

    ``description`` is the item's free-text property ("Description" in the
    UI, shown in the items tree's Description column); ``notes`` is a longer
    free text kept in the panel's "Notes" field. ``quantity`` and
    ``unit_price`` are the entered values, ``cbs_code`` the assigned CBS
    entry. ``use_unit`` says whether quantity x unit_price applies (true)
    or the allocation rows carry direct costs in the item's currency and the
    line total is their sum (false).
    """
    project_id: int
    description: str
    quantity: float
    unit_price: float
    cbs_code: str = ""
    id: int | None = None
    use_unit: bool = True
    """Whether quantity x unit_price applies (true) or the quantities are
    direct costs in the item's currency (false)."""
    unit_code: str | None = None
    """Code of the line item's unit of measure (None = no unit)."""
    currency_code: str | None = None
    """Code of the line item's currency (None = the project's primary currency)."""
    total_default: float | None = None
    """The line total converted into the project's primary currency (stored)."""
    notes: str = ""
    """Free-text notes shown in the panel's "Notes" field."""


@dataclass
class LineItemAllocation:
    """One allocation row of a line item over a phase/subproject combination.

    ``line_item_id`` references the owning line item; ``phase_id`` and
    ``subproject_id`` reference the project's phase / subproject (None =
    unassigned). ``quantity`` is the part of the item's quantity assigned to
    this combination; the (phase_id, subproject_id) pair is unique per line
    item. The line item's own ``quantity`` is the sum of its allocation
    quantities, so ``line_total`` and ``project_total`` are unchanged.
    """

    line_item_id: int
    quantity: float
    phase_id: int | None = None
    subproject_id: int | None = None
    id: int | None = None


@dataclass
class ExchangeRate:
    """One row of a project's exchange-rate table.

    ``buy_price`` is the price of 1 unit of ``currency_code`` in the
    project's primary currency when buying (used for costs), ``sell_price``
    the price when selling (used for credits).
    """

    project_id: int
    currency_code: str
    buy_price: float
    sell_price: float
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


@dataclass
class Unit:
    """A configurable unit of measure for line items: short code and label.

    ``code`` is the unique short symbol shown next to quantities ("h",
    "pc"); ``label`` is the optional long name ("Work hours") — an English
    source text for seed units, translated via ``tr()`` at display time.
    """

    code: str
    label: str = ""
    id: int | None = None


def line_total(item: LineItem) -> float:
    """Extended price of a single line item in the item's own currency.

    When the item uses a unit of measure (``use_unit`` true) this is
    quantity x unit_price; otherwise the allocation quantities are direct
    costs and the line total is their sum (``quantity``).
    """
    if item.use_unit:
        return item.quantity * item.unit_price
    return item.quantity


def item_allocations(
    item: LineItem, rows: list[LineItemAllocation] | None
) -> list[LineItemAllocation]:
    """Return stored allocation rows or the legacy wholly unassigned fallback.

    Older line items have no allocation rows. For those items, the whole
    quantity forms one synthetic allocation without a phase or subproject,
    matching the existing project-detail and editor behavior.
    """
    if rows:
        return rows
    return [LineItemAllocation(line_item_id=item.id, quantity=item.quantity)]


def allocation_local_amount(
    item: LineItem, allocation: LineItemAllocation
) -> float:
    """Return one allocation's amount in the line item's own currency.

    Unit-based items store an allocation quantity, so the unit price applies.
    Direct-cost items store the amount itself in the allocation quantity.
    """
    if item.use_unit:
        return allocation.quantity * item.unit_price
    return allocation.quantity


def convert_to_default(amount: float, buy_price: float, sell_price: float) -> float:
    """Convert an amount in a foreign currency into the primary currency.

    Positive amounts (costs) are converted with the buy price — the price of
    buying 1 unit of the foreign currency; negative amounts (credits) with
    the sell price — what 1 unit yields when selling it.
    """
    return amount * (buy_price if amount >= 0 else sell_price)


def converted_total(item: LineItem) -> float:
    """The line item's total in the project's primary currency.

    Uses the stored ``total_default`` when present (the storage recomputes
    it on every relevant change) and falls back to the raw line total, so
    items in the primary currency and pure-model callers without the field
    behave identically.
    """
    if item.total_default is not None:
        return item.total_default
    return line_total(item)


def project_total(items: list[LineItem]) -> float:
    """Project total in the primary currency: sum of the converted totals."""
    return sum(converted_total(item) for item in items)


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
    """Format a money amount in the active UI language and number format.

    The number of decimals comes from the configured preference (default 0);
    the decimal and group separators follow the interface language (dot
    decimal / comma group for English, comma decimal / dot group for German),
    with the group separator omitted when the preference disables it, and both
    replaceable through the custom-separator override. When a ``currency`` is
    given, its symbol is placed before or after the amount as recorded in
    ``symbol_position``; a currency without a symbol falls back to its
    3-letter code. The currency token is always separated from the amount
    by a space, whether it stands before or after it ("$ 100", "CHF 100",
    "100 €", "100 CHF").
    """
    amount = format_number(value)
    if currency is None:
        return amount
    token = currency.symbol or currency.code
    if currency.symbol_position == PREFIX:
        return f"{token} {amount}"
    return f"{amount} {token}"
