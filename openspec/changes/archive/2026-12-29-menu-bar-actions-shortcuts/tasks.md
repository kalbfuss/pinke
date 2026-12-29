# Tasks

## 1. Implementation

- [x] 1.1 `app.py`: `ActionSpec` (key/label/icon/handler/shortcuts); `_build_toolbar` shares QActions between toolbar and new Actions menu; new Edit menu with Undo/Redo + clipboard/delete (shared or disabled)
- [x] 1.2 `app.py`: shortcuts — File (Ctrl+N, Ctrl+,, Ctrl+Q), Help (F1), per-tab keys (Ctrl+X/C/V/D, Del, F2, Ctrl+O, Ctrl+Shift+N, Alt+arrows)
- [x] 1.3 `app.py`: retranslate + `self.menus` for the new menus; module/class docstrings

## 2. Specs

- [x] 2.1 Merge the app-shell delta into `openspec/specs/app-shell/spec.md`

## 3. i18n + tests

- [x] 3.1 pybabel extract/update ("Edit"), German msgstr, compile both domains
- [x] 3.2 test_main_window.py: menu titles (incl. German), Actions menu mirrors toolbar, Edit entries per tab, shortcuts, menu trigger == toolbar handler
- [x] 3.3 Targeted modules, then exactly one full suite run

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `menu-bar-actions-shortcuts`
