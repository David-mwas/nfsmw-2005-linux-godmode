# Project Roadmap — NFSMW (2005) Linux God-Mode Mod

Our roadmap for evolving this Linux setup & VLT modding toolkit into a full standalone community mod for Linux and Steam Deck players.

```mermaid
flowchart LR
    P1["Phase 1: Core Linux & God-Mode VLT (Done)"] --> P2["Phase 2: Interactive Linux Mod CLI/TUI"]
    P2 --> P3["Phase 3: Custom Pursuit Heat 8-10 Overhaul"]
    P3 --> P4["Phase 4: One-Click Lutris & Steam Deck Release"]
```

---

## Phase 1 — Reproducible Linux Base & God-Mode VLT Engine (Completed)
- [x] Fix Wine/DXVK `dinput8`, `d3d9`, and `d3dx9_43` overrides + `1920x1080` packed registry setup (`0x87800438`).
- [x] Integrate **FusionFix**, **Extra Options**, and **HD Reflections** without startup crashes (`0x0057DBB3` resolved).
- [x] Reverse-engineer `GLOBAL/attributes.bin` (`VPAK` + `NtaD` + `PtrN` + Jenkins `0xABCDEF00` hash) in pure Python (`mods/vlt_godmode.py`) — zero Windows VltEd dependency.
- [x] Fuse #1 supercar traits into the **BMW M3 GTR** and **Ford Mustang GT** (`26,214 HP`, `5,500 kg` mass, `4.85` grip, slammed widebody `ecar` stance) + `0x006A9EC8` run-flat spike-strip immunity.
- [x] Bundle checksum-validated `BOSS100` 100% Boss Garage save profile and Ubuntu Dock integration (`StartupWMClass=speed.exe`).

---

## Phase 2 — Interactive Per-Car Customizer & Mod Profiles (Next Up)
- [ ] **Interactive TUI (`nfsmw-tuner`)**: Terminal menu on Linux to pick *any* of the 32+ cars in the game, preview HP/grip/stance curves, and apply custom builds (Drift Spec, Juggernaut Cop-Hunter, Realistic GT3, or 26,000 HP God-Mode).
- [ ] **Frontend Stat Bars Sync (`FE_ATTRIB.bin`)**: Patch `GLOBAL/FE_ATTRIB.bin` alongside `attributes.bin` so the Car Select UI bars visually reflect modded Top Speed, Acceleration, and Handling.
- [ ] **Per-Car Sound Swaps**: Swap `pvehicle` engine/induction audio hashes (e.g., giving any car the iconic straight-cut gear whine of the M3 GTR or Carrera GT V10 scream).

---

## Phase 3 — Custom Pursuit Escalation & World Overhaul
- [ ] **True Heat Levels 8–10 VLT Tables**: Populate `pursuitlevels` & `aicop` in `attributes.bin` with custom aggressive Undercover Corvette + Cross + Heavy Rhino formations, faster backup timers, and massive bounty multipliers.
- [ ] **Playable Cop Mode Tweaks**: Tune `copsportghost` (Cross Corvette) and `copsuv` (Heavy Rhino) with custom siren/ram physics.
- [ ] **Custom Lossless Soundtrack Streamer**: Optional script to convert/inject custom `.flac`/`.mp3` tracks into `SOUND/PFDATA`.

---

## Phase 4 — Community Packaging (Lutris & Steam Deck)
- [ ] **Steam Deck / SteamOS Mode**: Auto-detect `1280x800` (`0x85000320`) and Proton/UMU prefixes, and add a non-Steam shortcut automatically.
- [ ] **Publish Lutris Installer YAML & GitHub Releases**: Share pre-packaged mod profiles so any Linux player can go from raw v1.3 game files to 1080p God-Mode in under 60 seconds.
