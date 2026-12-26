#!/usr/bin/env python3
"""
Phase 10 Exp 2 — Z2 Phase-Locked (010101) Crystal Quenching & Wire-2 Entry Discriminators
=========================================================================================
8x8 hexagonal torus (W=48, N=288, 128/128 live native Y-junctions).
ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice runs.

Part 2a — Phase-Locked 010101 Crystal-Anchor Sink on hOut=(4,2):
  Tests pure crystal-cladding MAJ anchors n_anchors in {0, 1, 2, 4} on Y_o_s1..Y_o_s4.
  Ys_O is permanently (False, True, False), "xor" and never couples active wire bus[3]
  into hOut seam 5. None of Y_o_s1..Y_o_s4 touch bus[3] or any active wire hex.
    - Silent control (4 pO phases, strictly unclocked)
    - Diagnostic finite-pulse sweep (explicitly labeled diagnostic control:
      Y_tap externally gated at t_open=160 for tau in {2, 4, 8, 16}, T_sim=720,
      hard pre-gate assertion classify_hex_seam_z2 == 'S' at t==160)
    - Production unclocked continuous drive (16 (pA, pO) phases, T_sim=560)

Part 2b — Strictly In-Lattice Unclocked Z2-Insensitive / S-Selective Wire-2 Entry:
  Tests 5 strictly in-lattice Wire-2 entry architectures (Baseline 30^6 XOR,
  Mix_4_2_alt XOR, 60-deg Chiral-Shadow Entry, MAJ-Crystal-Gated Entry,
  Offset d=8 XOR Entry) against 4 distinct input families (4 trials each):
    - S (4 phases, target: 4/4 = 100% ignition)
    - FROZEN_010101 (4 trials, target: 0/4 = 0% ignition)
    - 4 distinct FROZEN_101010 states (tau=2, pA=0, pO=0..3, asserted core==101010, target: 0/4)
    - 4 distinct settled CHAOS_p1 states (unclocked 30^6 drive, pA=0, pO=0..3, bonus: 0/4)
"""
import csv
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import exp1_mixed_30_86_wires as e1

DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)


def run_exp2():
    L = 8
    W = 48
    N = 6 * W
    T_diag = 720
    T_prod = 560
    t_open = 160
    tail_len = 64

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = e1.make_alt_mask(W)
    S_phases = e1.get_breather_phases("000010010111", W)

    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hA, hOut = hid(1, 0), hid(4, 2)

    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    # All 5 non-tap native junctions touching hOut=(4,2):
    # seam 5 is already in Ys_O (arm 2); seams 1, 2, 3, 4 are:
    Y_o_s1 = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))  # hOut is arm 0
    Y_o_s2 = ((hid(4, 2), 2), (hid(4, 3), 0), (hid(3, 3), 4))  # hOut is arm 0
    Y_o_s3 = ((hid(3, 2), 1), (hid(4, 2), 3), (hid(3, 3), 5))  # hOut is arm 1
    Y_o_s4 = ((hid(5, 1), 2), (hid(5, 2), 0), (hid(4, 2), 4))  # hOut is arm 2

    special_8 = [Y_inA, Ys_A, Y_inB, Ys_W, Ys_B2, Ys_B3, Y_tap, Ys_O]
    dist_active = e1.bfs_dist(adj, set(bus + [hA, hOut]))
    bulk_hexes = [h for h in range(H) if dist_active[h] >= 3]

    mask_30 = np.tile(alt_m, (H, 1))
    for h in bus:
        mask_30[h, :] = True

    ref_A = {}
    for p in range(4):
        trj = np.zeros((T_diag, N), dtype=np.uint8)
        cur = e1._shift1d(S_phases[p], 2 * W)
        for t in range(T_diag):
            trj[t] = cur
            cur = e1.step_1d_alt(cur, alt_m)
        ref_A[p] = trj

    def build_anchor_setup(n_anchors: int):
        # Pure crystal-cladding MAJ anchors ONLY (Y_o_s1..Y_o_s4).
        # Ys_O stays (False, True, False), "xor" so active wire bus[3]=(4,1) is never
        # coupled into hOut seam 5.
        extra_map = {
            0: [],
            1: [Y_o_s1],
            2: [Y_o_s1, Y_o_s3],
            4: [Y_o_s1, Y_o_s2, Y_o_s3, Y_o_s4],
        }
        if n_anchors not in extra_map:
            raise ValueError(n_anchors)
        extra = extra_map[n_anchors]
        active_wire = set(bus + [hA])
        for Y in extra:
            hs = {arm[0] for arm in Y}
            assert hs.isdisjoint(active_wire), f"Cladding anchor {Y} touches an active wire hex"
            assert hOut in hs
        spec = special_8 + extra
        y_bg = [tr for tr in y_all if tr not in spec]
        e1.assert_exact_partition([y_bg, spec], H, 128)
        hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)

        def mk_ops(tap_on: bool):
            ops = [
                (Y_inA, 0, (False, True, False), "xor"),
                (Ys_A, 0, (False, True, False), "xor"),
                (Y_inB, 0, (True, False, False), "xor"),
                (Ys_W, 0, (False, True, False), "xor"),
                (Ys_B2, 0, (False, True, False), "xor"),
                (Ys_B3, 0, (False, True, False), "xor"),
                (Y_tap, 8, (False, True, False) if tap_on else (False, False, True), "xor"),
                (Ys_O, 0, (False, True, False), "xor"),  # never MAJ; never write wire chaos into seam 5
            ]
            # Write MAJ only onto the hOut arm of each pure cladding junction.
            if n_anchors >= 1:
                ops.append((Y_o_s1, 0, (True, False, False), "maj"))   # hOut arm 0, seam 1
            if n_anchors >= 2:
                ops.append((Y_o_s3, 0, (False, True, False), "maj"))   # hOut arm 1, seam 3
            if n_anchors >= 4:
                ops.append((Y_o_s2, 0, (True, False, False), "maj"))   # hOut arm 0, seam 2
                ops.append((Y_o_s4, 0, (False, False, True), "maj"))   # hOut arm 2, seam 4
            for _tr, _d, wmask, _mode in ops:
                assert any(wmask)
            return ops

        return hs_bg, cL_bg, cR_bg, mk_ops(True), mk_ops(False)

    print(f"=== PHASE 10 EXP 2: Z2 PHASE-LOCKING & WIRE-2 ENTRY DISCRIMINATORS (8x8, W={W}, 128 Live Junctions) ===", flush=True)
    print("\n--- Part 2a: Pure Cladding 010101 MAJ Crystal-Anchor Sink on hOut (0, 1, 2, 4 Anchors; Ys_O stays XOR) ---", flush=True)

    part_2a = {}
    csv_rows = []
    frz_101010_states = []
    chaos_p1_states = []

    for n_anc in (0, 1, 2, 4):
        hs_bg, cL_bg, cR_bg, ops_on, ops_off = build_anchor_setup(n_anc)

        # 1. Silent control (4 pO phases, strictly unclocked)
        sil_cls = {}
        sil_bulk = 1.0
        for pO in range(4):
            g = np.tile(crystal, (H, 1))
            g[hOut] = S_phases[pO].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_prod):
                if t >= T_prod - tail_len:
                    tail[t - (T_prod - tail_len)] = g
                g = e1.step_torus_ops(g, mask_30, hs_bg, cL_bg, cR_bg, ops_on, W)
            st = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            sil_cls[st] = sil_cls.get(st, 0) + 1
            sil_bulk = min(sil_bulk, float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :])))
        assert sil_bulk == 1.0

        # 2. Diagnostic finite-pulse sweep (tau in {2, 4, 8, 16}, t_open=160, T_diag=720)
        pulse_res = {}
        for tau in (2, 4, 8, 16):
            cls = {}
            max_bp_A = 0.0
            min_bulk = 1.0
            lk_vals, lkL_vals, lkR_vals, osc_vals = [], [], [], []
            for pA in range(4):
                for pO in range(4):
                    g = np.tile(crystal, (H, 1))
                    g[hA] = e1._shift1d(S_phases[pA], 2 * W)
                    g[hOut] = S_phases[pO].copy()
                    pre_tail = np.zeros((tail_len, N), dtype=np.uint8)
                    tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                    for t in range(T_diag):
                        h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                        if h_err > max_bp_A:
                            max_bp_A = h_err
                        if 96 <= t < 160:
                            pre_tail[t - 96] = g[hOut]
                        if t == 160:
                            pre_st = e1.classify_hex_seam_z2(pre_tail, 0, W, crystal, inv_crystal)[0]
                            assert pre_st == "S", f"n_anc={n_anc} tau={tau} pre-gate failed: {pre_st}"
                        if t >= T_diag - tail_len:
                            tail[t - (T_diag - tail_len)] = g
                        g = e1.step_torus_ops(g, mask_30, hs_bg, cL_bg, cR_bg,
                                              ops_on if (160 <= t < 160 + tau) else ops_off, W)
                    st, lk, lk_L, lk_R = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)
                    cls[st] = cls.get(st, 0) + 1
                    lk_vals.append(lk); lkL_vals.append(lk_L); lkR_vals.append(lk_R)
                    locked = np.zeros(N, dtype=bool)
                    for per in range(1, 17):
                        locked |= np.all(tail[per:, hOut, :] == tail[:-per, hOut, :], axis=0)
                    osc_vals.append(int(np.sum(~locked)))
                    min_bulk = min(min_bulk, float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :])))
                    if n_anc == 0 and tau == 2 and pA == 0:
                        assert st == "FROZEN_101010", f"Expected FROZEN_101010 at tau=2, got {st}"
                        frz_101010_states.append(g[hOut].copy())
            assert max_bp_A == 0.0
            assert min_bulk == 1.0
            pulse_res[str(tau)] = {
                "tau": tau,
                "n_trials": 16,
                "pre_gate_seam0_S_asserted": True,
                "classes": cls,
                "frozen_010101_count": cls.get("FROZEN_010101", 0),
                "frozen_101010_count": cls.get("FROZEN_101010", 0),
                "max_backprop_ham_A": round(max_bp_A, 6),
                "min_bulk_d3_lock": round(min_bulk, 5),
                "min_lk": round(float(min(lk_vals)), 4),
                "max_lk": round(float(max(lk_vals)), 4),
                "min_lk_L_sector5": round(float(min(lkL_vals)), 4),
                "min_lk_R_sector0": round(float(min(lkR_vals)), 4),
                "min_oscillating_cells": int(min(osc_vals)),
                "max_oscillating_cells": int(max(osc_vals)),
            }

        # 3. Production unclocked continuous drive (16 (pA, pO) phases, T_prod=560)
        prod_cls = {}
        prod_bp_A = 0.0
        prod_bulk = 1.0
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = e1._shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                for t in range(T_prod):
                    h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                    if h_err > prod_bp_A:
                        prod_bp_A = h_err
                    if t >= T_prod - tail_len:
                        tail[t - (T_prod - tail_len)] = g
                    g = e1.step_torus_ops(g, mask_30, hs_bg, cL_bg, cR_bg, ops_on, W)
                st = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                prod_cls[st] = prod_cls.get(st, 0) + 1
                prod_bulk = min(prod_bulk, float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :])))
                if n_anc == 0 and pA == 0:
                    assert st == "CHAOS_p1", f"Expected CHAOS_p1, got {st}"
                    chaos_p1_states.append(g[hOut].copy())
        assert prod_bp_A == 0.0
        assert prod_bulk == 1.0

        part_2a[f"anchors_{n_anc}"] = {
            "n_anchors": n_anc,
            "silent_control": {"n_trials": 4, "classes": sil_cls, "min_bulk_d3_lock": round(sil_bulk, 5)},
            "diagnostic_pulses": pulse_res,
            "production_unclocked_drive": {
                "n_trials": 16,
                "classes": prod_cls,
                "max_backprop_ham_A": round(prod_bp_A, 6),
                "min_bulk_d3_lock": round(prod_bulk, 5),
            },
        }
        p2_str = " | ".join(f"tau={t}:01={pulse_res[str(t)]['frozen_010101_count']},10={pulse_res[str(t)]['frozen_101010_count']}" for t in (2, 4, 8, 16))
        print(f"  anchors={n_anc} | sil={sil_cls} | {p2_str} | prod={prod_cls}", flush=True)
        for tau in (2, 4, 8, 16):
            csv_rows.append({
                "part": "2a_anchors", "case": f"anchors_{n_anc}_tau{tau}",
                "metric_1": f"FRZ_01={pulse_res[str(tau)]['frozen_010101_count']}/16",
                "metric_2": f"FRZ_10={pulse_res[str(tau)]['frozen_101010_count']}/16",
                "classes": json.dumps(pulse_res[str(tau)]["classes"], sort_keys=True),
                "max_bp_A": f"{pulse_res[str(tau)]['max_backprop_ham_A']:.6f}",
                "bulk_d3": f"{pulse_res[str(tau)]['min_bulk_d3_lock']:.5f}",
            })
        csv_rows.append({
            "part": "2a_anchors_prod", "case": f"anchors_{n_anc}_unclocked",
            "metric_1": f"sil_S={sil_cls.get('S',0)}/4",
            "metric_2": f"prod_FRZ01={prod_cls.get('FROZEN_010101',0)}/16",
            "classes": json.dumps(prod_cls, sort_keys=True),
            "max_bp_A": f"{prod_bp_A:.6f}",
            "bulk_d3": f"{prod_bulk:.5f}",
        })

    assert len(frz_101010_states) == 4 and len({s.tobytes() for s in frz_101010_states}) == 4
    assert len(chaos_p1_states) == 4 and len({s.tobytes() for s in chaos_p1_states}) == 4

    # ==================== PART 2b: Strictly In-Lattice Unclocked Wire-2 Entry Discriminators ====================
    print("\n--- Part 2b: Strictly In-Lattice Unclocked Z2-Insensitive / S-Selective Wire-2 Entry ---", flush=True)
    # 5 architectures tested against 4 input families on hA=(1,0) seam 2:
    #   - S (4 phases), FROZEN_010101 (4 trials), 4 distinct FROZEN_101010, 4 distinct CHAOS_p1
    bus_60 = [hid(1, 1), hid(2, 1), hid(1, 2), hid(0, 3)]
    hOut_60 = hid(0, 4)
    Y_tap_60 = ((hid(0, 3), 2), (hid(0, 4), 0), (hid(7, 4), 4))
    Ys_O_60 = ((hid(0, 3), 1), (hid(1, 3), 3), (hid(0, 4), 5))
    spec_60 = [Y_inA, Ys_A, Y_tap_60, Ys_O_60]
    y_bg_60 = [tr for tr in y_all if tr not in spec_60]
    e1.assert_exact_partition([y_bg_60, spec_60], H, 128)
    hs_bg_60, cL_bg_60, cR_bg_60 = e1.make_y_arrays(y_bg_60, W, 0)
    ops_60 = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A, 0, (False, True, False), "xor"),
        (Y_tap_60, 8, (False, True, False), "xor"),
        (Ys_O_60, 0, (False, True, False), "xor"),
    ]
    dist_60 = e1.bfs_dist(adj, set(bus_60 + [hA, hOut_60]))
    bulk_60 = [h for h in range(H) if dist_60[h] >= 3]

    hs_bg_8, cL_bg_8, cR_bg_8, ops_base, _ = build_anchor_setup(0)
    ops_maj_entry = list(ops_base)
    ops_maj_entry[0] = (Y_inA, 0, (False, True, False), "maj")
    ops_d8_entry = list(ops_base)
    ops_d8_entry[0] = (Y_inA, 8, (False, True, False), "xor")

    mask_42 = np.tile(alt_m, (H, 1))
    for h in bus:
        mask_42[h, :] = e1.make_sector_mask(W, (30, 30, 86, 30, 30, 86))

    mask_60 = np.tile(alt_m, (H, 1))
    for h in bus_60:
        mask_60[h, :] = True

    archs = [
        ("Baseline_30x6_XOR",       mask_30, bus,    hOut,    hs_bg_8,  cL_bg_8,  cR_bg_8,  ops_base,      bulk_hexes),
        ("Mix_4_2_alt_XOR",         mask_42, bus,    hOut,    hs_bg_8,  cL_bg_8,  cR_bg_8,  ops_base,      bulk_hexes),
        ("Chiral_60_SW_Entry",      mask_60, bus_60, hOut_60, hs_bg_60, cL_bg_60, cR_bg_60, ops_60,        bulk_60),
        ("MAJ_Crystal_Gated_Entry", mask_30, bus,    hOut,    hs_bg_8,  cL_bg_8,  cR_bg_8,  ops_maj_entry, bulk_hexes),
        ("Offset_d8_XOR_Entry",     mask_30, bus,    hOut,    hs_bg_8,  cL_bg_8,  cR_bg_8,  ops_d8_entry,  bulk_hexes),
    ]

    input_families = [
        ("S",             [S_phases[p] for p in range(4)]),
        ("FROZEN_010101", [crystal.copy() for _ in range(4)]),
        ("FROZEN_101010", frz_101010_states),
        ("CHAOS_p1",      chaos_p1_states),
    ]

    part_2b = {}
    for aname, msk, b_hexes, h_tgt, hsb, cLb, cRb, ops_u, blk_h in archs:
        part_2b[aname] = {}
        summary = []
        for fname, states in input_families:
            n_ign = 0
            n_kill = 0
            arrs = []
            min_blk = 1.0
            max_bp = 0.0
            for idx in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = e1._shift1d(states[idx], 2 * W)
                g[h_tgt] = S_phases[idx].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                t_a = None
                for t in range(T_prod):
                    if fname == "S":
                        he = float(np.mean(g[hA] != ref_A[idx][t]))
                        if he > max_bp:
                            max_bp = he
                    if t_a is None and np.any(g[b_hexes[-1]] != crystal):
                        t_a = t
                    if t >= T_prod - tail_len:
                        tail[t - (T_prod - tail_len)] = g
                    g = e1.step_torus_ops(g, msk, hsb, cLb, cRb, ops_u, W)
                if t_a is not None:
                    n_ign += 1
                    arrs.append(t_a)
                st = e1.classify_hex_seam_z2(tail[:, h_tgt, :], 0, W, crystal, inv_crystal)[0]
                if st != "S":
                    n_kill += 1
                min_blk = min(min_blk, float(np.mean(tail[:, blk_h, :] == crystal[None, None, :])))
            if fname == "S":
                assert max_bp == 0.0, f"{aname}: backprop {max_bp}"
            assert min_blk == 1.0, f"{aname} {fname}: bulk {min_blk}"
            part_2b[aname][fname] = {
                "n_trials": 4,
                "wire_ignited": n_ign,
                "wire_ignited_pct": round(100.0 * n_ign / 4.0, 2),
                "target_killed": n_kill,
                "target_killed_pct": round(100.0 * n_kill / 4.0, 2),
                "mean_arrival_t": round(float(np.mean(arrs)), 2) if arrs else None,
                "max_backprop_ham_A": round(max_bp, 6) if fname == "S" else None,
                "min_bulk_d3_lock": round(min_blk, 5),
            }
            summary.append(f"{fname}={n_ign}/4(k={n_kill})")
            csv_rows.append({
                "part": "2b_entry", "case": f"{aname}__{fname}",
                "metric_1": f"ign={n_ign}/4",
                "metric_2": f"kill={n_kill}/4",
                "classes": f"arr={part_2b[aname][fname]['mean_arrival_t']}",
                "max_bp_A": f"{max_bp:.6f}" if fname == "S" else "N/A",
                "bulk_d3": f"{min_blk:.5f}",
            })
        print(f"  {aname:24s} | " + " | ".join(summary), flush=True)

    payload = {
        "experiment": "Phase 10 Exp 2 — Z2 Phase-Locked (010101) Crystal Quenching & Wire-2 Entry Discriminators",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128},
        "protocol": {
            "T_diag_2a": T_diag,
            "t_open_2a": t_open,
            "tail_window_2a_diag": [T_diag - tail_len, T_diag - 1],
            "T_prod": T_prod,
            "tail_len": tail_len,
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": [
                "2a diagnostic_pulses: externally gated Y_tap at t_open=160 for tau in {2, 4, 8, 16}"
            ],
            "bulk_d3_count": len(bulk_hexes),
        },
        "part_2a_010101_crystal_anchors": part_2a,
        "part_2b_wire2_entry_discriminators": part_2b,
    }
    (DATA / "exp2_z2_phase_locking.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp2_z2_phase_locking.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp2_z2_phase_locking.json and exp2_z2_phase_locking.csv", flush=True)


if __name__ == "__main__":
    run_exp2()
