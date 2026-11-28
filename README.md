<div align="center">
  <img src="assets/nfs-most-wanted.png" alt="NFS Most Wanted Icon" width="110" />

  # Need for Speed: Most Wanted (2005) — Linux `GOATS` Suite
  **Native 1080p60 Widescreen • Maxed `GOATS` Physics & Handling Tuner • Easy-Flip Police • 100% Unlocked Safehouse**

  Built and battle-tested on **Ubuntu 24.04 LTS** (`Wine + DXVK + GameMode`) for Intel Iris Xe, AMD, and NVIDIA GPUs — **zero Windows tools or VMs required**.
</div>

---

## Visual Showcase (Running on Ubuntu Linux + DXVK)

| Native 1920×1080 Widescreen Main Menu | `GOATS` Safehouse Garage (Maxed BMW M3 GTR) |
| :---: | :---: |
| ![1080p Widescreen Main Menu](assets/screenshots/main-menu-1080p.jpg) | ![GOATS Safehouse Garage](assets/screenshots/safehouse-goats-m3gtr.jpg) |
| **Heat `x5` Helicopter & 13-Cop Pursuit** | **In-Game Performance & `goats-tuner` Control** |
| ![Heat 5 Helicopter Pursuit](assets/screenshots/pursuit-heat5-chopper.jpg) | ![Rockport Pursuit Action](assets/screenshots/pursuit-hickley-field.jpg) |

<details>
<summary><b>Before vs. After: Stock Wine Registry (320×200 Stretched) vs. Automated 1080p Setup</b></summary>
<br />

| Before (`FirstTime=1`, `320×200` stretched, crashing `.asi`) | After (`setup_linux.sh` — `0x87800438` native `1920×1080` + FusionFix) |
| :---: | :---: |
| ![Before 320x200](assets/screenshots/before-320x200-blurry.jpg) | ![After 1080p](assets/screenshots/main-menu-1080p.jpg) |

</details>

---

## What's Inside

1. **One-Command Fresh Linux Installer (`setup_linux.sh`)**
   - Verifies 32-bit Vulkan drivers (`mesa-vulkan-drivers:i386`) for locked 60 FPS DXVK rendering.
   - Downloads & configures **FusionFix** (native 1080p/Ultrawide, SMAA, 2048px shadows, XInput/DualSense controller support via `Xidi`) and **Extra Options (`v10.0.1.1337`)**.
   - Pre-packs Wine's registry (`g_RacingResolution = 0x87800438`) to boot directly in crisp **1920×1080 Ultra** with zero intro/cutscene crashes.
   - Installs a proper rounded 256×256 GNOME/Ubuntu Dock & Desktop `.desktop` launcher (`StartupWMClass=speed.exe`) and symlinks `goats-tuner` into `~/.local/bin`.

2. **Native Python VLT Physics, Maxed Handling & Stance Modder (`mods/vlt_godmode.py` / `goats-tuner`)**
   - Edits EA Black Box's `VPAK` / `VLT` binary database (`GLOBAL/attributes.bin`) directly on Linux using Bob Jenkins `lookup2` hashing (`0xABCDEF00`) and `PtrN` pointer tables.
   - **All BMW M3 GTR Variants & Mustang GT (`GOATS` Tune)**: Tunes `bmwm3gtre46` (Race), `0x39DAE0F8` (Career M3 GTR), `bmwm3gtr` (Street), and `mustanggt` with **~1,575 HP/ton twin-turbo AWD rocket acceleration**, progressive non-whiplash gearing, **100% maxed Handling** (both F1-grade rear-biased `tires` + `chassis` downforce AND 100% full Safehouse `HandlingRating` UI bar), jet-boosted Nitrous across all tiers, and slammed widebody `ecar` stance.
   - **Easy-Flip Police Physics**: Drops all 10 police `pvehicle` chassis (`copmidsize`, `copgto`, `copsport`, `copsuv`, Rhinos, Undercover) to `620 kg` with raised roll centers and low roll/pitch inertia so your `3,600 kg` BMW sends surrounding cops Cartwheeling Effortlessly (`28.8 tons` in Speedbreaker!).
   - **No AI Catch-Up / Speed Cap**: Disables rubberbanding (`NoCatchUp = 1`) and caps AI opponent `aivehicle` top speed so no racer ever outruns your tweaked BMWs.

3. **All 70 Challenge Series Events in Your BMW M3 GTR (`--challenge-bmw`)**
   - Re-points `CS_CAR_*` `PtrN` string references in `GLOBAL/gameplay.bin` to `e3_demo_bmw` so every Challenge Series event (#1–#70) puts you behind the wheel of your God-Mode BMW M3 GTR instead of forced slow loaner cars.

4. **100% Kevlar Run-Flat Spike-Strip Immunity (`--runflat`)**
   - Surgical 1-byte patch at `0x006A9EC8` (`0x74` `je` → `0xEB` `jmp`) in `speed.exe` v1.3 so police spike strips never blow your tires.

5. **Checksum-Verified `GOATS` 100% Safehouse Save Profile**
   - Pre-installed `GOATS` save (`saves/GOATS/GOATS`) with `$99,999,999` cash, completed Blacklist Career, and a stacked Safehouse garage ready for Free Roam, Pursuits, and Career races alongside your personal profile.

---

## Quick Start (Fresh Install on Linux)

1. Extract your **NFS Most Wanted (2005) v1.3** PC game folder to `~/Games/NFS Most Wanted` (must contain `speed.exe`).
2. Run the automated setup script:
   ```bash
   chmod +x setup_linux.sh
   ./setup_linux.sh "$HOME/Games/NFS Most Wanted" 1920x1080
   ```
3. Launch **Need for Speed: Most Wanted** from your Desktop or Ubuntu App Menu and choose the **`GOATS`** profile (or start your own Career)!

---

## Customizing Speed, Accel, Nitro & Handling (`goats-tuner`)

Because the BMW M3 GTR is a Race/Bonus car that hides standard Career shop upgrade menus, this repo includes **`goats-tuner`** (`mods/vlt_godmode.py`) so you can dial every stat from `1` to `12` anytime:

```bash
# Launch the interactive slider menu (Top Speed, Accel, Nitro, Tire Grip, Steering, AI Speed Cap)
goats-tuner

# Apply the maxed-out GOATS preset + Run-Flat tires + All-BMW Challenge Series in one command
python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" \
  --preset goats --runflat --challenge-bmw

# Custom slider tune from CLI (e.g. 12/10 Speed & Grip, 8/10 Steering, 175 km/h AI cap)
goats-tuner --speed 12 --accel 11 --nitro 12 --grip 11 --steer 8 --ai-cap 175

# Inspect live Horsepower, HP/ton, Effective Grip, UI Handling % & Drag rankings
goats-tuner --inspect

# Restore 100% factory stock EA files from automatic .bak backups
goats-tuner --preset restore
```

---

## Why Every Fix Exists (Linux & Reverse-Engineering Notes)

| Symptom Hit on Linux / In-Game | Root Cause | Exact Fix in This Repo |
| :--- | :--- | :--- |
| **Mods (`.asi`) ignored on launch** | Wine loads its built-in `dinput8.dll` by default, skipping Ultimate ASI Loader in the game root. | `WINEDLLOVERRIDES="dinput8=n,b;d3d9=n;d3dx9_43=n"` in Lutris & `.desktop` launcher. |
| **Crash at `0x0057DBB3` on boot or `SkipMovies = 1`** | Legacy WidescreenFix / `SkipMovies` calls `NextScreen(NULL)` (`0x0057DBB0`) when `.vp6` boot movies are absent. | Replaced legacy WidescreenFix with **FusionFix**, kept `SkipMovies = 0`, and emptied `MOVIES/*.vp6` for 0s crash-free intro skips. |
| **Blurry `320×200` startup graphics** | Wine's `user.reg` defaults to `FirstTime = 1` + `g_RacingResolution = 0x814000c8` (`320×200`). | Packed `(1920 << 16) \| 1080 \| 0x80000000` = **`0x87800438`** with `FirstTime = 0` and max detail in `system.reg` & `user.reg`. |
| **FPS drops on integrated Intel Iris Xe** | Multi-pass real-time cubemap reflection shaders (`HDReflections`) + 4096px shadows saturate integrated GPU bandwidth. | Tuned to native 1080p SMAA + 2048px shadows (`FusionFix`) for a rock-solid locked **60 FPS**. |
| **Safehouse `HANDLING` bar stuck at 75% on BMW M3 GTR** | `speed.exe` (`0x678CE0` / `0x677F80`) interpolates `pvehicle.HandlingRating` (`0xAACBE2E7`, `[75.0, 100.0]`) by shop part level, which is always `0` on non-upgradeable Bonus cars; Career also uses child node `0x39DAE0F8`. | Patched `HandlingRating` to `[100.0, 100.0]` AND boosted `tires.GRIP_SCALE`, rear-biased `STATIC_GRIP` / `DYNAMIC_GRIP`, `SECTION_WIDTH`, and `AERO_COEFFICIENT` across **all** BMW nodes (`0x4E085FB3`, `0x39DAE0F8`, `0xCD88083F`, `0x7FB883AF`, `0xF9DC5F64`). |
| **Losing control on police spike strips** | Wheel loop at `0x006A9EC8` zeroes throttle and cuts grip by 90% when punctured. | 1-byte jump patch at `0x006A9EC8` (`0x74` → `0xEB`) with `.bak` backup. |

---

## In-Game Hotkeys Cheat Sheet

| Key | Action |
| :---: | :--- |
| `F5` | Toggle **Unlock All Things** on/off |
| `F7` then `PageUp` | Force-enable Heat override & cycle Heat levels (`x1`–`x7`) |
| `Scroll Lock` | Toggle police spawning on/off |
| `Left Shift + 1..5` | Bookmark current map spot to slot `1..5` |
| `Left Ctrl + 1..5` | Instant teleport to saved map slot `1..5` |
| `O` / `H` | Toggle Cop Lights (`O`) / Headlights (`H`) |
| `M` / `T` | Open World Map anywhere (`M`) / Skip soundtrack song (`T`) |

---

## License

Code, scripts, and documentation in this repository are released under the **MIT License**. Third-party `.asi` mods fetched by `setup_linux.sh` (FusionFix, Extra Options) belong to their respective open-source authors (ThirteenAG, ExOptsTeam). No proprietary EA game binaries (`speed.exe`, `attributes.bin`, `gameplay.bin`, `.bun`) are stored in this repository.
