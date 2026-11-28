# Need for Speed: Most Wanted (2005) — Linux Setup & God-Mode Mod Suite

A reproducible, open-source Linux toolkit and VLT physics mod for **Need for Speed: Most Wanted (2005) v1.3**. Built and battle-tested on **Ubuntu 24.04 LTS** with **Wine + DXVK + GameMode** on Intel Iris Xe / AMD / NVIDIA GPUs.

No Windows VM or GUI tools (`NFS-VltEd`) required — everything runs natively on Linux via Bash and Python 3.

---

## Features Included

1. **One-Command Fresh Linux Setup (`setup_linux.sh`)**
   - Verifies 32-bit Vulkan drivers (`mesa-vulkan-drivers:i386`) for DXVK.
   - Automatically fetches & configures **FusionFix** (1080p+/Ultrawide, SMAA, CAS sharpening, 2048px shadows, Xbox 360 gamma, XInput/DualSense controller support via `Xidi`), **Extra Options (`v10.0.1.1337`)**, and **NFS HD Reflections**.
   - Pre-configures Wine's registry to native **1920×1080 Ultra** graphics on first boot.
   - Creates proper GNOME/Ubuntu Desktop & Dock `.desktop` launchers (`StartupWMClass=speed.exe`).
2. **Native Python VLT Physics & Stance Modder (`mods/vlt_godmode.py`)**
   - Decodes EA's `VPAK` / `VLT` binary database (`GLOBAL/attributes.bin`) directly using Bob Jenkins `lookup2` hashing (`0xABCDEF00`) and `PtrN` pointer tables.
   - Tunes the **BMW M3 GTR (Race & Street)** and **Ford Mustang GT** into **26,214 HP AWD God-Cars** (`5,500 kg` cop-launching mass, `44 tons` in Speedbreaker, Lotus Elise yaw agility, SLR steering, Murciélago/Ford GT aero & grip, and slammed widebody `ecar` stance) while keeping Razor's AI node weak with rubberbanding disabled (`NoCatchUp = 1`).
   - Supports `--preset mild | extreme | godmode | restore`, custom `--cars`, and `--inspect` live rankings.
3. **100% Kevlar Run-Flat Spike-Strip Immunity (`--runflat`)**
   - Surgical 1-byte patch at `0x006A9EC8` (`je` → `jmp`) in `speed.exe` v1.3 so police spike strips never strip your throttle, braking, or tire grip.
4. **Unlocked World, Chaos Pursuits & `BOSS100` Save Profile**
   - All cars, hidden/cut tracks, Debug Car Customize, and the locked **Old Bridge** highway jump unlocked out of the box.
   - Natural Heat `x1`–`x7` progression unlocked from day one + Hollywood In-Race Pursuits (`PursuitActionMode = 1`), Police Free-Roam Radar, and `LShift`/`LCtrl + 1..5` Map Teleport Bookmarks.
   - Includes a checksum-verified **`BOSS100`** save profile (`$99,999,999` + 25 maxed-out Blacklist Pink-Slip & Bonus cars in the garage).

---

## Quick Start (Fresh Install on Linux)

1. Extract your **NFS Most Wanted (2005) v1.3** PC game folder to `~/Games/NFS Most Wanted` (must contain `speed.exe`).
2. Run the automated setup script:
   ```bash
   chmod +x setup_linux.sh
   ./setup_linux.sh "$HOME/Games/NFS Most Wanted" 1920x1080
   ```
3. Launch **Need for Speed: Most Wanted** from your Desktop or App Menu!

---

## Using the VLT Modder CLI (`mods/vlt_godmode.py`)

```bash
# Inspect live Horsepower, HP/ton, Grip, Steering & Drag rankings across top cars
python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --inspect

# Apply God-Mode + Run-Flat tires to additional cars (e.g. Carrera GT & Gallardo too!)
python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" \
  --preset godmode --cars bmwm3gtre46,bmwm3gtr,mustanggt,carreragt,gallardo --runflat

# Dial back to a tamer "mild" tune or restore 100% factory stock physics
python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --preset mild
python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --preset restore
```

---

## Why Every Fix Exists (Linux Engineering Notes)

| Symptom we hit on Linux | Root Cause | Exact Fix in this Repo |
| :--- | :--- | :--- |
| **Mods (`.asi`) ignored on launch** | Wine loads its built-in `dinput8.dll` by default, ignoring Ultimate ASI Loader (`dinput8.dll`) in the game root. | Set `WINEDLLOVERRIDES="dinput8=n,b;d3d9=n;d3dx9_43=n"` in Lutris / `.desktop` launcher. |
| **Crash at `0x0057DBB3` or stuck on `EA \| HD` splash** | Legacy Sept 2026 `NFSMostWanted.WidescreenFix.asi` double-advanced the boot sequence on installs without boot `.vp6` movies, calling `NextScreen(NULL)` (`0x0057DBB0`). | Replaced legacy WidescreenFix with **FusionFix** (`NFSMostWanted.FusionFix.asi`) and removed `scripts/` backup subfolders (ASI Loader scans `scripts/` recursively!). |
| **Blurry `320×200` / `640×480` startup graphics** | Wine's `user.reg` had `FirstTime=1` + packed `g_RacingResolution=0x814000c8` (`320×200`) and all detail keys at `0`. | Packed `1920×1080` as `(1920 << 16) \| 1080 \| 0x80000000` = **`0x87800438`** with `FirstTime=0` and max detail in `system.reg` & `user.reg`. |
| **Grey gear `speed.exe` icon in Ubuntu Dock** | GNOME/Wayland couldn't associate Wine's `WM_CLASS="speed.exe"` window with the `.desktop` shortcut. | Added `StartupWMClass=speed.exe` + 256×256 rounded PNG icon. |
| **Heat stuck at `x1` in early Career** | Vanilla Career caps max Heat by Blacklist rank (#15 = `x1`/`x2`). | Enabled `HeatLevelOverride = 1` (`Min = 1`, `Max = 7`) in `NFSMWExtraOptionsSettings.ini`. |
| **Losing control on police spike strips** | Wheel loop in `speed.exe` at `0x006A9EC8` zeroes throttle (`+0xCC`), adds full rim drag (`+0xC8 = 1.0`), and cuts grip by 90% when punctured. | Patched `0x006A9EC8` (`0x74` `je` → `0xEB` `jmp`) with automatic `.bak` backup. |

---

## In-Game Hotkeys Cheat Sheet

| Key | Action |
| :---: | :--- |
| `F5` | Toggle **Unlock All Things** on/off |
| `F7` then `PageUp` | Force-enable Heat override & cycle Heat levels (`x1`–`x7`) |
| `Scroll Lock` | Toggle cops on/off |
| `Left Shift + 1..5` | Save current map position to slot `1..5` |
| `Left Ctrl + 1..5` | Teleport instantly to saved map slot `1..5` |
| `O` / `H` | Toggle Cop Lights (`O`) / Headlights (`H`) |
| `M` / `T` | Open World Map anywhere (`M`) / Skip music track (`T`) |

---

## License

Code, scripts, and documentation in this repository are released under the **MIT License**. Third-party `.asi` mods fetched by `setup_linux.sh` (FusionFix, Extra Options, HD Reflections) belong to their respective open-source authors (ThirteenAG, ExOptsTeam, Aero_). No proprietary EA game binaries are included in this repository.
