#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <pyinstaller-onedir> <appdir>" >&2
    exit 2
fi

SOURCE_DIR=$1
APP_DIR=$2
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ ! -x "$SOURCE_DIR/pinke" ]; then
    echo "PyInstaller executable is missing: $SOURCE_DIR/pinke" >&2
    exit 1
fi
if [ -z "$APP_DIR" ] || [ "$APP_DIR" = "/" ]; then
    echo "Refusing unsafe AppDir path: $APP_DIR" >&2
    exit 1
fi

rm -rf "$APP_DIR"
mkdir -p \
    "$APP_DIR/usr/lib" \
    "$APP_DIR/usr/share/applications" \
    "$APP_DIR/usr/share/mime/packages" \
    "$APP_DIR/usr/share/icons/hicolor/scalable/apps"
cp -R "$SOURCE_DIR" "$APP_DIR/usr/lib/pinke"
cp "$SCRIPT_DIR/AppRun" "$APP_DIR/AppRun"
cp "$SCRIPT_DIR/pinke.desktop" "$APP_DIR/pinke.desktop"
cp "$SCRIPT_DIR/pinke.desktop" "$APP_DIR/usr/share/applications/pinke.desktop"
cp "$SCRIPT_DIR/pinke-mime.xml" "$APP_DIR/usr/share/mime/packages/pinke-mime.xml"
cp "$SCRIPT_DIR/pinke.svg" "$APP_DIR/pinke.svg"
cp "$SCRIPT_DIR/pinke.svg" "$APP_DIR/usr/share/icons/hicolor/scalable/apps/pinke.svg"
chmod +x "$APP_DIR/AppRun"
