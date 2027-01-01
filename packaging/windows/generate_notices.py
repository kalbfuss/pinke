"""Generate third-party license notices for the frozen Windows distribution."""
from __future__ import annotations

import argparse
from importlib import metadata
from pathlib import Path
import re
from typing import Iterable

CORE_DISTRIBUTIONS = (
    "pinke",
    "PySide6",
    "PySide6_Essentials",
    "PySide6_Addons",
    "shiboken6",
    "SQLAlchemy",
    "alembic",
    "sqlalchemy-history",
    "greenlet",
    "pyinstaller",
)
"""Distributions whose license information is mandatory in every build."""

OPTIONAL_DISTRIBUTIONS = ("altgraph", "macholib", "pefile", "pywin32-ctypes")
"""Platform-specific build dependencies included whenever they are installed."""

SPDX_LICENSE_FILES = {
    "GPL-2.0-only": "GPL-2.0-only.txt",
    "GPL-3.0-only": "GPL-3.0-only.txt",
    "LGPL-3.0-only": "LGPL-3.0-only.txt",
}
"""Official license texts bundled for SPDX expressions used by Qt packages."""


class NoticeError(RuntimeError):
    """Raised when required distribution license information is unavailable."""


def _installed_optional_distributions() -> list[str]:
    """Return optional build distributions available in the current environment."""
    installed: list[str] = []
    for name in OPTIONAL_DISTRIBUTIONS:
        try:
            metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        installed.append(name)
    return installed


def _license_files(distribution: metadata.Distribution) -> list[tuple[str, str]]:
    """Return unique license-file names and contents for one distribution."""
    files: list[tuple[str, str]] = []
    seen: set[str] = set()
    for license_path in distribution.metadata.get_all("License-File", []):
        candidates = [
            Path(distribution.locate_file(license_path)),
            Path(distribution.locate_file(f"licenses/{license_path}")),
        ]
        for package_file in distribution.files or []:
            normalized = str(package_file).replace("\\", "/")
            if normalized == license_path or normalized.endswith(f"/{license_path}"):
                candidates.append(Path(distribution.locate_file(package_file)))
        for path in candidates:
            if not path.is_file():
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
            if content not in seen:
                files.append((license_path, content))
                seen.add(content)
    for filename in ("LICENSE", "LICENSE.txt", "LICENCE", "COPYING"):
        for candidate in (filename, f"licenses/{filename}"):
            content = distribution.read_text(candidate)
            if content and content not in seen:
                files.append((candidate, content))
                seen.add(content)
    return files


def _spdx_files(expression: str) -> list[tuple[str, str]]:
    """Return bundled official texts for SPDX identifiers in an expression."""
    files: list[tuple[str, str]] = []
    for identifier, filename in SPDX_LICENSE_FILES.items():
        pattern = rf"(?<![A-Za-z0-9]){re.escape(identifier)}(?![A-Za-z0-9])"
        if not re.search(pattern, expression):
            continue
        path = Path(__file__).resolve().parent / "licenses" / filename
        if not path.is_file():
            raise NoticeError(f"Missing official license text for {identifier}: {path}")
        files.append((identifier, path.read_text(encoding="utf-8")))
    return files


def generate_notices(distribution_names: Iterable[str] | None = None) -> str:
    """Return deterministic license notices for the requested distributions."""
    names = list(distribution_names) if distribution_names is not None else list(CORE_DISTRIBUTIONS)
    if distribution_names is None:
        names.extend(_installed_optional_distributions())
    sections = ["# Third-party notices", ""]
    for name in sorted(names, key=str.casefold):
        try:
            distribution = metadata.distribution(name)
        except metadata.PackageNotFoundError as error:
            raise NoticeError(f"Required distribution is not installed: {name}") from error
        license_expression = (
            distribution.metadata.get("License-Expression")
            or distribution.metadata.get("License")
            or ""
        ).strip()
        files = _license_files(distribution) + _spdx_files(license_expression)
        if not license_expression and not files:
            raise NoticeError(f"No license information found for {name}")
        sections.extend(
            [
                f"## {distribution.metadata['Name']} {distribution.version}",
                "",
                f"License metadata: {license_expression or 'See included license files'}",
                "",
            ]
        )
        for filename, content in files:
            sections.extend([f"### {filename}", "", content.strip(), ""])
    return "\n".join(sections).rstrip() + "\n"


def main() -> None:
    """Generate notices from installed distributions into the requested file."""
    default_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=default_root / "build" / "THIRD_PARTY_NOTICES.txt",
    )
    parser.add_argument("--distribution", action="append", dest="distributions")
    arguments = parser.parse_args()
    content = generate_notices(arguments.distributions)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(content, encoding="utf-8")
    print(f"Wrote third-party notices to {arguments.output.resolve()}")


if __name__ == "__main__":
    main()
