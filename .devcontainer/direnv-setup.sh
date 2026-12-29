#!/usr/bin/env bash
# Haengt den direnv-Shell-Hook an ~/.bashrc und erlaubt die .envrc des
# Workspaces. Wird bei jedem Containerstart ueber "postStartCommand"
# aufgerufen; sicher mehrfach ausfuehrbar (idempotent).
#
# Hintergrund: pytest-xdist loest "-n auto" aus pyproject.toml ueber die
# Umgebungsvariable PYTEST_XDIST_AUTO_NUM_WORKERS auf. Die .envrc im
# Workspace-Root setzt sie maschinen-lokal (hier auf 8 Worker) und ist per
# .gitignore nicht eingecheckt -- auf anderen Maschinen ohne .envrc greift
# weiterhin die automatische CPU-Erkennung.

set -u

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace_folder="${1:-$(dirname "$script_dir")}"
BASHRC="$HOME/.bashrc"
MARKER="# direnv-hook (devcontainer)"

# 1. Shell-Hook in interaktiven Shells einbinden. Wie xauth-setup.sh mit
#    Marker idempotent an .bashrc anhaengen (VS Code bindet ~/.bashrc in
#    seinen Terminals ein).
if command -v direnv >/dev/null 2>&1; then
    if ! grep -qF "$MARKER" "$BASHRC" 2>/dev/null; then
        {
            echo ""
            echo "$MARKER"
            echo 'eval "$(direnv hook bash)"'
        } >> "$BASHRC"
        echo "pinke-direnv: Shell-Hook an $BASHRC angehaengt."
    fi
else
    echo "pinke-direnv: direnv nicht installiert (fehlgeschlagenes postCreateCommand?), Hook wird nicht eingetragen." >&2
fi

# 2. .envrc des Workspaces erlauben, damit direnv sie ohne Rueckfrage laedt.
if [ -f "$workspace_folder/.envrc" ] && command -v direnv >/dev/null 2>&1; then
    (cd "$workspace_folder" && direnv allow .)
    echo "pinke-direnv: $workspace_folder/.envrc erlaubt."
fi
