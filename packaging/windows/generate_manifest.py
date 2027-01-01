"""Generate the resource manifest consumed by frozen pinke startup."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


class ManifestError(RuntimeError):
    """Raised when required distribution resources are absent."""


def resource_entries(source_root: Path) -> list[str]:
    """Return sorted frozen-relative paths for every catalog and example container."""
    entries = [
        (Path("pinke") / path.relative_to(source_root / "src" / "pinke")).as_posix()
        for path in (source_root / "src" / "pinke" / "locale").rglob("*.mo")
    ]
    entries.extend(
        path.relative_to(source_root).as_posix()
        for path in (source_root / "examples").rglob("*.pinke")
    )
    entries = sorted(entries)
    required = {
        "pinke/locale/de/LC_MESSAGES/pinke.mo",
        "pinke/locale/en/LC_MESSAGES/pinke-bkp.mo",
        "examples/cbs templates/SIA-BKP.pinke",
    }
    missing = sorted(required - set(entries))
    if missing:
        raise ManifestError("Missing required resources: " + ", ".join(missing))
    if not any(entry.startswith("examples/projects/") for entry in entries):
        raise ManifestError("Missing required project examples")
    return entries


def write_manifest(source_root: Path, output_path: Path) -> list[str]:
    """Write the resource manifest and return its frozen-relative entries."""
    entries = resource_entries(source_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps({"resources": entries}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return entries


def main() -> None:
    """Generate a manifest from command-line source and output paths."""
    default_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=default_root)
    parser.add_argument(
        "--output", type=Path, default=default_root / "build" / "resources.manifest"
    )
    arguments = parser.parse_args()
    entries = write_manifest(arguments.source_root.resolve(), arguments.output.resolve())
    print(f"Wrote {len(entries)} resources to {arguments.output.resolve()}")


if __name__ == "__main__":
    main()
