#!/usr/bin/env python3
"""
NFSMW (2005) VLT Physics, Stance & Run-Flat Modder (Zero Windows GUI Required)

Directly parses EA's VPAK / VLT binary format (Bob Jenkins lookup2 seed 0xABCDEF00,
NtaD collections, and PtrN fixups) in GLOBAL/attributes.bin to inspect car physics
or apply balanced/extreme/god-tier vehicle & stance tunes in-place on Linux.

Usage examples:
  python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --inspect
  python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --preset godmode --runflat
  python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --preset godmode --cars bmwm3gtre46,bmwm3gtr,mustanggt,carreragt
  python3 mods/vlt_godmode.py --game-dir "$HOME/Games/NFS Most Wanted" --preset restore
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import struct
from pathlib import Path


def vlt_hash(text: str) -> int:
    """EA Black Box VLT 32-bit Bob Jenkins lookup2 hash (seed 0xABCDEF00)."""
    b_s = text.encode("ascii")

    def mix(a: int, b: int, c: int) -> tuple[int, int, int]:
        a = (a - b - c) & 0xFFFFFFFF; a ^= (c >> 13)
        b = (b - c - a) & 0xFFFFFFFF; b ^= ((a << 8) & 0xFFFFFFFF)
        c = (c - a - b) & 0xFFFFFFFF; c ^= (b >> 13)
        a = (a - b - c) & 0xFFFFFFFF; a ^= (c >> 12)
        b = (b - c - a) & 0xFFFFFFFF; b ^= ((a << 16) & 0xFFFFFFFF)
        c = (c - a - b) & 0xFFFFFFFF; c ^= (b >> 5)
        a = (a - b - c) & 0xFFFFFFFF; a ^= (c >> 3)
        b = (b - c - a) & 0xFFFFFFFF; b ^= ((a << 10) & 0xFFFFFFFF)
        c = (c - a - b) & 0xFFFFFFFF; c ^= (b >> 15)
        return a, b, c

    length = len(b_s)
    a = b = 0x9E3779B9
    c = 0xABCDEF00
    i = 0
    while i + 12 <= length:
        a = (a + struct.unpack_from("<I", b_s, i)[0]) & 0xFFFFFFFF
        b = (b + struct.unpack_from("<I", b_s, i + 4)[0]) & 0xFFFFFFFF
        c = (c + struct.unpack_from("<I", b_s, i + 8)[0]) & 0xFFFFFFFF
        a, b, c = mix(a, b, c)
        i += 12
    c = (c + length) & 0xFFFFFFFF
    rem = b_s[i:]
    for shift_idx in range(len(rem), 0, -1):
        val = rem[shift_idx - 1]
        if shift_idx >= 9:
            c = (c + (val << ((shift_idx - 8) * 8))) & 0xFFFFFFFF
        elif shift_idx >= 5:
            b = (b + (val << ((shift_idx - 5) * 8))) & 0xFFFFFFFF
        else:
            a = (a + (val << ((shift_idx - 1) * 8))) & 0xFFFFFFFF
    _, _, c = mix(a, b, c)
    return c


PRESETS = {
    "mild": {
        "mass": 2900.0,
        "torque_curve": [1250.0, 1850.0, 2500.0, 3150.0, 3450.0, 3350.0, 3050.0, 2800.0, 2600.0],
        "max_rpm": 10200.0,
        "red_line": 9200.0,
        "low_boost": 0.45,
        "high_boost": 0.55,
        "psi": 24.0,
        "spool": 0.02,
        "torque_split": 0.35,
        "shift_speed": 0.05,
        "final_gear": 2.75,
        "static_grip": (3.15, 3.25),
        "dynamic_grip": (2.85, 2.95),
        "steering": 1.08,
        "aero": 0.48,
        "drag": 0.21,
        "yaw_tensor": 0.82,
        "nos_boost": 2.0,
        "nos_cap": 10.0,
    },
    "extreme": {
        "mass": 5200.0,
        "torque_curve": [2180.0, 3210.0, 4350.0, 5480.0, 5980.0, 5790.0, 5260.0, 4800.0, 4480.0],
        "max_rpm": 11800.0,
        "red_line": 10800.0,
        "low_boost": 0.65,
        "high_boost": 0.75,
        "psi": 36.0,
        "spool": 0.01,
        "torque_split": 0.42,
        "shift_speed": 0.03,
        "final_gear": 2.10,
        "static_grip": (4.40, 4.60),
        "dynamic_grip": (3.95, 4.15),
        "steering": 1.24,
        "aero": 0.82,
        "drag": 0.11,
        "yaw_tensor": 0.74,
        "nos_boost": 2.6,
        "nos_cap": 14.0,
    },
    "godmode": {
        "mass": 3400.0,
        "torque_curve": [680.0, 1050.0, 1480.0, 1850.0, 2100.0, 2050.0, 1900.0, 1760.0, 1640.0],
        "max_rpm": 9800.0,
        "red_line": 8900.0,
        "low_boost": 0.35,
        "high_boost": 0.45,
        "psi": 24.0,
        "spool": 0.03,
        "torque_split": 0.40,
        "shift_speed": 0.06,
        "final_gear": 2.55,
        "static_grip": (3.15, 3.35),
        "dynamic_grip": (2.90, 3.15),
        "steering": 1.02,
        "aero": 0.52,
        "drag": 0.16,
        "yaw_tensor": 1.05,
        "nos_boost": 1.90,
        "nos_cap": 14.0,
        "easy_flip_cops": True,
    },
}


def build_ptr_map(data: bytes | bytearray) -> dict[int, int]:
    ptr_to_bin: dict[int, int] = {}
    for off in range(0x89068, 0x89060 + 0x1F5B0 - 8, 4):
        a, b, c = struct.unpack_from("<3I", data, off)
        if b == 0x10003 and a < 0x52A10 and c < 0x55B7F:
            ptr_to_bin[a] = 0x80 + c
    return ptr_to_bin


def apply_runflat_patch(exe_path: Path, restore: bool = False) -> None:
    """Patch/restore 0x006A9EC8 (je -> jmp) in v1.3 speed.exe for 100% spike-strip run-flat tires."""
    bak_path = exe_path.with_name("speed.exe.pre_runflat.bak")
    if restore:
        if bak_path.exists():
            shutil.copy2(bak_path, exe_path)
            print(f"[runflat] Restored {exe_path} from {bak_path.name}")
        return

    raw = bytearray(exe_path.read_bytes())
    foff = 0x006A9EC8 - 0x00400000
    if raw[foff - 4 : foff] != bytes([0xD3, 0xE0, 0x85, 0xC5]):
        raise RuntimeError("speed.exe does not match expected v1.3 signature at 0x006A9EC8.")
    if raw[foff] == 0x74 and not bak_path.exists():
        shutil.copy2(exe_path, bak_path)
    raw[foff] = 0xEB
    exe_path.write_bytes(raw)
    print("[runflat] Patched 0x006A9EC8 (0x74 -> 0xEB): 100% spike-strip run-flat immunity active.")


def apply_challenge_series_bmw(gp_path: Path, restore: bool = False) -> None:
    """Override all 69 Challenge Series events in GLOBAL/gameplay.bin to spawn e3_demo_bmw (BMW M3 GTR)."""
    bak_path = gp_path.with_name("gameplay.bin.bak")
    if restore:
        if bak_path.exists():
            shutil.copy2(bak_path, gp_path)
            print(f"[challenge] Restored stock {gp_path} from {bak_path.name}")
        return

    if not bak_path.exists():
        shutil.copy2(gp_path, bak_path)

    gp = bytearray(bak_path.read_bytes())

    def get_ptrn_bounds(vlt_off: int, vlt_sz: int) -> tuple[int, int]:
        pos = vlt_off
        while pos + 8 <= vlt_off + vlt_sz:
            tag = gp[pos : pos + 4]
            csz = struct.unpack_from("<I", gp, pos + 4)[0]
            if tag == b"NrtP":
                return pos, csz
            pos += csz
        raise RuntimeError("PtrN chunk not found in gameplay.bin")

    # Entry 268: Challenge Series Pursuit events
    _, _, vlt_sz_268, bin_off_268, vlt_off_268 = struct.unpack_from("<5I", gp, 0x10 + 268 * 20)
    erts_sz_268 = struct.unpack_from("<I", gp, bin_off_268 + 4)[0]
    target_rel_268 = erts_sz_268 - 12
    gp[bin_off_268 + target_rel_268 : bin_off_268 + erts_sz_268] = b"e3_demo_bmw\x00"
    cs_rels_268 = {m.start() for m in re.finditer(rb"CS_CAR_[A-Za-z0-9_]+\x00", gp[bin_off_268 : bin_off_268 + erts_sz_268])}
    ptr_off_268, ptr_sz_268 = get_ptrn_bounds(vlt_off_268, vlt_sz_268)
    for poff in range(ptr_off_268 + 8, ptr_off_268 + ptr_sz_268 - 8, 4):
        _, b, c = struct.unpack_from("<3I", gp, poff)
        if b == 0x10003 and c in cs_rels_268:
            struct.pack_into("<I", gp, poff + 8, target_rel_268)

    # Entry 269: Challenge Series Tollbooth + Burger King events
    _, _, vlt_sz_269, bin_off_269, vlt_off_269 = struct.unpack_from("<5I", gp, 0x10 + 269 * 20)
    erts_sz_269 = struct.unpack_from("<I", gp, bin_off_269 + 4)[0]
    m_bmw = re.search(rb"e3_demo_bmw\x00", gp[bin_off_269 : bin_off_269 + erts_sz_269])
    assert m_bmw is not None
    target_rel_269 = m_bmw.start()
    cs_rels_269 = {m.start() for m in re.finditer(rb"CS_CAR_[A-Za-z0-9_]+\x00", gp[bin_off_269 : bin_off_269 + erts_sz_269])}
    ptr_off_269, ptr_sz_269 = get_ptrn_bounds(vlt_off_269, vlt_sz_269)
    for poff in range(ptr_off_269 + 8, ptr_off_269 + ptr_sz_269 - 8, 4):
        _, b, c = struct.unpack_from("<3I", gp, poff)
        if b == 0x10003 and c in cs_rels_269:
            struct.pack_into("<I", gp, poff + 8, target_rel_269)

    gp_path.write_bytes(bytes(gp))
    print("[challenge] Patched all 70 Challenge Series events in gameplay.bin to spawn BMW M3 GTR (e3_demo_bmw).")


def inspect_top_cars(attr_path: Path) -> None:
    data = attr_path.read_bytes()
    ptr_to_bin = build_ptr_map(data)
    car_list = [
        "bmwm3gtre46", "bmwm3gtr", "mustanggt", "carreragt", "911turbo",
        "slr", "fordgt", "elise", "lancerevo8", "gallardo", "murcielago", "corvettec6r",
    ]
    hash_to_car = {vlt_hash(c): c for c in car_list}
    classes = {
        0xAFA210F0: "chassis",
        0xC92A0142: "induction",
        0xF1F5FBC7: "engine",
        0x07A7A3E5: "transmission",
        0xBD38D1CA: "tires",
        0x4A97EC8F: "pvehicle",
    }
    db = {c: {} for c in classes.values()}
    parent_map = {c: {} for c in classes.values()}
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                db[classes[cls]][nid] = boff
                parent_map[classes[cls]][nid] = parent

    def get_f(off: int) -> float:
        return struct.unpack_from("<f", data, off)[0]

    def root_of(cname: str, nid: int) -> int | None:
        cur = nid
        for _ in range(6):
            if cur in hash_to_car:
                return cur
            cur = parent_map[cname].get(cur, 0)
        return None

    best_hp: dict[int, float] = {}
    best_bst: dict[int, float] = {}
    best_grip: dict[int, tuple[float, float]] = {}

    for nid, boff in db["engine"].items():
        r = root_of("engine", nid)
        if not r:
            continue
        idle, max_rpm = get_f(boff + 0x5C) or 800.0, get_f(boff + 0x54)
        hp = max(get_f(boff + 0x08 + i * 4) * (idle + (max_rpm - idle) * i / 8.0) / 5252.0 for i in range(9))
        best_hp[r] = max(best_hp.get(r, 0.0), hp)

    for nid, boff in db["induction"].items():
        r = root_of("induction", nid)
        if r:
            best_bst[r] = max(best_bst.get(r, 0.0), get_f(boff + 0x00), get_f(boff + 0x18))

    for nid, boff in db["tires"].items():
        r = root_of("tires", nid)
        if r:
            gr = (get_f(boff + 0x38) + get_f(boff + 0x3C)) / 2.0
            if gr > best_grip.get(r, (0.0, 0.0))[0]:
                best_grip[r] = (gr, get_f(boff + 0x48))

    print(f"{'Car':<16} {'Mass(kg)':>8} {'EffHP':>8} {'HP/ton':>8} {'Grip':>6} {'Steer':>6} {'Aero':>6} {'Drag':>6}")
    print("-" * 68)
    for cname in car_list:
        h = vlt_hash(cname)
        if h not in db["pvehicle"]:
            continue
        mass = get_f(db["pvehicle"][h] + 0x38)
        eff_hp = best_hp.get(h, 0.0) * (1.0 + max(0.0, best_bst.get(h, 0.0)))
        gr, st = best_grip.get(h, (0.0, 0.0))
        aero = get_f(db["chassis"][h] + 0x68)
        drag = get_f(db["chassis"][h] + 0x70)
        print(f"{cname:<16} {mass:8.0f} {eff_hp:8.0f} {eff_hp * 1000 / mass:8.0f} {gr:6.2f} {st:6.2f} {aero:6.2f} {drag:6.2f}")


def tune_attributes(attr_path: Path, preset_name: str, car_names: list[str]) -> None:
    bak_path = attr_path.with_name("attributes.bin.bak")
    if preset_name == "restore":
        if not bak_path.exists():
            raise FileNotFoundError(f"Backup not found: {bak_path}")
        shutil.copy2(bak_path, attr_path)
        print(f"[vlt] Restored stock {attr_path} from {bak_path.name}")
        return

    if not bak_path.exists():
        shutil.copy2(attr_path, bak_path)
        print(f"[vlt] Saved clean backup to {bak_path}")

    cfg = PRESETS[preset_name]
    data = bytearray(bak_path.read_bytes())
    orig_len = len(data)
    ptr_to_bin = build_ptr_map(data)

    classes = {
        0xAFA210F0: "chassis",
        0xC92A0142: "induction",
        0xF1F5FBC7: "engine",
        0x07A7A3E5: "transmission",
        0xBD38D1CA: "tires",
        0x4A97EC8F: "pvehicle",
        struct.unpack_from("<I", data, 0x68670 + 4)[0]: "brakes",
        struct.unpack_from("<I", data, 0x767B8 + 4)[0]: "ecar",
    }

    roots = {vlt_hash(c.strip().lower()) for c in car_names if c.strip()}
    if vlt_hash("mustanggt") in roots:
        roots.update({0x8DE6D545, 0x2BF68334})  # Mustang GT top upgrade + base induction
    exclude_ai = {0x39DAE0F8}  # Keep nerfed boss/prologue AI node slow so Razor gets smoked
    cop_names = [
        "copmidsize", "copghost", "copmidsizeint", "copgto", "copgtoghost",
        "copsport", "copsporthench", "copsportghost", "copsuv", "copsuvl",
    ]
    cop_roots = {vlt_hash(c) for c in cop_names} if cfg.get("easy_flip_cops") else set()
    nodes_by_cls = {c: set(roots) for c in classes}
    cop_by_cls = {c: set(cop_roots) for c in classes}

    all_collections = []
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                all_collections.append((cls, nid, parent, boff))

    for _ in range(5):
        for cls, nid, parent, _ in all_collections:
            if parent in nodes_by_cls[cls] and nid not in exclude_ai:
                nodes_by_cls[cls].add(nid)
            if parent in cop_by_cls[cls]:
                cop_by_cls[cls].add(nid)

    def set_f(off: int, val: float) -> None:
        struct.pack_into("<f", data, off, float(val))

    def get_f(off: int) -> float:
        return struct.unpack_from("<f", data, off)[0]

    mass_new = cfg["mass"]
    for cls_id, nid, _, bin_off in all_collections:
        cname = classes[cls_id]
        if nid in cop_by_cls[cls_id]:
            if cname == "pvehicle" and 1000.0 <= get_f(bin_off + 0x38) <= 4000.0:
                set_f(bin_off + 0x38, 620.0)
                set_f(bin_off + 0x00, 0.32)
                set_f(bin_off + 0x04, 0.42)
                set_f(bin_off + 0x08, 0.45)
            elif cname == "chassis":
                for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x48, 0x4C):
                    set_f(bin_off + off, get_f(bin_off + off) * (620.0 / 2200.0))
                set_f(bin_off + 0x50, max(get_f(bin_off + 0x50), 9.0) + 4.5)
            continue

        if nid not in nodes_by_cls[cls_id] or nid in exclude_ai:
            continue

        if cname == "pvehicle":
            old_mass = get_f(bin_off + 0x38)
            if 700.0 <= old_mass <= 12000.0:
                set_f(bin_off + 0x38, mass_new)
                set_f(bin_off + 0x00, 1.85)
                set_f(bin_off + 0x04, 2.20)
                set_f(bin_off + 0x08, cfg["yaw_tensor"])

        elif cname == "chassis":
            scale = mass_new / 1350.0
            for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x48, 0x4C):
                set_f(bin_off + off, max(get_f(bin_off + off), 60.0) * scale)
            set_f(bin_off + 0x68, cfg["aero"])
            set_f(bin_off + 0x6C, 51.5)
            set_f(bin_off + 0x70, cfg["drag"])

        elif cname == "induction":
            set_f(bin_off + 0x00, cfg["low_boost"])
            set_f(bin_off + 0x0C, cfg["spool"])
            set_f(bin_off + 0x14, cfg["psi"])
            set_f(bin_off + 0x18, cfg["high_boost"])

        elif cname == "engine":
            na_comp = 1.55 if nid in (0xCD88083F, 0x9B93FD4D) else 1.0
            for i, tval in enumerate(cfg["torque_curve"]):
                set_f(bin_off + 0x08 + i * 4, tval * na_comp)
            set_f(bin_off + 0x54, cfg["max_rpm"])
            set_f(bin_off + 0x58, cfg["red_line"])

        elif cname == "transmission":
            ratios = [1.15, 0.0, 3.55, 2.28, 1.58, 1.20, 0.96, 0.78]
            for idx_r, rval in enumerate(ratios):
                set_f(bin_off + 0x08 + idx_r * 4, rval)
            set_f(bin_off + 0x70, cfg["torque_split"])
            set_f(bin_off + 0x7C, cfg["shift_speed"])
            set_f(bin_off + 0x80, cfg["final_gear"])

        elif cname == "tires":
            set_f(bin_off + 0x20, cfg["dynamic_grip"][0])
            set_f(bin_off + 0x24, cfg["dynamic_grip"][1])
            set_f(bin_off + 0x38, cfg["static_grip"][0])
            set_f(bin_off + 0x3C, cfg["static_grip"][1])
            set_f(bin_off + 0x48, cfg["steering"])

        elif cname == "brakes":
            b_scale = mass_new / 1300.0 * 1.15
            set_f(bin_off + 0x08, 475.0 * b_scale)
            set_f(bin_off + 0x0C, 600.0 * b_scale)
            set_f(bin_off + 0x10, 900.0 * b_scale)

        elif cname == "ecar":
            wf, wr = 0.935, 0.950
            rh = -3.95 if nid == 0x4E085FB3 else -3.35
            set_f(bin_off + 0x14, wf)
            set_f(bin_off + 0x24, -wf)
            set_f(bin_off + 0x34, -wr)
            set_f(bin_off + 0x44, wr)
            set_f(bin_off + 0xDC, 0.315)
            set_f(bin_off + 0xE0, 0.315)
            set_f(bin_off + 0xE4, 0.355)
            set_f(bin_off + 0xE8, 0.355)
            set_f(bin_off + 0xF0, 0.45)
            set_f(bin_off + 0xF8, 0.34)
            set_f(bin_off + 0xFC, rh)

    for nos_off in (0x81F0, 0x8230):
        set_f(nos_off + 0x00, 0.15)
        set_f(nos_off + 0x04, cfg["nos_boost"])
        set_f(nos_off + 0x0C, 6.0)
        set_f(nos_off + 0x10, cfg["nos_cap"])
        set_f(nos_off + 0x14, 4.0)

    assert len(data) == orig_len
    attr_path.write_bytes(data)
    print(f"[vlt] Applied '{preset_name}' preset to {car_names} ({len(data)} bytes).")


def main() -> None:
    parser = argparse.ArgumentParser(description="NFSMW 2005 Linux VLT Physics & Stance Modder")
    parser.add_argument("--game-dir", type=Path, default=Path.home() / "Games/NFS Most Wanted")
    parser.add_argument("--preset", choices=["mild", "extreme", "godmode", "restore"], default="godmode")
    parser.add_argument("--cars", default="bmwm3gtre46,bmwm3gtr,mustanggt", help="Comma-separated VLT car IDs")
    parser.add_argument("--runflat", action="store_true", help="Apply 1-byte spike-strip run-flat patch to speed.exe")
    parser.add_argument("--challenge-bmw", action="store_true", help="Override all Challenge Series events to spawn BMW M3 GTR")
    parser.add_argument("--inspect", action="store_true", help="Print live car performance rankings and exit")
    args = parser.parse_args()

    game_dir = args.game_dir.expanduser().resolve()
    attr_path = game_dir / "GLOBAL" / "attributes.bin"
    gp_path = game_dir / "GLOBAL" / "gameplay.bin"
    exe_path = game_dir / "speed.exe"

    if args.inspect:
        inspect_top_cars(attr_path)
        return

    tune_attributes(attr_path, args.preset, args.cars.split(","))
    if args.runflat or args.preset == "restore":
        apply_runflat_patch(exe_path, restore=(args.preset == "restore"))
    if args.challenge_bmw or args.preset == "restore":
        apply_challenge_series_bmw(gp_path, restore=(args.preset == "restore"))
    inspect_top_cars(attr_path)


if __name__ == "__main__":
    main()
