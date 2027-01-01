"""Command-line parsing for Pinke desktop imports and packaging diagnostics."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from pinke.i18n import tr


@dataclass
class CliOptions:
    """Parsed Pinke-specific options and the remaining Qt arguments."""

    import_path: str | None
    remaining: list[str]
    self_test_path: str | None = None
    profile_path: str | None = None


class CliError(ValueError):
    """Raised when command-line options are missing, repeated, or incompatible."""


def _usage_error() -> CliError:
    """Return the localized error shared by all invalid option combinations."""
    return CliError(tr("Usage: pinke [--import PATH] [--self-test RESULT_JSON [--profile PATH]]"))


def parse_cli_args(argv: Sequence[str]) -> CliOptions:
    """Extract Pinke options while preserving every other Qt argument."""
    import_path: str | None = None
    self_test_path: str | None = None
    profile_path: str | None = None
    remaining: list[str] = []
    option_names = {"--import", "--self-test", "--profile"}
    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument not in option_names:
            remaining.append(argument)
            index += 1
            continue
        if (
            index + 1 >= len(argv)
            or not argv[index + 1]
            or argv[index + 1] in option_names
        ):
            raise _usage_error()
        value = argv[index + 1]
        if argument == "--import":
            if import_path is not None or self_test_path is not None:
                raise _usage_error()
            import_path = value
        elif argument == "--self-test":
            if self_test_path is not None or import_path is not None:
                raise _usage_error()
            self_test_path = value
        else:
            if profile_path is not None:
                raise _usage_error()
            profile_path = value
        index += 2
    if profile_path is not None and self_test_path is None:
        raise _usage_error()
    return CliOptions(
        import_path=import_path,
        remaining=remaining,
        self_test_path=self_test_path,
        profile_path=profile_path,
    )
