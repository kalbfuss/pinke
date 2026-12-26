#!/usr/bin/env bash
# Richtet den Zugriff auf den X-Server des Hosts im Devcontainer ein.
# Wird bei jedem Containerstart ueber "postStartCommand" aufgerufen.
#
# Hintergrund: VS Code leitet den Host-Display als Byte-Relay weiter
# (/tmp/.X11-unix/X0). Ueber ein Relay koennen keine GPU-Deskriptoren
# (DRI3/SCM_RIGHTS) wandern, deshalb scheitert GLX dort mit
# "Couldn't find matching GLX visual" / "No matching FB config found".
# Der Host-Socket wird daher zusaetzlich direkt eingebunden (Mount nach
# /tmp/host-x11, siehe devcontainer.json) und als Display :77 per Symlink
# angesprochen. Der VS-Code-Relay auf :0 bleibt unberuehrt.

set -u

HOST_X11_DIR=/tmp/host-x11          # Mount des Host-/tmp/.X11-unix
HOST_RUNTIME_DIR=/tmp/host-runtime  # Mount des Host-/run/user/<uid>
CONTAINER_X11_DIR=/tmp/.X11-unix
DISPLAY_NR=77
XAUTH_FILE=/home/vscode/.Xauthority
BASHRC=/home/vscode/.bashrc
MARKER="# pinke-display (devcontainer)"

socket_ok=0

# 1. Host-X-Socket als Display :77 verfuegbar machen.
mkdir -p "$CONTAINER_X11_DIR"
if [ -S "$HOST_X11_DIR/X0" ]; then
    ln -sf "$HOST_X11_DIR/X0" "$CONTAINER_X11_DIR/X$DISPLAY_NR"
    socket_ok=1
else
    echo "pinke-display: Kein Host-X-Socket unter $HOST_X11_DIR/X0 gefunden." >&2
fi

# 2. Aktuelles Xwayland-Cookie des Hosts uebernehmen. Mutter legt pro
#    Host-Login eine neue Auth-Datei mit zufaelligem Namen an.
#    Der Mount ist read-only und xauth legt beim Lesen eine Lock-Datei
#    neben der Auth-Datei an, deshalb zuerst an einen schreibbaren Ort
#    kopieren.
auth_file=$(ls -t "$HOST_RUNTIME_DIR"/.mutter-Xwaylandauth.* 2>/dev/null | head -1)
if [ -n "$auth_file" ]; then
    auth_copy=$(mktemp)
    cp "$auth_file" "$auth_copy" 2>/dev/null
    cookie=$(xauth -f "$auth_copy" list 2>/dev/null | awk 'NR==1 {print $NF}')
    rm -f "$auth_copy"
    if [ -n "$cookie" ]; then
        touch "$XAUTH_FILE"
        xauth -f "$XAUTH_FILE" add ":$DISPLAY_NR" MIT-MAGIC-COOKIE-1 "$cookie"
        xauth -f "$XAUTH_FILE" add :0 MIT-MAGIC-COOKIE-1 "$cookie"
        if [ "$(id -u)" = "0" ]; then
            chown vscode:vscode "$XAUTH_FILE"
        fi
        echo "pinke-display: X-Cookie fuer Display :$DISPLAY_NR uebernommen."
    else
        echo "pinke-display: Kein Cookie in $auth_file lesbar." >&2
    fi
else
    echo "pinke-display: Keine Xwayland-Auth-Datei unter $HOST_RUNTIME_DIR gefunden." >&2
fi

# 3. DISPLAY/XAUTHORITY in interaktiven Shells setzen. Das ueberschreibt
#    ggf. das DISPLAY=:0 des VS-Code-Relays (VS Code bindet ~/.bashrc in
#    seinen Terminals ein).
if [ "$socket_ok" = "1" ] && ! grep -qF "$MARKER" "$BASHRC" 2>/dev/null; then
    {
        echo ""
        echo "$MARKER"
        echo "export DISPLAY=:$DISPLAY_NR"
        echo "export XAUTHORITY=$XAUTH_FILE"
    } >> "$BASHRC"
fi
