#!/usr/bin/env python3
"""
GOATS Tuner — NFSMW (2005) Linux VLT Physics, Stance, Challenge & AI Modder

Interactive & CLI tuning dashboard for BMW M3 GTR (all variants), Mustang GT,
and any car in Need for Speed: Most Wanted (2005) — directly editing
GLOBAL/attributes.bin and GLOBAL/gameplay.bin on Linux with zero Windows tools.

Usage:
  goats-tuner                                  # Launch interactive GOATS tuning menu
  goats-tuner --preset goats                   # Apply ultimate GOATS Rocket preset (all BMWs + Mustang)
  goats-tuner --speed 10 --accel 10 --nitro 10 --grip 9 --ai-cap 175
  goats-tuner --inspect                        # Show live HP, HP/ton, Grip & Drag rankings
  goats-tuner --preset restore                 # Restore 100% stock files from .bak backups
"""
from __future__ import annotations

import argparse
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


BASE_CURVE_SHAPE = [0.34, 0.52, 0.72, 0.90, 1.00, 0.98, 0.92, 0.86, 0.81]

PRESETS = {
    "mild": {
        "mass": 2900.0,
        "peak_torque": 2100.0,
        "max_rpm": 9800.0,
        "red_line": 8900.0,
        "low_boost": 0.35,
        "high_boost": 0.45,
        "psi": 24.0,
        "spool": 0.03,
        "torque_split": 0.38,
        "shift_speed": 0.06,
        "final_gear": 2.65,
        "grip_scale": (1.15, 1.20),
        "static_grip": (3.05, 3.25),
        "dynamic_grip": (2.80, 3.00),
        "steering": 1.00,
        "aero": 0.48,
        "drag": 0.19,
        "yaw_tensor": 1.10,
        "handling_rating": 92.0,
        "nos_boost": 1.90,
        "nos_cap": 12.0,
        "easy_flip_cops": True,
        "ai_racer_speed_cap": 260.0,
    },
    "godmode": {
        "mass": 3500.0,
        "peak_torque": 3650.0,
        "max_rpm": 10200.0,
        "red_line": 9200.0,
        "low_boost": 0.55,
        "high_boost": 0.65,
        "psi": 32.0,
        "spool": 0.02,
        "torque_split": 0.42,
        "shift_speed": 0.045,
        "final_gear": 2.25,
        "grip_scale": (1.22, 1.28),
        "static_grip": (4.15, 4.50),
        "dynamic_grip": (3.85, 4.20),
        "steering": 1.05,
        "aero": 0.78,
        "drag": 0.12,
        "yaw_tensor": 1.14,
        "handling_rating": 100.0,
        "nos_boost": 2.65,
        "nos_cap": 16.0,
        "easy_flip_cops": True,
        "ai_racer_speed_cap": 185.0,
    },
    "goats": {
        "mass": 3600.0,
        "peak_torque": 4200.0,
        "max_rpm": 10400.0,
        "red_line": 9400.0,
        "low_boost": 0.60,
        "high_boost": 0.72,
        "psi": 36.0,
        "spool": 0.015,
        "torque_split": 0.42,
        "shift_speed": 0.04,
        "final_gear": 2.15,
        "grip_scale": (1.25, 1.30),
        "static_grip": (4.35, 4.70),
        "dynamic_grip": (4.05, 4.40),
        "steering": 1.06,
        "aero": 0.85,
        "drag": 0.10,
        "yaw_tensor": 1.15,
        "handling_rating": 100.0,
        "nos_boost": 3.00,
        "nos_cap": 18.0,
        "easy_flip_cops": True,
        "ai_racer_speed_cap": 175.0,
    },
}
PRESETS["extreme"] = PRESETS["goats"]


def build_ptr_map(data: bytes | bytearray) -> dict[int, int]:
    ptr_to_bin: dict[int, int] = {}
    for off in range(0x89068, 0x89060 + 0x1F5B0 - 8, 4):
        a, b, c = struct.unpack_from("<3I", data, off)
        if b == 0x10003 and a < 0x52A10 and c < 0x55B7F:
            ptr_to_bin[a] = 0x80 + c
    return ptr_to_bin


def apply_slider_overrides(
    cfg: dict,
    speed: float | None = None,
    accel: float | None = None,
    nitro: float | None = None,
    grip: float | None = None,
    steer: float | None = None,
    ai_cap: float | None = None,
) -> dict:
    """Map 1..10 GOATS dial values onto safe, smooth, non-glitching VLT physics parameters."""
    out = dict(cfg)
    if speed is not None:
        s = max(1.0, min(12.0, float(speed)))
        out["final_gear"] = round(3.20 - (s / 10.0) * 1.10, 3)   # 10 -> 2.10 (~365+ mph)
        out["drag"] = round(max(0.08, 0.28 - (s / 10.0) * 0.18), 3)
    if accel is not None:
        a = max(1.0, min(12.0, float(accel)))
        out["peak_torque"] = round(1400.0 + (a / 10.0) * 2900.0, 1)  # 10 -> 4300 ft-lbs + turbo
    if nitro is not None:
        n = max(1.0, min(12.0, float(nitro)))
        out["nos_boost"] = round(1.0 + (n / 10.0) * 2.2, 2)      # 10 -> 3.2x jet NOS
        out["nos_cap"] = round(8.0 + n * 1.0, 1)
    if grip is not None:
        g = max(1.0, min(12.0, float(grip)))
        fg = round(2.35 + (g / 10.0) * 2.00, 2)
        rg = round(fg + 0.35, 2)  # Rear > Front keeps tail rock-steady!
        gs = round(1.05 + (g / 10.0) * 0.20, 3)
        out["grip_scale"] = (gs, round(gs + 0.05, 3))
        out["static_grip"] = (fg, rg)
        out["dynamic_grip"] = (round(fg - 0.30, 2), round(rg - 0.30, 2))
        out["aero"] = round(0.40 + (g / 10.0) * 0.45, 2)
        out["handling_rating"] = round(min(100.0, 50.0 + (g / 10.0) * 50.0), 1)
    if steer is not None:
        st = max(1.0, min(10.0, float(steer)))
        out["steering"] = round(0.88 + (st / 10.0) * 0.22, 3)    # 0.88..1.10 safe non-twitchy range
    if ai_cap is not None:
        out["ai_racer_speed_cap"] = float(ai_cap)
    return out


def apply_runflat_patch(exe_path: Path, restore: bool = False) -> None:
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
    car_entries = [
        ("bmwm3gtre46", 0x4E085FB3),
        ("bmwm3gtr_career", 0x39DAE0F8),
        ("bmwm3gtr_street", 0xCD88083F),
        ("mustanggt", vlt_hash("mustanggt")),
        ("carreragt", vlt_hash("carreragt")),
        ("911turbo", vlt_hash("911turbo")),
        ("slr", vlt_hash("slr")),
        ("fordgt", vlt_hash("fordgt")),
        ("elise", vlt_hash("elise")),
        ("gallardo", vlt_hash("gallardo")),
        ("murcielago", vlt_hash("murcielago")),
    ]
    hash_to_car = {h: c for c, h in car_entries}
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
    hr_ui: dict[int, float] = {}
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                db[classes[cls]][nid] = boff
                parent_map[classes[cls]][nid] = parent
                if cls == 0x4A97EC8F and nid in hash_to_car:
                    num_opt = struct.unpack_from("<I", data, pos + 0x0C)[0]
                    num_inl = struct.unpack_from("<I", data, pos + 0x18)[0]
                    opt_base = pos + 0x20 + num_inl * 4
                    for idx_o in range(num_opt):
                        ep = opt_base + idx_o * 12
                        if ep + 12 <= len(data):
                            fh, fmk, _ = struct.unpack_from("<3I", data, ep)
                            if fh == 0xAACBE2E7 and fmk == 0xEFFECADD:
                                hboff = ptr_to_bin.get((ep + 4) - 0x55C00)
                                if hboff is not None:
                                    hr_ui[nid] = struct.unpack_from("<f", data, hboff + 0x08)[0]

    def get_f(off: int) -> float:
        return struct.unpack_from("<f", data, off)[0]

    def root_of(cname: str, nid: int) -> int | None:
        if nid in hash_to_car:
            return nid
        cur = nid
        for _ in range(6):
            cur = parent_map[cname].get(cur, 0)
            if cur in hash_to_car:
                return cur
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
            gs = (get_f(boff + 0x18) + get_f(boff + 0x1C)) / 2.0
            gr = ((get_f(boff + 0x38) + get_f(boff + 0x3C)) / 2.0) * gs
            if gr > best_grip.get(r, (0.0, 0.0))[0]:
                best_grip[r] = (gr, get_f(boff + 0x48))

    print(f"{'Car':<18} {'Mass(kg)':>8} {'EffHP':>8} {'HP/ton':>8} {'EffGrip':>7} {'HndUI%':>7} {'Steer':>6} {'Aero':>6} {'Drag':>6}")
    print("-" * 79)
    for cname, h in car_entries:
        if h not in db["pvehicle"]:
            continue
        mass = get_f(db["pvehicle"][h] + 0x38)
        eff_hp = best_hp.get(h, 0.0) * (1.0 + max(0.0, best_bst.get(h, 0.0)))
        gr, st = best_grip.get(h, (0.0, 0.0))
        hui = hr_ui.get(h, 0.0)
        aero = get_f(db["chassis"][h] + 0x68)
        drag = get_f(db["chassis"][h] + 0x70)
        print(f"{cname:<18} {mass:8.0f} {eff_hp:8.0f} {eff_hp * 1000 / mass:8.0f} {gr:7.2f} {hui:6.0f}% {st:6.2f} {aero:6.2f} {drag:6.2f}")


def tune_attributes(attr_path: Path, preset_name: str, car_names: list[str], overrides: dict | None = None) -> None:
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

    cfg = dict(PRESETS[preset_name])
    if overrides:
        cfg = apply_slider_overrides(cfg, **overrides)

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
        0x22515733: "aivehicle",
        struct.unpack_from("<I", data, 0x68670 + 4)[0]: "brakes",
        struct.unpack_from("<I", data, 0x767B8 + 4)[0]: "ecar",
    }

    # Include ALL BMW variants (Race 0x4E085FB3, Career/Slow 0x39DAE0F8, Speedtest 0x7FB883AF, 0xF9DC5F64, Street 0xCD88083F) — ZERO exclusions!
    roots = {vlt_hash(c.strip().lower()) for c in car_names if c.strip()}
    if vlt_hash("bmwm3gtre46") in roots:
        roots.update({0x39DAE0F8, 0x7FB883AF, 0xF9DC5F64})
    if vlt_hash("mustanggt") in roots:
        roots.update({0x8DE6D545, 0x2BF68334})

    cop_names = [
        "copmidsize", "copghost", "copmidsizeint", "copgto", "copgtoghost",
        "copsport", "copsporthench", "copsportghost", "copsuv", "copsuvl",
    ]
    cop_roots = {vlt_hash(c) for c in cop_names} if cfg.get("easy_flip_cops") else set()
    ai_racer_roots = {0xA9811B93}  # AI opponent / Blacklist racer tree in aivehicle

    nodes_by_cls = {c: set(roots) for c in classes}
    cop_by_cls = {c: set(cop_roots) for c in classes}
    ai_racer_nodes = set(ai_racer_roots)

    all_collections = []
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                all_collections.append((cls, nid, parent, boff, pos))

    for _ in range(5):
        for cls, nid, parent, _, _ in all_collections:
            if parent in nodes_by_cls[cls]:
                nodes_by_cls[cls].add(nid)
            if parent in cop_by_cls[cls]:
                cop_by_cls[cls].add(nid)
            if cls == 0x22515733 and parent in ai_racer_nodes:
                ai_racer_nodes.add(nid)

    def set_f(off: int, val: float) -> None:
        struct.pack_into("<f", data, off, float(val))

    def get_f(off: int) -> float:
        return struct.unpack_from("<f", data, off)[0]

    mass_new = cfg["mass"]
    peak_tq = cfg["peak_torque"]
    torque_curve = [round(peak_tq * s, 1) for s in BASE_CURVE_SHAPE]
    ai_cap = cfg.get("ai_racer_speed_cap")

    for cls_id, nid, _, bin_off, vlt_pos in all_collections:
        cname = classes[cls_id]

        # Cap AI opponent MAXIMUM_AI_SPEED (+0x08) so no AI racer can ever outrun your GOATS BMWs!
        if cname == "aivehicle" and ai_cap and nid in ai_racer_nodes:
            cur_spd = get_f(bin_off + 0x08)
            if cur_spd > ai_cap:
                set_f(bin_off + 0x08, ai_cap)
            continue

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

        if nid not in nodes_by_cls[cls_id]:
            continue

        if cname == "pvehicle":
            old_mass = get_f(bin_off + 0x38)
            if 700.0 <= old_mass <= 12000.0:
                set_f(bin_off + 0x38, mass_new)
                set_f(bin_off + 0x00, 1.75)
                set_f(bin_off + 0x04, 2.00)
                set_f(bin_off + 0x08, cfg["yaw_tensor"])
            # Max out Safehouse / Car Select UI HandlingRating (0xAACBE2E7 -> [min_rating, max_rating])
            num_opt = struct.unpack_from("<I", data, vlt_pos + 0x0C)[0]
            num_inl = struct.unpack_from("<I", data, vlt_pos + 0x18)[0]
            opt_base = vlt_pos + 0x20 + num_inl * 4
            hr_val = cfg.get("handling_rating", 100.0)
            for idx_o in range(num_opt):
                ep = opt_base + idx_o * 12
                if ep + 12 <= len(data):
                    fh, fmk, _ = struct.unpack_from("<3I", data, ep)
                    if fh == 0xAACBE2E7 and fmk == 0xEFFECADD:
                        hr_boff = ptr_to_bin.get((ep + 4) - 0x55C00)
                        if hr_boff is not None and hr_boff != 0x2DBDC:
                            set_f(hr_boff + 0x08, hr_val)
                            set_f(hr_boff + 0x0C, max(hr_val, 100.0))

        elif cname == "chassis":
            scale = mass_new / 1350.0
            for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x48, 0x4C):
                set_f(bin_off + off, max(get_f(bin_off + off), 60.0) * scale)
            set_f(bin_off + 0x68, cfg["aero"])
            set_f(bin_off + 0x6C, 52.5)
            set_f(bin_off + 0x70, cfg["drag"])

        elif cname == "induction":
            set_f(bin_off + 0x00, cfg["low_boost"])
            set_f(bin_off + 0x0C, cfg["spool"])
            set_f(bin_off + 0x14, cfg["psi"])
            set_f(bin_off + 0x18, cfg["high_boost"])

        elif cname == "engine":
            na_comp = 1.65 if nid in (0xCD88083F, 0x9B93FD4D) else 1.0
            for i, tval in enumerate(torque_curve):
                set_f(bin_off + 0x08 + i * 4, tval * na_comp)
            set_f(bin_off + 0x54, cfg["max_rpm"])
            set_f(bin_off + 0x58, cfg["red_line"])

        elif cname == "transmission":
            ratios = [1.15, 0.0, 3.55, 2.28, 1.58, 1.20, 0.96, 0.76]
            for idx_r, rval in enumerate(ratios):
                set_f(bin_off + 0x08 + idx_r * 4, rval)
            set_f(bin_off + 0x70, cfg["torque_split"])
            set_f(bin_off + 0x7C, cfg["shift_speed"])
            set_f(bin_off + 0x80, cfg["final_gear"])

        elif cname == "tires":
            set_f(bin_off + 0x18, cfg["grip_scale"][0])
            set_f(bin_off + 0x1C, cfg["grip_scale"][1])
            set_f(bin_off + 0x20, cfg["dynamic_grip"][0])
            set_f(bin_off + 0x24, cfg["dynamic_grip"][1])
            set_f(bin_off + 0x38, cfg["static_grip"][0])
            set_f(bin_off + 0x3C, cfg["static_grip"][1])
            set_f(bin_off + 0x40, max(get_f(bin_off + 0x40), 315.0))
            set_f(bin_off + 0x44, max(get_f(bin_off + 0x44), 345.0))
            set_f(bin_off + 0x48, cfg["steering"])

        elif cname == "brakes":
            b_scale = mass_new / 1300.0 * 1.25
            set_f(bin_off + 0x08, 475.0 * b_scale)
            set_f(bin_off + 0x0C, 600.0 * b_scale)
            set_f(bin_off + 0x10, 900.0 * b_scale)

        elif cname == "ecar":
            wf, wr = 0.935, 0.945
            rh = -3.75 if nid == 0x4E085FB3 else -3.25
            set_f(bin_off + 0x14, wf)
            set_f(bin_off + 0x24, -wf)
            set_f(bin_off + 0x34, -wr)
            set_f(bin_off + 0x44, wr)
            set_f(bin_off + 0xDC, 0.310)
            set_f(bin_off + 0xE0, 0.310)
            set_f(bin_off + 0xE4, 0.350)
            set_f(bin_off + 0xE8, 0.350)
            set_f(bin_off + 0xF0, 0.42)
            set_f(bin_off + 0xF8, 0.32)
            set_f(bin_off + 0xFC, rh)

    # Boost ALL NOS packages (Levels 1, 2, 3, and Race/Bonus NOS: 0x81B0, 0x81F0, 0x8210, 0x8230)!
    for nos_off in (0x81B0, 0x81F0, 0x8210, 0x8230):
        set_f(nos_off + 0x00, 0.15)
        set_f(nos_off + 0x04, cfg["nos_boost"])
        set_f(nos_off + 0x0C, 5.0)
        set_f(nos_off + 0x10, cfg["nos_cap"])
        set_f(nos_off + 0x14, 3.5)

    assert len(data) == orig_len
    attr_path.write_bytes(data)
    print(f"[vlt] Applied '{preset_name}' GOATS tune to ALL BMWs & {car_names} + capped AI racers at {ai_cap} km/h!")


def interactive_menu(game_dir: Path) -> None:
    attr_path = game_dir / "GLOBAL" / "attributes.bin"
    gp_path = game_dir / "GLOBAL" / "gameplay.bin"
    exe_path = game_dir / "speed.exe"

    print("\n========================================================")
    print("   GOATS PERFORMANCE TUNER — NFS MOST WANTED (2005)")
    print("========================================================")
    print("Tune your BMW M3 GTR (all variants) & Mustang GT sliders")
    print("from 1 (Mild) to 10 (GOATS Max) — Press Enter for 10!\n")

    def ask(label: str, default: float) -> float:
        raw = input(f"  {label:<28} [default {default}]: ").strip()
        return float(raw) if raw else default

    speed = ask("Top Speed       (1 - 12)", 10)
    accel = ask("Acceleration    (1 - 12)", 10)
    nitro = ask("Nitrous Power   (1 - 12)", 10)
    grip  = ask("Tire Grip       (1 - 12)", 10)
    steer = ask("Steering Sharp  (1 - 10)", 7.5)
    aicap = ask("AI Max Speed km/h (120-400)", 175)

    tune_attributes(
        attr_path,
        "goats",
        ["bmwm3gtre46", "bmwm3gtr", "mustanggt"],
        overrides={"speed": speed, "accel": accel, "nitro": nitro, "grip": grip, "steer": steer, "ai_cap": aicap},
    )
    apply_runflat_patch(exe_path, restore=False)
    apply_challenge_series_bmw(gp_path, restore=False)
    print("")
    inspect_top_cars(attr_path)
    print("\nDone! Restart NFS Most Wanted to feel your new GOATS tune.")


def main() -> None:
    import sys

    parser = argparse.ArgumentParser(description="GOATS Tuner — NFSMW 2005 Linux VLT Performance Dashboard")
    parser.add_argument("--game-dir", type=Path, default=Path.home() / "Games/NFS Most Wanted")
    parser.add_argument("--preset", choices=["mild", "extreme", "godmode", "goats", "restore"], default="goats")
    parser.add_argument("--cars", default="bmwm3gtre46,bmwm3gtr,mustanggt", help="Comma-separated VLT car IDs")
    parser.add_argument("--speed", type=float, help="Top Speed slider (1-12)")
    parser.add_argument("--accel", type=float, help="Acceleration slider (1-12)")
    parser.add_argument("--nitro", type=float, help="Nitrous boost slider (1-12)")
    parser.add_argument("--grip", type=float, help="Cornering grip slider (1-12)")
    parser.add_argument("--steer", type=float, help="Steering sharpness slider (1-10)")
    parser.add_argument("--ai-cap", type=float, help="Cap AI opponent top speed in km/h (e.g. 175)")
    parser.add_argument("--runflat", action="store_true", help="Apply 1-byte spike-strip run-flat patch to speed.exe")
    parser.add_argument("--challenge-bmw", action="store_true", help="Override all Challenge Series events to spawn BMW M3 GTR")
    parser.add_argument("--inspect", action="store_true", help="Print live car performance rankings and exit")
    args = parser.parse_args()

    game_dir = args.game_dir.expanduser().resolve()
    if len(sys.argv) == 1 and sys.stdin.isatty():
        interactive_menu(game_dir)
        return

    attr_path = game_dir / "GLOBAL" / "attributes.bin"
    gp_path = game_dir / "GLOBAL" / "gameplay.bin"
    exe_path = game_dir / "speed.exe"

    if args.inspect:
        inspect_top_cars(attr_path)
        return

    overrides = {
        "speed": args.speed,
        "accel": args.accel,
        "nitro": args.nitro,
        "grip": args.grip,
        "steer": args.steer,
        "ai_cap": args.ai_cap,
    }
    tune_attributes(attr_path, args.preset, args.cars.split(","), overrides=overrides)
    if args.runflat or args.preset == "restore":
        apply_runflat_patch(exe_path, restore=(args.preset == "restore"))
    if args.challenge_bmw or args.preset == "restore":
        apply_challenge_series_bmw(gp_path, restore=(args.preset == "restore"))
    inspect_top_cars(attr_path)


if __name__ == "__main__":
    main()
