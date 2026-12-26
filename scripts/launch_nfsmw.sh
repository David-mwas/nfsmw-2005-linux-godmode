#!/usr/bin/env bash
# ==============================================================================
# NFSMW (2005) Modern Linux Launcher — Auto Save Backup + Mode Switcher
# ==============================================================================
# Usage:
#   nfsmw-launch [current|tiered|goats|balanced|stock]
# ==============================================================================
set -euo pipefail

MODE="${1:-current}"
GAME_DIR="${NFSMW_GAME_DIR:-$HOME/Games/NFS Most Wanted}"
SAVE_ROOT="$GAME_DIR/drive_c/users/$USER/Documents/NFS Most Wanted"
BACKUP_ROOT="$HOME/.local/share/nfsmw-backups"
TUNER="$HOME/.local/bin/goats-tuner"

# 1. Snapshot all save profiles (mwas, GOATS, etc.) before launch (keep last 10)
if [[ -d "$SAVE_ROOT" ]]; then
    mkdir -p "$BACKUP_ROOT"
    STAMP="$(date +%Y%m%d-%H%M%S)"
    tar -czf "$BACKUP_ROOT/saves-$STAMP.tar.gz" -C "$SAVE_ROOT" . 2>/dev/null || true
    ls -1t "$BACKUP_ROOT"/saves-*.tar.gz 2>/dev/null | tail -n +11 | xargs -r rm -f
fi

# 2. Switch physics/difficulty preset when requested from Desktop right-click menu
if [[ -x "$TUNER" && "$MODE" != "current" ]]; then
    case "$MODE" in
        tiered)
            python3 "$TUNER" --game-dir "$GAME_DIR" --preset tiered --cars all --hard-bust --challenge-bmw >/dev/null
            ;;
        goats)
            python3 "$TUNER" --game-dir "$GAME_DIR" --preset goats --cars all --hard-bust --challenge-bmw >/dev/null
            ;;
        balanced)
            python3 "$TUNER" --game-dir "$GAME_DIR" --preset balanced --cars all --hard-bust >/dev/null
            ;;
        stock)
            python3 "$TUNER" --game-dir "$GAME_DIR" --preset restore >/dev/null
            ;;
    esac
fi

# 3. Launch via Lutris (if configured) or direct Wine fallback
if command -v lutris >/dev/null 2>&1 && [[ -f "$HOME/.local/share/lutris/pga.db" ]]; then
    exec lutris lutris:rungameid/1
else
    cd "$GAME_DIR"
    exec env WINEPREFIX="$GAME_DIR" WINEDLLOVERRIDES="dinput8=n,b;d3d9=n;d3dx9_43=n" gamemoderun wine "$GAME_DIR/speed.exe"
fi
