#!/usr/bin/env python3
"""
Phase 12 Exp 3 — End-to-End All-In-Lattice Zero-Roll Breather-Clocked 2-Stage NOR->NOR Cascade (12x12)
======================================================================================================
12x12 hexagonal torus (W=48, N=288, 288/288 live native Y-junctions, 54 bulk d>=3 hexes).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO Python clock. ZERO manual mid-run bit flips.

Assembles the two Phase 12 breakthroughs into a single all-in-lattice 2-stage NOR -> NOR cascade:
  - Stage 1: hA1=(1,0), hB1=(1,2) -> w1=[(1,1),(2,1),(3,1),(4,1)] (Mix_4_2_s24, Y_inA1 d=5, full MAJ sinks)
             -> Y_tap1 (d=36) -> hMid=(4,2) (on ~alt_m, S1 spanning seams 0 & 1).
             When Stage 1 fires (A1=1 or B1=1), w1 kills S1 on hMid before t_clk ~ 296,
             leaving hMid seam 0 in CHAOS_p1 while seam 1 drains cleanly back to 010101 crystal.
  - Native Breather Clock: hClk=(0,5) -> c_bus=[(0,4),(1,4),(2,4),(3,4),(4,3)] (5-hop Mix_4_2_s24 + MAJ sinks)
             -> Y_in2 = MAJ(hMid=(4,2) seam 1, w2[0]=(5,2) seam 3, clk_end=(4,3) seam 5)
             (write_mask=(False, True, False), op="maj").
             Holds Stage 2 at 100% crystal until t ~ 296, completely eliminating the Stage-1/Stage-2 race!
  - Stage 2: w2=[(5,2),(6,2),(7,2),(8,2)] (Mix_4_2_s24 + MAJ sinks), hB2=(6,3) -> w2[1]=(6,2) -> hOut=(8,3).

Evaluated across ALL 5 truth-table cases with non-redundant phase designs:
  - NOR_NOR(0,0;0) [exp 0]: full-factorial 64 (pClk, pM, pO)
  - NOR_NOR(1,0;0) [exp 1]: balanced OA(64, 4, 4, 3) (pA1, pClk, pM, pO)
  - NOR_NOR(0,1;0) [exp 1]: balanced OA(64, 4, 4, 3) (pB1, pClk, pM, pO)
  - NOR_NOR(1,1;0) [exp 1]: balanced OA(64, 5, 4, 3) (pA1, pB1, pClk, pM, pO)
  - NOR_NOR(1,0;1) [exp 0, hB2 liveness]: balanced OA(64, 5, 4, 3) (pA1, pB2, pClk, pM, pO)
Plus a direct unclocked baseline comparison (Y_in2=XOR, hClk=crystal) on (0,0;0) [exact 16] and (1,0;0) [ff 64].
Computes and asserts every-tick max_bp == 0.000000 on ALL 4 input ports (hA1, hB1, hB2, hClk)
and every-tick min_bulk_d3_lock == 1.00000 on every run.
"""
import csv
import json
from pathlib import Path
import numpy as np
import hexfield_core as hc

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)


def gf4_mul(a: int, b: int) -> int:
    """Multiplication in GF(4) = GF(2)[x]/(x^2 + x + 1)."""
    res = 0
    for _ in range(2):
        if b & 1:
            res ^= a
        hi = a & 2
        a = (a << 1) & 3
        if hi:
            a ^= 3
        b >>= 1
    return res


def make_oa64_5():
    """
    Exact MDS linear orthogonal array OA(64, 5, 4, 3) over GF(4)^3:
    Every 3 columns contain all 64 triples exactly once; every axis has {0:16, 1:16, 2:16, 3:16}.
    """
    rows = []
    for x in range(4):
        for y in range(4):
            for z in range(4):
                c3 = x ^ y ^ z
                c4 = x ^ gf4_mul(2, y) ^ gf4_mul(3, z)
                rows.append((x, y, z, c3, c4))
    assert len(rows) == 64 and len(set(rows)) == 64
    for ax in range(5):
        assert {v: sum(1 for r in rows if r[ax] == v) for v in range(4)} == {0: 16, 1: 16, 2: 16, 3: 16}
    # Assert strength 3 on all 10 triples of columns
    for i in range(5):
        for j in range(i + 1, 5):
            for k in range(j + 1, 5):
                assert len({(r[i], r[j], r[k]) for r in rows}) == 64
    return rows


def run_exp3():
    L, W = 12, 48
    N = 6 * W
    T_sim = 720
    tail_len = 64

    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 288

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)
    s24 = (30, 30, 86, 30, 86, 30)

    hA1, hB1, hMid, hB2, hOut = hid(1, 0), hid(1, 2), hid(4, 2), hid(6, 3), hid(8, 3)
    w1 = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    w2 = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    hClk = hid(0, 5)
    c_bus = [hid(0, 4), hid(1, 4), hid(2, 4), hid(3, 4), hid(4, 3)]

    wire_set = set(w1 + w2 + c_bus)
    io_set = {hA1, hB1, hMid, hB2, hOut, hClk}
    dist_all = hc.bfs_dist(adj, wire_set | io_set)
    bulk_h = [h for h in range(H) if dist_all[h] >= 3]
    assert len(bulk_h) == 54

    # Precompute isolated reference trajectories for all 4 input ports
    ref_A = {}
    ref_B = {}
    for p in range(4):
        tA = np.zeros((T_sim, N), dtype=np.uint8)
        tB = np.zeros((T_sim, N), dtype=np.uint8)
        cA = hc.shift1d(S_phases[p], 2 * W)
        cB = S_phases[p].copy()
        for t in range(T_sim):
            tA[t] = cA
            tB[t] = cB
            cA = hc.step_1d_alt(cA, alt_m)
            cB = hc.step_1d_alt(cB, alt_m)
        ref_A[p] = tA
        ref_B[p] = tB

    # Stage 1 junctions
    Y_inA1 = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A1  = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB1 = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W1  = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B12 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B13 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap1 = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O1  = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))
    Y1_h12 = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    Y1_h23 = ((hid(3, 1), 1), (hid(4, 1), 3), (hid(3, 2), 5))
    Y1_m20 = ((hid(2, 0), 2), (hid(2, 1), 0), (hid(1, 1), 4))
    Y1_m30 = ((hid(3, 0), 2), (hid(3, 1), 0), (hid(2, 1), 4))
    Y1_m40 = ((hid(4, 0), 2), (hid(4, 1), 0), (hid(3, 1), 4))

    # Stage 2 junctions
    Y_in2  = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))
    Ys_M2  = ((hid(5, 1), 2), (hid(5, 2), 0), (hid(4, 2), 4))
    Ys_X1  = ((hid(5, 1), 1), (hid(6, 1), 3), (hid(5, 2), 5))
    Ys_X2  = ((hid(6, 1), 2), (hid(6, 2), 0), (hid(5, 2), 4))
    Y_sh52 = ((hid(5, 2), 2), (hid(5, 3), 0), (hid(4, 3), 4))
    Ys_W2  = ((hid(5, 2), 1), (hid(6, 2), 3), (hid(5, 3), 5))
    Y_inB2 = ((hid(6, 2), 2), (hid(6, 3), 0), (hid(5, 3), 4))
    Ys_B22 = ((hid(6, 2), 1), (hid(7, 2), 3), (hid(6, 3), 5))
    Ys_B23 = ((hid(6, 3), 1), (hid(7, 3), 3), (hid(6, 4), 5))
    Y_shB2a= ((hid(7, 2), 2), (hid(7, 3), 0), (hid(6, 3), 4))
    Y_shB2b= ((hid(5, 3), 1), (hid(6, 3), 3), (hid(5, 4), 5))  # shields hB2=(6,3) seam 3 -> bpB2 = 0.000000!
    Y2_h23 = ((hid(7, 2), 1), (hid(8, 2), 3), (hid(7, 3), 5))
    Y_tap2 = ((hid(8, 2), 2), (hid(8, 3), 0), (hid(7, 3), 4))
    Ys_O2  = ((hid(8, 2), 1), (hid(9, 2), 3), (hid(8, 3), 5))
    Y2_m71 = ((hid(7, 1), 2), (hid(7, 2), 0), (hid(6, 2), 4))
    Y2_m81 = ((hid(8, 1), 2), (hid(8, 2), 0), (hid(7, 2), 4))

    # Clock line junctions
    Yc_in  = ((hid(0, 4), 2), (hid(0, 5), 0), (hid(11, 5), 4))
    Yc_sA  = ((hid(0, 4), 1), (hid(1, 4), 3), (hid(0, 5), 5))
    Yc_12  = ((hid(1, 4), 1), (hid(2, 4), 3), (hid(1, 5), 5))
    Yc_23  = ((hid(2, 4), 1), (hid(3, 4), 3), (hid(2, 5), 5))
    Yc_34  = ((hid(4, 3), 2), (hid(4, 4), 0), (hid(3, 4), 4))
    Yc_sh1 = ((hid(0, 5), 1), (hid(1, 5), 3), (hid(0, 6), 5))
    Yc_sh2 = ((hid(0, 5), 2), (hid(0, 6), 0), (hid(11, 6), 4))
    Yc_sh3 = ((hid(11, 5), 1), (hid(0, 5), 3), (hid(11, 6), 5))
    Yc_sh4 = ((hid(1, 4), 2), (hid(1, 5), 0), (hid(0, 5), 4))
    Yc_shM = ((hid(4, 2), 2), (hid(4, 3), 0), (hid(3, 3), 4))
    Yc_p33 = ((hid(3, 3), 1), (hid(4, 3), 3), (hid(3, 4), 5))
    Yc_m13 = ((hid(1, 3), 2), (hid(1, 4), 0), (hid(0, 4), 4))
    Yc_m23 = ((hid(2, 3), 2), (hid(2, 4), 0), (hid(1, 4), 4))
    Yc_m33 = ((hid(3, 3), 2), (hid(3, 4), 0), (hid(2, 4), 4))

    def build_ops(clocked: bool):
        core = [
            (Y_inA1, 5,  (False, True, False), "xor"),
            (Ys_A1,  0,  (False, True, False), "xor"),
            (Y_inB1, 0,  (True, False, False), "xor"),
            (Ys_W1,  0,  (False, True, False), "xor"),
            (Ys_B12, 0,  (False, True, False), "xor"),
            (Ys_B13, 0,  (False, True, False), "xor"),
            (Y_tap1, 36, (False, True, False), "xor"),
            (Ys_O1,  0,  (False, True, False), "xor"),  # strictly XOR
            (Y1_h12, 0,  (False, True, False), "xor"),
            (Y1_h23, 0,  (False, True, False), "xor"),
            (Y1_m20, 0,  (False, True, False), "xor"),
            (Y1_m30, 0,  (False, True, False), "xor"),
            (Y1_m40, 0,  (False, True, False), "xor"),
            # Stage 2
            (Y_in2,  0,  (False, True, False), "maj" if clocked else "xor"),
            (Ys_M2,  0,  (True, False, False), "xor"),
            (Ys_X1,  0,  (True, False, False), "xor"),
            (Ys_X2,  0,  (True, False, False), "xor"),
            (Y_sh52, 0,  (False, True, False), "maj"),
            (Ys_W2,  0,  (False, True, False), "xor"),
            (Y_inB2, 0,  (True, False, False), "xor"),
            (Ys_B22, 0,  (False, True, False), "xor"),
            (Ys_B23, 0,  (False, True, True),  "xor"),
            (Y_shB2a,0,  (False, True, False), "xor"),
            (Y_shB2b,0,  (False, False, True), "xor"),
            (Y2_h23, 0,  (False, True, False), "xor"),
            (Y_tap2, 8,  (False, True, False), "xor"),
            (Ys_O2,  0,  (False, True, False), "xor"),  # strictly XOR
            (Y2_m71, 0,  (False, True, False), "xor"),
            (Y2_m81, 0,  (False, True, False), "xor"),
            # Clock
            (Yc_in,  5,  (True, False, False), "xor"),
            (Yc_sA,  0,  (False, True, False), "xor"),
            (Yc_12,  0,  (False, True, False), "xor"),
            (Yc_23,  0,  (False, True, False), "xor"),
            (Yc_34,  0,  (True, False, False), "xor"),
            (Yc_sh1, 0,  (False, True, False), "xor"),
            (Yc_sh2, 0,  (False, True, False), "xor"),
            (Yc_sh3, 0,  (True, False, False), "xor"),
            (Yc_sh4, 0,  (False, True, False), "xor"),
            (Yc_shM, 0,  (False, False, True), "maj"),
            (Yc_p33, 0,  (True, False, False), "xor"),
            (Yc_m13, 0,  (False, True, False), "xor"),
            (Yc_m23, 0,  (False, True, False), "xor"),
            (Yc_m33, 0,  (False, True, False), "xor"),
        ]
        used = {o[0] for o in core}
        ops = list(core)
        n_sinks = 0
        for tr in y_all:
            if tr in used:
                continue
            hs = {tr[0][0], tr[1][0], tr[2][0]}
            if len(hs & wire_set) == 1 and len(hs & io_set) == 0:
                ops.append((tr, 0, (True, True, True), "maj"))
                used.add(tr)
                n_sinks += 1
        # Verify hygiene on all MAJ cladding sinks and Ys_O1/Ys_O2
        for tr, _, wm, op in ops:
            if tr in (Ys_O1, Ys_O2):
                assert op == "xor"
            if op == "maj" and tr not in (Y_in2, Y_sh52, Yc_shM):
                hs = {tr[0][0], tr[1][0], tr[2][0]}
                assert len(hs & wire_set) == 1 and len(hs & io_set) == 0
        return ops, n_sinks

    ops_clk, n_sinks_clk = build_ops(True)
    ops_unc, n_sinks_unc = build_ops(False)
    spec_c = [o[0] for o in ops_clk]
    y_bg_c = [tr for tr in y_all if tr not in spec_c]
    hc.assert_exact_partition([y_bg_c, spec_c], H, 288)
    hs_c, cL_c, cR_c = hc.make_y_arrays(y_bg_c, W, 0)

    spec_u = [o[0] for o in ops_unc]
    y_bg_u = [tr for tr in y_all if tr not in spec_u]
    hc.assert_exact_partition([y_bg_u, spec_u], H, 288)
    hs_u, cL_u, cR_u = hc.make_y_arrays(y_bg_u, W, 0)

    msk = np.tile(alt_m, (H, 1))
    sm_s24 = hc.make_sector_mask(W, s24)
    for h in w1 + w2 + c_bus:
        msk[h, :] = sm_s24
    msk[hMid, :] = ~alt_m
    msk[c_bus[-1], :] = True

    oa5 = make_oa64_5()
    oa4 = [(r[0], r[1], r[2], r[3]) for r in oa5]
    ff64 = [(a, b, c) for a in range(4) for b in range(4) for c in range(4)]
    ex16 = [(a, b) for a in range(4) for b in range(4)]

    # Build exact test suite
    # Tuple: (arch_label, clocked, case_name, a1, b1, b2, exp_out, design_name, rows)
    # Row fields: (pA1, pB1, pB2, pClk, pM, pO)
    suite = [
        # Unclocked baseline contrast
        ("Unclocked_Baseline_12x12", False, "NOR_NOR_0_0_0_exp0", False, False, False, 0, "exact_16_pM_pO",
         [(0, 0, 0, 0, m, o) for m, o in ex16]),
        ("Unclocked_Baseline_12x12", False, "NOR_NOR_1_0_0_exp1", True,  False, False, 1, "full_factorial_64_pA1_pM_pO",
         [(a, 0, 0, 0, m, o) for a, m, o in ff64]),
        # Phase 12 All-In-Lattice Breather-Clocked MAJ Cascade (ALL 5 truth-table cases!)
        ("Phase12_BreatherClocked_MAJ_12x12", True, "NOR_NOR_0_0_0_exp0", False, False, False, 0, "full_factorial_64_pClk_pM_pO",
         [(0, 0, 0, c, m, o) for c, m, o in ff64]),
        ("Phase12_BreatherClocked_MAJ_12x12", True, "NOR_NOR_1_0_0_exp1", True,  False, False, 1, "balanced_OA64_4_pA1_pClk_pM_pO",
         [(a, 0, 0, c, m, o) for a, c, m, o in oa4]),
        ("Phase12_BreatherClocked_MAJ_12x12", True, "NOR_NOR_0_1_0_exp1", False, True,  False, 1, "balanced_OA64_4_pB1_pClk_pM_pO",
         [(0, b, 0, c, m, o) for b, c, m, o in oa4]),
        ("Phase12_BreatherClocked_MAJ_12x12", True, "NOR_NOR_1_1_0_exp1", True,  True,  False, 1, "balanced_OA64_5_pA1_pB1_pClk_pM_pO",
         [(a, b, 0, c, m, o) for a, b, c, m, o in oa5]),
        ("Phase12_BreatherClocked_MAJ_12x12", True, "NOR_NOR_1_0_1_exp0_hB2_live", True, False, True, 0, "balanced_OA64_5_pA1_pB2_pClk_pM_pO",
         [(a, 0, b2, c, m, o) for a, b2, c, m, o in oa5]),
    ]

    print("=== PHASE 12 EXP 3: ALL-IN-LATTICE BREATHER-CLOCKED 2-STAGE NOR->NOR CASCADE (12x12, 288/288 LIVE) ===", flush=True)
    res_all = {}
    csv_rows = []
    for alabel, clocked, cname, a1, b1, b2, exp_out, dname, rows in suite:
        ops = ops_clk if clocked else ops_unc
        hs, cL, cR = (hs_c, cL_c, cR_c) if clocked else (hs_u, cL_u, cR_u)
        n_pass = 0
        w2_ign = 0
        w2_ts = []
        clk_ts = []
        mid_cls, out_cls = {}, {}
        bpA = bpB1 = bpB2 = bpC = 0.0
        min_blk = 1.0

        for pA1, pB1, pB2, pClk, pM, pO in rows:
            g = np.tile(crystal, (H, 1))
            if a1:
                g[hA1] = hc.shift1d(S_phases[pA1], 2 * W)
            if b1:
                g[hB1] = S_phases[pB1].copy()
            if b2:
                g[hB2] = S_phases[pB2].copy()
            if clocked:
                g[hClk] = S_phases[pClk].copy()
            g[hMid] = hc.shift1d(S_phases[pM], 1 * W)
            g[hOut] = S_phases[pO].copy()

            tc = None
            tw = None
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_sim):
                blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                if blk < min_blk:
                    min_blk = blk
                heA = float(np.mean(g[hA1] != (ref_A[pA1][t] if a1 else crystal)))
                if heA > bpA:
                    bpA = heA
                heB1 = float(np.mean(g[hB1] != (ref_B[pB1][t] if b1 else crystal)))
                if heB1 > bpB1:
                    bpB1 = heB1
                heB2 = float(np.mean(g[hB2] != (ref_B[pB2][t] if b2 else crystal)))
                if heB2 > bpB2:
                    bpB2 = heB2
                heC = float(np.mean(g[hClk] != (ref_B[pClk][t] if clocked else crystal)))
                if heC > bpC:
                    bpC = heC
                if tc is None and np.any(g[c_bus[-1]] != crystal):
                    tc = t
                if tw is None and np.any(g[w2[0]] != crystal):
                    tw = t
                if t >= T_sim - tail_len:
                    tail[t - (T_sim - tail_len)] = g
                g = hc.step_torus_ops(g, msk, hs, cL, cR, ops, W)

            stm = hc.classify_hex_seam_z2(tail[:, hMid, :], 1, W, crystal, inv_crystal)[0]
            sto = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            mid_cls[stm] = mid_cls.get(stm, 0) + 1
            out_cls[sto] = out_cls.get(sto, 0) + 1
            if tc is not None:
                clk_ts.append(tc)
            if tw is not None:
                w2_ign += 1
                w2_ts.append(tw)
            if (exp_out == 1 and sto == "S") or (exp_out == 0 and sto != "S"):
                n_pass += 1

        assert bpA == 0.0, f"{alabel} {cname} bpA={bpA}"
        assert bpB1 == 0.0, f"{alabel} {cname} bpB1={bpB1}"
        assert bpB2 == 0.0, f"{alabel} {cname} bpB2={bpB2}"
        assert bpC == 0.0, f"{alabel} {cname} bpC={bpC}"
        assert min_blk == 1.0, f"{alabel} {cname} bulk={min_blk}"

        mt_clk = round(float(np.mean(clk_ts)), 2) if clk_ts else None
        mt_w2 = round(float(np.mean(w2_ts)), 2) if w2_ts else None
        res_all.setdefault(alabel, {})[cname] = {
            "design": dname,
            "n_trials": len(rows),
            "expected_out": exp_out,
            "pass": n_pass,
            "pass_pct": round(100.0 * n_pass / len(rows), 2),
            "w2_ignited": w2_ign,
            "mean_t_clk_end": mt_clk,
            "mean_t_w2_ign": mt_w2,
            "hMid_classes": mid_cls,
            "hOut_classes": out_cls,
            "max_bp_A1_every_tick": round(bpA, 6),
            "max_bp_B1_every_tick": round(bpB1, 6),
            "max_bp_B2_every_tick": round(bpB2, 6),
            "max_bp_Clk_every_tick": round(bpC, 6),
            "min_bulk_d3_every_tick": round(min_blk, 5),
        }
        csv_rows.append({
            "arch": alabel,
            "case": cname,
            "design": dname,
            "pass": f"{n_pass}/{len(rows)}",
            "w2_ign": f"{w2_ign}/{len(rows)}",
            "mean_t_clk": str(mt_clk),
            "mean_t_w2": str(mt_w2),
            "hMid": json.dumps(mid_cls, sort_keys=True),
            "hOut": json.dumps(out_cls, sort_keys=True),
            "bp_A1_B1_B2_Clk": f"{bpA:.6f}/{bpB1:.6f}/{bpB2:.6f}/{bpC:.6f}",
            "bulk_d3_every_tick": f"{min_blk:.5f}",
        })
        print(
            f"  {alabel:34s} | {cname:28s} | pass={n_pass:2d}/{len(rows):2d} | w2_ign={w2_ign:2d}/{len(rows):2d} "
            f"t_clk={str(mt_clk):>6s} t_w2={str(mt_w2):>6s} | mid={mid_cls} out={out_cls} | "
            f"bp={bpA:.6f}/{bpB1:.6f}/{bpB2:.6f}/{bpC:.6f} blk={min_blk:.5f}",
            flush=True,
        )

    payload = {
        "experiment": "Phase 12 Exp 3 — All-In-Lattice Zero-Roll Breather-Clocked 2-Stage NOR->NOR Cascade (12x12)",
        "lattice": {
            "L": L, "H": H, "W": W, "N": N,
            "native_junctions": 288, "live_junctions": 288,
            "bulk_d3_count": len(bulk_h),
            "specialized_junctions_clocked": len(ops_clk),
            "maj_cladding_sinks_clocked": n_sinks_clk,
        },
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_python_clock": True,
            "zero_manual_bit_flips": True,
            "T_sim": T_sim,
            "tail_len": tail_len,
            "every_tick_bulk_and_bp_asserted": True,
        },
        "results": res_all,
    }
    (DATA / "exp3_cascade_phase12.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp3_cascade_phase12.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp3_cascade_phase12.json and exp3_cascade_phase12.csv", flush=True)


if __name__ == "__main__":
    run_exp3()
