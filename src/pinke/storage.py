"""SQLite-backed storage for projects and line items."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from pinke.models import LineItem, Project
from pinke.models import project_total as compute_total
from pinke.validation import (
    ValidationError,
    require_non_empty,
    require_non_negative_price,
    require_positive_quantity,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS line_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL
);
"""


class Storage:
    """CRUD access to the pinke SQLite database."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    # -- projects ------------------------------------------------------

    def create_project(self, name: str) -> Project:
        name = require_non_empty(name, "project name")
        cur = self._conn.execute("INSERT INTO projects (name) VALUES (?)", (name,))
        self._conn.commit()
        return Project(id=cur.lastrowid, name=name)

    def list_projects(self) -> list[Project]:
        rows = self._conn.execute(
            "SELECT id, name FROM projects ORDER BY name, id"
        ).fetchall()
        return [Project(id=row["id"], name=row["name"]) for row in rows]

    def get_project(self, project_id: int) -> Project | None:
        row = self._conn.execute(
            "SELECT id, name FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if row is None:
            return None
        return Project(id=row["id"], name=row["name"])

    def delete_project(self, project_id: int) -> None:
        self._conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        self._conn.commit()

    # -- line items ----------------------------------------------------

    def add_line_item(
        self, project_id: int, description: str, quantity: float, unit_price: float
    ) -> LineItem:
        if self.get_project(project_id) is None:
            raise ValidationError("project does not exist")
        description = require_non_empty(description, "description")
        quantity = require_positive_quantity(float(quantity))
        unit_price = require_non_negative_price(float(unit_price))
        cur = self._conn.execute(
            "INSERT INTO line_items (project_id, description, quantity, unit_price)"
            " VALUES (?, ?, ?, ?)",
            (project_id, description, quantity, unit_price),
        )
        self._conn.commit()
        return LineItem(
            id=cur.lastrowid,
            project_id=project_id,
            description=description,
            quantity=quantity,
            unit_price=unit_price,
        )

    def update_line_item(
        self, item_id: int, description: str, quantity: float, unit_price: float
    ) -> LineItem | None:
        row = self._conn.execute(
            "SELECT project_id FROM line_items WHERE id = ?", (item_id,)
        ).fetchone()
        if row is None:
            return None
        description = require_non_empty(description, "description")
        quantity = require_positive_quantity(float(quantity))
        unit_price = require_non_negative_price(float(unit_price))
        self._conn.execute(
            "UPDATE line_items SET description = ?, quantity = ?, unit_price = ?"
            " WHERE id = ?",
            (description, quantity, unit_price, item_id),
        )
        self._conn.commit()
        return LineItem(
            id=item_id,
            project_id=row["project_id"],
            description=description,
            quantity=quantity,
            unit_price=unit_price,
        )

    def delete_line_item(self, item_id: int) -> None:
        self._conn.execute("DELETE FROM line_items WHERE id = ?", (item_id,))
        self._conn.commit()

    def line_items_for_project(self, project_id: int) -> list[LineItem]:
        rows = self._conn.execute(
            "SELECT id, project_id, description, quantity, unit_price"
            " FROM line_items WHERE project_id = ? ORDER BY id",
            (project_id,),
        ).fetchall()
        return [
            LineItem(
                id=row["id"],
                project_id=row["project_id"],
                description=row["description"],
                quantity=row["quantity"],
                unit_price=row["unit_price"],
            )
            for row in rows
        ]

    def project_total(self, project_id: int) -> float:
        return compute_total(self.line_items_for_project(project_id))
