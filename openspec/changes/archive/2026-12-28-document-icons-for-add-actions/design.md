# Design

## Context

See `proposal.md` for the motivation and `specs/app-shell/spec.md` for the required behavior. Add project currently uses the native `SP_FileIcon`, Add item uses `SP_FileDialogNewFolder`, and `make_pages_icon(with_plus=True)` draws two overlapping pages for Duplicate. Existing drawn icons use a transparent, antialiased pixmap with a white fill and dark outline; `uistyle.py` defines semantic tokens for errors, not a separate icon color system.

## Goals / Non-Goals

**Goals:**

- Add a dedicated renderer for one white page with a centered plus badge, using the existing 32×32 default icon size.
- Construct both Add project and Add item with that same renderer while preserving their handlers, tooltips, positions, and click targets.
- Verify the rendered icon and both creation workflows without adding icon-only automated tests.

**Non-Goals:**

- No changes to `make_pages_icon`, New folder, Copy, Duplicate, or any other action.
- No new dependencies, bundled assets, color system, layout, typography, animation, or localization changes.

## Decisions

1. **Add a dedicated `make_page_with_plus_icon(size=32)` helper in `ui_helpers.py`.** A dedicated helper expresses the only required variant and avoids unnecessary options. Reusing `make_pages_icon(with_plus=True)` was rejected because it draws two pages, contrary to the clarified single-page requirement.
2. **Use the established drawn-icon geometry and colors.** Draw one front page with the existing margin/offset proportions and a bottom-right circular white badge containing a dark, centered plus. The circular badge keeps the plus from reading as a second page. This keeps the symbol consistent with the current toolbar icons. A native `SP_FileIcon` with an overlaid badge was rejected because the page appearance would vary by platform style.
3. **Leave `make_pages_icon` untouched.** Extracting a shared badge renderer would reduce a small amount of duplication but expand the regression scope to Copy and Duplicate. That refactor is intentionally excluded; the new helper remains independent.
4. **Use temporary Qt smoke renders plus existing functional tests.** Compare both actions' icons and inspect the page and badge at toolbar size and enlarged size, including light and dark palettes. Do not commit pixel- or appearance-only tests, following the repository's testing convention. Run the existing overview and project-detail modules for functional coverage.

## Risks / Trade-offs

- [The plus badge could clip or obscure the page at small sizes] → Reuse the established badge proportions and inspect both the 32×32 source icon and the actual toolbar rendering.
- [A white page or badge could lose contrast against a light or dark toolbar] → Retain the dark outline and plus stroke, and manually verify both palettes; no global color changes are needed.
- [The independent badge drawing duplicates a small amount of existing code] → Accepted to keep Copy and Duplicate outside this change; any shared-renderer refactor should be proposed separately.

## Qt UI checklist

- **Applicable:** document-plus affordance, icon/background contrast, existing minimum 24×24 px interaction target, unchanged tooltip and keyboard activation, and light/dark rendering.
- **Not applicable:** screen geometry and layout, typography scale, motion/animation, text expansion, RTL mirroring for this non-directional symbol, and AI-specific UX. These areas are unchanged by an icon-only toolbar update.
