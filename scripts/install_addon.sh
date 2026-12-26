#!/usr/bin/env bash
# ==============================================================================
# NFSMW (2005) Safe Drop-In Add-On Installer (Sound Mods, Texture Packs, Scripts)
# ==============================================================================
# Usage:
#   nfsmw-install-addon ~/Downloads/some-sound-or-texture-mod.zip
#
# Automatically backs up any overwritten game files to
#   ~/.local/share/nfsmw-backups/addon-<timestamp>/
# before copying SOUND/, TRACKS/, CARS/, GLOBAL/, or scripts/ assets into place.
# ==============================================================================
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: nfsmw-install-addon <path-to-mod.zip|7z|folder> [GAME_DIR]"
    exit 1
fi

SRC="$1"
GAME_DIR="${2:-${NFSMW_GAME_DIR:-$HOME/Games/NFS Most Wanted}}"
BACKUP_DIR="$HOME/.local/share/nfsmw-backups/addon-$(date +%Y%m%d-%H%M%S)"

if [[ ! -d "$GAME_DIR" ]]; then
    echo "ERROR: Game directory not found: $GAME_DIR"
    exit 1
fi

TMPD="$(mktemp -d)"
trap 'rm -rf "$TMPD"' EXIT

if [[ -d "$SRC" ]]; then
    WORK="$SRC"
elif [[ "$SRC" == *.zip ]]; then
    unzip -qo "$SRC" -d "$TMPD/mod"
    WORK="$TMPD/mod"
elif [[ "$SRC" == *.7z ]] && command -v 7z >/dev/null 2>&1; then
    7z x -y -o"$TMPD/mod" "$SRC" >/dev/null
    WORK="$TMPD/mod"
else
    echo "ERROR: Unsupported archive (provide a .zip, .7z, or extracted folder): $SRC"
    exit 1
fi

mkdir -p "$BACKUP_DIR"
COPIED=0

for subdir in SOUND TRACKS CARS GLOBAL FRONTEND scripts; do
    while IFS= read -r -d '' found_dir; do
        while IFS= read -r -d '' f; do
            rel="${f#"$found_dir"/}"
            dst="$GAME_DIR/$subdir/$rel"
            if [[ -f "$dst" ]]; then
                mkdir -p "$BACKUP_DIR/$subdir/$(dirname "$rel")"
                cp -f "$dst" "$BACKUP_DIR/$subdir/$rel"
            fi
            mkdir -p "$(dirname "$dst")"
            cp -f "$f" "$dst"
            COPIED=$((COPIED + 1))
        done < <(find "$found_dir" -type f -print0)
    done < <(find "$WORK" -type d -iname "$subdir" -print0)
done

# Also catch standalone .gin / .abk sound files dropped at the archive root
while IFS= read -r -d '' f; do
    base="$(basename "$f")"
    dst="$(find "$GAME_DIR/SOUND" -type f -iname "$base" | head -n 1 || true)"
    if [[ -n "$dst" ]]; then
        rel="${dst#"$GAME_DIR"/}"
        mkdir -p "$BACKUP_DIR/$(dirname "$rel")"
        cp -f "$dst" "$BACKUP_DIR/$rel"
        cp -f "$f" "$dst"
        COPIED=$((COPIED + 1))
    fi
done < <(find "$WORK" -maxdepth 2 -type f \( -iname "*.gin" -o -iname "*.abk" \) -print0)

echo "==> Installed $COPIED add-on file(s) into '$GAME_DIR'."
echo "==> Overwritten stock files backed up to: $BACKUP_DIR"
