#!/usr/bin/env python3
"""
Phase 11 Exp 3 — End-to-End 10x10 2-Stage NOR->NOR Cascade Integration & Wire-2 Self-Extinction
===============================================================================================
10x10 hexagonal torus (W=48, N=288, 200/200 live native Y-junctions, 34 bulk d>=3 hexes).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice cascade runs.

Part 3a — Strictly In-Lattice Unclocked 10x10 2-Stage NOR->NOR Head-to-Head (T_sim=800):
  Compares 3 architectures across all 3 non-redundant truth-table designs:
    * NOR_NOR(0,0;0) [expected 0]: exact 16 (pM, pO) pairs
    * NOR_NOR(1,0;0) [expected 1]: full-factorial 64 (pA, pM, pO) triples
    * NOR_NOR(1,1;0) [expected 1]: genuine balanced OA(64,4,4,3) over (pA, pB, pM, pO)
  Architectures:
    1. Baseline_30x6_Cascade         (Pure Rule 30 wires, 18 directional diodes incl. Ys_B23)
    2. Phase10_Mix42_alt_Cascade     (Mix_4_2_alt (30,30,86,30,30,86) + 18 diodes: sector 5 blocks w2)
    3. Phase11_DampFuse_s24_Cascade  (Mix_4_2_s24 (30,30,86,30,86,30) + inter-hop diodes + MAJ cladding
                                      echo sinks: 38 specialized junctions, 200/200 live, Ys_O1 stays XOR)
  Asserts max_bp_A == max_bp_B1 == max_bp_B2 == 0.000000 and min_bulk_d3_lock == 1.00000 everywhere.

Part 3b — [DIAGNOSTIC CONTROL] Stage-1 Quench Wire-2 Self-Extinction Test (t_cut=160, T_diag=900):
  Externally resets hMid = crystal (010101) at t_cut=160 across 4 pM phases (with hA1=hB1=hB2=hOut=crystal)
  to isolate Wire-2 self-extinction on the 10x10 cascade without Stage-1 CHAOS_p1 drive:
  proves Phase11_DampFuse_s24_Cascade self-extinguishes Wire 2 cleanly back to crystal while
  Baseline_30x6_Cascade remains permanently chaotic.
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


def run_exp3():
    L, W = 10, 48
    N = 6 * W
    T_sim = 800
    T_diag = 900
    t_cut = 160
    tail_len = 64

    H, hid, y_plus, y_minus, adj = hc.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 200

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)

    w1 = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    w2 = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    hA1, hB1, hMid, hB2, hOut = hid(1, 0), hid(1, 2), hid(4, 2), hid(5, 3), hid(8, 3)

    dist_all = hc.bfs_dist(adj, set(w1 + w2 + [hA1, hB1, hMid, hB2, hOut]))
    bulk_h = [h for h in range(H) if dist_all[h] >= 3]
    assert len(bulk_h) == 34

    # Base 18 directional diodes (including Ys_B23)
    Y_inA1 = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A1  = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB1 = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W1  = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B12 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B13 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap1 = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O1  = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))
    Ys_X1  = ((hid(5, 1), 1), (hid(6, 1), 3), (hid(5, 2), 5))
    Ys_X2  = ((hid(6, 1), 2), (hid(6, 2), 0), (hid(5, 2), 4))
    Y_in2  = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))
    Ys_M2  = ((hid(5, 1), 2), (hid(5, 2), 0), (hid(4, 2), 4))
    Y_inB2 = ((hid(5, 2), 2), (hid(5, 3), 0), (hid(4, 3), 4))
    Ys_W2  = ((hid(5, 2), 1), (hid(6, 2), 3), (hid(5, 3), 5))
    Ys_B22 = ((hid(6, 2), 2), (hid(6, 3), 0), (hid(5, 3), 4))
    Y_tap2 = ((hid(8, 2), 2), (hid(8, 3), 0), (hid(7, 3), 4))
    Ys_O2  = ((hid(8, 2), 1), (hid(9, 2), 3), (hid(8, 3), 5))
    Ys_B23 = ((hid(5, 3), 1), (hid(6, 3), 3), (hid(5, 4), 5))

    # Additional w1 & w2 inter-hop diodes + MAJ cladding echo sinks (Phase 11 Damp-Fuse)
    Y1_h12 = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    Y1_h23 = ((hid(3, 1), 1), (hid(4, 1), 3), (hid(3, 2), 5))
    Y1_m20 = ((hid(2, 0), 2), (hid(2, 1), 0), (hid(1, 1), 4))
    Y1_m30 = ((hid(3, 0), 2), (hid(3, 1), 0), (hid(2, 1), 4))
    Y1_m40 = ((hid(4, 0), 2), (hid(4, 1), 0), (hid(3, 1), 4))
    Y1_m50 = ((hid(5, 0), 2), (hid(5, 1), 0), (hid(4, 1), 4))
    Y1_p20 = ((hid(2, 0), 1), (hid(3, 0), 3), (hid(2, 1), 5))
    Y1_p30 = ((hid(3, 0), 1), (hid(4, 0), 3), (hid(3, 1), 5))
    Y1_p40 = ((hid(4, 0), 1), (hid(5, 0), 3), (hid(4, 1), 5))
    Y1_m31 = ((hid(3, 1), 2), (hid(3, 2), 0), (hid(2, 2), 4))
    Y1_p01 = ((hid(0, 1), 1), (hid(1, 1), 3), (hid(0, 2), 5))

    Y2_h12 = ((hid(6, 2), 1), (hid(7, 2), 3), (hid(6, 3), 5))
    Y2_h23 = ((hid(7, 2), 1), (hid(8, 2), 3), (hid(7, 3), 5))
    Y2_m71 = ((hid(7, 1), 2), (hid(7, 2), 0), (hid(6, 2), 4))
    Y2_m81 = ((hid(8, 1), 2), (hid(8, 2), 0), (hid(7, 2), 4))
    Y2_m91 = ((hid(9, 1), 2), (hid(9, 2), 0), (hid(8, 2), 4))
    Y2_p61 = ((hid(6, 1), 1), (hid(7, 1), 3), (hid(6, 2), 5))
    Y2_p71 = ((hid(7, 1), 1), (hid(8, 1), 3), (hid(7, 2), 5))
    Y2_p81 = ((hid(8, 1), 1), (hid(9, 1), 3), (hid(8, 2), 5))
    Y2_m72 = ((hid(7, 2), 2), (hid(7, 3), 0), (hid(6, 3), 4))

    ops_base18 = [
        (Y_inA1, 0, (False, True, False), "xor"),
        (Ys_A1,  0, (False, True, False), "xor"),
        (Y_inB1, 0, (True, False, False), "xor"),
        (Ys_W1,  0, (False, True, False), "xor"),
        (Ys_B12, 0, (False, True, False), "xor"),
        (Ys_B13, 0, (False, True, False), "xor"),
        (Y_tap1, 8, (False, True, False), "xor"),
        (Ys_O1,  0, (False, True, False), "xor"),
        (Ys_X1,  0, (True, False, False), "xor"),
        (Ys_X2,  0, (True, False, False), "xor"),
        (Y_in2,  0, (False, True, False), "xor"),
        (Ys_M2,  0, (True, False, False), "xor"),
        (Y_inB2, 0, (True, False, False), "xor"),
        (Ys_W2,  0, (False, True, False), "xor"),
        (Ys_B22, 0, (False, True, False), "xor"),
        (Y_tap2, 8, (False, True, False), "xor"),
        (Ys_O2,  0, (False, True, False), "xor"),
        (Ys_B23, 0, (False, True, True),  "xor"),
    ]

    ops_dampfuse38 = [
        (Y_inA1, 0, (False, True, False), "xor"),
        (Ys_A1,  0, (False, True, False), "xor"),
        (Y_inB1, 0, (True, False, False), "xor"),
        (Ys_W1,  0, (False, True, False), "xor"),
        (Ys_B12, 0, (False, True, False), "xor"),
        (Ys_B13, 0, (False, True, False), "xor"),
        (Y_tap1, 8, (False, True, False), "xor"),
        (Ys_O1,  0, (False, True, False), "xor"),  # never MAJ
        (Ys_X1,  0, (True, False, False), "xor"),
        (Ys_X2,  0, (False, True, False), "xor"),  # forward w2[0]->w2[1]
        (Y_in2,  0, (False, True, False), "xor"),
        (Ys_M2,  0, (True, False, False), "xor"),
        (Y_inB2, 0, (True, False, False), "xor"),
        (Ys_W2,  0, (False, True, False), "xor"),
        (Ys_B22, 0, (False, True, False), "xor"),
        (Y_tap2, 8, (False, True, False), "xor"),
        (Ys_O2,  0, (False, True, False), "xor"),
        (Ys_B23, 0, (False, True, True),  "xor"),
        # w1 inter-hop + cladding echo sinks
        (Y1_h12, 0, (False, True, False), "xor"),
        (Y1_h23, 0, (False, True, False), "xor"),
        (Y1_m20, 0, (False, True, False), "xor"),
        (Y1_m30, 0, (False, True, False), "xor"),
        (Y1_m40, 0, (False, True, False), "xor"),
        (Y1_m50, 0, (True, True, True),   "maj"),
        (Y1_p20, 0, (True, True, True),   "maj"),
        (Y1_p30, 0, (True, True, True),   "maj"),
        (Y1_p40, 0, (True, True, True),   "maj"),
        (Y1_m31, 0, (True, True, True),   "maj"),
        (Y1_p01, 0, (True, True, True),   "maj"),
        # w2 inter-hop + cladding echo sinks
        (Y2_h12, 0, (False, True, False), "xor"),
        (Y2_h23, 0, (False, True, False), "xor"),
        (Y2_m71, 0, (False, True, False), "xor"),
        (Y2_m81, 0, (False, True, False), "xor"),
        (Y2_m91, 0, (True, True, True),   "maj"),
        (Y2_p61, 0, (True, True, True),   "maj"),
        (Y2_p71, 0, (True, True, True),   "maj"),
        (Y2_p81, 0, (True, True, True),   "maj"),
        (Y2_m72, 0, (True, True, True),   "maj"),
    ]

    # Precompute isolated reference trajectories for hA1 (seam 2) and hB1 (seam 0)
    ref_A, ref_B = {}, {}
    for p in range(4):
        trA = np.zeros((T_sim, N), dtype=np.uint8)
        curA = hc.shift1d(S_phases[p], 2 * W)
        trB = np.zeros((T_sim, N), dtype=np.uint8)
        curB = S_phases[p].copy()
        for t in range(T_sim):
            trA[t] = curA
            curA = hc.step_1d_alt(curA, alt_m)
            trB[t] = curB
            curB = hc.step_1d_alt(curB, alt_m)
        ref_A[p] = trA
        ref_B[p] = trB

    # Exact phase designs (zero dummy-axis repetition!)
    pairs16 = [(m, o) for m in range(4) for o in range(4)]
    assert len(pairs16) == 16 and len(set(pairs16)) == 16
    ff64 = [(a, m, o) for a in range(4) for m in range(4) for o in range(4)]
    assert len(ff64) == 64 and len(set(ff64)) == 64
    oa64 = [(a, b, m, (-(a + b + m)) % 4) for a in range(4) for b in range(4) for m in range(4)]
    assert len(oa64) == 64 and len(set(oa64)) == 64
    for ax in range(4):
        assert {v: sum(1 for row in oa64 if row[ax] == v) for v in range(4)} == {0: 16, 1: 16, 2: 16, 3: 16}

    cases = [
        ("NOR_NOR_0_0_0_exp0", 0, 0, 0, "exact_16_pM_pO", [(None, None, m, o) for m, o in pairs16]),
        ("NOR_NOR_1_0_0_exp1", 1, 0, 1, "full_factorial_64_pA_pM_pO", [(a, None, m, o) for a, m, o in ff64]),
        ("NOR_NOR_1_1_0_exp1", 1, 1, 1, "balanced_OA64_pA_pB_pM_pO", oa64),
    ]

    archs = [
        ("Baseline_30x6_Cascade",        (30, 30, 30, 30, 30, 30), ops_base18),
        ("Phase10_Mix42_alt_Cascade",    (30, 30, 86, 30, 30, 86), ops_base18),
        ("Phase11_DampFuse_s24_Cascade", (30, 30, 86, 30, 86, 30), ops_dampfuse38),
    ]

    print("=== PHASE 11 EXP 3a: 10x10 2-STAGE NOR->NOR HEAD-TO-HEAD (200/200 LIVE) ===", flush=True)
    res_3a = {}
    csv_rows = []
    for aname, tup, ops in archs:
        spec = [o[0] for o in ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        hc.assert_exact_partition([y_bg, spec], H, 200)
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)

        msk = np.tile(alt_m, (H, 1))
        sm = hc.make_sector_mask(W, tup)
        for h in w1 + w2:
            msk[h, :] = sm

        res_3a[aname] = {"sector_rules": list(tup), "n_specialized_junctions": len(ops)}
        for case_name, a_on, b_on, exp_out, design, tuples in cases:
            cls_mid, cls_out = {}, {}
            n_pass, n_w2_ign = 0, 0
            max_bp_A = max_bp_B1 = max_bp_B2 = 0.0
            min_blk = 1.0
            hop_n = [0, 0, 0, 0]
            hop_sum = [0, 0, 0, 0]
            for pA, pB, pM, pO in tuples:
                g = np.tile(crystal, (H, 1))
                if a_on:
                    g[hA1] = hc.shift1d(S_phases[pA], 2 * W)
                if b_on:
                    g[hB1] = S_phases[pB].copy()
                g[hMid] = S_phases[pM].copy()
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                hop_t = [None, None, None, None]
                for t in range(T_sim):
                    ref_a1 = ref_A[pA][t] if a_on else crystal
                    heA = float(np.mean(g[hA1] != ref_a1))
                    if heA > max_bp_A:
                        max_bp_A = heA
                    ref_b1 = ref_B[pB][t] if b_on else crystal
                    heB1 = float(np.mean(g[hB1] != ref_b1))
                    if heB1 > max_bp_B1:
                        max_bp_B1 = heB1
                    heB2 = float(np.mean(g[hB2] != crystal))
                    if heB2 > max_bp_B2:
                        max_bp_B2 = heB2
                    for hi, hh in enumerate(w2):
                        if hop_t[hi] is None and np.any(g[hh] != crystal):
                            hop_t[hi] = t
                    if t >= T_sim - tail_len:
                        tail[t - (T_sim - tail_len)] = g
                    g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                if hop_t[-1] is not None:
                    n_w2_ign += 1
                for hi in range(4):
                    if hop_t[hi] is not None:
                        hop_n[hi] += 1
                        hop_sum[hi] += hop_t[hi]
                stm = hc.classify_hex_seam_z2(tail[:, hMid, :], 0, W, crystal, inv_crystal)[0]
                sto = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                cls_mid[stm] = cls_mid.get(stm, 0) + 1
                cls_out[sto] = cls_out.get(sto, 0) + 1
                if (sto == "S") if exp_out == 1 else (sto != "S"):
                    n_pass += 1
                min_blk = min(min_blk, float(np.mean(tail[:, bulk_h, :] == crystal[None, None, :])))

            assert max_bp_A == 0.0, f"{aname} {case_name} bpA={max_bp_A}"
            assert max_bp_B1 == 0.0, f"{aname} {case_name} bpB1={max_bp_B1}"
            assert max_bp_B2 == 0.0, f"{aname} {case_name} bpB2={max_bp_B2}"
            assert min_blk == 1.0, f"{aname} {case_name} bulk={min_blk}"

            n_tot = len(tuples)
            hop_mean = [round(hop_sum[i] / hop_n[i], 2) if hop_n[i] else None for i in range(4)]
            res_3a[aname][case_name] = {
                "n_trials": n_tot,
                "phase_design": design,
                "expected_out": exp_out,
                "pass_count": n_pass,
                "pass_pct": round(100.0 * n_pass / n_tot, 2),
                "w2_ignited": n_w2_ign,
                "w2_hop_arrived": hop_n,
                "w2_hop_mean_arrival_t": hop_mean,
                "hMid_classes": cls_mid,
                "hOut_classes": cls_out,
                "max_backprop_ham_A": round(max_bp_A, 6),
                "max_backprop_ham_B1": round(max_bp_B1, 6),
                "max_backprop_ham_B2": round(max_bp_B2, 6),
                "min_bulk_d3_lock": round(min_blk, 5),
            }
            csv_rows.append({
                "part": "3a_unclocked_cascade",
                "arch": aname,
                "case": case_name,
                "design": design,
                "pass": f"{n_pass}/{n_tot}",
                "w2_ign": f"{n_w2_ign}/{n_tot}",
                "w2_hop_means": json.dumps(hop_mean),
                "hMid": json.dumps(cls_mid, sort_keys=True),
                "hOut": json.dumps(cls_out, sort_keys=True),
                "bp_A_B1_B2": f"{max_bp_A:.6f}/{max_bp_B1:.6f}/{max_bp_B2:.6f}",
                "bulk_d3": f"{min_blk:.5f}",
            })
            print(
                f"  {aname:28s} | {case_name} | pass={n_pass:2d}/{n_tot} | w2_ign={n_w2_ign:2d}/{n_tot} "
                f"mean={hop_mean} | mid={cls_mid} out={cls_out} | bp=0/0/0 blk=1.0",
                flush=True,
            )

    # Part 3b: [DIAGNOSTIC CONTROL] Stage-1 Quench Wire-2 Self-Extinction Test (t_cut=160, T_diag=900)
    print("\n=== PHASE 11 EXP 3b: [DIAGNOSTIC CONTROL] STAGE-1 QUENCH WIRE-2 SELF-EXTINCTION (10x10) ===", flush=True)
    res_3b = {}
    for aname, tup, ops in [
        ("Baseline_30x6_Cascade",        (30, 30, 30, 30, 30, 30), ops_base18),
        ("Phase11_DampFuse_s24_Cascade", (30, 30, 86, 30, 86, 30), ops_dampfuse38),
    ]:
        spec = [o[0] for o in ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
        msk = np.tile(alt_m, (H, 1))
        sm = hc.make_sector_mask(W, tup)
        for h in w1 + w2:
            msk[h, :] = sm

        exact_ext = 0
        t_exts = []
        res_cells = []
        p1_sum = np.zeros(4, dtype=np.float64)
        ham_sum = np.zeros(4, dtype=np.float64)
        min_blk = 1.0
        max_bp_A = 0.0
        max_bp_B1 = 0.0
        max_bp_B2 = 0.0
        for pM in range(4):
            g = np.tile(crystal, (H, 1))
            g[hMid] = S_phases[pM].copy()
            tail_w2 = np.zeros((tail_len, 4, N), dtype=np.uint8)
            t_ext = None
            for t in range(T_diag):
                heA = float(np.mean(g[hA1] != crystal))
                heB1 = float(np.mean(g[hB1] != crystal))
                heB2 = float(np.mean(g[hB2] != crystal))
                if heA > max_bp_A:
                    max_bp_A = heA
                if heB1 > max_bp_B1:
                    max_bp_B1 = heB1
                if heB2 > max_bp_B2:
                    max_bp_B2 = heB2
                if t == t_cut:
                    g[hMid] = crystal.copy()
                if t > t_cut and t_ext is None and np.all(g[w2] == crystal[None, :]):
                    t_ext = t
                if t >= T_diag - tail_len:
                    tail_w2[t - (T_diag - tail_len)] = g[w2]
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            p1_h = [float(np.mean(tail_w2[1:, hi] == tail_w2[:-1, hi])) for hi in range(4)]
            ham_h = [float(np.mean(g[w2[hi]] != crystal)) for hi in range(4)]
            rc = int(np.sum(g[w2] != crystal[None, :]))
            p1_sum += np.array(p1_h)
            ham_sum += np.array(ham_h)
            res_cells.append(rc)
            if rc == 0:
                exact_ext += 1
            t_exts.append(t_ext)
            min_blk = min(min_blk, float(np.mean(g[bulk_h] == crystal[None, :])))
        assert min_blk == 1.0
        assert max_bp_A == 0.0, f"{aname} 3b bpA={max_bp_A}"
        assert max_bp_B1 == 0.0, f"{aname} 3b bpB1={max_bp_B1}"
        assert max_bp_B2 == 0.0, f"{aname} 3b bpB2={max_bp_B2}"
        mean_p1 = [round(float(x / 4.0), 4) for x in p1_sum]
        mean_ham = [round(float(x / 4.0), 6) for x in ham_sum]
        xtal_pct = round(100.0 * (1.0 - float(np.mean(ham_sum / 4.0))), 4)
        res_3b[aname] = {
            "is_diagnostic_control": True,
            "t_cut": t_cut,
            "T_diag": T_diag,
            "n_trials": 4,
            "exact_full_4hop_w2_crystal_ext": exact_ext,
            "t_full_ext_per_phase": t_exts,
            "residual_w2_cells_of_1152": res_cells,
            "mean_w2_crystal_pct": xtal_pct,
            "mean_w2_hop_p1_lock": mean_p1,
            "mean_w2_hop_ham_to_crystal": mean_ham,
            "min_bulk_d3_lock": round(min_blk, 5),
            "max_backprop_ham_A": round(max_bp_A, 6),
            "max_backprop_ham_B1": round(max_bp_B1, 6),
            "max_backprop_ham_B2": round(max_bp_B2, 6),
        }
        csv_rows.append({
            "part": "3b_diag_w2_quench",
            "arch": aname,
            "case": "DIAG_hMid_reset_t160",
            "design": "4_pM_phases",
            "pass": f"{exact_ext}/4 exact_ext",
            "w2_ign": f"xtal={xtal_pct:.4f}%",
            "w2_hop_means": json.dumps(mean_ham),
            "hMid": "reset_010101",
            "hOut": "crystal",
            "bp_A_B1_B2": f"{max_bp_A:.6f}/{max_bp_B1:.6f}/{max_bp_B2:.6f}",
            "bulk_d3": f"{min_blk:.5f}",
        })
        print(
            f"  {aname:28s} | exact_w2_ext={exact_ext}/4 | w2_xtal={xtal_pct:7.3f}% "
            f"| res_cells={res_cells} | p1={mean_p1} | ham={mean_ham}",
            flush=True,
        )

    payload = {
        "experiment": "Phase 11 Exp 3 — 10x10 2-Stage NOR->NOR Cascade Integration & Wire-2 Self-Extinction",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 200, "live_junctions": 200, "bulk_d3_count": len(bulk_h)},
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": ["part_3b_diag_w2_quench (g[hMid]=crystal at t=160, eval t=900)"],
            "T_sim": T_sim,
            "T_diag": T_diag,
            "t_cut": t_cut,
            "tail_len": tail_len,
        },
        "part_3a_unclocked_10x10_cascade": res_3a,
        "part_3b_diagnostic_w2_quench": res_3b,
    }
    (DATA / "exp3_cascade_integration.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp3_cascade_integration.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp3_cascade_integration.json and exp3_cascade_integration.csv", flush=True)


if __name__ == "__main__":
    run_exp3()
