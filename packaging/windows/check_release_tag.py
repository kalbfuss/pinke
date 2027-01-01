"""Validate that a Windows release tag exactly matches the project version."""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReleaseTagError(ValueError):
    """Report an unreadable project version or a mismatched release tag."""


def read_project_version(pyproject_path: Path) -> str:
    """Read the nonempty project version from a pyproject.toml file."""
    try:
        with pyproject_path.open("rb") as stream:
            document = tomllib.load(stream)
        version = document["project"]["version"]
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise ReleaseTagError(
            f"Cannot read the project version from {pyproject_path}: {error}"
        ) from error
    if not isinstance(version, str) or not version:
        raise ReleaseTagError(f"Invalid project version in {pyproject_path}")
    return version


def validate_release_tag(tag: str, pyproject_path: Path) -> str:
    """Return the project version when tag is exactly v followed by that version."""
    version = read_project_version(pyproject_path)
    expected = f"v{version}"
    if tag != expected:
        raise ReleaseTagError(f"Release tag {tag!r} does not match expected {expected!r}")
    return version


def main(argv: Sequence[str] | None = None) -> int:
    """Run the release-tag command-line validator and return a process exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="Git tag to validate, for example v0.1.0")
    parser.add_argument(
        "--pyproject",
        type=Path,
        default=ROOT / "pyproject.toml",
        help="Path to the pyproject.toml containing the project version",
    )
    arguments = parser.parse_args(argv)
    try:
        version = validate_release_tag(arguments.tag, arguments.pyproject)
    except ReleaseTagError as error:
        print(f"Release tag error: {error}", file=sys.stderr)
        return 1
    print(f"Validated {arguments.tag} for pinke {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
