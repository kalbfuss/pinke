# Design

## Context

The Undo/Redo actions currently prefer the icon theme's edit-undo/edit-redo
icons and fall back to QStyle's plain back/forward arrows. QStyle has no
undo/redo standard icons, and minimal environments (the devcontainer, bare
desktops) often have no icon theme, so the fallback arrows show — the same
arrows the CBS editor uses for its In/Out buttons.

## Goals / Non-Goals

**Goals:** the usual curved-arrow symbols on every platform, without new
asset files.

**Non-Goals:** no theme-specific icon variants, no custom-drawn vector
arrows, no changes to any other toolbar icon.

## Decisions

Render the Unicode glyphs U+21B6 (↶, anticlockwise top semicircle arrow)
and U+21B7 (↷, clockwise top semicircle arrow) into a QPixmap with
QPainter once at startup, via a small `make_glyph_icon` helper in
`app.py`. Alternatives considered: icon-theme icons (unreliable without a
theme — the current problem), QStyle standard icons (none exist for
undo/redo), bundled SVG/PNG assets (new files to maintain for two glyphs).
The glyphs are contained in the standard UI fonts on all three target
platforms (DejaVu Sans, Segoe UI, Apple Symbols).

## Risks / Trade-offs

- [Risk] A font without the glyphs renders a placeholder box → accepted:
  the glyphs belong to the common fonts on Windows, macOS, and Linux.
