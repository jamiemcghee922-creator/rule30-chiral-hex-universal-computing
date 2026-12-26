#!/usr/bin/env python3
"""
Phase 13, Experiment 3: Composite Non-Linear Boolean Gate AND(A, B) = NOR(NOT A, NOT B)
                        & Torus-Footprint Analysis of 4-NOR XNOR vs 5-NOR XOR
=======================================================================================
Author: Jamie McGhee (private offline Rule 30 / Hexfield research)

Pure 2-state {0, 1} Rule 30 / Rule 86 hard mode on a 16x16 torus (H=256,
512/512 live native 3-arm XOR/MAJ Y-junctions, W=48, zero spoke-rotation rolls, zero
Python clock or signal readers, zero disabled junctions).

Verifies the complete 3-NOR composite Boolean gate AND(A, B) = NOR(NOT A, NOT B):
  - Stage 1A: hA -> wA (4 hops) -> h_nA = NOT(A) [~alt_m, S1]
  - Stage 1B: hB -> wB (4 hops) -> h_nB = NOT(B) [~alt_m, S1]
  - Single native hClk breather clock tree with in-lattice Fan-Out = 2
    driving both clk1A (Y_inA = MAJ) and clk1B (Y_inB = MAJ)
  - Stage 2: w_nA (horizontal s24) and w_nB (7-hop NE diagonal) merge into
    hOut = NOR(nA, nB) = AND(A, B) [alt_m, S0]
across ALL 4 truth-table rows (0,0)->0, (0,1)->0, (1,0)->0, (1,1)->1 x 16
strength-2 OA(16, 5, 4, 2) phase trials = 64 trials, asserting every-tick
max_bp == 0.000000 on hA, hB, hClk and every-tick bulk d >= 3 == 1.00000.

Also records the exact Boolean algebra & 16x16 torus-footprint limit:
  - 4-NOR topology g1=NOR(A,B), g2=NOR(A,g1), g3=NOR(B,g1), out=NOR(g2,g3)
    computes XNOR(A,B), NOT XOR(A,B).
  - True 1-bit XOR(A,B) at depth 3 requires 5 NOR gates (nA, nB, p1, p2, out),
    2 input fan-out=2 splitters, and 4 clock taps. Because the 3-NOR AND(A,B)
    circuit already occupies 197/256 hexes (77.0%) on 16x16 at d_wall >= 2
    (leaving 59 bulk d >= 3 hexes), a 5-NOR XOR at d_wall >= 2 exceeds the
    16x16 torus area and requires >= 20x20.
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
    mul = [
        [0, 0, 0, 0],
        [0, 1, 2, 3],
        [0, 2, 3, 1],
        [0, 3, 1, 2],
    ]
    rows = []
    for a in range(4):
        for b in range(4):
            cols = [a, b, a ^ b, a ^ mul[2][b], a ^ mul[3][b]]
            rows.append(tuple(cols[:n_axes]))
    for j in range(n_axes):
        cnt = [sum(1 for r in rows if r[j] == v) for v in range(4)]
        assert cnt == [4, 4, 4, 4]
    for j1 in range(n_axes):
        for j2 in range(j1 + 1, n_axes):
            assert len({(r[j1], r[j2]) for r in rows}) == 16
    return rows


def build_and_circuit():
    L, W = 16, 48
    N = 6 * W
    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 512

    def yp_tr(q, r):
        return ((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5))

    def ym_tr(q, r):
        return ((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4))

    hA, h_nA = hid(1, 0), hid(4, 2)
    hB, h_nB = hid(3, 7), hid(6, 9)
    hOut = hid(15, 3)
    hClk = hid(15, 5)
    clk1A, clk1B = hid(4, 3), hid(6, 10)

    wA = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    wB = [hid(3, 8), hid(4, 8), hid(5, 8), hid(6, 8)]
    w_nA = [hid(q, 2) for q in range(5, 16)]  # (5,2)..(15,2)
    w_nB = [hid(7, 9), hid(8, 8), hid(9, 7), hid(10, 6), hid(11, 5), hid(12, 4), hid(13, 3)]
    c_trunk = [hid(15, 4), hid(0, 4)]
    c1A = [hid(1, 4), hid(2, 4), hid(3, 4), clk1A]
    c1B = [
        hid(0, 5), hid(0, 6), hid(0, 7), hid(0, 8), hid(0, 9), hid(0, 10), hid(0, 11),
        hid(1, 11), hid(2, 11), hid(3, 11), hid(4, 11), hid(5, 11), clk1B,
    ]

    core = [
        # Stage 1A: hA=(1,0) [S2] -> wA (4 hops) -> h_nA=(4,2) [~alt_m, S1]
        (ym_tr(1, 0), 5, (False, True, False), "xor"),
        (yp_tr(1, 0), 0, (False, True, False), "xor"),
        (yp_tr(0, 0), 0, (True, False, False), "xor"),
        (ym_tr(0, 0), 0, (True, False, False), "xor"),
        (ym_tr(1, 15), 0, (True, False, False), "xor"),
        (yp_tr(1, 15), 0, (True, False, False), "xor"),
        (yp_tr(1, 1), 0, (False, True, False), "xor"),
        (yp_tr(2, 1), 0, (False, True, False), "xor"),
        (yp_tr(3, 1), 0, (False, True, False), "xor"),
        (ym_tr(2, 0), 0, (False, True, False), "xor"),
        (ym_tr(3, 0), 0, (False, True, False), "xor"),
        (ym_tr(4, 0), 0, (False, True, False), "xor"),
        (ym_tr(4, 1), 36, (False, True, False), "xor"),
        (yp_tr(4, 1), 0, (False, True, False), "xor"),  # Ys_O_nA: strictly XOR

        # Stage 1B: hB=(3,7) [S2] -> wB (4 hops) -> h_nB=(6,9) [~alt_m, S1]
        (ym_tr(3, 7), 5, (False, True, False), "xor"),
        (yp_tr(3, 7), 0, (False, True, False), "xor"),
        (yp_tr(2, 7), 0, (True, False, False), "xor"),
        (ym_tr(2, 7), 0, (True, False, False), "xor"),
        (ym_tr(3, 6), 0, (True, False, False), "xor"),
        (yp_tr(3, 6), 0, (True, False, False), "xor"),
        (yp_tr(3, 8), 0, (False, True, False), "xor"),
        (yp_tr(4, 8), 0, (False, True, False), "xor"),
        (yp_tr(5, 8), 0, (False, True, False), "xor"),
        (ym_tr(4, 7), 0, (False, True, False), "xor"),
        (ym_tr(5, 7), 0, (False, True, False), "xor"),
        (ym_tr(6, 7), 0, (False, True, False), "xor"),
        (ym_tr(6, 8), 36, (False, True, False), "xor"),
        (yp_tr(6, 8), 0, (False, True, False), "xor"),  # Ys_O_nB: strictly XOR

        # Stage 2A: Y_inA (MAJ) -> w_nA=[(5,2)..(15,2)] -> hOut=(15,3)
        (yp_tr(4, 2), 0, (False, True, False), "maj"),
        (ym_tr(5, 1), 0, (True, False, False), "xor"),
        (yp_tr(5, 1), 0, (True, False, False), "xor"),
        (ym_tr(6, 1), 0, (True, False, False), "xor"),
        (ym_tr(5, 2), 0, (False, True, False), "maj"),
        (ym_tr(4, 2), 0, (False, False, True), "maj"),
        (yp_tr(3, 3), 0, (True, False, False), "xor"),
    ]
    for q in range(5, 15):
        core.append((yp_tr(q, 2), 0, (False, True, False), "xor"))
    for q in range(7, 16):
        core.append((ym_tr(q, 1), 0, (False, True, False), "xor"))
    core += [
        (ym_tr(15, 2), 8, (False, True, False), "xor"),
        (yp_tr(15, 2), 0, (False, True, False), "xor"),  # Ys_O_out: strictly XOR

        # Stage 2B: Y_inB (MAJ) -> w_nB=[(7,9)..(13,3)] -> (14,2)
        (yp_tr(6, 9), 0, (False, True, False), "maj"),
        (ym_tr(7, 8), 0, (True, False, False), "xor"),
        (yp_tr(7, 8), 0, (True, False, False), "xor"),
        (ym_tr(8, 8), 0, (True, False, False), "xor"),
        (ym_tr(7, 9), 0, (False, True, False), "maj"),
        (ym_tr(6, 9), 0, (False, False, True), "maj"),
        (yp_tr(5, 10), 0, (True, False, False), "xor"),
        (ym_tr(9, 7), 0, (True, False, False), "xor"),
        (yp_tr(8, 7), 0, (True, False, False), "maj"),
        (ym_tr(10, 6), 0, (True, False, False), "xor"),
        (yp_tr(9, 6), 0, (True, False, False), "maj"),
        (ym_tr(11, 5), 0, (True, False, False), "xor"),
        (yp_tr(10, 5), 0, (True, False, False), "maj"),
        (ym_tr(12, 4), 0, (True, False, False), "xor"),
        (yp_tr(11, 4), 0, (True, False, False), "maj"),
        (ym_tr(13, 3), 0, (True, False, False), "xor"),
        (yp_tr(12, 3), 0, (True, False, False), "maj"),
        (ym_tr(14, 2), 0, (True, False, False), "xor"),

        # Single native clock tree: hClk=(15,5) -> (15,4) -> (0,4) -> {c1A -> clk1A, c1B -> clk1B}
        (ym_tr(15, 4), 5, (True, False, False), "xor"),
        (yp_tr(15, 4), 0, (False, True, False), "xor"),
        (yp_tr(15, 5), 0, (False, True, False), "xor"),
        (ym_tr(15, 5), 0, (False, True, False), "xor"),
        (yp_tr(14, 5), 0, (True, False, False), "xor"),
        (ym_tr(0, 4), 0, (False, True, False), "xor"),
        (ym_tr(0, 5), 0, (False, True, False), "xor"),
        (yp_tr(0, 4), 0, (False, True, False), "xor"),
        (yp_tr(1, 4), 0, (False, True, False), "xor"),
        (yp_tr(2, 4), 0, (False, True, False), "xor"),
        (ym_tr(4, 3), 0, (True, False, False), "xor"),
        (ym_tr(1, 3), 0, (False, True, False), "xor"),
        (ym_tr(2, 3), 0, (False, True, False), "xor"),
        (ym_tr(3, 3), 0, (False, True, False), "xor"),
        (ym_tr(0, 6), 0, (False, True, False), "xor"),
        (ym_tr(0, 7), 0, (False, True, False), "xor"),
        (ym_tr(0, 8), 0, (False, True, False), "xor"),
        (ym_tr(0, 9), 0, (False, True, False), "xor"),
        (ym_tr(0, 10), 0, (False, True, False), "xor"),
        (yp_tr(0, 11), 0, (False, True, False), "xor"),
        (yp_tr(1, 11), 0, (False, True, False), "xor"),
        (yp_tr(2, 11), 0, (False, True, False), "xor"),
        (yp_tr(3, 11), 0, (False, True, False), "xor"),
        (yp_tr(4, 11), 0, (False, True, False), "xor"),
        (ym_tr(6, 10), 0, (True, False, False), "xor"),
        (ym_tr(1, 10), 0, (False, True, False), "xor"),
        (ym_tr(2, 10), 0, (False, True, False), "xor"),
        (ym_tr(3, 10), 0, (False, True, False), "xor"),
        (ym_tr(4, 10), 0, (False, True, False), "xor"),
        (ym_tr(5, 10), 0, (False, True, False), "xor"),
        (yp_tr(0, 5), 0, (False, True, False), "xor"),
        (yp_tr(0, 6), 0, (False, True, False), "xor"),
        (yp_tr(0, 7), 0, (False, True, False), "xor"),
        (yp_tr(0, 8), 0, (False, True, False), "xor"),
        (yp_tr(0, 9), 0, (False, True, False), "xor"),
        (yp_tr(0, 10), 0, (False, True, False), "xor"),
    ]

    trs = [o[0] for o in core]
    assert len(trs) == len(set(trs))

    wire_set = set(wA + wB + w_nA + w_nB + c_trunk + c1A + c1B)
    io_set = {hA, hB, h_nA, h_nB, hOut, hClk}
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

    for tr, d, wm, op in ops:
        assert any(wm), f"Forbidden disabled junction: {tr}"
        assert op in ("xor", "maj")
        if tr in (yp_tr(4, 1), yp_tr(6, 8), yp_tr(15, 2)):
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
    msk[h_nA, :] = ~alt_m
    msk[h_nB, :] = ~alt_m
    msk[clk1A, :] = True
    for h in c1B[:7] + [clk1B] + w_nB:
        msk[h, :] = True

    return {
        "L": L, "W": W, "N": N, "H": H,
        "msk": msk, "alt_m": alt_m,
        "hs_bg": hs_bg, "cL_bg": cL_bg, "cR_bg": cR_bg,
        "ops": ops, "n_sinks": n_sinks, "bulk_h": bulk_h,
        "active_hexes": len(wire_set | io_set),
        "occupied_d2_hexes": H - len(bulk_h),
        "ports": {
            "hA": hA, "hB": hB, "h_nA": h_nA, "h_nB": h_nB, "hOut": hOut, "hClk": hClk,
        },
        "w_nA": w_nA, "w_nB": w_nB,
    }


def main():
    t0 = time.time()
    circ = build_and_circuit()
    L, W, N, H = circ["L"], circ["W"], circ["N"], circ["H"]
    msk, alt_m = circ["msk"], circ["alt_m"]
    hs_bg, cL_bg, cR_bg = circ["hs_bg"], circ["cL_bg"], circ["cR_bg"]
    ops, bulk_h = circ["ops"], circ["bulk_h"]
    p = circ["ports"]
    w_nA, w_nB = circ["w_nA"], circ["w_nB"]

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    S_phases = hc.get_breather_phases("000010010111", W)
    S1_phases = [hc.shift1d(sp, W) for sp in S_phases]
    S2_phases = [hc.shift1d(sp, 2 * W) for sp in S_phases]

    oa = balanced_phases_16(5)  # (p_in, p_nA, p_nB, p_out, p_clk)
    T_sim = 2000
    summary_rows = []

    print(
        f"Exp 3 Composite 3-NOR AND(A,B) on {L}x{L} (512/512 live, ops={len(ops)}, "
        f"MAJ_sinks={circ['n_sinks']}, active={circ['active_hexes']}, "
        f"occupied_d2={circ['occupied_d2_hexes']}/256, bulk_d3={len(bulk_h)})"
    )

    for a in (0, 1):
        for b in (0, 1):
            exp = 1 if (a and b) else 0
            label = f"{a},{b}"
            counts = {"S": 0, "FROZEN_010101": 0, "FROZEN_101010": 0, "CHAOS_p1": 0, "CHAOS_pNone": 0}
            n_pass = 0
            case_max_bp = 0.0
            case_min_blk = 1.0
            tA_list, tB_list = [], []
            dA_list, dB_list = [], []

            for run_idx, (p_in, p_nA, p_nB, p_out, p_clk) in enumerate(oa):
                g = np.tile(crystal, (H, 1))
                if a:
                    g[p["hA"]] = S2_phases[p_in].copy()
                if b:
                    g[p["hB"]] = S2_phases[(p_in + 1) % 4].copy()
                g[p["h_nA"]] = S1_phases[p_nA].copy()
                g[p["h_nB"]] = S1_phases[p_nB].copy()
                g[p["hOut"]] = S_phases[p_out].copy()
                g[p["hClk"]] = S_phases[p_clk].copy()

                refs = {
                    p["hA"]: g[p["hA"]].copy(),
                    p["hB"]: g[p["hB"]].copy(),
                    p["hClk"]: g[p["hClk"]].copy(),
                }
                max_bp = 0.0
                min_blk = 1.0
                tA = tB = None
                last_nA_s1 = 0
                last_nB_s1 = 0
                tail_out = np.zeros((32, N), dtype=np.uint8)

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
                    if tA is None and np.any(g[w_nA[0]] != crystal):
                        tA = t + 1
                    if tB is None and np.any(g[w_nB[0]] != crystal):
                        tB = t + 1
                    if g[p["h_nA"], W] != crystal[W]:
                        last_nA_s1 = t + 1
                    if g[p["h_nB"], W] != crystal[W]:
                        last_nB_s1 = t + 1
                    if t >= T_sim - 32:
                        tail_out[t - (T_sim - 32)] = g[p["hOut"]]

                assert max_bp == 0.0, f"Back-prop violation on AND({label}) run {run_idx}: {max_bp}"
                assert min_blk == 1.0, f"Bulk violation on AND({label}) run {run_idx}: {min_blk}"

                cls = hc.classify_hex_seam_z2(tail_out, 0, W, crystal, inv_crystal)[0]
                counts[cls] = counts.get(cls, 0) + 1
                ok = (cls == "S") if exp == 1 else (cls != "S")
                if ok:
                    n_pass += 1
                if max_bp > case_max_bp:
                    case_max_bp = max_bp
                if min_blk < case_min_blk:
                    case_min_blk = min_blk
                if tA is not None:
                    tA_list.append(tA)
                if tB is not None:
                    tB_list.append(tB)
                if a:
                    dA_list.append(last_nA_s1)
                if b:
                    dB_list.append(last_nB_s1)

            srow = {
                "case": f"AND({label})", "A": a, "B": b, "expected": exp,
                "pass": n_pass, "total": len(oa),
                "S": counts["S"],
                "FROZEN_010101": counts["FROZEN_010101"],
                "FROZEN_101010": counts["FROZEN_101010"],
                "CHAOS_p1": counts["CHAOS_p1"],
                "CHAOS_pNone": counts["CHAOS_pNone"],
                "max_bp": f"{case_max_bp:.6f}",
                "min_bulk_d3": f"{case_min_blk:.5f}",
                "tA_range": [min(tA_list), max(tA_list)] if tA_list else None,
                "tB_range": [min(tB_list), max(tB_list)] if tB_list else None,
                "drainA_max": max(dA_list) if dA_list else None,
                "drainB_max": max(dB_list) if dB_list else None,
            }
            summary_rows.append(srow)
            print(
                f"  AND({label}) -> {exp} | {n_pass}/{len(oa)} | S={counts['S']} "
                f"C1={counts['CHAOS_p1']} CN={counts['CHAOS_pNone']} | "
                f"bp={case_max_bp:.6f} blk={case_min_blk:.5f} | "
                f"tA={srow['tA_range']} tB={srow['tB_range']} dAmax={srow['drainA_max']} dBmax={srow['drainB_max']}"
            )

    # Long-horizon check (T=2500) on AND(1,1) -> S (verifies zero late clock/branch leak)
    g = np.tile(crystal, (H, 1))
    g[p["hA"]] = S2_phases[0].copy()
    g[p["hB"]] = S2_phases[1].copy()
    g[p["h_nA"]] = S1_phases[0].copy()
    g[p["h_nB"]] = S1_phases[0].copy()
    g[p["hOut"]] = S_phases[0].copy()
    g[p["hClk"]] = S_phases[0].copy()
    tail_out = np.zeros((32, N), dtype=np.uint8)
    min_blk = 1.0
    for t in range(2500):
        g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
        blk = float(np.mean(g[bulk_h] == crystal))
        if blk < min_blk:
            min_blk = blk
        if t >= 2500 - 32:
            tail_out[t - (2500 - 32)] = g[p["hOut"]]
    cls_lh = hc.classify_hex_seam_z2(tail_out, 0, W, crystal, inv_crystal)[0]
    assert cls_lh == "S" and min_blk == 1.0

    tot_pass = sum(r["pass"] for r in summary_rows)
    tot_runs = sum(r["total"] for r in summary_rows)
    elapsed = round(time.time() - t0, 2)
    print(f"Exp 3 TOTAL: {tot_pass}/{tot_runs} ({100.0 * tot_pass / tot_runs:.2f}%) in {elapsed}s")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_json = {
        "experiment": "Exp 3: Composite 3-NOR AND(A,B) = NOR(NOT A, NOT B) & 5-NOR XOR Footprint Analysis",
        "lattice": {
            "L": L, "W": W, "H": H, "live_junctions": 512,
            "specialized_ops": len(ops), "maj_sinks": circ["n_sinks"],
            "active_hexes": circ["active_hexes"],
            "occupied_d2_hexes": circ["occupied_d2_hexes"],
            "bulk_d3": len(bulk_h),
        },
        "T_sim": T_sim,
        "total_pass": tot_pass,
        "total_runs": tot_runs,
        "summary": summary_rows,
        "long_horizon_T2500_AND11": {"cls_out": cls_lh, "pass": True, "min_bulk_d3": min_blk},
        "xor_footprint_note": {
            "four_nor_topology_function": "XNOR(A, B) = NOR(NOR(A, NOR(A,B)), NOR(B, NOR(A,B)))",
            "true_xor_depth3_gates": 5,
            "and3_occupied_d2_fraction_16x16": round(circ["occupied_d2_hexes"] / 256.0, 4),
            "estimated_min_torus_for_5nor_xor_dwall2": ">= 20x20",
        },
    }
    (data_dir / "exp3_composite_xor.json").write_text(json.dumps(out_json, indent=2) + "\n")

    with (data_dir / "exp3_composite_xor.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "case", "A", "B", "expected", "pass", "total",
            "S", "FROZEN_010101", "FROZEN_101010", "CHAOS_p1", "CHAOS_pNone",
            "max_bp", "min_bulk_d3", "tA_range", "tB_range", "drainA_max", "drainB_max",
        ])
        w.writeheader()
        for r in summary_rows:
            w.writerow(r)


if __name__ == "__main__":
    main()
