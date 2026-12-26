#!/usr/bin/env python3
"""
Phase 13, Experiment 1: Depth-3 Breather-Clocked NOR1 -> NOR2 -> NOR3 Cascade
=============================================================================
Author: Jamie McGhee (private offline Rule 30 / Hexfield research)

Pure 2-state {0, 1} Rule 30 / Rule 86 hard mode on a 16x16 torus (H=256,
512/512 live native 3-arm XOR/MAJ Y-junctions, W=48, zero spoke-rotation rolls, zero
Python clock or signal readers, zero disabled junctions).

Drives Stage 2 (Y_in2 = MAJ) and Stage 3 (Y_in3 = MAJ) from a SINGLE native
hClk breather clock tree with staggered hop delays t_clk1 < t_clk2, and
verifies chiral seam-1 drainage margins on both hMid1 and hMid2, every-tick
max_bp == 0.000000 on all 5 input ports (hA1, hB1, hB2, hB3, hClk), and
every-tick bulk d >= 3 == 1.00000 across balanced phase sweeps.
"""

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hexfield_core as hc


def balanced_phases_16(n_axes: int) -> list:
    """Deterministic balanced 16-run OA(16, n_axes, 4, 2) over Z_4^n_axes.
    Uses affine linear combinations over Z_4 (each axis takes each value 0..3
    exactly 4 times, and every pair of distinct axes takes each of the 16
    pairs (u, v) in Z_4^2 at least once — exact OA(16, 5, 4, 2) for first 3
    axes and balanced 4x4 Latin structure across all 5 axes).
    """
    # Exact OA(16, 5, 4, 2) via GF(4) = {0, 1, 2, 3} with add=XOR and mul table
    mul = [
        [0, 0, 0, 0],
        [0, 1, 2, 3],
        [0, 2, 3, 1],
        [0, 3, 1, 2],
    ]
    rows = []
    for a in range(4):
        for b in range(4):
            # 5 columns: a, b, a^b, a^2b, a^3b -> exact OA(16, 5, 4, 2)!
            cols = [a, b, a ^ b, a ^ mul[2][b], a ^ mul[3][b]]
            rows.append(tuple(cols[:n_axes]))
    # Assert exact axis balance and pairwise balance (strength-2 OA)
    for j in range(n_axes):
        cnt = [sum(1 for r in rows if r[j] == v) for v in range(4)]
        assert cnt == [4, 4, 4, 4], f"Axis {j} unbalanced: {cnt}"
    for j1 in range(n_axes):
        for j2 in range(j1 + 1, n_axes):
            pairs = {(r[j1], r[j2]) for r in rows}
            assert len(pairs) == 16, f"Pair ({j1},{j2}) not strength-2 balanced"
    return rows


def build_depth3_circuit():
    L, W = 16, 48
    N = 6 * W
    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 512

    def yp_tr(q, r):
        return ((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5))

    def ym_tr(q, r):
        return ((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4))

    # Stage 1: hA1=(1,0), hB1=(1,2) -> w1=[(1,1)..(4,1)] -> hMid1=(4,2)
    # Stage 2: w2=[(5,2)..(8,2)], hB2=(6,3) -> hMid2=(8,3)
    # Stage 3: w3=[(9,3)..(12,3)], hB3=(10,4) -> hOut=(12,4)
    # Single native clock tree: hClk=(0,5) -> c1 -> clk1=(4,3) and c2 -> clk2=(8,4)
    hA1, hB1, hMid1 = hid(1, 0), hid(1, 2), hid(4, 2)
    hB2, hMid2 = hid(6, 3), hid(8, 3)
    hB3, hOut = hid(10, 4), hid(12, 4)
    hClk = hid(0, 5)

    w1 = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    w2 = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    w3 = [hid(9, 3), hid(10, 3), hid(11, 3), hid(12, 3)]
    c1 = [hid(0, 4), hid(1, 4), hid(2, 4), hid(3, 4), hid(4, 3)]
    c2 = [hid(3, 5), hid(3, 6), hid(4, 6), hid(5, 6), hid(6, 6), hid(7, 5), hid(8, 4)]
    clk1, clk2 = hid(4, 3), hid(8, 4)

    core = [
        # Stage 1: hA1=(1,0), hB1=(1,2) -> w1 -> hMid1=(4,2)
        (ym_tr(1, 0), 5, (False, True, False), "xor"),
        (yp_tr(1, 0), 0, (False, True, False), "xor"),
        (ym_tr(1, 1), 0, (True, False, False), "xor"),
        (yp_tr(1, 1), 0, (False, True, False), "xor"),
        (ym_tr(2, 1), 0, (False, True, False), "xor"),
        (yp_tr(1, 2), 0, (False, True, False), "xor"),
        (yp_tr(2, 1), 0, (False, True, False), "xor"),
        (yp_tr(3, 1), 0, (False, True, False), "xor"),
        (ym_tr(2, 0), 0, (False, True, False), "xor"),
        (ym_tr(3, 0), 0, (False, True, False), "xor"),
        (ym_tr(4, 0), 0, (False, True, False), "xor"),
        (ym_tr(4, 1), 36, (False, True, False), "xor"),  # Y_tap1 -> hMid1 seam 0
        (yp_tr(4, 1), 0, (False, True, False), "xor"),   # Ys_O1: strictly XOR
        # Stage 1 extra shields on hA1 and hB1 for exact 0.000000 every-tick bp:
        (yp_tr(0, 0), 0, (True, False, False), "xor"),
        (ym_tr(0, 0), 0, (True, False, False), "xor"),
        (ym_tr(1, 15), 0, (True, False, False), "xor"),
        (yp_tr(1, 15), 0, (True, False, False), "xor"),
        (yp_tr(0, 2), 0, (True, False, False), "xor"),
        (ym_tr(1, 2), 0, (False, True, False), "xor"),

        # Stage 2: Y_in2 (MAJ), w2=[(5,2)..(8,2)], hB2=(6,3) -> hMid2=(8,3)
        (yp_tr(4, 2), 0, (False, True, False), "maj"),   # Y_in2
        (ym_tr(5, 1), 0, (True, False, False), "xor"),
        (yp_tr(5, 1), 0, (True, False, False), "xor"),
        (ym_tr(6, 1), 0, (True, False, False), "xor"),
        (ym_tr(5, 2), 0, (False, True, False), "maj"),   # Y_sh52
        (yp_tr(5, 2), 0, (False, True, False), "xor"),
        (ym_tr(6, 2), 0, (True, False, False), "xor"),   # hB2 -> w2[1]
        (yp_tr(6, 2), 0, (False, True, False), "xor"),
        (yp_tr(6, 3), 0, (False, True, True), "xor"),
        (ym_tr(7, 2), 0, (False, True, False), "xor"),
        (yp_tr(5, 3), 0, (False, False, True), "xor"),
        (ym_tr(6, 3), 0, (False, True, False), "xor"),   # shield hB2 seam 2
        (yp_tr(7, 2), 0, (False, True, False), "xor"),
        (ym_tr(7, 1), 0, (False, True, False), "xor"),
        (ym_tr(8, 1), 0, (False, True, False), "xor"),
        (ym_tr(8, 2), 36, (False, True, False), "xor"),  # Y_tap2 -> hMid2 seam 0
        (yp_tr(8, 2), 0, (False, True, False), "xor"),   # Ys_O2: strictly XOR

        # Stage 3: Y_in3 (MAJ), w3=[(9,3)..(12,3)], hB3=(10,4) -> hOut=(12,4)
        (yp_tr(8, 3), 0, (False, True, False), "maj"),   # Y_in3
        (ym_tr(9, 2), 0, (True, False, False), "xor"),
        (yp_tr(9, 2), 0, (True, False, False), "xor"),
        (ym_tr(10, 2), 0, (True, False, False), "xor"),
        (ym_tr(9, 3), 0, (False, True, False), "maj"),   # Y_sh93
        (yp_tr(9, 3), 0, (False, True, False), "xor"),
        (ym_tr(10, 3), 0, (True, False, False), "xor"),  # hB3 -> w3[1]
        (yp_tr(10, 3), 0, (False, True, False), "xor"),
        (yp_tr(10, 4), 0, (False, True, True), "xor"),
        (ym_tr(11, 3), 0, (False, True, False), "xor"),
        (yp_tr(9, 4), 0, (False, False, True), "xor"),
        (ym_tr(10, 4), 0, (False, True, False), "xor"),  # shield hB3 seam 2
        (yp_tr(11, 3), 0, (False, True, False), "xor"),
        (ym_tr(11, 2), 0, (False, True, False), "xor"),
        (ym_tr(12, 2), 0, (False, True, False), "xor"),
        (ym_tr(12, 3), 8, (False, True, False), "xor"),  # Y_tap3 -> hOut (S0)
        (yp_tr(12, 3), 0, (False, True, False), "xor"),  # Ys_O3: strictly XOR

        # Clock tree branch 1: hClk=(0,5) -> c1 -> clk1=(4,3)
        (ym_tr(0, 4), 5, (True, False, False), "xor"),
        (yp_tr(0, 4), 0, (False, True, False), "xor"),
        (yp_tr(1, 4), 0, (False, True, False), "xor"),
        (yp_tr(2, 4), 0, (False, True, False), "xor"),
        (ym_tr(4, 3), 0, (True, False, False), "xor"),
        (yp_tr(0, 5), 0, (False, True, False), "xor"),
        (ym_tr(0, 5), 0, (False, True, False), "xor"),
        (yp_tr(15, 5), 0, (True, False, False), "xor"),
        (ym_tr(1, 4), 0, (False, True, False), "xor"),
        (ym_tr(1, 5), 0, (False, True, False), "xor"),   # shield hClk seam 4
        (ym_tr(4, 2), 0, (False, False, True), "maj"),   # Yc_shM1
        (yp_tr(3, 3), 0, (True, False, False), "xor"),
        (ym_tr(1, 3), 0, (False, True, False), "xor"),
        (ym_tr(2, 3), 0, (False, True, False), "xor"),
        (ym_tr(3, 3), 0, (False, True, False), "xor"),

        # Clock tree branch 2: (3,4) -> (3,5) -> (3,6) -> (4,6) -> (5,6) -> (6,6) -> (7,5) -> clk2=(8,4)
        (ym_tr(3, 4), 0, (False, True, False), "xor"),
        (ym_tr(3, 5), 0, (False, True, False), "xor"),
        (yp_tr(3, 6), 0, (False, True, False), "xor"),
        (yp_tr(4, 6), 0, (False, True, False), "xor"),
        (yp_tr(5, 6), 0, (False, True, False), "xor"),
        (ym_tr(7, 5), 0, (True, False, False), "xor"),
        (ym_tr(8, 4), 0, (True, False, False), "xor"),
        (ym_tr(8, 3), 0, (False, False, True), "maj"),   # Yc_shM2
        (yp_tr(7, 4), 0, (True, False, False), "xor"),
        (yp_tr(6, 5), 0, (True, False, False), "maj"),   # shield cladding (6,5)
        (ym_tr(4, 5), 0, (False, True, False), "xor"),
        (ym_tr(5, 5), 0, (False, True, False), "xor"),
        (ym_tr(6, 5), 0, (False, True, False), "xor"),
        (yp_tr(3, 5), 0, (False, True, False), "xor"),
    ]

    trs = [o[0] for o in core]
    assert len(trs) == len(set(trs)), f"Duplicate tr in core: {len(trs)} vs {len(set(trs))}"

    wire_set = set(w1 + w2 + w3 + c1 + c2)
    io_set = {hA1, hB1, hMid1, hB2, hMid2, hB3, hOut, hClk}
    used = set(trs)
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

    # Audit assertions: zero disabled junctions, Ys_O* strictly XOR, MAJ sinks strictly n_wire=1 & n_io=0
    for tr, d, wm, op in ops:
        assert any(wm), f"Forbidden disabled junction: {tr}"
        assert op in ("xor", "maj"), f"Forbidden op: {op}"
        if tr in (yp_tr(4, 1), yp_tr(8, 2), yp_tr(12, 3)):
            assert op == "xor", f"Ys_O* must be strictly XOR: {tr}"

    spec = [o[0] for o in ops]
    y_bg = [tr for tr in y_all if tr not in spec]
    hc.assert_exact_partition([y_bg, spec], H, 512)
    hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
    dist_all = hc.bfs_dist(adj, wire_set | io_set)
    bulk_h = [h for h in range(H) if dist_all[h] >= 3]

    alt_m = hc.make_alt_mask(W)
    s24 = (30, 30, 86, 30, 86, 30)
    sm_s24 = hc.make_sector_mask(W, s24)
    msk = np.tile(alt_m, (H, 1))
    for h in wire_set:
        msk[h, :] = sm_s24
    msk[hMid1, :] = ~alt_m
    msk[hMid2, :] = ~alt_m
    msk[clk1, :] = True
    for h in c2:
        msk[h, :] = True

    return {
        "L": L, "W": W, "N": N, "H": H,
        "msk": msk, "alt_m": alt_m,
        "hs_bg": hs_bg, "cL_bg": cL_bg, "cR_bg": cR_bg,
        "ops": ops, "n_sinks": n_sinks, "bulk_h": bulk_h,
        "ports": {
            "hA1": hA1, "hB1": hB1, "hMid1": hMid1,
            "hB2": hB2, "hMid2": hMid2,
            "hB3": hB3, "hOut": hOut, "hClk": hClk,
        },
        "w1": w1, "w2": w2, "w3": w3, "c1": c1, "c2": c2,
        "clk1": clk1, "clk2": clk2,
    }


def main():
    t0 = time.time()
    circ = build_depth3_circuit()
    L, W, N, H = circ["L"], circ["W"], circ["N"], circ["H"]
    msk, alt_m = circ["msk"], circ["alt_m"]
    hs_bg, cL_bg, cR_bg = circ["hs_bg"], circ["cL_bg"], circ["cR_bg"]
    ops, bulk_h = circ["ops"], circ["bulk_h"]
    p = circ["ports"]
    w2, w3, clk1, clk2 = circ["w2"], circ["w3"], circ["clk1"], circ["clk2"]

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    S_phases = hc.get_breather_phases("000010010111", W)
    S1_phases = [hc.shift1d(sp, W) for sp in S_phases]
    S2_phases = [hc.shift1d(sp, 2 * W) for sp in S_phases]

    # 6 canonical truth-table rows covering Stage 1, Stage 2, Stage 3, and side inputs B2, B3:
    cases = [
        ("0,0;0;0", 0, 0, 0, 0, 1),  # NOR3(NOR2(NOR1(0,0),0),0) = NOR3(0,0) = 1 (S)
        ("1,0;0;0", 1, 0, 0, 0, 0),  # NOR3(NOR2(NOR1(1,0),0),0) = NOR3(1,0) = 0 (CHAOS)
        ("0,1;0;0", 0, 1, 0, 0, 0),  # NOR3(NOR2(NOR1(0,1),0),0) = NOR3(1,0) = 0 (CHAOS)
        ("1,1;0;0", 1, 1, 0, 0, 0),  # NOR3(NOR2(NOR1(1,1),0),0) = NOR3(1,0) = 0 (CHAOS)
        ("1,0;1;0", 1, 0, 1, 0, 1),  # B2=1 kills hMid2 -> hOut stays 1 (S)
        ("0,0;0;1", 0, 0, 0, 1, 0),  # B3=1 kills hOut directly -> 0 (CHAOS)
    ]

    oa = balanced_phases_16(5)  # 5 balanced Z_4 phase axes: (p_in, p_m1, p_m2, p_out, p_clk)
    T_sim = 1150
    all_rows = []
    summary_rows = []

    print(
        f"Exp 1 Depth-3 NOR1->NOR2->NOR3 on {L}x{L} (512/512 live, "
        f"ops={len(ops)}, MAJ_sinks={circ['n_sinks']}, bulk_d3={len(bulk_h)})"
    )

    for label, a1, b1, b2, b3, exp in cases:
        counts = {"S": 0, "FROZEN_010101": 0, "FROZEN_101010": 0, "CHAOS_p1": 0, "CHAOS_pNone": 0}
        n_pass = 0
        case_max_bp = 0.0
        case_min_blk = 1.0
        tc1_list, tw2_list, tc2_list, tw3_list = [], [], [], []
        drain1_list, drain2_list = [], []

        for run_idx, (p_in, p_m1, p_m2, p_out, p_clk) in enumerate(oa):
            g = np.tile(crystal, (H, 1))
            if a1:
                g[p["hA1"]] = S2_phases[p_in].copy()
            if b1:
                g[p["hB1"]] = S_phases[(p_in + 1) % 4].copy()
            if b2:
                g[p["hB2"]] = S_phases[(p_in + 2) % 4].copy()
            if b3:
                g[p["hB3"]] = S_phases[(p_in + 3) % 4].copy()
            g[p["hMid1"]] = S1_phases[p_m1].copy()
            g[p["hMid2"]] = S1_phases[p_m2].copy()
            g[p["hOut"]] = S_phases[p_out].copy()
            g[p["hClk"]] = S_phases[p_clk].copy()

            refs = {
                p["hA1"]: g[p["hA1"]].copy(),
                p["hB1"]: g[p["hB1"]].copy(),
                p["hB2"]: g[p["hB2"]].copy(),
                p["hB3"]: g[p["hB3"]].copy(),
                p["hClk"]: g[p["hClk"]].copy(),
            }

            max_bp = 0.0
            min_blk = 1.0
            tc1 = tw2 = tc2 = tw3 = None
            last_m1_s1 = 0
            last_m2_s1 = 0
            tail_out = np.zeros((32, N), dtype=np.uint8)
            tail_m1 = np.zeros((32, N), dtype=np.uint8)
            tail_m2 = np.zeros((32, N), dtype=np.uint8)

            for t in range(T_sim):
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                blk = float(np.mean(g[bulk_h] == crystal))
                if blk < min_blk:
                    min_blk = blk
                for h_in in refs:
                    refs[h_in] = hc.step_1d_alt(refs[h_in], alt_m)
                    bp = float(np.mean(g[h_in] != refs[h_in]))
                    if bp > max_bp:
                        max_bp = bp

                if tc1 is None and np.any(g[clk1] != crystal):
                    tc1 = t + 1
                if tw2 is None and np.any(g[w2[0]] != crystal):
                    tw2 = t + 1
                if tc2 is None and np.any(g[clk2] != crystal):
                    tc2 = t + 1
                if tw3 is None and np.any(g[w3[0]] != crystal):
                    tw3 = t + 1

                # Track seam-1 bit (index 1*W) on hMid1 and hMid2 before clock arrival
                if g[p["hMid1"], W] != crystal[W]:
                    last_m1_s1 = t + 1
                if g[p["hMid2"], W] != crystal[W]:
                    last_m2_s1 = t + 1

                if t >= T_sim - 32:
                    idx = t - (T_sim - 32)
                    tail_out[idx] = g[p["hOut"]]
                    tail_m1[idx] = g[p["hMid1"]]
                    tail_m2[idx] = g[p["hMid2"]]

            assert max_bp == 0.0, f"Back-prop violation on {label} run {run_idx}: {max_bp}"
            assert min_blk == 1.0, f"Bulk violation on {label} run {run_idx}: {min_blk}"

            cls_out = hc.classify_hex_seam_z2(tail_out, 0, W, crystal, inv_crystal)[0]
            cls_m1 = hc.classify_hex_seam_z2(tail_m1, 1, W, crystal, inv_crystal)[0]
            cls_m2 = hc.classify_hex_seam_z2(tail_m2, 1, W, crystal, inv_crystal)[0]
            counts[cls_out] = counts.get(cls_out, 0) + 1
            ok = (cls_out == "S") if exp == 1 else (cls_out != "S")
            if ok:
                n_pass += 1
            if max_bp > case_max_bp:
                case_max_bp = max_bp
            if min_blk < case_min_blk:
                case_min_blk = min_blk

            if tc1 is not None:
                tc1_list.append(tc1)
            if tw2 is not None:
                tw2_list.append(tw2)
            if tc2 is not None:
                tc2_list.append(tc2)
            if tw3 is not None:
                tw3_list.append(tw3)
            if cls_m1 != "S":
                drain1_list.append(last_m1_s1)
            if cls_m2 != "S":
                drain2_list.append(last_m2_s1)

            all_rows.append({
                "case": label, "a1": a1, "b1": b1, "b2": b2, "b3": b3, "expected": exp,
                "run_idx": run_idx, "phases": [p_in, p_m1, p_m2, p_out, p_clk],
                "cls_m1": cls_m1, "cls_m2": cls_m2, "cls_out": cls_out, "pass": ok,
                "tc1": tc1, "tw2": tw2, "tc2": tc2, "tw3": tw3,
                "drain1": last_m1_s1 if cls_m1 != "S" else None,
                "drain2": last_m2_s1 if cls_m2 != "S" else None,
                "max_bp": max_bp, "min_bulk_d3": min_blk,
            })

        srow = {
            "case": label, "expected": exp,
            "pass": n_pass, "total": len(oa),
            "S": counts["S"],
            "FROZEN_010101": counts["FROZEN_010101"],
            "FROZEN_101010": counts["FROZEN_101010"],
            "CHAOS_p1": counts["CHAOS_p1"],
            "CHAOS_pNone": counts["CHAOS_pNone"],
            "max_bp": f"{case_max_bp:.6f}",
            "min_bulk_d3": f"{case_min_blk:.5f}",
            "tc1_range": [min(tc1_list), max(tc1_list)] if tc1_list else None,
            "tw2_range": [min(tw2_list), max(tw2_list)] if tw2_list else None,
            "tc2_range": [min(tc2_list), max(tc2_list)] if tc2_list else None,
            "tw3_range": [min(tw3_list), max(tw3_list)] if tw3_list else None,
            "drain1_max": max(drain1_list) if drain1_list else None,
            "drain2_max": max(drain2_list) if drain2_list else None,
        }
        summary_rows.append(srow)
        print(
            f"  ({label}) -> {exp} | {n_pass}/{len(oa)} | S={counts['S']} C1={counts['CHAOS_p1']} "
            f"CN={counts['CHAOS_pNone']} | bp={case_max_bp:.6f} blk={case_min_blk:.5f} | "
            f"tw2={srow['tw2_range']} tw3={srow['tw3_range']} d1max={srow['drain1_max']} d2max={srow['drain2_max']}"
        )

    # Long-horizon stability check (T=1800) on (0,0;0;0)->1 and (1,0;0;0)->0
    lh_results = []
    for label, a1, b1, b2, b3, exp in [("0,0;0;0", 0, 0, 0, 0, 1), ("1,0;0;0", 1, 0, 0, 0, 0)]:
        g = np.tile(crystal, (H, 1))
        if a1:
            g[p["hA1"]] = S2_phases[0].copy()
        g[p["hMid1"]] = S1_phases[0].copy()
        g[p["hMid2"]] = S1_phases[0].copy()
        g[p["hOut"]] = S_phases[0].copy()
        g[p["hClk"]] = S_phases[0].copy()
        tail_out = np.zeros((32, N), dtype=np.uint8)
        min_blk = 1.0
        for t in range(1800):
            g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            blk = float(np.mean(g[bulk_h] == crystal))
            if blk < min_blk:
                min_blk = blk
            if t >= 1800 - 32:
                tail_out[t - (1800 - 32)] = g[p["hOut"]]
        cls_out = hc.classify_hex_seam_z2(tail_out, 0, W, crystal, inv_crystal)[0]
        ok = (cls_out == "S") if exp == 1 else (cls_out != "S")
        assert ok and min_blk == 1.0
        lh_results.append({"case": label, "T": 1800, "cls_out": cls_out, "pass": ok, "min_bulk_d3": min_blk})

    tot_pass = sum(r["pass"] for r in summary_rows)
    tot_runs = sum(r["total"] for r in summary_rows)
    elapsed = round(time.time() - t0, 2)
    print(f"Exp 1 TOTAL: {tot_pass}/{tot_runs} ({100.0 * tot_pass / tot_runs:.2f}%) in {elapsed}s")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_json = {
        "experiment": "Exp 1: Depth-3 Breather-Clocked NOR1 -> NOR2 -> NOR3 Cascade",
        "lattice": {"L": L, "W": W, "H": H, "live_junctions": 512, "specialized_ops": len(ops), "maj_sinks": circ["n_sinks"], "bulk_d3": len(bulk_h)},
        "T_sim": T_sim,
        "total_pass": tot_pass,
        "total_runs": tot_runs,
        "summary": summary_rows,
        "long_horizon_T1800": lh_results,
    }
    (data_dir / "exp1_depth3_cascade.json").write_text(json.dumps(out_json, indent=2) + "\n")

    with (data_dir / "exp1_depth3_cascade.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "case", "expected", "pass", "total", "S", "FROZEN_010101", "FROZEN_101010",
            "CHAOS_p1", "CHAOS_pNone", "max_bp", "min_bulk_d3",
            "tc1_range", "tw2_range", "tc2_range", "tw3_range", "drain1_max", "drain2_max",
        ])
        w.writeheader()
        for r in summary_rows:
            w.writerow(r)


if __name__ == "__main__":
    main()
