"""Command-line parsing for Pinke desktop container imports."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from pinke.i18n import tr


@dataclass
class CliOptions:
    """Parsed Pinke-specific options and the remaining Qt arguments."""

    import_path: str | None
    remaining: list[str]


class CliError(ValueError):
    """A command-line usage error with a localized message."""


def parse_cli_args(argv: Sequence[str]) -> CliOptions:
    """Extract `--import PATH` while preserving every other Qt argument."""
    import_path: str | None = None
    remaining: list[str] = []
    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument != "--import":
            remaining.append(argument)
            index += 1
            continue
        if (
            import_path is not None
            or index + 1 >= len(argv)
            or not argv[index + 1]
        ):
            raise CliError(tr("Usage: pinke [--import PATH]"))
        import_path = argv[index + 1]
        index += 2
    return CliOptions(import_path=import_path, remaining=remaining)
