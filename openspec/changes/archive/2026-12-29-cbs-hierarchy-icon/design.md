# Design

## Context

The project-overview toolbar builds its actions in `MainWindow._toolbar_actions()`. The existing `cbs_templates` action uses `QStyle.SP_DirIcon`; its handler already opens or focuses the CBS overview. The project targets desktop Windows, macOS, and Linux with the existing native Qt style and 32-pixel toolbar icons. See `proposal.md` for the motivation and the app-shell delta for the required behavior.

## Goals / Non-Goals

**Goals:**
- Give the existing CBS templates action a recognizable hierarchical-list graphic.
- Keep the action wiring, tooltip, keyboard behavior, and tab lifecycle unchanged.
- Use the existing Qt painting and palette conventions so the icon works without a desktop icon theme.

**Non-Goals:**
- No changes to CBS template data, navigation, menus, translations, or other toolbar icons.
- No new dependency, animation, layout change, or embedded/MCU-specific UI work.

## Decisions

- Add `make_hierarchical_list_icon()` beside the other drawn icons in `ui_helpers.py`. It paints a root row and two indented child rows with connecting lines, using the active palette's text and base colors for light/dark-theme contrast.
- Use the drawn icon instead of `QIcon.fromTheme("view-list-tree")`: theme icons are not guaranteed on all supported platforms. A Unicode list glyph was also rejected because it does not consistently communicate hierarchy across fonts.
- Pass the ready `QIcon` through the existing `ActionSpec` path; no special toolbar handling is needed.
- Cover the icon assignment together with triggering the action and verifying that the CBS overview opens, rather than adding a purely visual test.
- Qt UI checklist: desktop geometry and native design system are already established; content priority, viewing distance, locale, and input methods are unchanged. Motion, embedded/MCU, and AI-specific sections are not applicable. Existing keyboard focus, tooltip access, target size, and locale-aware text remain intact; the new graphic uses semantic palette colors rather than a fixed foreground color.

## Risks / Trade-offs

[Small icon details can be difficult to distinguish] → Use a root plus two child rows, thick enough strokes, and the existing 32-pixel canvas; verify the action icon and navigation in the focused Qt test.

## Migration Plan

No migration is required. The change is limited to the rendered icon and its specification; rollback is to restore the previous `QStyle.SP_DirIcon` assignment.
