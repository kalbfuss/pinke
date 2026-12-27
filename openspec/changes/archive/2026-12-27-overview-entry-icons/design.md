# Design

## Kind icons in the overview tree

### Decision: native standard icons, set on the Name column

Each row of the project overview tree gets an icon via
`QTreeWidgetItem.setIcon(0, icon)` when the tree is rebuilt in
`ProjectListScreen.refresh`. The icons come from the Qt style's standard
icons (`QStyle.standardIcon`):

- folder rows: `QStyle.SP_DirIcon`
- project rows: `QStyle.SP_FileIcon`

Rationale:

- **Jakob's Law / recognition over recall** (qt-ui-design): users know folder
  and document icons from their OS file manager; native icons match that
  mental model on every platform instead of introducing a custom visual
  language.
- **Cross-platform look and feel**: standard icons are drawn by the active
  Qt style, so they follow the native theme on Windows, macOS, and Linux and
  adapt to light and dark color schemes automatically — no bundled assets,
  no theme handling, no new dependencies.
- **Universal symbols** (qt-ui-design localisation): folder and document
  glyphs carry no culturally variable meaning and contain no embedded text,
  so no translation is needed and no pybabel cycle is triggered.
- **Ockham's Razor**: two standard icons solve the distinction; custom SVG
  assets or icon fonts would add build and maintenance cost for no gain.

### Decisions kept deliberately small

- **Icon size**: the view default (small icon size). Tree rows are compact;
  the style picks an appropriate size from the standard icon's available
  sizes. No explicit `setIconSize` override.
- **Expanded folders keep the closed-folder icon** (`SP_DirIcon` always, not
  `SP_DirOpenIcon`): the native disclosure triangle already communicates
  expansion, and switching icons per expansion state adds visual noise
  without information gain.
- **Scope**: only the overview tree rows. Detail panels, project tabs,
  dialogs, toolbar actions, and the CBS screens keep their current
  appearance; toolbar actions already carry their own icons.
- **No new msgids**: icons are language-independent, so the gettext catalogs
  are untouched.

### Implementation sketch

A small module-level helper in `src/pinke/app.py` maps an entry kind to its
standard icon, and the build loop in `ProjectListScreen.refresh` sets it on
column 0 of each new item:

```python
def kind_icon(kind: str) -> QIcon:
    """The standard icon for an overview entry kind ("folder"/"project")."""
    style = QApplication.style()
    if kind == "folder":
        return style.standardIcon(QStyle.SP_DirIcon)
    return style.standardIcon(QStyle.SP_FileIcon)
```

The helper needs a running `QApplication` (for `QApplication.style()`),
which always exists when the UI builds the tree; tests construct the window
under the `qapp` fixture, so the helper is directly testable.

### Testing

- `kind_icon("folder")` and `kind_icon("project")` return non-null icons
  that differ from each other (compare rendered pixmaps).
- After building a tree with a folder and a project, the folder item's
  column-0 icon equals the folder standard icon and the project item's
  equals the project standard icon (pixmap comparison), and both are
  non-null.
- Icons survive a refresh/rebuild (they are set on every build, not stored
  per item).
