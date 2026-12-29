"""Undo/redo support: a snapshot stack and a recording storage facade.

The facade wraps the ``Storage`` instance held by ``MainWindow`` so that
every data change made through the UI is recorded without per-operation
inverse logic: screens and dialogs already share ``window.storage``, so
present and future mutations through that object are captured
automatically. When adding a mutating method to ``Storage``, register its
name in ``UndoableStorage.MUTATING_METHODS`` so the facade records it.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pinke.storage import DatabaseState, Storage

UNDO_STEPS_SETTING_KEY = "undo/max_steps"
"""QSettings key of the maximum number of undo steps."""

DEFAULT_MAX_UNDO_STEPS = 50
"""Default maximum number of undo steps when the setting is absent."""


class UndoStack:
    """LIFO history of database snapshots with a configurable depth.

    ``past`` holds the states before each recorded change (oldest first),
    ``future`` the states undone back into. A limit of 0 disables the
    history entirely. The stack is session-scoped and holds plain data
    only, so it needs no Qt and no database access of its own.
    """

    def __init__(self, max_steps: int = DEFAULT_MAX_UNDO_STEPS) -> None:
        self._past: list[DatabaseState] = []
        self._future: list[DatabaseState] = []
        self._max_steps = max(0, max_steps)

    @property
    def max_steps(self) -> int:
        """The configured maximum number of undo steps."""
        return self._max_steps

    def set_max_steps(self, max_steps: int) -> None:
        """Set the history depth, discarding the oldest steps beyond it."""
        self._max_steps = max(0, max_steps)
        self._trim()

    def _trim(self) -> None:
        """Drop the oldest steps that exceed the configured depth."""
        del self._past[: max(0, len(self._past) - self._max_steps)]
        del self._future[: max(0, len(self._future) - self._max_steps)]

    def push(self, state: DatabaseState) -> None:
        """Record the state before a change; clears the redo history."""
        if self._max_steps == 0:
            return
        self._past.append(state)
        self._future.clear()
        self._trim()

    def can_undo(self) -> bool:
        """Whether an undo step is available."""
        return bool(self._past)

    def can_redo(self) -> bool:
        """Whether a redo step is available."""
        return bool(self._future)

    def undo(self, current: DatabaseState) -> DatabaseState | None:
        """Move the current state to the redo list; return the previous state.

        Returns None when no undo step is available.
        """
        if not self._past:
            return None
        self._future.append(current)
        return self._past.pop()

    def redo(self, current: DatabaseState) -> DatabaseState | None:
        """Move the current state to the undo list; return the next state.

        Returns None when no redo step is available.
        """
        if not self._future:
            return None
        self._past.append(current)
        return self._future.pop()


class UndoableStorage:
    """Storage facade that records every data change on an ``UndoStack``.

    Reads and non-mutating methods delegate to the wrapped ``Storage``
    unchanged — including ``snapshot``/``restore``/``close``, which the main
    window uses to perform undo/redo itself (so restores are never
    recorded). Calls to the methods named in ``MUTATING_METHODS`` snapshot
    the data before and after and push the before-state only when the data
    actually changed; exceptions propagate without recording, and no-op
    successes compare equal and are skipped.
    """

    MUTATING_METHODS = frozenset(
        {
            "create_project",
            "update_project",
            "delete_project",
            "create_subproject",
            "update_subproject",
            "delete_subproject",
            "reorder_subprojects",
            "create_phase",
            "update_phase",
            "delete_phase",
            "reorder_phases",
            "add_line_item",
            "update_line_item",
            "delete_line_item",
            "set_allocations",
            "create_template",
            "rename_template",
            "update_template",
            "delete_template",
            "move_template",
            "copy_template",
            "add_entry",
            "update_entry",
            "delete_entry",
            "move_entry",
            "move_entry_to",
            "copy_entry",
            "indent_entry",
            "outdent_entry",
            "create_folder",
            "update_folder",
            "delete_folder",
            "move_project",
            "move_folder",
            "copy_project",
            "copy_folder",
            "create_currency",
            "update_currency",
            "delete_currency",
            "set_exchange_rate",
            "create_unit",
            "update_unit",
            "delete_unit",
            "apply_portability_import",
        }
    )
    """Names of the Storage methods that change data and must be recorded."""

    def __init__(
        self,
        storage: Storage,
        stack: UndoStack,
        on_record: Callable[[], None] | None = None,
    ) -> None:
        self._storage = storage
        self._stack = stack
        self._on_record = on_record

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._storage, name)
        if name not in self.MUTATING_METHODS or not callable(attr):
            return attr

        def recorded(*args: Any, **kwargs: Any) -> Any:
            before = self._storage.snapshot()
            result = attr(*args, **kwargs)
            if self._storage.snapshot() != before:
                self._stack.push(before)
                if self._on_record is not None:
                    self._on_record()
            return result

        return recorded
