#!/usr/bin/env bash
# Store pinke's mutable application data in the persistent workspace.
# Run at every container start; safe to run repeatedly. Existing home
# directories are moved into the workspace on first run, never overwritten.

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace_folder="${1:-$(dirname "$script_dir")}"
data_root="$workspace_folder/.data"

link_directory() {
    local link_path="$1"
    local target_path="$2"

    if [ -L "$link_path" ]; then
        if [ "$(readlink "$link_path")" != "$target_path" ]; then
            printf 'pinke-data: %s points to %s, expected %s\n' \
                "$link_path" "$(readlink "$link_path")" "$target_path" >&2
            return 1
        fi
        mkdir -p "$target_path"
        return 0
    fi

    if [ -e "$link_path" ] && [ ! -d "$link_path" ]; then
        printf 'pinke-data: refusing to replace non-directory %s\n' "$link_path" >&2
        return 1
    fi

    if [ -d "$link_path" ]; then
        if [ -e "$target_path" ] || [ -L "$target_path" ]; then
            if [ ! -d "$target_path" ] || [ -L "$target_path" ]; then
                printf 'pinke-data: target is not a real directory: %s\n' "$target_path" >&2
                return 1
            fi
            if [ -n "$(find "$target_path" -mindepth 1 -maxdepth 1 -print -quit)" ]; then
                printf 'pinke-data: refusing to merge %s into non-empty %s\n' \
                    "$link_path" "$target_path" >&2
                return 1
            fi
            rmdir "$target_path"
        fi
        mkdir -p "$(dirname "$target_path")"
        mv "$link_path" "$target_path"
    else
        mkdir -p "$target_path"
    fi

    mkdir -p "$(dirname "$link_path")"
    ln -s "$target_path" "$link_path"
    printf 'pinke-data: linked %s -> %s\n' "$link_path" "$target_path"
}

link_directory "$HOME/.local/share/pinke" "$data_root/app-data"
link_directory "$HOME/.config/pinke" "$data_root/app-config"
printf 'pinke-data: application data is stored in %s\n' "$data_root"
