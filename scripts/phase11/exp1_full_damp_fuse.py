#!/usr/bin/env python3
"""
Phase 11 Exp 1 — Full 4-Hop Self-Extinguishing Wires via Asymmetric Cladding Echo Sinks
=======================================================================================
8x8 hexagonal torus (W=48, N=288, 128/128 live native Y-junctions, 20 bulk d>=3 hexes).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice runs.

Part 1a — Cladding-Sink Ablation on Mix_4_2_alt (30,30,86,30,30,86) and Exhaustive
  64-Rule (30/86)^6 Screen with Full Inter-Hop Diodes + MAJ Cladding Echo Sinks (19 specialized
  junctions, 128/128 live):
    - Tests 8 featured configurations, including progressive cladding-sink architectures
      on Mix_4_2_alt plus the top transmitting mixed-rule candidates from the exhaustive
      64-rule (30/86)^6 screen:
      * Pure_30x6 (baseline, 8 diodes)
      * Mix_4_2_alt (Phase 10 baseline, 8 diodes)
      * Mix_4_2_alt + InterHop Diodes (Phase 10, 10 diodes)
      * Mix_4_2_alt + InterHop + MAJ Cladding Sinks (19 specialized junctions)
      * Mix_5_1_sec2_86 (30,30,86,30,30,30) + Full MAJ Cladding Sinks (19 specialized junctions)
      * Mix_4_2_s24_86  (30,30,86,30,86,30) + Full MAJ Cladding Sinks (19 specialized junctions)
      * Mix_3_3_s125_86 (30,86,86,30,30,86) + Full MAJ Cladding Sinks (19 specialized junctions)
      * Mix_2_4_s1245_86 (30,86,86,30,86,86) + Full MAJ Cladding Sinks (19 specialized junctions)

For each featured configuration:
  1. Production Strictly In-Lattice Unclocked NOT Gate (T_prod=560):
     - NOT(0): 4 pO phases (silent hA=crystal)
     - NOT(1): 16 (pA, pO) phases (active hA=S)
     - True forward arrival: 4 distinct pA phases with hOut=crystal
     - Asserts max_backprop_ham_A == 0.000000 and min_bulk_d3_lock == 1.00000.
  2. [DIAGNOSTIC CONTROL] Source-Removal Self-Extinguishing Test:
     - External reset g[hA] = crystal at t_cut=160, observed through T_diag=900 across all 4 pA phases.
     - Records exact per-hop period-1 lock, exact per-hop Hamming distance to 010101 crystal,
       full-bus crystal fraction (out of 1,152 cells), exact full 4-hop extinction count (ham==0.0),
       and first full-extinction tick t_full_ext.
"""
import csv
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hexfield_core as hc

DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)


def run_exp1():
    L, W = 8, 48
    N = 6 * W
    T_prod = 560
    T_diag = 900
    t_cut = 160
    tail_len = 64

    H, hid, y_plus, y_minus, adj = hc.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)

    hA = hid(1, 0)
    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hOut = hid(4, 2)
    dist_act = hc.bfs_dist(adj, set(bus + [hA, hOut]))
    bulk_h = [h for h in range(H) if dist_act[h] >= 3]
    assert len(bulk_h) == 20

    # Precompute isolated hA reference trajectories for exact back-prop verification
    ref_A = {}
    for p in range(4):
        trj = np.zeros((T_prod, N), dtype=np.uint8)
        cur = hc.shift1d(S_phases[p], 2 * W)
        for t in range(T_prod):
            trj[t] = cur
            cur = hc.step_1d_alt(cur, alt_m)
        ref_A[p] = trj

    # Native Y-junctions along the 4-hop bus
    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A  = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W  = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O  = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    Y_h12 = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    Y_h23 = ((hid(3, 1), 1), (hid(4, 1), 3), (hid(3, 2), 5))
    Ym_20 = ((hid(2, 0), 2), (hid(2, 1), 0), (hid(1, 1), 4))
    Ym_30 = ((hid(3, 0), 2), (hid(3, 1), 0), (hid(2, 1), 4))
    Ym_40 = ((hid(4, 0), 2), (hid(4, 1), 0), (hid(3, 1), 4))
    Ym_50 = ((hid(5, 0), 2), (hid(5, 1), 0), (hid(4, 1), 4))
    Yp_20 = ((hid(2, 0), 1), (hid(3, 0), 3), (hid(2, 1), 5))
    Yp_30 = ((hid(3, 0), 1), (hid(4, 0), 3), (hid(3, 1), 5))
    Yp_40 = ((hid(4, 0), 1), (hid(5, 0), 3), (hid(4, 1), 5))
    Ym_31 = ((hid(3, 1), 2), (hid(3, 2), 0), (hid(2, 2), 4))
    Yp_01 = ((hid(0, 1), 1), (hid(1, 1), 3), (hid(0, 2), 5))

    base8_ops = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A,  0, (False, True, False), "xor"),
        (Y_inB, 0, (True, False, False), "xor"),
        (Ys_W,  0, (False, True, False), "xor"),
        (Ys_B2, 0, (False, True, False), "xor"),
        (Ys_B3, 0, (False, True, False), "xor"),
        (Y_tap, 8, (False, True, False), "xor"),
        (Ys_O,  0, (False, True, False), "xor"),
    ]
    ihop10_ops = base8_ops + [
        (Y_h12, 0, (False, True, False), "xor"),
        (Y_h23, 0, (False, True, False), "xor"),
    ]
    full_sink19_ops = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A,  0, (False, True, False), "xor"),
        (Y_inB, 0, (True, True, True),   "maj"),
        (Ys_W,  0, (False, True, False), "xor"),
        (Ys_B2, 0, (True, True, True),   "maj"),
        (Ys_B3, 0, (False, True, False), "xor"),
        (Y_tap, 8, (False, True, False), "xor"),
        (Ys_O,  0, (False, True, False), "xor"),  # Ys_O stays XOR (never couples wire into hOut via MAJ)
        (Y_h12, 0, (False, True, False), "xor"),
        (Y_h23, 0, (False, True, False), "xor"),
        (Ym_20, 0, (False, True, False), "xor"),
        (Ym_30, 0, (False, True, False), "xor"),
        (Ym_40, 0, (False, True, False), "xor"),
        (Ym_50, 0, (True, True, True),   "maj"),
        (Yp_20, 0, (True, True, True),   "maj"),
        (Yp_30, 0, (True, True, True),   "maj"),
        (Yp_40, 0, (True, True, True),   "maj"),
        (Ym_31, 0, (True, True, True),   "maj"),
        (Yp_01, 0, (True, True, True),   "maj"),
    ]

    # Step 1: Exhaustive 64-rule (30/86)^6 screen under full_sink19_ops (pA=0, pO=0 quick screen)
    spec19 = [o[0] for o in full_sink19_ops]
    y_bg19 = [tr for tr in y_all if tr not in spec19]
    hc.assert_exact_partition([y_bg19, spec19], H, 128)
    hs19, cL19, cR19 = hc.make_y_arrays(y_bg19, W, 0)

    print("=== PHASE 11 EXP 1a: EXHAUSTIVE 64-RULE (30/86)^6 SCREEN WITH FULL MAJ CLADDING SINKS ===", flush=True)
    screen64_transmitting = []
    screen64_all = []
    for bits in range(64):
        tup = tuple(30 if (bits >> k) & 1 else 86 for k in range(6))
        msk = np.tile(alt_m, (H, 1))
        sm = hc.make_sector_mask(W, tup)
        for h in bus:
            msk[h, :] = sm
        g = np.tile(crystal, (H, 1))
        g[hA] = hc.shift1d(S_phases[0], 2 * W)
        g[hOut] = S_phases[0].copy()
        arr = None
        max_bp_A = 0.0
        min_blk = 1.0
        tail = np.zeros((tail_len, N), dtype=np.uint8)
        for t in range(420):
            he = float(np.mean(g[hA] != ref_A[0][t]))
            if he > max_bp_A:
                max_bp_A = he
            if arr is None and np.any(g[bus[-1]] != crystal):
                arr = t
            if t >= 420 - tail_len:
                tail[t - (420 - tail_len)] = g[hOut]
            g = hc.step_torus_ops(g, msk, hs19, cL19, cR19, full_sink19_ops, W)
        min_blk = min(min_blk, float(np.mean(g[bulk_h] == crystal[None, :])))
        assert max_bp_A == 0.0, f"Exp 1a {tup} bp_A={max_bp_A}"
        assert min_blk == 1.0, f"Exp 1a {tup} bulk={min_blk}"
        st_all = hc.classify_hex_seam_z2(tail, 0, W, crystal, inv_crystal)[0]
        screen64_all.append({
            "sector_rules": list(tup),
            "arrival_t_p0": arr,
            "hOut_state_p0": st_all,
            "max_backprop_ham_A": round(max_bp_A, 6),
            "min_bulk_d3_lock": round(min_blk, 5),
        })
        if arr is None:
            continue
        st = hc.classify_hex_seam_z2(tail, 0, W, crystal, inv_crystal)[0]
        if st == "S":
            continue
        # Diagnostic source cut at t_cut=160, eval at t=700 (pA=0)
        g = np.tile(crystal, (H, 1))
        g[hA] = hc.shift1d(S_phases[0], 2 * W)
        tail_b = np.zeros((tail_len, 4, N), dtype=np.uint8)
        for t in range(700):
            if t == t_cut:
                g[hA] = crystal.copy()
            if t >= 700 - tail_len:
                tail_b[t - (700 - tail_len)] = g[bus]
            g = hc.step_torus_ops(g, msk, hs19, cL19, cR19, full_sink19_ops, W)
        p1 = [round(float(np.mean(tail_b[1:, hi] == tail_b[:-1, hi])), 4) for hi in range(4)]
        ham = [round(float(np.mean(g[bus[hi]] != crystal)), 6) for hi in range(4)]
        screen64_transmitting.append({
            "sector_rules": list(tup),
            "arrival_t_p0": arr,
            "hOut_state_p0": st,
            "max_backprop_ham_A": round(max_bp_A, 6),
            "min_bulk_d3_lock": round(min_blk, 5),
            "diag_t700_hop_p1_lock_p0": p1,
            "diag_t700_hop_ham_p0": ham,
            "diag_t700_max_hop_ham_p0": round(max(ham), 6),
        })
    screen64_transmitting.sort(key=lambda x: x["diag_t700_max_hop_ham_p0"])
    print(f"  Transmitting+killing rules out of 64: {len(screen64_transmitting)}", flush=True)
    for row in screen64_transmitting:
        print(f"    {tuple(row['sector_rules'])} | arr={row['arrival_t_p0']} | max_ham={row['diag_t700_max_hop_ham_p0']:.6f} | ham={row['diag_t700_hop_ham_p0']}", flush=True)

    # Step 2: Full multi-phase evaluation of 8 featured configurations
    featured = [
        ("Pure_30x6_Base8",          (30, 30, 30, 30, 30, 30), base8_ops),
        ("Mix_4_2_alt_Base8",        (30, 30, 86, 30, 30, 86), base8_ops),
        ("Mix_4_2_alt_InterHop10",   (30, 30, 86, 30, 30, 86), ihop10_ops),
        ("Mix_4_2_alt_FullSinks19",  (30, 30, 86, 30, 30, 86), full_sink19_ops),
        ("Mix_5_1_sec2_FullSinks19", (30, 30, 86, 30, 30, 30), full_sink19_ops),
        ("Mix_4_2_s24_FullSinks19",  (30, 30, 86, 30, 86, 30), full_sink19_ops),
        ("Mix_3_3_s125_FullSinks19", (30, 86, 86, 30, 30, 86), full_sink19_ops),
        ("Mix_2_4_s1245_FullSinks19",(30, 86, 86, 30, 86, 86), full_sink19_ops),
    ]

    print("\n=== PHASE 11 EXP 1b: FULL MULTI-PHASE PRODUCTION & DIAGNOSTIC SOURCE-CUT VERIFICATION ===", flush=True)
    results = {}
    csv_rows = []
    for cname, tup, ops in featured:
        spec = [o[0] for o in ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        hc.assert_exact_partition([y_bg, spec], H, 128)
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)

        msk = np.tile(alt_m, (H, 1))
        sm = hc.make_sector_mask(W, tup)
        for h in bus:
            msk[h, :] = sm

        # 1. Production NOT(0) (4 pO phases)
        not0_pass = 0
        min_blk_0 = 1.0
        for pO in range(4):
            g = np.tile(crystal, (H, 1))
            g[hOut] = S_phases[pO].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_prod):
                if t >= T_prod - tail_len:
                    tail[t - (T_prod - tail_len)] = g
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            st = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            if st == "S":
                not0_pass += 1
            min_blk_0 = min(min_blk_0, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))

        # 2. Production NOT(1) (16 (pA, pO) phases)
        not1_pass = 0
        prod_cls = {}
        max_bp_A = 0.0
        min_blk_1 = 1.0
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = hc.shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                for t in range(T_prod):
                    he = float(np.mean(g[hA] != ref_A[pA][t]))
                    if he > max_bp_A:
                        max_bp_A = he
                    if t >= T_prod - tail_len:
                        tail[t - (T_prod - tail_len)] = g
                    g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                st = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                prod_cls[st] = prod_cls.get(st, 0) + 1
                if st != "S":
                    not1_pass += 1
                min_blk_1 = min(min_blk_1, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))

        # 3. True forward arrival (4 distinct pA phases, hOut = crystal)
        fwd_n = 0
        fwd_ts = []
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = hc.shift1d(S_phases[pA], 2 * W)
            ta = None
            for t in range(T_prod):
                if ta is None and np.any(g[bus[-1]] != crystal):
                    ta = t
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            if ta is not None:
                fwd_n += 1
                fwd_ts.append(ta)

        # 4. [DIAGNOSTIC CONTROL] Source reset at t_cut=160, eval through T_diag=900 (4 pA phases)
        diag_p1_sum = np.zeros(4, dtype=np.float64)
        diag_ham_sum = np.zeros(4, dtype=np.float64)
        diag_exact_ext = 0
        diag_t_exts = []
        diag_per_phase_ham = []
        diag_residual_cells = []
        min_blk_d = 1.0
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = hc.shift1d(S_phases[pA], 2 * W)
            tail_b = np.zeros((tail_len, 4, N), dtype=np.uint8)
            t_ext = None
            for t in range(T_diag):
                if t == t_cut:
                    g[hA] = crystal.copy()
                if t > t_cut and t_ext is None and np.all(g[bus] == crystal[None, :]):
                    t_ext = t
                if t >= T_diag - tail_len:
                    tail_b[t - (T_diag - tail_len)] = g[bus]
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            p1_h = [float(np.mean(tail_b[1:, hi] == tail_b[:-1, hi])) for hi in range(4)]
            ham_h = [float(np.mean(g[bus[hi]] != crystal)) for hi in range(4)]
            res_c = int(np.sum(g[bus] != crystal[None, :]))
            diag_p1_sum += np.array(p1_h)
            diag_ham_sum += np.array(ham_h)
            diag_per_phase_ham.append([round(x, 6) for x in ham_h])
            diag_residual_cells.append(res_c)
            if res_c == 0:
                diag_exact_ext += 1
            diag_t_exts.append(t_ext)
            min_blk_d = min(min_blk_d, float(np.mean(g[bulk_h] == crystal[None, :])))

        min_blk = min(min_blk_0, min_blk_1, min_blk_d)
        assert max_bp_A == 0.0, f"{cname}: bp_A={max_bp_A}"
        assert min_blk == 1.0, f"{cname}: bulk={min_blk}"

        mean_p1 = [round(float(x / 4.0), 4) for x in diag_p1_sum]
        mean_ham = [round(float(x / 4.0), 6) for x in diag_ham_sum]
        mean_bus_xtal_pct = round(100.0 * (1.0 - float(np.mean(diag_ham_sum / 4.0))), 4)
        mean_fwd_t = round(float(np.mean(fwd_ts)), 2) if fwd_ts else None

        results[cname] = {
            "sector_rules": list(tup),
            "n_specialized_junctions": len(ops),
            "production_in_lattice": {
                "not0_pass": not0_pass,
                "not0_total": 4,
                "not1_pass": not1_pass,
                "not1_total": 16,
                "not1_classes": prod_cls,
                "true_fwd_arr": fwd_n,
                "true_fwd_arr_total": 4,
                "true_fwd_mean_arrival_t": mean_fwd_t,
                "max_backprop_ham_A": round(max_bp_A, 6),
                "min_bulk_d3_lock": round(min(min_blk_0, min_blk_1), 5),
            },
            "diagnostic_source_reset_t160": {
                "is_diagnostic_control": True,
                "t_cut": t_cut,
                "T_diag": T_diag,
                "n_trials": 4,
                "exact_full_4hop_crystal_ext": diag_exact_ext,
                "t_full_ext_per_phase": diag_t_exts,
                "residual_bus_cells_of_1152": diag_residual_cells,
                "mean_bus_crystal_pct": mean_bus_xtal_pct,
                "mean_hop_p1_lock": mean_p1,
                "mean_hop_ham_to_crystal": mean_ham,
                "per_phase_hop_ham": diag_per_phase_ham,
                "min_bulk_d3_lock": round(min_blk_d, 5),
            },
        }
        csv_rows.append({
            "config": cname,
            "sector_rules": "".join("3" if r == 30 else "8" for r in tup),
            "n_spec_junc": len(ops),
            "not0_pass": f"{not0_pass}/4",
            "not1_pass": f"{not1_pass}/16",
            "true_fwd_arr": f"{fwd_n}/4",
            "fwd_mean_t": str(mean_fwd_t),
            "prod_classes": json.dumps(prod_cls, sort_keys=True),
            "max_bp_A": f"{max_bp_A:.6f}",
            "bulk_d3": f"{min_blk:.5f}",
            "diag_exact_4hop_ext": f"{diag_exact_ext}/4",
            "diag_bus_crystal_pct": f"{mean_bus_xtal_pct:.4f}",
            "diag_residual_cells": json.dumps(diag_residual_cells),
            "diag_mean_hop_p1": json.dumps(mean_p1),
            "diag_mean_hop_ham": json.dumps(mean_ham),
        })
        print(
            f"  {cname:26s} | NOT0={not0_pass}/4 NOT1={not1_pass:2d}/16 fwd={fwd_n}/4({mean_fwd_t}) "
            f"| diag_ext={diag_exact_ext}/4 xtal={mean_bus_xtal_pct:7.3f}% res={diag_residual_cells} "
            f"| p1={mean_p1} | bp={max_bp_A:.6f} blk={min_blk:.5f}",
            flush=True,
        )

    payload = {
        "experiment": "Phase 11 Exp 1 — Full 4-Hop Self-Extinguishing Wires via Asymmetric Cladding Echo Sinks",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128, "bulk_d3_count": len(bulk_h)},
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": ["diagnostic_source_reset_t160 (g[hA]=crystal at t=160, eval t=900)"],
            "T_prod": T_prod,
            "T_diag": T_diag,
            "t_cut": t_cut,
            "tail_len": tail_len,
        },
        "exhaustive_64_rule_screen_with_full_sinks19": {
            "total_rules_tested": 64,
            "transmitting_and_killing_count": len(screen64_transmitting),
            "transmitting_and_killing_rules": screen64_transmitting,
            "all_64_rules_guardrails": screen64_all,
            "max_backprop_ham_A_over_all_64": round(max(r["max_backprop_ham_A"] for r in screen64_all), 6),
            "min_bulk_d3_lock_over_all_64": round(min(r["min_bulk_d3_lock"] for r in screen64_all), 5),
        },
        "featured_configurations": results,
    }
    (DATA / "exp1_full_damp_fuse.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp1_full_damp_fuse.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    with (DATA / "exp1a_64_rule_screen.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["sector_rules", "arrival_t_p0", "hOut_state_p0", "max_backprop_ham_A", "min_bulk_d3_lock"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in screen64_all:
            w.writerow({
                "sector_rules": "".join("3" if r == 30 else "8" for r in row["sector_rules"]),
                "arrival_t_p0": "" if row["arrival_t_p0"] is None else row["arrival_t_p0"],
                "hOut_state_p0": row["hOut_state_p0"],
                "max_backprop_ham_A": f"{row['max_backprop_ham_A']:.6f}",
                "min_bulk_d3_lock": f"{row['min_bulk_d3_lock']:.5f}",
            })
    print("\nSaved exp1_full_damp_fuse.json and exp1_full_damp_fuse.csv", flush=True)


if __name__ == "__main__":
    run_exp1()
