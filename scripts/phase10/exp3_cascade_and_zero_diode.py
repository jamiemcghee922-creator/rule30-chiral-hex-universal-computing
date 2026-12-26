#!/usr/bin/env python3
"""
Phase 10 Exp 3 — Diode Minimization, Zero-Diode 60-deg Corner, & 10x10 2-Stage NOR->NOR Stress Test
====================================================================================================
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips. Completely unclocked. Bit-for-bit deterministic.

Part 3a — Diode-Count Minimization & Zero-Diode 60-deg Corner Integration (8x8, W=48, 128 Live):
  Tests 7 strictly in-lattice unclocked NOT-gate / wire-tap circuits across all 20 (A, pA, pO)
  phase combinations (4 silent NOT(0) + 16 active NOT(1)), establishing the exact minimum diode
  count for 20/20 (100%) truth-table pass with 0.000000 back-propagation:
    1. Baseline_Straight_8diodes (Phase 8 baseline)
    2. Reduced_Straight_5diodes (Y_inA, Ys_A, Ys_W, Y_tap, Ys_O — 3 diodes eliminated!)
    3. Reduced_Straight_4diodes (Y_inA, Ys_A, Y_tap, Ys_O — Ys_W removed)
    4. Reduced_Straight_2diodes (Y_inA, Ys_A only)
    5. ZeroDiode_Straight_0diodes (128/128 symmetric native junctions)
    6. ZeroDiode_60deg_Corner_0diodes (128/128 symmetric junctions on Bend_60_SW)
    7. Hybrid_60deg_Corner_2diodes (Y_inA, Ys_A + symmetric Bend_60_SW)

Part 3b — 10x10 (200 Live Native Junctions, 18 directional diodes including Ys_B23) 2-Stage NOR->NOR:
  Compares Baseline_30x6_Cascade vs BestMixed_4_2_alt with pure cladding MAJ anchors on hMid
  (Ys_O1 stays XOR). NOR_NOR(0,0;0) uses the exact 16 (pM, pO) pairs; NOR_NOR(1,0;0) is the
  full-factorial 64 (pA, pM, pO); NOR_NOR(1,1;0) uses the genuine balanced OA(64,4,4,3).
  Asserts max_bp_A = max_bp_B1 = max_bp_B2 = 0.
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


def run_part_3a():
    L = 8
    W = 48
    N = 6 * W
    T_sim = 560
    tail_len = 64

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = e1.make_alt_mask(W)
    S_phases = e1.get_breather_phases("000010010111", W)

    ref_A = {}
    ref_B = {}
    ref_xtal = np.tile(crystal, (T_sim, 1))
    for p in range(4):
        trj = np.zeros((T_sim, N), dtype=np.uint8)
        cur = e1._shift1d(S_phases[p], 2 * W)
        for t in range(T_sim):
            trj[t] = cur
            cur = e1.step_1d_alt(cur, alt_m)
        ref_A[p] = trj
        trb = np.zeros((T_sim, N), dtype=np.uint8)
        curb = S_phases[p].copy()  # B pads are seeded at seam 0
        for t in range(T_sim):
            trb[t] = curb
            curb = e1.step_1d_alt(curb, alt_m)
        ref_B[p] = trb

    hA = hid(1, 0)
    bus_st = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hOut_st = hid(4, 2)
    bus_60 = [hid(1, 1), hid(2, 1), hid(1, 2), hid(0, 3)]
    hOut_60 = hid(0, 4)

    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap_st = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O_st = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    configs_3a = [
        ("Baseline_Straight_8diodes", bus_st, hOut_st, [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
            (Y_inB, 0, (True, False, False), "xor"),
            (Ys_W, 0, (False, True, False), "xor"),
            (Ys_B2, 0, (False, True, False), "xor"),
            (Ys_B3, 0, (False, True, False), "xor"),
            (Y_tap_st, 8, (False, True, False), "xor"),
            (Ys_O_st, 0, (False, True, False), "xor"),
        ]),
        ("Reduced_Straight_5diodes", bus_st, hOut_st, [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
            (Ys_W, 0, (False, True, False), "xor"),
            (Y_tap_st, 8, (False, True, False), "xor"),
            (Ys_O_st, 0, (False, True, False), "xor"),
        ]),
        ("Reduced_Straight_4diodes", bus_st, hOut_st, [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
            (Y_tap_st, 8, (False, True, False), "xor"),
            (Ys_O_st, 0, (False, True, False), "xor"),
        ]),
        ("Reduced_Straight_2diodes", bus_st, hOut_st, [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
        ]),
        ("ZeroDiode_Straight_0diodes", bus_st, hOut_st, []),
        ("ZeroDiode_60deg_Corner_0diodes", bus_60, hOut_60, []),
        ("Hybrid_60deg_Corner_2diodes", bus_60, hOut_60, [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
        ]),
    ]

    print(f"=== PHASE 10 EXP 3a: DIODE MINIMIZATION & ZERO-DIODE 60-DEG CORNER (8x8, W={W}, 128 Live) ===", flush=True)
    res_3a = {}
    csv_3a = []

    for cname, bus, hOut, dir_ops in configs_3a:
        spec = [op[0] for op in dir_ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        e1.assert_exact_partition([y_bg, spec], H, 128)
        hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)

        mask_w = np.tile(alt_m, (H, 1))
        for h in bus:
            mask_w[h, :] = True

        dist_act = e1.bfs_dist(adj, set(bus + [hA, hOut]))
        bulk_h = [h for h in range(H) if dist_act[h] >= 3]

        not0_pass = 0
        not0_cls = {}
        min_blk_0 = 1.0
        for pO in range(4):
            g = np.tile(crystal, (H, 1))
            g[hOut] = S_phases[pO].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_sim):
                if t >= T_sim - tail_len:
                    tail[t - (T_sim - tail_len)] = g
                g = e1.step_torus_ops(g, mask_w, hs_bg, cL_bg, cR_bg, dir_ops, W)
            st = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            not0_cls[st] = not0_cls.get(st, 0) + 1
            if st == "S":
                not0_pass += 1
            min_blk_0 = min(min_blk_0, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))

        not1_pass = 0
        not1_arr = 0
        not1_cls = {}
        max_bp_A = 0.0
        min_blk_1 = 1.0
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = e1._shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                arrived = False
                for t in range(T_sim):
                    he = float(np.mean(g[hA] != ref_A[pA][t]))
                    if he > max_bp_A:
                        max_bp_A = he
                    if (not arrived) and np.any(g[bus[-1]] != crystal):
                        arrived = True
                    if t >= T_sim - tail_len:
                        tail[t - (T_sim - tail_len)] = g
                    g = e1.step_torus_ops(g, mask_w, hs_bg, cL_bg, cR_bg, dir_ops, W)
                if arrived:
                    not1_arr += 1
                st = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                not1_cls[st] = not1_cls.get(st, 0) + 1
                if st != "S":
                    not1_pass += 1
                min_blk_1 = min(min_blk_1, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))

        # True forward wire arrival: hA = S(pA), hOut = crystal (no breather that can
        # leak backward through a symmetric tap at t=1). 4 distinct pA phases.
        fwd_n = 0
        fwd_times = []
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = e1._shift1d(S_phases[pA], 2 * W)
            t_arr = None
            for t in range(T_sim):
                if t_arr is None and np.any(g[bus[-1]] != crystal):
                    t_arr = t
                g = e1.step_torus_ops(g, mask_w, hs_bg, cL_bg, cR_bg, dir_ops, W)
            if t_arr is not None:
                fwd_n += 1
                fwd_times.append(t_arr)
        vacuous_not1 = (not0_pass == 0)

        min_blk = min(min_blk_0, min_blk_1)
        assert min_blk == 1.0
        tot_pass = not0_pass + not1_pass
        res_3a[cname] = {
            "n_diodes": len(dir_ops),
            "diodes_eliminated_vs_baseline": 8 - len(dir_ops),
            "not0_pass": not0_pass,
            "not0_total": 4,
            "not0_classes": not0_cls,
            "not1_wire_arrived_with_hOut_S_confounded": not1_arr,
            "true_fwd_wire_arr": fwd_n,
            "true_fwd_wire_arr_total": 4,
            "true_fwd_wire_arr_of_16": fwd_n * 4,
            "true_fwd_wire_arr_of_16_total": 16,
            "true_fwd_note": "hOut is held at crystal, so only the 4 source phases pA are distinct. The /16 figure pairs each of those 4 phases with the 4 pO labels of the NOT(1) grid; pO is not an independent degree of freedom.",
            "true_fwd_mean_arrival_t": round(float(np.mean(fwd_times)), 2) if fwd_times else None,
            "not1_vacuous_stuck_at_0": vacuous_not1,
            "not1_pass": not1_pass,
            "not1_total": 16,
            "not1_classes": not1_cls,
            "total_pass": tot_pass,
            "total_trials": 20,
            "total_pass_pct": round(100.0 * tot_pass / 20.0, 2),
            "max_backprop_ham_A": round(max_bp_A, 6),
            "min_bulk_d3_lock": round(min_blk, 5),
        }
        csv_3a.append({
            "part": "3a_diode_min", "case": cname,
            "n_diodes": len(dir_ops),
            "pass_rate": f"{tot_pass}/20 ({100.0*tot_pass/20.0:.2f}%)",
            "detail": f"NOT0={not0_pass}/4 NOT1={not1_pass}/16 vacuous_stuck0={int(vacuous_not1)} true_fwd_arr={fwd_n}/4 t={round(float(np.mean(fwd_times)), 2) if fwd_times else 'None'}",
            "max_bp_A": f"{max_bp_A:.6f}",
            "bulk_d3": f"{min_blk:.5f}",
        })
        print(f"  {cname:30s} | diodes={len(dir_ops)} | pass={tot_pass:2d}/20 (NOT0={not0_pass}/4, NOT1={not1_pass}/16 vacuous={vacuous_not1}) | true_fwd={fwd_n}/4 t={fwd_times and round(float(np.mean(fwd_times)),2)} | bp_A={max_bp_A:.6f} | bulk={min_blk:.5f}", flush=True)

    return res_3a, csv_3a


def run_part_3b():
    L = 10
    W = 48
    N = 6 * W
    T_sim = 800
    tail_len = 64

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 200

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = e1.make_alt_mask(W)
    S_phases = e1.get_breather_phases("000010010111", W)

    # Verified Phase 8 zero-roll 10x10 2-stage NOR -> NOR floor plan (17 directional diodes, 200 live native junctions)
    w1 = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    w2 = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    hA1, hB1, hMid, hB2, hOut = hid(1, 0), hid(1, 2), hid(4, 2), hid(5, 3), hid(8, 3)

    Y_inA1 = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A1 = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB1 = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W1 = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B12 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B13 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap1 = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O1 = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))
    Ys_X1 = ((hid(5, 1), 1), (hid(6, 1), 3), (hid(5, 2), 5))
    Ys_X2 = ((hid(6, 1), 2), (hid(6, 2), 0), (hid(5, 2), 4))
    Y_in2 = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))
    Ys_M2 = ((hid(5, 1), 2), (hid(5, 2), 0), (hid(4, 2), 4))
    Y_inB2 = ((hid(5, 2), 2), (hid(5, 3), 0), (hid(4, 3), 4))
    Ys_W2 = ((hid(5, 2), 1), (hid(6, 2), 3), (hid(5, 3), 5))
    Ys_B22 = ((hid(6, 2), 2), (hid(6, 3), 0), (hid(5, 3), 4))
    Y_tap2 = ((hid(8, 2), 2), (hid(8, 3), 0), (hid(7, 3), 4))
    Ys_O2 = ((hid(8, 2), 1), (hid(9, 2), 3), (hid(8, 3), 5))
    # Stage-2 shield for hB2=(5,3): arm 0 is hB2. Write the two non-pad arms only,
    # so the junction stays live without overwriting hB2.
    Ys_B23 = ((hid(5, 3), 1), (hid(6, 3), 3), (hid(5, 4), 5))
    # Pure crystal-cladding junctions of hMid=(4,2), seams 2 and 3 (do not touch w1 or w2).
    Y_mid_s2 = ((hid(4, 2), 2), (hid(4, 3), 0), (hid(3, 3), 4))
    Y_mid_s3 = ((hid(3, 2), 1), (hid(4, 2), 3), (hid(3, 3), 5))

    spec_base = [
        Y_inA1, Ys_A1, Y_inB1, Ys_W1, Ys_B12, Ys_B13, Y_tap1, Ys_O1,
        Ys_X1, Ys_X2,
        Y_in2, Ys_M2, Y_inB2, Ys_W2, Ys_B22, Y_tap2, Ys_O2,
        Ys_B23,
    ]
    assert len(set(spec_base)) == 18
    for Y in spec_base:
        assert Y in y_all, f"Non-native junction {Y}"

    def build_cascade(cladding_maj: bool):
        extra = [Y_mid_s2, Y_mid_s3] if cladding_maj else []
        wire_hexes = set(w1 + w2)
        for Y in extra:
            hs = {arm[0] for arm in Y}
            assert hs.isdisjoint(wire_hexes), f"cladding anchor touches wire {Y}"
            assert hMid in hs
        spec = spec_base + extra
        y_bg = [tr for tr in y_all if tr not in spec]
        e1.assert_exact_partition([y_bg, spec], H, 200)
        hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)
        ops = [
            (Y_inA1, 0, (False, True, False), "xor"),
            (Ys_A1, 0, (False, True, False), "xor"),
            (Y_inB1, 0, (True, False, False), "xor"),
            (Ys_W1, 0, (False, True, False), "xor"),
            (Ys_B12, 0, (False, True, False), "xor"),
            (Ys_B13, 0, (False, True, False), "xor"),
            (Y_tap1, 8, (False, True, False), "xor"),
            (Ys_O1, 0, (False, True, False), "xor"),  # never MAJ
            (Ys_X1, 0, (True, False, False), "xor"),
            (Ys_X2, 0, (True, False, False), "xor"),
            (Y_in2, 0, (False, True, False), "xor"),
            (Ys_M2, 0, (True, False, False), "xor"),
            (Y_inB2, 0, (True, False, False), "xor"),
            (Ys_W2, 0, (False, True, False), "xor"),
            (Ys_B22, 0, (False, True, False), "xor"),
            (Y_tap2, 8, (False, True, False), "xor"),
            (Ys_O2, 0, (False, True, False), "xor"),
            (Ys_B23, 0, (False, True, True), "xor"),  # shield cladding arms, leave hB2
        ]
        if cladding_maj:
            ops.append((Y_mid_s2, 0, (True, False, False), "maj"))
            ops.append((Y_mid_s3, 0, (False, True, False), "maj"))
        for op in ops:
            assert any(op[2]), f"disabled junction {op[0]}"
        return hs_bg, cL_bg, cR_bg, ops, len(spec)

    dist_all = e1.bfs_dist(adj, set(w1 + w2 + [hA1, hB1, hMid, hB2, hOut]))
    bulk_h = [h for h in range(H) if dist_all[h] >= 3]

    ref_A = {}
    ref_B = {}
    for p in range(4):
        trj = np.zeros((T_sim, N), dtype=np.uint8)
        cur = e1._shift1d(S_phases[p], 2 * W)
        for t in range(T_sim):
            trj[t] = cur
            cur = e1.step_1d_alt(cur, alt_m)
        ref_A[p] = trj
        trb = np.zeros((T_sim, N), dtype=np.uint8)
        curb = S_phases[p].copy()  # B pads are seeded at seam 0
        for t in range(T_sim):
            trb[t] = curb
            curb = e1.step_1d_alt(curb, alt_m)
        ref_B[p] = trb

    # Exact balanced OA(64, 4, 4, 3): (pA, pB, pM, pO) with sum % 4 == 0
    oa64 = [(a, b, m, (-(a + b + m)) % 4) for a in range(4) for b in range(4) for m in range(4)]
    assert len(oa64) == 64
    for ax in range(4):
        counts = {v: sum(1 for row in oa64 if row[ax] == v) for v in range(4)}
        assert counts == {0: 16, 1: 16, 2: 16, 3: 16}

    mask_30 = np.tile(alt_m, (H, 1))
    for h in w1 + w2:
        mask_30[h, :] = True

    mask_42 = np.tile(alt_m, (H, 1))
    m42 = e1.make_sector_mask(W, (30, 30, 86, 30, 30, 86))
    for h in w1 + w2:
        mask_42[h, :] = m42

    cascades = [
        ("Baseline_30x6_Cascade", mask_30, False),
        ("BestMixed_4_2_alt_MAJ_Cascade", mask_42, True),
    ]

    # Genuine 4-active-breather OA(64,4,4,3) for NOR_NOR(1,1;0)
    oa64 = [(a, b, m, (-(a + b + m)) % 4) for a in range(4) for b in range(4) for m in range(4)]
    assert len(oa64) == 64 and len(set(oa64)) == 64
    for ax in range(4):
        counts = {v: sum(1 for row in oa64 if row[ax] == v) for v in range(4)}
        assert counts == {0: 16, 1: 16, 2: 16, 3: 16}

    pairs16 = [(m, o) for m in range(4) for o in range(4)]
    assert len(pairs16) == 16 and len(set(pairs16)) == 16
    ff64 = [(a, m, o) for a in range(4) for m in range(4) for o in range(4)]
    assert len(ff64) == 64 and len(set(ff64)) == 64

    cases = [
        ("NOR_NOR_0_0_0_exp0", 0, 0, 0, "exact_16_pM_pO", [(None, None, m, o) for m, o in pairs16]),
        ("NOR_NOR_1_0_0_exp1", 1, 0, 1, "full_factorial_64_pA_pM_pO", [(a, None, m, o) for a, m, o in ff64]),
        ("NOR_NOR_1_1_0_exp1", 1, 1, 1, "balanced_OA64_pA_pB_pM_pO", oa64),
    ]

    print("\n=== PHASE 10 EXP 3b: 10x10 2-STAGE NOR->NOR HEAD-TO-HEAD (200 Live, 18 Diodes) ===", flush=True)
    res_3b = {}
    csv_3b = []

    for cname, msk, cladding_maj in cascades:
        hs_bg, cL_bg, cR_bg, ops_c, n_dir = build_cascade(cladding_maj)
        res_3b[cname] = {"n_directional_junctions": n_dir, "cladding_maj_on_hMid": cladding_maj}
        for case_name, a_on, b_on, exp_out, design, tuples in cases:
            cls_mid = {}
            cls_out = {}
            n_pass = 0
            n_w2_ign = 0
            max_bp_A = 0.0
            max_bp_B1 = 0.0
            max_bp_B2 = 0.0
            min_blk = 1.0
            hop_arr_sum = [0, 0, 0, 0]
            hop_arr_n = [0, 0, 0, 0]
            for pA, pB, pM, pO in tuples:
                g = np.tile(crystal, (H, 1))
                if a_on:
                    g[hA1] = e1._shift1d(S_phases[pA], 2 * W)
                if b_on:
                    g[hB1] = S_phases[pB].copy()
                g[hMid] = S_phases[pM].copy()
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                w2_fired = False
                hop_t = [None, None, None, None]
                for t in range(T_sim):
                    if a_on:
                        he = float(np.mean(g[hA1] != ref_A[pA][t]))
                        if he > max_bp_A:
                            max_bp_A = he
                    ref_b1 = ref_B[pB][t] if b_on else crystal
                    hb1e = float(np.mean(g[hB1] != ref_b1))
                    if hb1e > max_bp_B1:
                        max_bp_B1 = hb1e
                    hb2e = float(np.mean(g[hB2] != crystal))
                    if hb2e > max_bp_B2:
                        max_bp_B2 = hb2e
                    for hi, hh in enumerate(w2):
                        if hop_t[hi] is None and np.any(g[hh] != crystal):
                            hop_t[hi] = t
                    if (not w2_fired) and hop_t[-1] is not None:
                        w2_fired = True
                    if t >= T_sim - tail_len:
                        tail[t - (T_sim - tail_len)] = g
                    g = e1.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops_c, W)
                if w2_fired:
                    n_w2_ign += 1
                for hi in range(4):
                    if hop_t[hi] is not None:
                        hop_arr_n[hi] += 1
                        hop_arr_sum[hi] += hop_t[hi]
                stm = e1.classify_hex_seam_z2(tail[:, hMid, :], 0, W, crystal, inv_crystal)[0]
                sto = e1.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                cls_mid[stm] = cls_mid.get(stm, 0) + 1
                cls_out[sto] = cls_out.get(sto, 0) + 1
                ok = (sto == "S") if exp_out == 1 else (sto != "S")
                if ok:
                    n_pass += 1
                min_blk = min(min_blk, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))
            assert max_bp_A == 0.0, f"{cname} {case_name} bpA {max_bp_A}"
            assert max_bp_B1 == 0.0, f"{cname} {case_name} bpB1 {max_bp_B1}"
            assert max_bp_B2 == 0.0, f"{cname} {case_name} bpB2 {max_bp_B2}"
            assert min_blk == 1.0
            n_tot = len(tuples)
            hop_mean = [round(hop_arr_sum[i] / hop_arr_n[i], 2) if hop_arr_n[i] else None for i in range(4)]
            res_3b[cname][case_name] = {
                "n_trials": n_tot,
                "phase_design": design,
                "expected_out": exp_out,
                "pass_count": n_pass,
                "pass_pct": round(100.0 * n_pass / n_tot, 2),
                "w2_ignited": n_w2_ign,
                "w2_hop_arrived": hop_arr_n,
                "w2_hop_mean_arrival_t": hop_mean,
                "hMid_classes": cls_mid,
                "hOut_classes": cls_out,
                "max_backprop_ham_A": round(max_bp_A, 6),
                "max_backprop_ham_B1": round(max_bp_B1, 6),
                "max_backprop_ham_B2": round(max_bp_B2, 6),
                "min_bulk_d3_lock": round(min_blk, 5),
            }
            csv_3b.append({
                "part": "3b_cascade", "case": f"{cname}__{case_name}",
                "n_diodes": n_dir,
                "pass_rate": f"{n_pass}/{n_tot} ({100.0*n_pass/n_tot:.2f}%)",
                "detail": f"design={design} w2_ign={n_w2_ign}/{n_tot} hops={hop_arr_n} mid={json.dumps(cls_mid, sort_keys=True)} out={json.dumps(cls_out, sort_keys=True)}",
                "max_bp_A": f"{max_bp_A:.6f}",
                "bulk_d3": f"{min_blk:.5f}",
            })
            print(f"  {cname:32s} | {case_name} | {design} | pass={n_pass:2d}/{n_tot} | w2_ign={n_w2_ign}/{n_tot} hops={hop_arr_n} mean={hop_mean} | mid={cls_mid} | out={cls_out} | bpA={max_bp_A:.6f} bpB1={max_bp_B1:.6f} bpB2={max_bp_B2:.6f} | bulk={min_blk:.5f}", flush=True)

    # Sector probe: which Rule-86 sector blocks Wire 2? Compare hop arrivals on NOR_NOR(0,0;0), pM=0,pO=0.
    print("\n--- Exp 3b sector probe (Wire-2 hop arrivals, hMid=S, inputs silent) ---", flush=True)
    sector_probe = {}
    probes = [
        ("mix_4_2_alt", (30, 30, 86, 30, 30, 86)),
        ("only_sector2_86", (30, 30, 86, 30, 30, 30)),
        ("only_sector5_86", (30, 30, 30, 30, 30, 86)),
        ("pure_30", (30, 30, 30, 30, 30, 30)),
    ]
    hs_bg, cL_bg, cR_bg, ops_c, n_dir = build_cascade(False)
    for pname, tup6 in probes:
        msk = np.tile(alt_m, (H, 1))
        sm = e1.make_sector_mask(W, tup6)
        for h in w1 + w2:
            msk[h, :] = sm
        g = np.tile(crystal, (H, 1))
        g[hMid] = S_phases[0].copy()
        g[hOut] = S_phases[0].copy()
        hop_t = [None, None, None, None]
        for t in range(T_sim):
            for hi, hh in enumerate(w2):
                if hop_t[hi] is None and np.any(g[hh] != crystal):
                    hop_t[hi] = t
            g = e1.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops_c, W)
        sector_probe[pname] = {"sector_rules": list(tup6), "w2_hop_arrival_t": hop_t}
        print(f"  {pname:18s} rules={tup6} hop_arr={hop_t}", flush=True)
    res_3b["sector_probe_wire2_hop_arrivals"] = sector_probe

    return res_3b, csv_3b, len(bulk_h)


def run_exp3():
    res_3a, csv_3a = run_part_3a()
    res_3b, csv_3b, bulk_10 = run_part_3b()
    payload = {
        "experiment": "Phase 10 Exp 3 — Diode Minimization, Zero-Diode 60-deg Corner, & 10x10 2-Stage NOR->NOR Stress Test",
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "unclocked": True,
            "live_junctions_3a": 128,
            "live_junctions_3b": 200,
            "bulk_d3_count_3b": bulk_10,
        },
        "part_3a_diode_minimization_and_60deg_corner": res_3a,
        "part_3b_10x10_cascade_head_to_head": res_3b,
    }
    (DATA / "exp3_cascade_and_zero_diode.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    all_rows = csv_3a + csv_3b
    with (DATA / "exp3_cascade_and_zero_diode.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print("\nSaved exp3_cascade_and_zero_diode.json and exp3_cascade_and_zero_diode.csv", flush=True)


if __name__ == "__main__":
    run_exp3()
