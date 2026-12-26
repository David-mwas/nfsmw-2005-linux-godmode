#!/usr/bin/env python3
"""
GOATS Tuner — NFSMW (2005) Linux VLT Physics, Cornering, Tank Impact & Anti-Bust Suite

Interactive & CLI tuning dashboard for BMW M3 GTR (all variants), Mustang GT,
and any car in Need for Speed: Most Wanted (2005) — directly editing
GLOBAL/attributes.bin, GLOBAL/gameplay.bin, and speed.exe on Linux.

Usage:
  goats-tuner                                  # Launch interactive GOATS tuning menu
  goats-tuner --preset goats --runflat --anti-bust --challenge-bmw
  goats-tuner --speed 10 --accel 10 --nitro 10 --grip 10 --ai-cap 175
  goats-tuner --inspect                        # Show live HP, HP/ton, EffGrip & UI Handling %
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


# High low-RPM bulldozer torque so even at 0 MPH against a wall/pile of cops, all 4 wheels claw out instantly
BASE_CURVE_SHAPE = [0.88, 0.94, 0.98, 1.00, 1.00, 0.99, 0.96, 0.92, 0.88]

PRESETS = {
    "mild": {
        "mass": 1420.0,
        "peak_torque": 980.0,
        "max_rpm": 9800.0,
        "red_line": 8900.0,
        "low_boost": 0.40,
        "high_boost": 0.48,
        "psi": 24.0,
        "spool": 0.02,
        "torque_split": 0.44,
        "shift_speed": 0.05,
        "final_gear": 2.65,
        "grip_scale": (1.18, 1.24),
        "static_grip": (3.40, 3.75),
        "dynamic_grip": (3.15, 3.50),
        "yaw_control": (0.45, 0.72, 0.95, 1.12),
        "yaw_speed": 0.45,
        "steering": 1.02,
        "aero": 0.65,
        "roll_center": 7.8,
        "drag": 0.18,
        "tensor_scale": (2.00, 2.20, 1.02),
        "handling_rating": 95.0,
        "nos_boost": 1.95,
        "nos_cap": 12.0,
        "easy_flip_cops": True,
        "light_traffic": True,
        "unshakeable_impacts": True,
        "anti_bust_vlt": "hard",
        "ai_racer_speed_cap": 250.0,
    },
    "godmode": {
        "mass": 1450.0,
        "peak_torque": 1680.0,
        "max_rpm": 10200.0,
        "red_line": 9200.0,
        "low_boost": 0.60,
        "high_boost": 0.68,
        "psi": 34.0,
        "spool": 0.015,
        "torque_split": 0.46,
        "shift_speed": 0.04,
        "final_gear": 2.22,
        "grip_scale": (1.28, 1.34),
        "static_grip": (4.50, 4.90),
        "dynamic_grip": (4.20, 4.60),
        "yaw_control": (0.52, 0.82, 1.10, 1.28),
        "yaw_speed": 0.50,
        "steering": 1.06,
        "aero": 0.90,
        "roll_center": 7.4,
        "drag": 0.11,
        "tensor_scale": (2.15, 2.35, 1.05),
        "handling_rating": 100.0,
        "nos_boost": 2.75,
        "nos_cap": 16.0,
        "easy_flip_cops": True,
        "light_traffic": True,
        "unshakeable_impacts": True,
        "anti_bust_vlt": "hard",
        "ai_racer_speed_cap": 185.0,
    },
    "goats": {
        "mass": 1450.0,
        "peak_torque": 2200.0,
        "max_rpm": 10600.0,
        "red_line": 9600.0,
        "low_boost": 0.78,
        "high_boost": 0.88,
        "psi": 40.0,
        "spool": 0.005,
        "torque_split": 0.46,
        "shift_speed": 0.032,
        "final_gear": 2.75,
        "grip_scale": (1.30, 1.36),
        "static_grip": (4.65, 5.05),
        "dynamic_grip": (4.35, 4.75),
        "yaw_control": (0.55, 0.85, 1.15, 1.35),
        "yaw_speed": 0.52,
        "steering": 1.08,
        "aero": 0.95,
        "roll_center": 7.2,
        "drag": 0.08,
        "tensor_scale": (2.20, 2.40, 1.06),
        "handling_rating": 100.0,
        "nos_boost": 3.80,
        "nos_cap": 40.0,
        "easy_flip_cops": True,
        "light_traffic": True,
        "unshakeable_impacts": True,
        "anti_bust_vlt": "hard",
        "ai_racer_speed_cap": 210.0,
    },
    "balanced": {
        "mass": 1420.0,
        "peak_torque": 980.0,
        "max_rpm": 9800.0,
        "red_line": 8900.0,
        "low_boost": 0.40,
        "high_boost": 0.48,
        "psi": 24.0,
        "spool": 0.02,
        "torque_split": 0.44,
        "shift_speed": 0.048,
        "final_gear": 2.95,
        "grip_scale": (1.18, 1.24),
        "static_grip": (3.40, 3.75),
        "dynamic_grip": (3.15, 3.50),
        "yaw_control": (0.45, 0.72, 0.95, 1.12),
        "yaw_speed": 0.45,
        "steering": 1.02,
        "aero": 0.65,
        "roll_center": 7.8,
        "drag": 0.16,
        "tensor_scale": (2.00, 2.20, 1.02),
        "handling_rating": 95.0,
        "nos_boost": 2.10,
        "nos_cap": 20.0,
        "easy_flip_cops": True,
        "light_traffic": True,
        "unshakeable_impacts": True,
        "anti_bust_vlt": "hard",
        "ai_racer_speed_cap": 265.0,
        "tiered": True,
    },
    "tiered": {
        "mass": 1450.0,
        "peak_torque": 2200.0,
        "max_rpm": 10600.0,
        "red_line": 9600.0,
        "low_boost": 0.78,
        "high_boost": 0.88,
        "psi": 40.0,
        "spool": 0.005,
        "torque_split": 0.46,
        "shift_speed": 0.032,
        "final_gear": 2.75,
        "grip_scale": (1.30, 1.36),
        "static_grip": (4.65, 5.05),
        "dynamic_grip": (4.35, 4.75),
        "yaw_control": (0.55, 0.85, 1.15, 1.35),
        "yaw_speed": 0.52,
        "steering": 1.08,
        "aero": 0.95,
        "roll_center": 7.2,
        "drag": 0.08,
        "tensor_scale": (2.20, 2.40, 1.06),
        "handling_rating": 100.0,
        "nos_boost": 3.80,
        "nos_cap": 40.0,
        "easy_flip_cops": True,
        "light_traffic": True,
        "unshakeable_impacts": True,
        "anti_bust_vlt": "hard",
        "ai_racer_speed_cap": 210.0,
        "tiered": True,
    },
}
PRESETS["extreme"] = dict(PRESETS["goats"])

# Class tiers for "--preset tiered" / "--preset balanced" progression (torque, boost, grip, drag, handling_ui scales)
CAR_TIERS: dict[str, set[int]] = {
    "street": {vlt_hash(c) for c in ("punto", "cobaltss", "clio", "gti", "is300", "a3", "a4", "tt", "eclipsegt", "rx8", "cts")},
    "sport": {vlt_hash(c) for c in ("supra", "rx7", "lancerevo8", "imprezawrx", "mustanggt", "gto", "monaro", "camaro", "caymans", "clk500", "sl500", "db9", "elise")} | {0x28E675AE},
    "exotic": {vlt_hash(c) for c in ("carreragt", "gallardo", "murcielago", "slr", "sl65", "911turbo", "911gt2", "fordgt", "viper", "corvette", "corvettec6r")} | {0x9B3EF46F},
    "apex": {0x4E085FB3, 0x39DAE0F8, 0xCD88083F, 0xF9DC5F64, 0x7FB883AF},
}
TIER_FACTORS: dict[str, tuple[float, float, float, float, float]] = {
    # (torque_scale, boost_scale, grip_scale, drag_add, handling_ui_delta)
    "street": (0.48, 0.62, 0.78, 0.07, -10.0),
    "sport":  (0.68, 0.78, 0.88, 0.04, -5.0),
    "exotic": (0.86, 0.90, 0.95, 0.02, -2.0),
    "apex":   (1.00, 1.00, 1.00, 0.00, 0.0),
}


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
    """Map 1..12 GOATS dial values onto planted, sharp-cornering, impact-proof VLT parameters."""
    out = dict(cfg)
    if speed is not None:
        s = max(1.0, min(12.0, float(speed)))
        out["final_gear"] = round(3.40 - (s / 10.0) * 0.65, 3)
        out["drag"] = round(max(0.06, 0.24 - (s / 10.0) * 0.16), 3)
    if accel is not None:
        a = max(1.0, min(12.0, float(accel)))
        out["peak_torque"] = round(800.0 + (a / 10.0) * 1400.0, 1)
    if nitro is not None:
        n = max(1.0, min(12.0, float(nitro)))
        out["nos_boost"] = round(1.0 + (n / 10.0) * 2.1, 2)
        out["nos_cap"] = round(8.0 + n * 1.0, 1)
    if grip is not None:
        g = max(1.0, min(12.0, float(grip)))
        fg = round(2.60 + (g / 10.0) * 2.05, 2)
        rg = round(fg + 0.40, 2)  # Rear > Front prevents oversteer spinouts at 300+ mph
        gs = round(1.08 + (g / 10.0) * 0.22, 3)
        out["grip_scale"] = (gs, round(gs + 0.06, 3))
        out["static_grip"] = (fg, rg)
        out["dynamic_grip"] = (round(fg - 0.30, 2), round(rg - 0.30, 2))
        out["aero"] = round(0.45 + (g / 10.0) * 0.50, 2)
        out["handling_rating"] = round(min(100.0, 50.0 + (g / 10.0) * 50.0), 1)
    if steer is not None:
        st = max(1.0, min(12.0, float(steer)))
        out["steering"] = round(0.94 + (st / 12.0) * 0.18, 3)    # 0.94..1.12 crisp non-twitchy turn-in
        yc_scale = 0.72 + (st / 12.0) * 0.32
        out["yaw_control"] = tuple(round(v * yc_scale, 3) for v in (0.55, 0.85, 1.15, 1.35))
        out["yaw_speed"] = round(0.40 + (st / 12.0) * 0.16, 3)
    if ai_cap is not None:
        out["ai_racer_speed_cap"] = float(ai_cap)
    return out


def apply_exe_patches(
    exe_path: Path,
    runflat: bool = False,
    anti_bust: bool = False,
    sky_ram: bool = True,
    bust_seconds: float = 120.0,
    restore: bool = False,
) -> None:
    """Apply clean, reversible binary patches to speed.exe v1.3 (backed up once to speed.exe.pre_runflat.bak)."""
    bak_path = exe_path.with_name("speed.exe.pre_runflat.bak")
    if restore:
        if bak_path.exists():
            shutil.copy2(bak_path, exe_path)
            print(f"[exe] Restored clean {exe_path} from {bak_path.name}")
        return

    if not bak_path.exists():
        shutil.copy2(exe_path, bak_path)

    # Always start from clean v1.3 backup bytes so toggled patches apply idempotently
    raw = bytearray(bak_path.read_bytes())

    if runflat:
        foff_rf = 0x006A9EC8 - 0x00400000
        if raw[foff_rf - 4 : foff_rf] != bytes([0xD3, 0xE0, 0x85, 0xC5]):
            raise RuntimeError("speed.exe does not match expected v1.3 signature at 0x006A9EC8.")
        raw[foff_rf] = 0xEB
        print("[runflat] Patched 0x006A9EC8 (0x74 -> 0xEB): 100% spike-strip run-flat immunity active.")

    if sky_ram:
        # VehicleRigidBody::OnPrepareCollision (0x0069ABF0):
        # 1. Player branch (0x0069AC59..0x0069ACEE, entered ONLY when IVehicle::IsPlayer() == true):
        #    - Set Player mCollisionMassOverride ([ebp+0x16c]) = 70,000.0 kg (70 tons!) with zero driving-weight penalty!
        #    - Jump unconditionally to EA's low-wedge COG scoop (0x0069ACA4) with -0.45m vertical scoop depth.
        # 2. Victim branch (0x0069ACEE..0x0069AD39, entered when K-9 SUV / Cop / AI Racer / Traffic / Semi collides):
        #    - When struck by DRIVER_HUMAN (0), apply GOATS Sky-Launch CrashReactionEntry at 0x0069AC70:
        #      +1.15m raised vertical Collision COG + 0.12x collision mass/inertia scale -> launches struck cars sky-high!
        foff_p = 0x0069AC59 - 0x00400000
        if raw[foff_p : foff_p + 6] != bytes.fromhex("8b853c010000"):
            raise RuntimeError("speed.exe does not match expected v1.3 signature at 0x0069AC59.")

        # 0x0069AC59: mov dword ptr [ebp+0x16c], 70000.0f; jmp 0x0069ACA4
        raw[foff_p : foff_p + 12] = (
            b"\xC7\x85\x6C\x01\x00\x00" + struct.pack("<f", 70000.0) + b"\xEB\x3F"
        )
        # 0x0069AC68: float32(0.45) player low-wedge vertical scoop constant
        foff_wedge = 0x0069AC68 - 0x00400000
        raw[foff_wedge : foff_wedge + 4] = struct.pack("<f", 0.45)
        # 0x0069AC70: 16-byte GOATS Sky-Launch CrashReactionEntry [spin=1.0, cog_y=+1.15m, cog_z=0.0, mass_scale=0.12]
        foff_react = 0x0069AC70 - 0x00400000
        raw[foff_react : foff_react + 16] = struct.pack("<4f", 1.0, 1.15, 0.0, 0.12)
        # 0x0069ACDC: point Player fsub ds:[0x890f14] -> ds:[0x0069AC68] (0.45f)
        foff_fsub = 0x0069ACDC - 0x00400000
        raw[foff_fsub : foff_fsub + 4] = struct.pack("<I", 0x0069AC68)
        # 0x0069ACF6: 6x NOP so K-9 SUVs & AI Racers without stock flip tables also sky-launch when hit by Player
        foff_je = 0x0069ACF6 - 0x00400000
        raw[foff_je : foff_je + 6] = b"\x90" * 6
        # 0x0069AD1F: 5x NOP so ONLY DRIVER_HUMAN (eax == 0) triggers sky-launch (not AI-on-AI collisions)
        foff_dc = 0x0069AD1F - 0x00400000
        raw[foff_dc : foff_dc + 5] = b"\x90" * 5
        # 0x0069AD2C..0x0069AD39 (14 bytes): mov edi, 0x0069AC70 + 9x NOP
        foff_edi = 0x0069AD2C - 0x00400000
        raw[foff_edi : foff_edi + 14] = b"\xBF" + struct.pack("<I", 0x0069AC70) + (b"\x90" * 9)
        print("[sky-ram] Patched 0x0069AC59: 70-ton Player Juggernaut Wedge + Sky-Launch on K-9s/Cops/Racers/Traffic!")

    if anti_bust == "hard":
        # Hard-to-arrest mode: keep EA's bust timer (0x00444505), mIsBusted trigger (0x004445D7),
        # and PursuitFormation shared vtable getter (0x00438260) STOCK so police can arrest you
        # when they pin you down, while VLT pursuitlevels tunes arrest difficulty cleanly.
        print("[hard-bust] Kept BUSTED & PursuitFormation STOCK in speed.exe (arrestable when pinned).")
    elif anti_bust:
        # 1. 0x00444505: Force EA's native PreventPlayerBeingBusted zeroing of mBustTimerDelta ([esi+0x120] = 0)
        foff_pb = 0x00444505 - 0x00400000
        if raw[foff_pb : foff_pb + 2] != b"\x74\x06":
            raise RuntimeError("speed.exe does not match expected v1.3 signature at 0x00444505.")
        raw[foff_pb : foff_pb + 2] = b"\x90\x90"

        # 2. 0x004445D7: Unconditionally bypass AIPursuit mIsBusted trigger (0F 85 rel32 -> 90 E9 rel32)
        foff_bt = 0x004445D7 - 0x00400000
        if raw[foff_bt : foff_bt + 6] != bytes.fromhex("0f8549010000"):
            raise RuntimeError("speed.exe does not match expected v1.3 signature at 0x004445D7.")
        raw[foff_bt : foff_bt + 2] = b"\x90\xE9"

        # 3. 0x00438260: PursuitFormation box-in duration extended (4s -> bust_seconds)
        foff_ab = 0x00438260 - 0x00400000
        patch = (
            b"\x68" + struct.pack("<f", float(bust_seconds))
            + b"\xD9\x04\x24"
            + b"\x8D\x64\x24\x04"
            + b"\xC3\xCC\xCC\xCC"
        )
        raw[foff_ab : foff_ab + 16] = patch
        print("[anti-bust] Patched PreventPlayerBeingBusted (0x00444505 & 0x004445D7): 100% Unbustable Immunity active!")

    exe_path.write_bytes(raw)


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
    hr_ui: dict[int, float] = {}
    pveh_refs: dict[int, dict[str, list[int]]] = {}
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes and parent != 0xEFFECADD:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                db[classes[cls]][nid] = boff
                if cls == 0x4A97EC8F and nid in hash_to_car:
                    refs: dict[str, list[int]] = {}
                    num_opt = struct.unpack_from("<I", data, pos + 0x0C)[0]
                    num_inl = struct.unpack_from("<I", data, pos + 0x18)[0]
                    opt_base = pos + 0x20 + num_inl * 4
                    for idx_o in range(num_opt):
                        ep = opt_base + idx_o * 12
                        if ep + 12 <= len(data):
                            fh, fmk, _ = struct.unpack_from("<3I", data, ep)
                            if fmk != 0xEFFECADD:
                                continue
                            hboff = ptr_to_bin.get((ep + 4) - 0x55C00)
                            if hboff is None:
                                continue
                            if fh == 0xAACBE2E7:
                                hr_ui[nid] = struct.unpack_from("<f", data, hboff + 0x08)[0]
                            elif fh in classes:
                                hdr_cnt, hdr_esz = struct.unpack_from("<2I", data, hboff)
                                cnt = hdr_cnt & 0xFFFF
                                if hdr_esz == 12 and 1 <= cnt <= 8:
                                    rlist = []
                                    for k in range(cnt):
                                        _, rn, _ = struct.unpack_from("<3I", data, hboff + 8 + k * 12)
                                        rlist.append(rn)
                                    refs[classes[fh]] = rlist
                    pveh_refs[nid] = refs

    def get_f(off: int) -> float:
        return struct.unpack_from("<f", data, off)[0]

    print(f"{'Car':<18} {'Mass(kg)':>8} {'EffHP':>8} {'HP/ton':>8} {'EffGrip':>7} {'HndUI%':>7} {'Steer':>6} {'Aero':>6} {'Drag':>6}")
    print("-" * 79)
    for cname, h in car_entries:
        if h not in db["pvehicle"]:
            continue
        refs = pveh_refs.get(h, {})
        mass = get_f(db["pvehicle"][h] + 0x38)
        # Compute real active HP from pvehicle's actual RefSpec engine & induction chains
        hp_best = 0.0
        for enid in refs.get("engine", [h]):
            boff = db["engine"].get(enid)
            if boff is not None:
                idle, max_rpm = get_f(boff + 0x5C) or 800.0, get_f(boff + 0x54)
                hp = max(get_f(boff + 0x08 + i * 4) * (idle + (max_rpm - idle) * i / 8.0) / 5252.0 for i in range(9))
                hp_best = max(hp_best, hp)
        bst_best = 0.0
        for inid in refs.get("induction", []):
            boff = db["induction"].get(inid)
            if boff is not None:
                bst_best = max(bst_best, get_f(boff + 0x00), get_f(boff + 0x18))
        gr, st = 0.0, 0.0
        for tnid in refs.get("tires", [h]):
            boff = db["tires"].get(tnid)
            if boff is not None:
                gs = (get_f(boff + 0x18) + get_f(boff + 0x1C)) / 2.0
                g_cur = ((get_f(boff + 0x38) + get_f(boff + 0x3C)) / 2.0) * gs
                if g_cur > gr:
                    gr, st = g_cur, get_f(boff + 0x48)
        ch_nodes = refs.get("chassis", [h])
        ch_off = db["chassis"].get(ch_nodes[-1], db["chassis"].get(h))
        aero = get_f(ch_off + 0x68) if ch_off is not None else 0.0
        drag = get_f(ch_off + 0x70) if ch_off is not None else 0.0
        eff_hp = hp_best * (1.0 + max(0.0, bst_best))
        hui = hr_ui.get(h, 0.0)
        print(f"{cname:<18} {mass:8.0f} {eff_hp:8.0f} {eff_hp * 1000 / mass:8.0f} {gr:7.2f} {hui:6.0f}% {st:6.2f} {aero:6.2f} {drag:6.2f}")


def tune_attributes(
    attr_path: Path,
    preset_name: str,
    car_names: list[str],
    overrides: dict | None = None,
    anti_bust_vlt: str | bool | None = None,
) -> None:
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
    if anti_bust_vlt is not None:
        cfg["anti_bust_vlt"] = anti_bust_vlt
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
        0x7C90BB38: "rigidbodyspecs",
        0x551E22B3: "pursuitlevels",
        struct.unpack_from("<I", data, 0x68670 + 4)[0]: "brakes",
        struct.unpack_from("<I", data, 0x767B8 + 4)[0]: "ecar",
    }

    # Include ALL playable racer cars when "--cars all" is passed, or specific VLT car IDs
    tune_all_racers = any(c.strip().lower() == "all" for c in car_names)
    roots = set() if tune_all_racers else {vlt_hash(c.strip().lower()) for c in car_names if c.strip()}
    if vlt_hash("bmwm3gtre46") in roots:
        roots.update({0x39DAE0F8, 0x7FB883AF, 0xF9DC5F64})
    if vlt_hash("mustanggt") in roots:
        roots.update({0x8DE6D545, 0x2BF68334})

    cop_names = [
        "copmidsize", "copghost", "copmidsizeint", "copgto", "copgtoghost",
        "copsport", "copsporthench", "copsportghost", "copsuv", "copsuvl",
        "copsuvpatrol", "cs_mustang_copsuv",
    ]
    cop_exclude = {vlt_hash("cs_mustang_copsuv")}
    cop_roots = ({vlt_hash(c) for c in cop_names} | {0xA9811B93, 0x38B38226}) if cfg.get("easy_flip_cops") else set()
    # Include civilian traffic (0xDF9C02AC), semi-tractors (0x230EB710 / semi), and 10-ton trailers (0xCC4A9B89)
    traffic_roots = (
        {0xDF9C02AC, 0x230EB710, 0xCC4A9B89, vlt_hash("semi")} if cfg.get("light_traffic") else set()
    )
    # Include AI race opponents (racers = 0xA6ABC921, 0xD78FDF78) and pursuit AI (cops = 0xA9811B93)
    ai_racer_roots = {0xA6ABC921, 0xD78FDF78, 0xA9811B93}

    nodes_by_cls = {c: set(roots) - cop_exclude for c in classes}
    cop_by_cls = {c: set(cop_roots) for c in classes}
    traffic_by_cls = {c: set(traffic_roots) for c in classes}
    ai_racer_nodes = set(ai_racer_roots)

    all_collections = []
    for pos in range(0x55C48, 0x7D750, 4):
        nid, cls, parent = struct.unpack_from("<3I", data, pos)
        if cls in classes and parent != 0xEFFECADD:
            boff = ptr_to_bin.get((pos + 0x1C) - 0x55C00)
            if boff is not None:
                all_collections.append((cls, nid, parent, boff, pos))

    # Build lookup of all pvehicle IDs and existing induction nodes so we can safely follow RefSpec upgrade chains
    all_pveh_ids = {nid for cls, nid, _, _, _ in all_collections if cls == 0x4A97EC8F}
    existing_induction = {nid for cls, nid, _, _, _ in all_collections if cls == 0xC92A0142}

    if tune_all_racers:
        # Select all playable racer pvehicles descending from racers (0xA6ABC921), excluding cops/traffic
        racer_pvehs = {0xA6ABC921}
        for _ in range(5):
            for cls, nid, parent, _, _ in all_collections:
                if cls == 0x4A97EC8F and parent in racer_pvehs and nid not in cop_exclude:
                    racer_pvehs.add(nid)
        racer_pvehs.discard(0xA6ABC921)
        for cls in classes:
            nodes_by_cls[cls].update(racer_pvehs)

    for _ in range(5):
        for cls, nid, parent, _, _ in all_collections:
            if parent in nodes_by_cls[cls] and nid not in cop_exclude:
                nodes_by_cls[cls].add(nid)
            if parent in cop_by_cls[cls]:
                cop_by_cls[cls].add(nid)
            if parent in traffic_by_cls[cls]:
                traffic_by_cls[cls].add(nid)
            if cls == 0x22515733 and parent in ai_racer_nodes:
                ai_racer_nodes.add(nid)

    # Walk pvehicle RefSpec arrays on every tuned car to:
    # 1) Include all upgrade-level child nodes (Stage 1..3 / Junkman, even when parent != car_root)
    # 2) Activate level-0 induction (turbo) on Race/Career BMWs & Mustang GT (replacing 0xEEC2271A default 0-boost)
    # 3) Track truly naturally-aspirated tuned engines (e.g. bmwm3gtr_street) for exact turbo-equivalent na_comp
    # 4) Map every owned component node to its car's class tier (for --preset tiered / balanced)
    na_engine_nodes: set[int] = set()
    node_tier: dict[tuple[int, int], str] = {}
    tier_rank = {"street": 0, "sport": 1, "exotic": 2, "apex": 3}

    def car_tier_of(pveh_id: int) -> str:
        for tname, idset in CAR_TIERS.items():
            if pveh_id in idset:
                return tname
        return "sport"

    def set_node_tier(c_id: int, n_id: int, tname: str) -> None:
        prev = node_tier.get((c_id, n_id))
        if prev is None or tier_rank[tname] > tier_rank[prev]:
            node_tier[(c_id, n_id)] = tname

    refspec_classes = {0xAFA210F0, 0xC92A0142, 0xF1F5FBC7, 0x07A7A3E5, 0xBD38D1CA, struct.unpack_from("<I", data, 0x68670 + 4)[0]}
    for cls, nid, _, _, vlt_pos in all_collections:
        if cls != 0x4A97EC8F or nid not in nodes_by_cls[0x4A97EC8F]:
            continue
        tname = car_tier_of(nid)
        set_node_tier(0x4A97EC8F, nid, tname)
        num_opt = struct.unpack_from("<I", data, vlt_pos + 0x0C)[0]
        num_inl = struct.unpack_from("<I", data, vlt_pos + 0x18)[0]
        opt_base = vlt_pos + 0x20 + num_inl * 4
        car_engines: list[int] = []
        car_has_turbo = False
        for idx_o in range(num_opt):
            ep = opt_base + idx_o * 12
            if ep + 12 > len(data):
                continue
            fh, fmk, _ = struct.unpack_from("<3I", data, ep)
            if fmk != 0xEFFECADD or fh not in refspec_classes:
                continue
            pboff = ptr_to_bin.get((ep + 4) - 0x55C00)
            if pboff is None:
                continue
            hdr_cnt, hdr_esz = struct.unpack_from("<2I", data, pboff)
            cnt = hdr_cnt & 0xFFFF
            if hdr_esz != 12 or not (1 <= cnt <= 8):
                continue
            refs = [struct.unpack_from("<3I", data, pboff + 8 + k * 12) for k in range(cnt)]
            if fh == 0xC92A0142:
                # Find a dedicated induction node for this car (either in RefSpec[1..] or matching nid / career BMW)
                best_ind = next((rn for _, rn, _ in refs if rn != 0xEEC2271A and rn not in cop_exclude), None)
                if best_ind is None and nid in existing_induction:
                    best_ind = nid
                elif best_ind is None and nid == 0xF9DC5F64 and 0x39DAE0F8 in existing_induction:
                    best_ind = 0x39DAE0F8
                if best_ind is not None and (best_ind not in all_pveh_ids or best_ind in nodes_by_cls[0x4A97EC8F]):
                    # Activate turbo at level 0 (replaces 0xEEC2271A zero-boost default)
                    if refs[0][1] == 0xEEC2271A:
                        struct.pack_into("<I", data, pboff + 8 + 4, best_ind)
                    nodes_by_cls[0xC92A0142].add(best_ind)
                    set_node_tier(0xC92A0142, best_ind, tname)
                    for _, rn, _ in refs:
                        if rn != 0xEEC2271A and rn not in cop_exclude and (rn not in all_pveh_ids or rn in nodes_by_cls[0x4A97EC8F]):
                            nodes_by_cls[0xC92A0142].add(rn)
                            set_node_tier(0xC92A0142, rn, tname)
                    car_has_turbo = True
            else:
                for rc, rn, _ in refs:
                    if rn in (0x0, 0xEEC2271A) or rn in cop_exclude:
                        continue
                    # Don't leak into an unrelated car's root (e.g. speedtest 0x7FB883AF -> imprezawrx)
                    if rn in all_pveh_ids and rn not in nodes_by_cls[0x4A97EC8F]:
                        continue
                    if rc in nodes_by_cls:
                        nodes_by_cls[rc].add(rn)
                        set_node_tier(rc, rn, tname)
                    if rc == 0xF1F5FBC7:
                        car_engines.append(rn)
        if not car_has_turbo:
            na_engine_nodes.update(car_engines or [nid])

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

        # 1. RigidBody collision specs: Teflon wall-glide for Player + Sky-Flip elasticity for Cops/K-9s/Traffic!
        if cname == "rigidbodyspecs":
            if cfg.get("unshakeable_impacts"):
                if nid == 0xA6ABC921:  # racers / player
                    set_f(bin_off + 0x60, 2.20)
                    set_f(bin_off + 0x64, 2.20)
                    set_f(bin_off + 0x68, 0.35)
                    set_f(bin_off + 0x50, 0.00)
                    set_f(bin_off + 0x54, 0.00)
                    set_f(bin_off + 0x58, 0.00)
                    set_f(bin_off + 0x5C, 0.55)
                    set_f(bin_off + 0x70, 0.00)
                    set_f(bin_off + 0x74, 0.00)
                    set_f(bin_off + 0x78, 0.00)
                    set_f(bin_off + 0x7C, 0.05)
                    set_f(bin_off + 0xC8, 0.01)
                    set_f(bin_off + 0xCC, 0.005)
                    set_f(bin_off + 0xD8, 0.005)
                    set_f(bin_off + 0xDC, 0.002)
                    set_f(bin_off + 0xF4, 0.35)
                elif nid in (0xA9811B93, 0x38B38226, 0xDF9C02AC, 0x230EB710, 0xCC4A9B89):
                    # Cops, K-9 SUVs (0x38B38226), Traffic, Semis & Trailers: high flip torque + skyward bounce!
                    set_f(bin_off + 0x30, 4.50)
                    set_f(bin_off + 0x34, 8.50)
                    set_f(bin_off + 0x38, 3.50)
                    set_f(bin_off + 0x50, 0.35)
                    set_f(bin_off + 0x54, 0.45)
                    set_f(bin_off + 0x58, 0.25)
                    set_f(bin_off + 0x5C, 0.65)
                    set_f(bin_off + 0xC8, 0.02)
                    set_f(bin_off + 0xCC, 0.01)
            continue

        # 2. Pursuit Anti-Bust & Anti-Box-In VLT tuning across all 21 Heat/Pursuit nodes
        if cname == "pursuitlevels":
            ab_mode = cfg.get("anti_bust_vlt")
            if ab_mode:
                num_opt = struct.unpack_from("<I", data, vlt_pos + 0x0C)[0]
                num_inl = struct.unpack_from("<I", data, vlt_pos + 0x18)[0]
                opt_base = vlt_pos + 0x20 + num_inl * 4
                for idx_o in range(num_opt):
                    ep = opt_base + idx_o * 12
                    if ep + 12 <= len(data):
                        fh, _, fflg = struct.unpack_from("<3I", data, ep)
                        if fflg == 0xEFFECADD:
                            continue
                        if ab_mode == "hard":
                            # Note: speed.exe multiplies BustSpeed & CollapseSpeed by 1/3.6 (units are km/h!)
                            stock_val = get_f(ep + 4)
                            if fh == 0x769E8D9E:      # BustSpeed (km/h): scale down ~55%, clamped [4, 12] km/h
                                set_f(ep + 4, max(4.0, min(12.0, round(stock_val * 0.55, 2))))
                            elif fh == 0xDB66950C:    # CollapseSpeed (km/h): scale down ~65%, clamped [15, 65] km/h
                                set_f(ep + 4, max(15.0, min(65.0, round(stock_val * 0.65, 2))))
                            elif fh == 0x67A15750:    # BoxinTightness: slightly looser so you can fight out
                                set_f(ep + 4, max(0.40, round(stock_val * 0.75, 2)))
                            elif fh == 0x858B1097:    # BoxinDuration (s): keep >= 4.5s so cops can complete a bust if they pin you
                                set_f(ep + 4, max(4.50, round(stock_val * 0.80, 2)))
                        else:
                            if fh == 0x769E8D9E:      # BustSpeed (km/h): 25 -> 0.5 km/h
                                set_f(ep + 4, 0.5)
                            elif fh == 0xDB66950C:    # CollapseSpeed (km/h): 90 -> 2.0 km/h
                                set_f(ep + 4, 2.0)
                            elif fh == 0x67A15750:    # BoxinTightness: 1.0 -> 0.10
                                set_f(ep + 4, 0.10)
                            elif fh == 0x858B1097:    # BoxinDuration: 8.0 -> 0.25s
                                set_f(ep + 4, 0.25)
            continue

        # 3. Cap AI opponent & pursuit MAXIMUM_AI_SPEED (+0x08)
        if cname == "aivehicle" and ai_cap and nid in ai_racer_nodes:
            if get_f(bin_off + 0x08) > ai_cap:
                set_f(bin_off + 0x08, ai_cap)
            continue

        # 4. Sky-Flip Police cars & K-9 SUVs (320 kg + low inertia + high roll center)
        if nid in cop_by_cls[cls_id]:
            if cname == "pvehicle" and 800.0 <= get_f(bin_off + 0x38) <= 15000.0:
                set_f(bin_off + 0x38, 320.0)
                set_f(bin_off + 0x00, 0.22)
                set_f(bin_off + 0x04, 0.28)
                set_f(bin_off + 0x08, 0.28)
            elif cname == "chassis":
                for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x48, 0x4C):
                    set_f(bin_off + off, get_f(bin_off + off) * (320.0 / 2200.0))
                set_f(bin_off + 0x50, max(get_f(bin_off + 0x50), 9.5) + 5.5)
            continue

        # 5. Featherweight Traffic, Semi-Tractors & 10-Ton Trailers (350 kg -> fly out of your path!)
        if nid in traffic_by_cls[cls_id] and nid not in (0xDF9C02AC, 0x230EB710, 0xCC4A9B89):
            if cname == "pvehicle" and get_f(bin_off + 0x38) >= 700.0:
                set_f(bin_off + 0x38, 350.0)
                set_f(bin_off + 0x00, 0.25)
                set_f(bin_off + 0x04, 0.30)
                set_f(bin_off + 0x08, 0.30)
            elif cname == "chassis":
                old_sp = max(get_f(bin_off + 0x38), 300.0)
                t_scale = 200.0 / old_sp
                for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x48, 0x4C):
                    set_f(bin_off + off, get_f(bin_off + off) * t_scale)
            continue

        if nid not in nodes_by_cls[cls_id]:
            continue

        # Apply class-tier scaling when preset uses tiered progression (Street -> Sport -> Exotic -> Apex)
        if cfg.get("tiered"):
            tq_s, bs_s, gr_s, dr_add, hr_d = TIER_FACTORS[node_tier.get((cls_id, nid), car_tier_of(nid))]
        else:
            tq_s, bs_s, gr_s, dr_add, hr_d = (1.0, 1.0, 1.0, 0.0, 0.0)

        if cname == "pvehicle":
            old_mass = get_f(bin_off + 0x38)
            if 700.0 <= old_mass <= 12000.0:
                tx, ty, tz = cfg["tensor_scale"]
                set_f(bin_off + 0x38, mass_new)
                set_f(bin_off + 0x00, tx)
                set_f(bin_off + 0x04, ty)
                set_f(bin_off + 0x08, tz)
            # Max out Safehouse / Car Select UI HandlingRating (0xAACBE2E7 -> [100.0, 100.0])
            num_opt = struct.unpack_from("<I", data, vlt_pos + 0x0C)[0]
            num_inl = struct.unpack_from("<I", data, vlt_pos + 0x18)[0]
            opt_base = vlt_pos + 0x20 + num_inl * 4
            hr_val = max(70.0, min(100.0, cfg.get("handling_rating", 100.0) + hr_d))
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
            for off in (0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C):
                set_f(bin_off + off, max(get_f(bin_off + off), 65.0) * scale)
            # Extra anti-roll swaybar stiffness (+0x48, +0x4C) & low roll center (+0x50) for zero body lean in hairpins
            for off in (0x48, 0x4C):
                set_f(bin_off + off, max(get_f(bin_off + off), 260.0) * scale)
            set_f(bin_off + 0x50, cfg["roll_center"])
            set_f(bin_off + 0x68, cfg["aero"] * gr_s)
            set_f(bin_off + 0x6C, 51.5)
            set_f(bin_off + 0x70, cfg["drag"] + dr_add)

        elif cname == "induction":
            set_f(bin_off + 0x00, cfg["low_boost"] * bs_s)
            set_f(bin_off + 0x0C, cfg["spool"])
            set_f(bin_off + 0x14, cfg["psi"] * bs_s)
            set_f(bin_off + 0x18, cfg["high_boost"] * bs_s)

        elif cname == "engine":
            # Compensate naturally-aspirated engines (no induction turbo) to match boosted twin-turbo HP exactly
            na_comp = (1.0 + max(cfg["low_boost"], cfg["high_boost"]) * bs_s) if nid in na_engine_nodes else 1.0
            for i, tval in enumerate(torque_curve):
                set_f(bin_off + 0x08 + i * 4, tval * tq_s * na_comp)
            set_f(bin_off + 0x54, cfg["max_rpm"])
            set_f(bin_off + 0x58, cfg["red_line"])

        elif cname == "transmission":
            ratios = [1.25, 0.0, 3.85, 2.55, 1.82, 1.38, 1.08, 0.85]
            for idx_r, rval in enumerate(ratios):
                set_f(bin_off + 0x08 + idx_r * 4, rval)
            set_f(bin_off + 0x70, cfg["torque_split"])
            set_f(bin_off + 0x7C, cfg["shift_speed"])
            set_f(bin_off + 0x80, cfg["final_gear"])

        elif cname == "tires":
            # Full 4-stage speed-sensitive YAW_CONTROL (+0x08..+0x14) + YAW_SPEED (+0x4C) for razor-sharp hairpins!
            struct.pack_into("<I", data, bin_off + 0x00, 0x00040004)
            for idx_y, yval in enumerate(cfg["yaw_control"]):
                set_f(bin_off + 0x08 + idx_y * 4, yval)
            set_f(bin_off + 0x18, cfg["grip_scale"][0])
            set_f(bin_off + 0x1C, cfg["grip_scale"][1])
            set_f(bin_off + 0x20, cfg["dynamic_grip"][0] * gr_s)
            set_f(bin_off + 0x24, cfg["dynamic_grip"][1] * gr_s)
            set_f(bin_off + 0x38, cfg["static_grip"][0] * gr_s)
            set_f(bin_off + 0x3C, cfg["static_grip"][1] * gr_s)
            set_f(bin_off + 0x40, max(get_f(bin_off + 0x40), 325.0))
            set_f(bin_off + 0x44, max(get_f(bin_off + 0x44), 355.0))
            set_f(bin_off + 0x48, cfg["steering"])
            set_f(bin_off + 0x4C, cfg["yaw_speed"])

        elif cname == "brakes":
            b_scale = mass_new / 1300.0 * 1.35
            set_f(bin_off + 0x08, 500.0 * b_scale)
            set_f(bin_off + 0x0C, 630.0 * b_scale)
            set_f(bin_off + 0x10, 1050.0 * b_scale)

        elif cname == "ecar":
            # Only apply BMW M3 GTR / Mustang GT wheel-arch stance & ride height to those specific chassis
            if nid not in (0x4E085FB3, 0x39DAE0F8, 0xCD88083F, 0x9B93FD4D, 0x8DE6D545, 0x28E675AE):
                continue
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

    # Boost ALL NOS packages without ever shrinking larger stock tanks
    for nos_off in (0x81B0, 0x81F0, 0x8210, 0x8230):
        set_f(nos_off + 0x00, 0.10)
        set_f(nos_off + 0x04, cfg["nos_boost"])
        set_f(nos_off + 0x0C, 5.0)
        set_f(nos_off + 0x10, max(get_f(nos_off + 0x10), cfg["nos_cap"]))
        set_f(nos_off + 0x14, 3.5)

    assert len(data) == orig_len
    attr_path.write_bytes(data)
    print(
        f"[vlt] Applied '{preset_name}' GOATS tune: Unshakeable Wall/Car Impacts + Sharp-Corner Yaw + "
        f"Featherweight Cops/Traffic + Anti-Bust VLT + AI Cap ({ai_cap} km/h)!"
    )


def interactive_menu(game_dir: Path) -> None:
    attr_path = game_dir / "GLOBAL" / "attributes.bin"
    gp_path = game_dir / "GLOBAL" / "gameplay.bin"
    exe_path = game_dir / "speed.exe"

    print("\n========================================================")
    print("   GOATS PERFORMANCE TUNER — NFS MOST WANTED (2005)")
    print("========================================================")
    print("Tune your BMW M3 GTR (all variants) & Mustang GT sliders")
    print("from 1 (Mild) to 10+ (GOATS Max) — Press Enter for defaults!\n")

    def ask(label: str, default: float) -> float:
        raw = input(f"  {label:<28} [default {default}]: ").strip()
        return float(raw) if raw else default

    try:
        speed = ask("Top Speed       (1 - 12)", 10)
        accel = ask("Acceleration    (1 - 12)", 10)
        nitro = ask("Nitrous Power   (1 - 12)", 10)
        grip  = ask("Cornering Grip  (1 - 12)", 10)
        steer = ask("Sharp Turn-In   (1 - 12)", 10)
        aicap = ask("AI Max Speed km/h (120-400)", 210)
    except (KeyboardInterrupt, EOFError):
        print("\n[goats-tuner] Cancelled — no files were changed.")
        return

    tune_attributes(
        attr_path,
        "goats",
        ["all"],
        overrides={"speed": speed, "accel": accel, "nitro": nitro, "grip": grip, "steer": steer, "ai_cap": aicap},
    )
    apply_exe_patches(exe_path, runflat=True, anti_bust="hard", sky_ram=True, bust_seconds=18.0, restore=False)
    apply_challenge_series_bmw(gp_path, restore=False)
    print("")
    inspect_top_cars(attr_path)
    print("\nDone! Restart NFS Most Wanted to feel your new GOATS tune.")


def main() -> None:
    import sys

    parser = argparse.ArgumentParser(description="GOATS Tuner — NFSMW 2005 Linux VLT Performance Dashboard")
    parser.add_argument("--game-dir", type=Path, default=Path.home() / "Games/NFS Most Wanted")
    parser.add_argument("--preset", choices=["mild", "balanced", "tiered", "extreme", "godmode", "goats", "restore"], default="goats")
    parser.add_argument("--cars", default="all", help="Comma-separated VLT car IDs, or 'all' for all playable cars")
    parser.add_argument("--speed", type=float, help="Top Speed slider (1-12)")
    parser.add_argument("--accel", type=float, help="Acceleration slider (1-12)")
    parser.add_argument("--nitro", type=float, help="Nitrous boost slider (1-12)")
    parser.add_argument("--grip", type=float, help="Cornering grip slider (1-12)")
    parser.add_argument("--steer", type=float, help="Sharp cornering turn-in slider (1-12)")
    parser.add_argument("--ai-cap", type=float, help="Cap AI opponent top speed in km/h (e.g. 160)")
    parser.add_argument("--runflat", action="store_true", help="Apply spike-strip run-flat immunity patch to speed.exe (enabled by default)")
    parser.add_argument("--no-runflat", action="store_true", help="Disable spike-strip run-flat immunity patch in speed.exe")
    parser.add_argument("--anti-bust", action="store_true", help="Enable 100% unbustable police immunity in speed.exe + VLT")
    parser.add_argument("--hard-bust", action="store_true", help="Hard to arrest, but still possible to be busted (default)")
    parser.add_argument("--no-sky-ram", action="store_true", help="Disable 70-ton player sky-launch collision wedge in speed.exe")
    parser.add_argument("--bust-seconds", type=float, default=120.0, help="Formation timeout seconds for --anti-bust (default: 120)")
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

    is_restore = args.preset == "restore"
    bust_mode: str | bool = False if is_restore else (True if args.anti_bust else "hard")
    overrides = {
        "speed": args.speed,
        "accel": args.accel,
        "nitro": args.nitro,
        "grip": args.grip,
        "steer": args.steer,
        "ai_cap": args.ai_cap,
    }
    tune_attributes(
        attr_path,
        args.preset,
        args.cars.split(","),
        overrides=overrides,
        anti_bust_vlt=bust_mode if not is_restore else None,
    )
    if exe_path.exists():
        apply_exe_patches(
            exe_path,
            runflat=(not args.no_runflat) and (not is_restore),
            anti_bust=bust_mode,
            sky_ram=(not args.no_sky_ram) and (not is_restore),
            bust_seconds=args.bust_seconds,
            restore=is_restore,
        )
    if args.challenge_bmw or is_restore:
        apply_challenge_series_bmw(gp_path, restore=is_restore)
    inspect_top_cars(attr_path)


if __name__ == "__main__":
    main()
