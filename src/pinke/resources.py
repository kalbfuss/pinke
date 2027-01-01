"""Resource locations and manifest validation for source and frozen distributions."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MANIFEST_FILENAME = "resources.manifest"
"""Name of the generated manifest at the frozen distribution root."""


class ResourceError(RuntimeError):
    """Raised when a frozen distribution has invalid or incomplete resources."""


def is_frozen() -> bool:
    """Return whether the application is running from a frozen distribution."""
    return bool(getattr(sys, "frozen", False))


def distribution_root() -> Path:
    """Return the repository root in source mode or the bundle root when frozen."""
    if not is_frozen():
        return Path(__file__).resolve().parents[2]
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        return Path(bundle_root).resolve()
    return Path(sys.executable).resolve().parent


def locale_dir() -> Path:
    """Return the compiled gettext catalog directory for the running distribution."""
    root = distribution_root()
    if is_frozen():
        return root / "pinke" / "locale"
    return root / "src" / "pinke" / "locale"


def examples_dir() -> Path:
    """Return the bundled example-container directory for the running distribution."""
    return distribution_root() / "examples"


def _manifest_entries(manifest_path: Path) -> list[str]:
    """Read and validate relative resource names from a JSON manifest."""
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ResourceError(f"Cannot read resource manifest {manifest_path}: {error}") from error
    entries = payload.get("resources") if isinstance(payload, dict) else None
    if (
        not isinstance(entries, list)
        or not entries
        or any(not isinstance(entry, str) or not entry for entry in entries)
    ):
        raise ResourceError(f"Invalid resource manifest {manifest_path}: expected a nonempty resources list")
    return entries


def validate_resource_manifest(root: Path | None = None) -> None:
    """Raise ResourceError when any manifest entry is unsafe, missing, or unreadable."""
    bundle_root = root if root is not None else distribution_root()
    entries = _manifest_entries(bundle_root / MANIFEST_FILENAME)
    unavailable: list[str] = []
    for entry in entries:
        relative = Path(entry)
        if relative.is_absolute() or ".." in relative.parts:
            raise ResourceError(f"Unsafe resource manifest entry: {entry}")
        try:
            with (bundle_root / relative).open("rb"):
                pass
        except OSError:
            unavailable.append(entry)
    if unavailable:
        raise ResourceError("Missing or unreadable bundled resources: " + ", ".join(unavailable))
