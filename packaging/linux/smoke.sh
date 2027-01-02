#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <Pinke-version-x86_64.AppImage>" >&2
    exit 2
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
APPIMAGE=$1
FILENAME=${APPIMAGE##*/}
PYTHON_EXECUTABLE=${PYTHON_EXECUTABLE:-python3}
SMOKE_DIR=${PINKE_SMOKE_DIR:-"$ROOT/build/linux/smoke"}
PROFILE_DIR="$SMOKE_DIR/profile"
FIRST_RESULT="$SMOKE_DIR/first-result.json"
SECOND_RESULT="$SMOKE_DIR/second-result.json"

if [[ ! -f "$APPIMAGE" ]]; then
    echo "AppImage does not exist: $APPIMAGE" >&2
    exit 1
fi
if [[ "$FILENAME" =~ ^Pinke-(.+)-x86_64\.AppImage$ ]]; then
    EXPECTED_VERSION=${BASH_REMATCH[1]}
else
    echo "AppImage filename must be Pinke-<version>-x86_64.AppImage: $FILENAME" >&2
    exit 1
fi
if [[ -z "$SMOKE_DIR" || "$SMOKE_DIR" = "/" ]]; then
    echo "Refusing unsafe smoke directory: $SMOKE_DIR" >&2
    exit 1
fi

rm -rf "$SMOKE_DIR"
mkdir -p \
    "$SMOKE_DIR/home" \
    "$SMOKE_DIR/xdg-config" \
    "$SMOKE_DIR/xdg-data" \
    "$SMOKE_DIR/xdg-cache" \
    "$SMOKE_DIR/runtime" \
    "$PROFILE_DIR"
chmod 700 "$SMOKE_DIR/runtime"
export HOME="$SMOKE_DIR/home"
export XDG_CONFIG_HOME="$SMOKE_DIR/xdg-config"
export XDG_DATA_HOME="$SMOKE_DIR/xdg-data"
export XDG_CACHE_HOME="$SMOKE_DIR/xdg-cache"
export XDG_RUNTIME_DIR="$SMOKE_DIR/runtime"
export QT_QPA_PLATFORM=offscreen

run_self_test() {
    local result_path=$1
    if ! "$APPIMAGE" \
        --appimage-extract-and-run \
        --self-test "$result_path" \
        --profile "$PROFILE_DIR"; then
        echo "Packaged AppImage self-test failed: $result_path" >&2
        if [[ -f "$result_path" ]]; then
            cat "$result_path" >&2
        fi
        return 1
    fi
}

run_self_test "$FIRST_RESULT"
run_self_test "$SECOND_RESULT"

"$PYTHON_EXECUTABLE" - "$FIRST_RESULT" "$SECOND_RESULT" "$EXPECTED_VERSION" <<'PY'
"""Validate packaged status, version, and functional checks from both runs."""
import json
from pathlib import Path
import sys

first_path, second_path, expected_version = sys.argv[1:]
for result_path in (first_path, second_path):
    try:
        result = json.loads(Path(result_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SystemExit(f"Cannot read AppImage smoke result {result_path}: {error}") from error
    if result.get("status") != "passed":
        raise SystemExit(f"AppImage smoke status is not passed: {result.get('status')!r}")
    if result.get("version") != expected_version:
        raise SystemExit(
            f"Running version {result.get('version')!r} does not match "
            f"AppImage filename version {expected_version!r}"
        )
    checks = result.get("checks")
    required = {
        "bundled_resources",
        "languages",
        "marker",
        "import_with_spaces",
        "persistence",
    }
    if not isinstance(checks, dict) or not required.issubset(checks):
        raise SystemExit(f"AppImage smoke result lacks required checks: {sorted(required)}")
    if checks["persistence"].get("restart_verified") is not True:
        raise SystemExit("AppImage restart persistence was not verified")
    import_path = checks["import_with_spaces"].get("path", "")
    if " " not in import_path:
        raise SystemExit("AppImage import check did not use a path containing spaces")
print(f"AppImage smoke tests passed for version {expected_version}")
PY
