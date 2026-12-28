# Tasks

## 1. Implementation

- [x] 1.1 `panels.py` `_assemble_layout`: disable auto-fill on the scroll area viewport so the panel inherits the window background
- [x] 1.2 Verify by rendering on the host display (:77): panel area pixels match the window background (#fbfbfb), no darker band

## 2. Workflow

- [x] 2.1 `openspec validate`, agent-driven merge into the main spec, `openspec validate --specs`, archive, single commit referencing `project-panel-window-background`
- [x] 2.2 Run the full test suite once before committing (no new tests: purely visual assertion forbidden by AGENTS.md)
