# Tasks

## 1. Implementation (project_detail.py)

- [x] 1.1 `refresh()`: create the project root row (key ("project", id), CBS code tr("Project")), build entries as its children, aggregate all items into the root's group/Grand-total cells, always expand it
- [x] 1.2 Remove `total_label` and `template_label` from the layout, `retranslate`, `open_project`, `refresh`
- [x] 1.3 Check selection/click/level logic treats the project row as inert (no panel)

## 2. Catalogs

- [x] 2.1 pybabel extract/update: "Total: {amount}" becomes obsolete — delete the `#~` entry, recompile both domains ("Project" msgid already exists)

## 3. Tests

- [x] 3.1 Update tree-structure assertions in test_project_detail.py (root row first, entries as children, levels +1), total assertions → project root row's Grand total cell (test_project_detail, test_main_window, test_exchange_rates)
- [x] 3.2 Add assertions: root row key/cells, header contains only the title (no total/template labels)
- [x] 3.3 Targeted modules, then the full suite

## 4. Workflow

- [x] 4.1 `openspec validate`, agent-driven merge into the main spec, `openspec validate --specs`, archive, single commit referencing `project-root-node`
