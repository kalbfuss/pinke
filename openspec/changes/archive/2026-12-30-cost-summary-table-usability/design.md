# Design

## Context

See proposal.md. The summary screen (`cost_summary_screen.py`) builds a
`ConfiguredTree` whose columns are managed by `ColumnWidths` (stretch
mode today) and shows a non-interactive `GroupHeaderBand` above the
header. The line-items tree (`project_detail.py`) already implements the
requested patterns: `ColumnWidths(stretch_last=False)` content-fit
columns, an interactive `GroupHeaderBand` whose `group_clicked` signal
toggles `_collapsed_phases` (a collapsed phase is rebuilt with only its
Total column), and toolbar `ActionSpec` entries wired in `app.py`.

## Goals / Non-Goals

- Goals: reuse the existing building blocks unchanged; no new strings
  (the Copy action reuses the existing "Copy" msgid, so no gettext
  catalog changes); no storage/model changes.
- Non-Goals: no changes to the line-items tree, the pivot model, or the
  other screens; no persistence of the collapse state.

## Decisions

### Content-fit columns

Construct the screen's `ColumnWidths` with `stretch_last=False` — the
same content-fit mode the line-items table uses via `ColumnConfig`.
Every visible column then defaults to its content minimum (header label
and cell texts plus `ColumnWidths.CELL_PADDING`, the 24 px spacing
allowance to the neighboring columns), user drags are honored, clamped
at the minimum, and persisted by column key, and unused window width
stays empty at the right. The existing `begin_update` /
`set_column_keys` rebuild flow keeps working unchanged; saved keyed
widths from the previous stretch mode remain valid (the previously
unpersisted last column simply falls back to its content minimum).

### Phase collapse

Mirror `ProjectDetailScreen`: the band becomes interactive
(`GroupHeaderBand` default), `group_clicked` maps the clicked span index
through a `_band_phase_ids` list built in `_build_columns`, and the
toggled phase ID enters/leaves a session-only `_collapsed_phases` set.
A collapsed phase gets no detail columns — only its Total column — so no
hidden sections and no gaps appear; the band span shrinks to the Total
column and paints the "+" toggle. `_rebuild()` re-projects from the
cached model, so no storage read is needed. Unlike the line-items tree
(where the None group is an unnamed no-phase placeholder), the summary's
None phase is a real labeled "Not assigned" group with its own Total
column, so it can be collapsed like any named phase. `open_project`
clears the set, matching the line-items screen.

### Copy tool

`ProjectCostSummaryScreen.copy_table()` builds the grid from the current
tree: visible columns in visual order, all rows in display order
(top-level and children — the complete pivot, not only expanded rows),
cell texts exactly as displayed. It sets a `QMimeData` with two formats:

- `text/html`: a `<table>` whose first header row reproduces the phase
  band (label column as `rowspan=2`, each phase span as `colspan`), then
  the column-label row, then one `<tr>` per data row. Excel and
  LibreOffice Calc prefer HTML clipboard content and paste it directly
  as cells, spans included.
- `text/plain`: the same grid as tab-separated rows (phase labels in the
  first column of their span, empty filler cells elsewhere) — the
  fallback for targets that ignore HTML.

The action is wired in `app.py._toolbar_actions` for
`ProjectCostSummaryScreen` as `ActionSpec("copy", tr("Copy"),
make_pages_icon(), widget.copy_table, (QKeySequence.Copy,))` — the same
pages icon and shortcut every other Copy action in the app uses, so it
also appears enabled in the Edit menu via the existing `EDIT_MENU_KEYS`.

Alternatives considered: (a) TSV only — rejected, LibreOffice Calc shows
a text-import dialog for plain text while HTML pastes directly;
(b) copying raw numbers instead of displayed texts — rejected, displayed
texts are locale-formatted and predictable (what you see is what you
paste), and the request targets paste-ability, not numeric typing;
(c) copying only expanded rows — rejected, the tool copies the complete
pivot data.

## UI design checklist (qt-ui-design skill)

- Applied: content-first column sizing with a spacing allowance;
  recognition over recall (same band toggle, pages icon, and Ctrl+C as
  the rest of the app); full keyboard access (toolbar action, Edit menu,
  shortcut; the band toggle remains pointer-only like the line-items
  tree's, with the same functions reachable via the level switches);
  no color-only state (the toggle glyph "+"/"-" carries the state);
  locale-aware amount texts copied as displayed; text expansion is
  absorbed by content-fitted columns.
- Non-applicable sections recorded: motion/animation (no animated
  transitions in this change), embedded/MCU targets (desktop app),
  AI-specific UX (no AI features), RTL mirroring (app languages are
  German/English, LTR), modular type scale (no typography changes).

## Risks / Trade-offs

- [HTML clipboard flavors vary by OS] → Mitigation: the TSV fallback
  covers plain-text targets; both formats carry the same grid.
- [Displayed amounts paste as text in spreadsheets] → Mitigation:
  documented decision; the locale-formatted texts match the UI language.

## Migration Plan

Not applicable (UI-only change; saved column widths remain compatible).

## Open Questions

None.
