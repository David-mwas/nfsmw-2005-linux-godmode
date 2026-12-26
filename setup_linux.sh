#!/usr/bin/env bash
# ==============================================================================
# Need for Speed: Most Wanted (2005) — Complete Linux Setup & God-Mode Installer
# ==============================================================================
# Automates DXVK/Wine registry configuration, FusionFix + ExtraOptions +
# HD Reflections installation, story cutscene bypass, BOSS100 save deployment,
# Ubuntu Dock/Desktop launcher setup, and VLT God-Mode physics tuning.
#
# Usage:
#   ./setup_linux.sh [GAME_DIR] [RESOLUTION_WxH]
#   Example: ./setup_linux.sh "$HOME/Games/NFS Most Wanted" 1920x1080
# ==============================================================================
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${1:-$HOME/Games/NFS Most Wanted}"
RES="${2:-1920x1080}"
WIDTH="${RES%x*}"
HEIGHT="${RES#*x}"

echo "==> Target Game Directory: $GAME_DIR"
echo "==> Target Resolution:     ${WIDTH}x${HEIGHT}"

if [[ ! -f "$GAME_DIR/speed.exe" ]]; then
    echo "ERROR: speed.exe not found in '$GAME_DIR'."
    echo "Extract your NFS Most Wanted (2005) v1.3 game files to '$GAME_DIR' first."
    exit 1
fi

# 1. Check 32-bit Vulkan drivers on Debian/Ubuntu
if command -v dpkg >/dev/null 2>&1; then
    if ! dpkg -l mesa-vulkan-drivers:i386 >/dev/null 2>&1; then
        echo "==> Installing 32-bit Vulkan Mesa drivers (requires sudo)..."
        sudo dpkg --add-architecture i386
        sudo apt-get update
        sudo apt-get install -y wine winetricks lutris gamemode mesa-vulkan-drivers mesa-vulkan-drivers:i386
    fi
fi

mkdir -p "$GAME_DIR/scripts"
TMP_DL="$(mktemp -d)"
trap 'rm -rf "$TMP_DL"' EXIT

# 2. Download & install NFSMostWanted.FusionFix (replaces legacy WidescreenFix)
echo "==> Downloading NFSMostWanted.FusionFix..."
rm -f "$GAME_DIR/scripts/NFSMostWanted.WidescreenFix."*
curl -fSL -o "$TMP_DL/ff.zip" \
    "https://nightly.link/ThirteenAG/WidescreenFixesPack/workflows/main/master/NFSMostWanted.FusionFix.zip"
unzip -qo "$TMP_DL/ff.zip" -d "$TMP_DL/ff"
cp -f "$TMP_DL/ff/dinput8.dll" "$GAME_DIR/dinput8.dll"
cp -f "$TMP_DL/ff/Xidi.32.dll" "$GAME_DIR/Xidi.32.dll"
cp -f "$TMP_DL/ff/Xidi.ini" "$GAME_DIR/Xidi.ini"
cp -f "$TMP_DL/ff/scripts/NFSMostWanted.FusionFix.asi" "$GAME_DIR/scripts/"

# 3. Download & install NFSMW Extra Options (v10.0.1.1337) & NFSMW Unlimiter (v4.0.1.1337)
echo "==> Downloading NFSMW Extra Options..."
curl -fSL -o "$TMP_DL/exopts.zip" \
    "https://github.com/ExOptsTeam/NFSMWExOpts/releases/download/v10.0.1.1337/NFSMW.ExOpts.v10.0.1.1337.zip"
unzip -qo "$TMP_DL/exopts.zip" -d "$TMP_DL/exopts"
cp -f "$TMP_DL/exopts/scripts/NFSMWExtraOptions.asi" "$GAME_DIR/scripts/"

echo "==> Downloading NFSMW Unlimiter (Expanded Memory Pools, Junkman Backroom, Fixes)..."
curl -fSL -o "$TMP_DL/unlimiter.zip" \
    "https://github.com/nlgxzef/NFSMWUnlimiter/releases/download/v4.0.1.1337/NFSMW.Unlimiter.v4.0.1.1337.zip"
unzip -qo "$TMP_DL/unlimiter.zip" "Binary/scripts/*" -d "$TMP_DL/ul"
cp -rf "$TMP_DL/ul/Binary/scripts/"* "$GAME_DIR/scripts/"

echo "==> Downloading Xbox 360 XenonEffects & FusionRainDroplets..."
curl -fSL -o "$TMP_DL/xenon.zip" \
    "https://github.com/xan1242/NFSMW_XenonEffects/releases/download/1.02/NFSMW_XenonEffects.zip"
unzip -qo "$TMP_DL/xenon.zip" -d "$TMP_DL/xenon"
cp -f "$TMP_DL/xenon/GLOBAL/XenonEffects.tpk" "$GAME_DIR/GLOBAL/"
cp -f "$TMP_DL/xenon/scripts/"* "$GAME_DIR/scripts/"

curl -fSL -o "$TMP_DL/rain.zip" \
    "https://github.com/ThirteenAG/FusionRainDroplets/releases/download/nfsmw/NFSMostWanted.FusionRainDroplets.zip"
unzip -qo "$TMP_DL/rain.zip" -d "$TMP_DL/rain"
cp -f "$TMP_DL/rain/NFSMostWanted.FusionRainDroplets.asi" "$GAME_DIR/scripts/"

# 4. Copy pre-tuned mod configs (FusionFix + ExtraOptions + Unlimiter)
echo "==> Installing pre-tuned FusionFix (Xbox 360 Gamma + Soft Shadows), ExtraOptions (Time-of-Day) & Unlimiter configs..."
cp -f "$REPO_DIR/configs/NFSMWExtraOptionsSettings.ini" "$GAME_DIR/scripts/"
cp -f "$REPO_DIR/configs/NFSMostWanted.FusionFix.cfg" "$GAME_DIR/scripts/"
cp -f "$REPO_DIR/configs/NFSMWUnlimiterSettings.ini" "$GAME_DIR/scripts/"

# 6. Skip story/tutorial cutscenes cleanly by removing .vp6 files from MOVIES/
if compgen -G "$GAME_DIR/MOVIES/*.vp6" >/dev/null; then
    echo "==> Removing .vp6 cutscenes from MOVIES/ for instant crash-free intro skip..."
    rm -f "$GAME_DIR/MOVIES/"*.vp6
fi

# 7. Patch Wine registry to packed WxH resolution ((W << 16) | H | 0x80000000) + Ultra Graphics
WINEPREFIX="$GAME_DIR" wineserver -k 2>/dev/null || true
if [[ -f "$GAME_DIR/system.reg" && -f "$GAME_DIR/user.reg" ]]; then
    echo "==> Setting ${WIDTH}x${HEIGHT} Ultra graphics in Wine registry..."
    python3 - "$GAME_DIR" "$WIDTH" "$HEIGHT" << 'PY'
import re, sys
from pathlib import Path

gdir = Path(sys.argv[1])
w, h = int(sys.argv[2]), int(sys.argv[3])
packed = (w << 16) | (h & 0xFFFF) | 0x80000000

vals = {
    "FirstTime": "dword:00000000",
    "g_RacingResolution": f"dword:{packed:08x}",
    "g_PerformanceLevel": "dword:00000005",
    "g_WorldLodLevel": "dword:00000003",
    "g_CarLodLevel": "dword:00000001",
    "g_CarEnvironmentMapEnable": "dword:00000002",
    "g_CarEnvironmentMapUpdateData": "dword:00000001",
    "g_RoadReflectionEnable": "dword:00000002",
    "g_ShadowDetail": "dword:00000002",
    "g_TextureFiltering": "dword:00000002",
    "g_OverBrightEnable": "dword:00000001",
    "g_VisualTreatment": "dword:00000001",
    "g_ParticleSystemEnable": "dword:00000001",
    "g_RainEnable": "dword:00000001",
    "g_MotionBlurEnable": "dword:00000001",
    "g_VSyncOn": "dword:00000001",
    "g_FSAALevel": "dword:00000000",
}

hdr = "[Software\\\\EA Games\\\\Need for Speed Most Wanted]"
for name in ("system.reg", "user.reg"):
    p = gdir / name
    txt = p.read_text(encoding="utf-8", errors="surrogateescape")
    idx = txt.find(hdr)
    if idx == -1:
        continue
    end = txt.find("\n[", idx + len(hdr))
    if end == -1:
        end = len(txt)
    block = txt[idx:end]
    for k, v in vals.items():
        pat = re.compile(rf'^"{re.escape(k)}"=.*$', re.M)
        block = pat.sub(f'"{k}"={v}', block) if pat.search(block) else block.rstrip("\n") + f'\n"{k}"={v}\n'
    p.write_text(txt[:idx] + block + txt[end:], encoding="utf-8", errors="surrogateescape")
PY
fi

# 8. Install GOATS 100% Completed Career Safehouse save profile alongside existing profiles
DOCS_SAVE_DIR="$GAME_DIR/drive_c/users/$USER/Documents/NFS Most Wanted/GOATS"
if [[ -f "$REPO_DIR/saves/GOATS/GOATS" ]]; then
    mkdir -p "$DOCS_SAVE_DIR"
    cp -f "$REPO_DIR/saves/GOATS/GOATS" "$DOCS_SAVE_DIR/GOATS"
    echo "==> Installed GOATS 100% Completed Career Safehouse save profile."
fi

# 9. Apply VLT GOATS physics to all playable cars + maxed handling + impact/wall stability + hard-bust + run-flat + Challenge Series BMW
echo "==> Applying VLT GOATS Physics (All Cars), Wall-Glide, Sharp-Corner Yaw, Hard-Bust & Run-Flat Patches..."
python3 "$REPO_DIR/mods/vlt_godmode.py" --game-dir "$GAME_DIR" --preset goats --cars all --runflat --hard-bust --challenge-bmw

mkdir -p "$HOME/.local/bin"
chmod +x "$REPO_DIR/mods/vlt_godmode.py" "$REPO_DIR/scripts/launch_nfsmw.sh" "$REPO_DIR/scripts/install_addon.sh"
ln -sf "$REPO_DIR/mods/vlt_godmode.py" "$HOME/.local/bin/goats-tuner"
ln -sf "$REPO_DIR/scripts/launch_nfsmw.sh" "$HOME/.local/bin/nfsmw-launch"
ln -sf "$REPO_DIR/scripts/install_addon.sh" "$HOME/.local/bin/nfsmw-install-addon"

# 10. Install icon & Desktop/App Menu shortcuts with auto save-backup + right-click Mode Switcher
if [[ -f "$REPO_DIR/assets/nfs-most-wanted.png" ]]; then
    mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps"
    cp -f "$REPO_DIR/assets/nfs-most-wanted.png" "$HOME/.local/share/icons/hicolor/256x256/apps/nfs-most-wanted.png"
fi

mkdir -p "$HOME/.local/share/applications" "$HOME/Desktop"
cat > "$HOME/.local/share/applications/nfs-most-wanted.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Need for Speed: Most Wanted
Comment=Need for Speed: Most Wanted (2005) — Auto Save Backup + Mode Switcher
Exec=$HOME/.local/bin/nfsmw-launch current
Path=$GAME_DIR
Icon=$HOME/.local/share/icons/hicolor/256x256/apps/nfs-most-wanted.png
Terminal=false
Categories=Game;
StartupNotify=true
StartupWMClass=speed.exe
Actions=Tiered;Goats;Balanced;Stock;

[Desktop Action Tiered]
Name=Play — Tiered Modern Career (Class-Scaled)
Exec=$HOME/.local/bin/nfsmw-launch tiered

[Desktop Action Goats]
Name=Play — GOATS Max (All Cars Maxed)
Exec=$HOME/.local/bin/nfsmw-launch goats

[Desktop Action Balanced]
Name=Play — Balanced Pro Arcade
Exec=$HOME/.local/bin/nfsmw-launch balanced

[Desktop Action Stock]
Name=Play — 100% Stock (Restore)
Exec=$HOME/.local/bin/nfsmw-launch stock
EOF
cp -f "$HOME/.local/share/applications/nfs-most-wanted.desktop" "$HOME/Desktop/nfs-most-wanted.desktop"
chmod +x "$HOME/.local/share/applications/nfs-most-wanted.desktop" "$HOME/Desktop/nfs-most-wanted.desktop"
gio set "$HOME/Desktop/nfs-most-wanted.desktop" metadata::trusted true 2>/dev/null || true
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo "==> Done! Launch Need for Speed: Most Wanted from your Desktop or App Menu."
