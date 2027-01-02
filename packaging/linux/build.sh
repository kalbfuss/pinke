#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
SHARED_DIR="$ROOT/packaging/shared"
BUILD_DIR="$ROOT/build/linux"
VENV_DIR="$BUILD_DIR/venv"
VENV_PYTHON="$VENV_DIR/bin/python"
DIST_DIR="$ROOT/dist"
ONEDIR_DIR="$DIST_DIR/pinke"
APP_DIR="$BUILD_DIR/AppDir"
NOTICES_PATH="$BUILD_DIR/THIRD_PARTY_NOTICES.txt"
PYTHON_EXECUTABLE=${PYTHON_EXECUTABLE:-python3}
APPIMAGETOOL_VERSION="1.9.1"
APPIMAGETOOL_SHA256="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"
APPIMAGETOOL_URL="https://github.com/AppImage/appimagetool/releases/download/${APPIMAGETOOL_VERSION}/appimagetool-x86_64.AppImage"
APPIMAGETOOL="$BUILD_DIR/tools/appimagetool-${APPIMAGETOOL_VERSION}-x86_64.AppImage"
APPIMAGETOOL_DOWNLOAD="${APPIMAGETOOL}.download"

mkdir -p "$BUILD_DIR" "$DIST_DIR"
"$PYTHON_EXECUTABLE" -m venv "$VENV_DIR"
"$VENV_PYTHON" -m pip install --upgrade pip
"$VENV_PYTHON" -m pip install --editable "$ROOT"
"$VENV_PYTHON" -m pip install -r "$SHARED_DIR/requirements.txt"
"$VENV_PYTHON" "$SHARED_DIR/generate_notices.py" --output "$NOTICES_PATH"
Version=$("$VENV_PYTHON" -c 'from importlib.metadata import version; print(version("pinke"))')
if [[ -z "$Version" ]]; then
    echo "Could not determine the pinke package version" >&2
    exit 1
fi
OUTPUT="$DIST_DIR/Pinke-${Version}-x86_64.AppImage"

"$VENV_PYTHON" -m PyInstaller \
    --noconfirm \
    --clean \
    --workpath "$BUILD_DIR/pyinstaller" \
    --distpath "$DIST_DIR" \
    "$SCRIPT_DIR/pinke.spec"
"$SCRIPT_DIR/stage_appdir.sh" "$ONEDIR_DIR" "$APP_DIR"

mkdir -p "$BUILD_DIR/tools"
rm -f "$APPIMAGETOOL_DOWNLOAD"
curl --fail --location --silent --show-error "$APPIMAGETOOL_URL" --output "$APPIMAGETOOL_DOWNLOAD"
echo "$APPIMAGETOOL_SHA256  $APPIMAGETOOL_DOWNLOAD" | sha256sum --check --status || {
    echo "appimagetool SHA-256 mismatch; refusing to execute the download" >&2
    exit 1
}
chmod +x "$APPIMAGETOOL_DOWNLOAD"
mv "$APPIMAGETOOL_DOWNLOAD" "$APPIMAGETOOL"

run_appimagetool() {
    if [[ -c /dev/fuse ]] && { command -v fusermount3 >/dev/null 2>&1 || command -v fusermount >/dev/null 2>&1; }; then
        "$APPIMAGETOOL" "$@"
    else
        "$APPIMAGETOOL" --appimage-extract-and-run "$@"
    fi
}

rm -f "$OUTPUT"
export ARCH=x86_64 VERSION="$Version"
run_appimagetool "$APP_DIR" "$OUTPUT"
if [[ ! -s "$OUTPUT" ]]; then
    echo "Expected AppImage was not created: $OUTPUT" >&2
    exit 1
fi
printf '%s\n' "$OUTPUT"
