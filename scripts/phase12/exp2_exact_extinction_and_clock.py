#!/usr/bin/env python3
"""
Phase 12 Exp 2 — 4/4 Exact 0-Cell Full 4-Hop Wire Extinction & Native In-Lattice Breather-Clocked Stage Gate
=============================================================================================================
8x8 hexagonal torus (W=48, N=288, 128/128 live native Y-junctions).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice runs.

  Part 2a — Eliminating the Last 2 Single-Cell Residuals for 4/4 (100%) Exact 0-Cell Extinction:
    Compares 4 wire configurations on the canonical 4-hop bus [(1,1),(2,1),(3,1),(4,1)]:
      1. Pure_30x6_Base8               (Phase 11 baseline, 8 diodes)
      2. Mix_4_2_s24_FullSinks19_d0    (Phase 11 champion: 2/4 exact, 99.957%, res=[0,1,1,0])
      3. Mix_4_2_s24_FullSinks19_d23_8 (Y_h23 d=8 refinement: 3/4 exact)
      4. Mix_4_2_s24_FullSinks19_dInA5 (Y_inA d=5 breakthrough: 4/4 exact 0-cell at T=900 & T=1500!)
    Tests production NOT(0) (4 phases), NOT(1) (16 phases), true forward arrival (4 phases,
    hOut=crystal), and [DIAGNOSTIC CONTROL] source-cut at t_cut=160 through T_diag=900 and T_long=1500.
    Computes and asserts every-tick max_bp_A == 0.000000 and every-tick min_bulk_d3 == 1.00000.

  Part 2b — Strictly In-Lattice Breather-Clocked MAJ Delayed-Launch Stage Gate & One-Shot Emitter
            (ZERO Python Clock, ZERO Manual Bit Flips):
    2b-i:  Native S breather hClk=(1,0) drives the 4-hop Mix_4_2_s24 (Y_inA d=5) clock bus into
           Y_gate = MAJ(clk_end=(4,1), hMid=(4,2), hW2=(3,2)) (write_mask=(False,False,True), op="maj").
           Tests clk_OFF+S (4), clk_ON+FRZ_01 (4), clk_ON+S (16), clk_ON+FRZ_10 (16), clk_ON+CHAOS_p1 (16).
           Asserts every-tick max_bp_Clk == 0.0, max_bp_Mid == 0.0 (on S & FRZ_01), min_bulk_d3 == 1.0.
    2b-ii: In-lattice self-killing one-shot emitter (hPulse=s24 with Ys_A feedback diode, 16 (pPulse,pOut) pairs),
           verifying hPulse self-extinguishes to FROZEN_010101 without any Python cut while killing hOut.
"""
import csv
import json
from pathlib import Path
import numpy as np
import hexfield_core as hc
from exp1_unequal_delay_xor import harvest_frozen_and_chaos_states

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)


def run_exp2():
    L, W = 8, 48
    N = 6 * W
    T_prod = 560
    T_diag = 900
    T_long = 1500
    t_cut = 160
    tail_len = 64

    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)
    s24 = (30, 30, 86, 30, 86, 30)
    r30 = (30, 30, 30, 30, 30, 30)

    hA = hid(1, 0)
    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hOut = hid(4, 2)
    dist_act = hc.bfs_dist(adj, set(bus + [hA, hOut]))
    bulk_h = [h for h in range(H) if dist_act[h] >= 3]
    assert len(bulk_h) == 20

    # Reference trajectories for hA (through T_prod)
    ref_A = {}
    for p in range(4):
        trj = np.zeros((T_prod, N), dtype=np.uint8)
        cur = hc.shift1d(S_phases[p], 2 * W)
        for t in range(T_prod):
            trj[t] = cur
            cur = hc.step_1d_alt(cur, alt_m)
        ref_A[p] = trj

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

    def make_sinks19(d_inA=0, d_h23=0):
        ops = [
            (Y_inA, d_inA, (False, True, False), "xor"),
            (Ys_A,  0,     (False, True, False), "xor"),
            (Y_inB, 0,     (True, True, True),   "maj"),
            (Ys_W,  0,     (False, True, False), "xor"),
            (Ys_B2, 0,     (True, True, True),   "maj"),
            (Ys_B3, 0,     (False, True, False), "xor"),
            (Y_tap, 8,     (False, True, False), "xor"),
            (Ys_O,  0,     (False, True, False), "xor"),
            (Y_h12, 0,     (False, True, False), "xor"),
            (Y_h23, d_h23, (False, True, False), "xor"),
            (Ym_20, 0,     (False, True, False), "xor"),
            (Ym_30, 0,     (False, True, False), "xor"),
            (Ym_40, 0,     (False, True, False), "xor"),
            (Ym_50, 0,     (True, True, True),   "maj"),
            (Yp_20, 0,     (True, True, True),   "maj"),
            (Yp_30, 0,     (True, True, True),   "maj"),
            (Yp_40, 0,     (True, True, True),   "maj"),
            (Ym_31, 0,     (True, True, True),   "maj"),
            (Yp_01, 0,     (True, True, True),   "maj"),
        ]
        # Verify MAJ cladding sink hygiene: every MAJ junction has n_wire == 1 and n_io == 0; Ys_O is XOR
        bus_s, io_s = set(bus), {hA, hOut}
        for tr, _, _, op in ops:
            if op == "maj":
                hs = {tr[0][0], tr[1][0], tr[2][0]}
                assert len(hs & bus_s) == 1 and len(hs & io_s) == 0, f"MAJ hygiene violation on {tr}"
            if tr == Ys_O:
                assert op == "xor"
        return ops

    configs = [
        ("Pure_30x6_Base8",               r30, base8_ops),
        ("Mix_4_2_s24_FullSinks19_d0",    s24, make_sinks19(0, 0)),
        ("Mix_4_2_s24_FullSinks19_d23_8", s24, make_sinks19(0, 8)),
        ("Mix_4_2_s24_FullSinks19_dInA5", s24, make_sinks19(5, 0)),
    ]

    print("=== PHASE 12 EXP 2a: 4/4 EXACT 0-CELL FULL 4-HOP WIRE EXTINCTION (8x8, 128/128 LIVE) ===", flush=True)
    res_2a = {}
    csv_2a = []
    for cname, tup, ops in configs:
        spec = [o[0] for o in ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        hc.assert_exact_partition([y_bg, spec], H, 128)
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)

        msk = np.tile(alt_m, (H, 1))
        sm = hc.make_sector_mask(W, tup)
        for h in bus:
            msk[h, :] = sm

        max_bp_A = 0.0
        min_blk = 1.0

        # 1. Production NOT(0) (4 pO phases)
        not0_pass = 0
        for pO in range(4):
            g = np.tile(crystal, (H, 1))
            g[hOut] = S_phases[pO].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_prod):
                blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                if blk < min_blk:
                    min_blk = blk
                heA = float(np.mean(g[hA] != crystal))
                if heA > max_bp_A:
                    max_bp_A = heA
                if t >= T_prod - tail_len:
                    tail[t - (T_prod - tail_len)] = g
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            if hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0] == "S":
                not0_pass += 1

        # 2. Production NOT(1) (16 (pA, pO) phases)
        not1_pass = 0
        not1_cls = {}
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = hc.shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                for t in range(T_prod):
                    blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                    if blk < min_blk:
                        min_blk = blk
                    heA = float(np.mean(g[hA] != ref_A[pA][t]))
                    if heA > max_bp_A:
                        max_bp_A = heA
                    if t >= T_prod - tail_len:
                        tail[t - (T_prod - tail_len)] = g
                    g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                st = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                not1_cls[st] = not1_cls.get(st, 0) + 1
                if st != "S":
                    not1_pass += 1

        # 3. True forward arrival (4 pA phases, hOut = crystal)
        fwd_ts = []
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = hc.shift1d(S_phases[pA], 2 * W)
            ta = None
            for t in range(T_prod):
                blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                if blk < min_blk:
                    min_blk = blk
                heA = float(np.mean(g[hA] != ref_A[pA][t]))
                if heA > max_bp_A:
                    max_bp_A = heA
                if ta is None and np.any(g[bus[-1]] != crystal):
                    ta = t
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
            if ta is not None:
                fwd_ts.append(ta)

        # 4. [DIAGNOSTIC CONTROL] Source reset at t_cut=160, eval at T_diag=900 and T_long=1500
        res900, res1500, t_exts = [], [], []
        ham900_sum = np.zeros(4, dtype=np.float64)
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = hc.shift1d(S_phases[pA], 2 * W)
            te = None
            for t in range(T_long):
                blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                if blk < min_blk:
                    min_blk = blk
                if t < t_cut:
                    heA = float(np.mean(g[hA] != ref_A[pA][t]))
                    if heA > max_bp_A:
                        max_bp_A = heA
                elif t == t_cut:
                    g[hA] = crystal.copy()
                else:
                    heA = float(np.mean(g[hA] != crystal))
                    if heA > max_bp_A:
                        max_bp_A = heA
                if t > t_cut and te is None and np.all(g[bus] == crystal[None, :]):
                    te = t
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                if t + 1 == T_diag:
                    res900.append(int(np.sum(g[bus] != crystal[None, :])))
                    ham900_sum += np.array([float(np.mean(g[bus[hi]] != crystal)) for hi in range(4)])
            res1500.append(int(np.sum(g[bus] != crystal[None, :])))
            t_exts.append(te)

        assert max_bp_A == 0.0, f"{cname}: bp_A={max_bp_A}"
        assert min_blk == 1.0, f"{cname}: bulk={min_blk}"

        exact900 = sum(x == 0 for x in res900)
        exact1500 = sum(x == 0 for x in res1500)
        xtal900 = round(100.0 * (1.0 - float(np.mean(ham900_sum / 4.0))), 4)
        mean_fwd = round(float(np.mean(fwd_ts)), 2) if fwd_ts else None
        res_2a[cname] = {
            "sector_rules": list(tup),
            "n_specialized_junctions": len(ops),
            "production_in_lattice": {
                "not0_pass": not0_pass,
                "not0_total": 4,
                "not1_pass": not1_pass,
                "not1_total": 16,
                "not1_classes": not1_cls,
                "true_fwd_arr": len(fwd_ts),
                "true_fwd_arr_total": 4,
                "true_fwd_times": fwd_ts,
                "true_fwd_mean_t": mean_fwd,
                "max_backprop_ham_A_every_tick": round(max_bp_A, 6),
                "min_bulk_d3_lock_every_tick": round(min_blk, 5),
            },
            "diagnostic_source_reset_t160": {
                "is_diagnostic_control": True,
                "t_cut": t_cut,
                "T_diag": T_diag,
                "T_long": T_long,
                "exact_ext_900": exact900,
                "exact_ext_1500": exact1500,
                "n_trials": 4,
                "t_full_ext_per_phase": t_exts,
                "res_cells_900_of_1152": res900,
                "res_cells_1500_of_1152": res1500,
                "mean_bus_crystal_pct_900": xtal900,
            },
        }
        csv_2a.append({
            "config": cname,
            "not0": f"{not0_pass}/4",
            "not1": f"{not1_pass}/16",
            "fwd_mean_t": str(mean_fwd),
            "diag_exact_900": f"{exact900}/4",
            "diag_exact_1500": f"{exact1500}/4",
            "diag_xtal_pct_900": f"{xtal900:.4f}",
            "diag_res_900": json.dumps(res900),
            "diag_res_1500": json.dumps(res1500),
            "diag_t_ext": json.dumps(t_exts),
            "max_bp_A_every_tick": f"{max_bp_A:.6f}",
            "bulk_d3_every_tick": f"{min_blk:.5f}",
        })
        print(
            f"  {cname:30s} | NOT0={not0_pass}/4 NOT1={not1_pass}/16 fwd={mean_fwd} | "
            f"diag900={exact900}/4 ({xtal900:7.3f}%) res900={res900} res1500={res1500} t_ext={t_exts} | "
            f"bp={max_bp_A:.6f} blk={min_blk:.5f}",
            flush=True,
        )

    # ------------------------------------------------------------------
    # PART 2b-i: 100% In-Lattice Native Breather-Clocked MAJ Stage Gate
    # ------------------------------------------------------------------
    print("\n=== PHASE 12 EXP 2b-i: NATIVE BREATHER-CLOCKED MAJ DELAYED-LAUNCH GATE (ZERO PYTHON CLOCK) ===", flush=True)
    hClk = hid(1, 0)
    clk_bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hMid = hid(4, 2)
    hW2  = hid(3, 2)
    Y_sh_MW = ((hid(3, 2), 1), (hid(4, 2), 3), (hid(3, 3), 5))
    ops_clk_gate = [
        (Y_inA,   5, (False, True, False), "xor"),
        (Ys_A,    0, (False, True, False), "xor"),
        (Y_inB,   0, (True, True, True),   "maj"),
        (Ys_W,    0, (False, True, False), "xor"),
        (Ys_B2,   0, (True, True, True),   "maj"),
        (Ys_B3,   0, (False, True, False), "xor"),
        (Y_tap,   0, (False, False, True), "maj"),  # MAJ(clk_end=(4,1), hMid=(4,2), hW2=(3,2)) -> writes hW2!
        (Ys_O,    0, (False, True, False), "xor"),  # writes (5,1), shields hMid=(4,2)
        (Y_h12,   0, (False, True, False), "xor"),
        (Y_h23,   0, (False, True, False), "xor"),
        (Ym_20,   0, (False, True, False), "xor"),
        (Ym_30,   0, (False, True, False), "xor"),
        (Ym_40,   0, (False, True, False), "xor"),
        (Ym_50,   0, (True, True, True),   "maj"),
        (Yp_20,   0, (True, True, True),   "maj"),
        (Yp_30,   0, (True, True, True),   "maj"),
        (Yp_40,   0, (True, True, True),   "maj"),
        (Ym_31,   0, (True, True, True),   "maj"),
        (Yp_01,   0, (True, True, True),   "maj"),
        (Y_sh_MW, 0, (False, False, True), "xor"),  # writes (3,3), shields hMid <-> hW2!
    ]
    spec_g = [o[0] for o in ops_clk_gate]
    y_bg_g = [tr for tr in y_all if tr not in spec_g]
    hc.assert_exact_partition([y_bg_g, spec_g], H, 128)
    hs_g, cL_g, cR_g = hc.make_y_arrays(y_bg_g, W, 0)

    dist_g = hc.bfs_dist(adj, set(clk_bus + [hClk, hMid, hW2]))
    bulk_g = [h for h in range(H) if dist_g[h] >= 3]
    assert len(bulk_g) > 0

    msk_g = np.tile(alt_m, (H, 1))
    sm_s24 = hc.make_sector_mask(W, s24)
    for h in clk_bus + [hW2]:
        msk_g[h, :] = sm_s24

    T_gate = 400
    ref_mid_S = {}
    for p in range(4):
        trj = np.zeros((T_gate, N), dtype=np.uint8)
        cur = S_phases[p].copy()
        for t in range(T_gate):
            trj[t] = cur
            cur = hc.step_1d_alt(cur, alt_m)
        ref_mid_S[p] = trj

    frz10_raw, chaos_raw = harvest_frozen_and_chaos_states(W)

    gate_cases = [
        ("clk_OFF_hMid_S",          False, "S",             [(0, pM) for pM in range(4)]),
        ("clk_ON_hMid_FRZ01",       True,  "FROZEN_010101", [(pC, 0) for pC in range(4)]),
        ("clk_ON_hMid_S",           True,  "S",             [(pC, pM) for pC in range(4) for pM in range(4)]),
        ("clk_ON_hMid_FRZ10",       True,  "FROZEN_101010", [(pC, i) for pC in range(4) for i in range(4)]),
        ("clk_ON_hMid_CHAOS_p1",    True,  "CHAOS_p1",      [(pC, i) for pC in range(4) for i in range(4)]),
    ]
    res_2b_gate = {}
    csv_2b = []
    for gname, clk_on, mfam, pairs in gate_cases:
        ign_n = 0
        t_clks, t_w2s = [], []
        max_bp_clk = 0.0
        max_bp_mid = 0.0
        min_blk_g = 1.0
        for pC, idxM in pairs:
            g = np.tile(crystal, (H, 1))
            if clk_on:
                g[hClk] = hc.shift1d(S_phases[pC], 2 * W)
            if mfam == "S":
                g[hMid] = S_phases[idxM].copy()
            elif mfam == "FROZEN_101010":
                g[hMid] = frz10_raw[idxM].copy()
            elif mfam == "CHAOS_p1":
                g[hMid] = chaos_raw[idxM].copy()
            tc = None
            tw = None
            for t in range(T_gate):
                blk = float(np.mean(g[bulk_g] == crystal[None, :]))
                if blk < min_blk_g:
                    min_blk_g = blk
                ref_c = ref_A[pC][t] if clk_on else crystal
                heC = float(np.mean(g[hClk] != ref_c))
                if heC > max_bp_clk:
                    max_bp_clk = heC
                if mfam == "S":
                    heM = float(np.mean(g[hMid] != ref_mid_S[idxM][t]))
                    if heM > max_bp_mid:
                        max_bp_mid = heM
                elif mfam == "FROZEN_010101":
                    heM = float(np.mean(g[hMid] != crystal))
                    if heM > max_bp_mid:
                        max_bp_mid = heM
                if tc is None and np.any(g[clk_bus[-1]] != crystal):
                    tc = t
                if tw is None and np.any(g[hW2] != crystal):
                    tw = t
                g = hc.step_torus_ops(g, msk_g, hs_g, cL_g, cR_g, ops_clk_gate, W)
            if tc is not None:
                t_clks.append(tc)
            if tw is not None:
                ign_n += 1
                t_w2s.append(tw)

        assert max_bp_clk == 0.0, f"{gname} bp_clk={max_bp_clk}"
        if mfam in ("S", "FROZEN_010101"):
            assert max_bp_mid == 0.0, f"{gname} bp_mid={max_bp_mid}"
        assert min_blk_g == 1.0, f"{gname} bulk={min_blk_g}"

        mt_clk = round(float(np.mean(t_clks)), 2) if t_clks else None
        mt_w2 = round(float(np.mean(t_w2s)), 2) if t_w2s else None
        res_2b_gate[gname] = {
            "n_trials": len(pairs),
            "w2_ignited": ign_n,
            "w2_ignited_pct": round(100.0 * ign_n / len(pairs), 2),
            "mean_t_clk_arr": mt_clk,
            "mean_t_w2_ign": mt_w2,
            "max_backprop_ham_Clk_every_tick": round(max_bp_clk, 6),
            "max_backprop_ham_Mid_every_tick": round(max_bp_mid, 6) if mfam in ("S", "FROZEN_010101") else None,
            "min_bulk_d3_lock_every_tick": round(min_blk_g, 5),
        }
        csv_2b.append({
            "subtest": "2b_i_maj_clock_gate",
            "case": gname,
            "n_trials": len(pairs),
            "ignited_or_pass": f"{ign_n}/{len(pairs)}",
            "mean_t_clk": str(mt_clk),
            "mean_t_w2": str(mt_w2),
            "bp_clk_mid": f"{max_bp_clk:.6f}/" + (f"{max_bp_mid:.6f}" if mfam in ("S", "FROZEN_010101") else "N/A"),
            "bulk_d3_every_tick": f"{min_blk_g:.5f}",
        })
        print(
            f"  {gname:24s} | w2_ign={ign_n:2d}/{len(pairs):2d} | t_clk={str(mt_clk):>6s} t_w2={str(mt_w2):>6s} | "
            f"bp_clk={max_bp_clk:.6f} blk={min_blk_g:.5f}",
            flush=True,
        )

    # ------------------------------------------------------------------
    # PART 2b-ii: In-Lattice Self-Killing One-Shot Breather Emitter (16 pairs)
    # ------------------------------------------------------------------
    print("\n=== PHASE 12 EXP 2b-ii: IN-LATTICE SELF-KILLING ONE-SHOT BREATHER EMITTER (ZERO PYTHON CUT) ===", flush=True)
    ops_oneshot = make_sinks19(5, 0)
    ops_oneshot = [
        (tr, d, (True, False, False) if tr == Ys_A else wm, op)
        for tr, d, wm, op in ops_oneshot
    ]
    spec_o = [o[0] for o in ops_oneshot]
    y_bg_o = [tr for tr in y_all if tr not in spec_o]
    hc.assert_exact_partition([y_bg_o, spec_o], H, 128)
    hs_o, cL_o, cR_o = hc.make_y_arrays(y_bg_o, W, 0)

    msk_o = np.tile(alt_m, (H, 1))
    for h in [hA] + bus:
        msk_o[h, :] = sm_s24

    pulse_cls, out_cls = {}, {}
    bus_res_list = []
    min_blk_o = 1.0
    for pP in range(4):
        for pO in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = hc.shift1d(S_phases[pP], 2 * W)
            g[hOut] = S_phases[pO].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_diag):
                blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                if blk < min_blk_o:
                    min_blk_o = blk
                if t >= T_diag - tail_len:
                    tail[t - (T_diag - tail_len)] = g
                g = hc.step_torus_ops(g, msk_o, hs_o, cL_o, cR_o, ops_oneshot, W)
            stp = hc.classify_hex_seam_z2(tail[:, hA, :], 2, W, crystal, inv_crystal)[0]
            sto = hc.classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            pulse_cls[stp] = pulse_cls.get(stp, 0) + 1
            out_cls[sto] = out_cls.get(sto, 0) + 1
            bus_res_list.append(int(np.sum(g[bus] != crystal[None, :])))
    assert min_blk_o == 1.0
    mean_bus_res = round(float(np.mean(bus_res_list)), 2)
    res_2b_oneshot = {
        "n_trials": 16,
        "T_eval": T_diag,
        "hPulse_classes": pulse_cls,
        "hOut_classes": out_cls,
        "mean_bus_residual_cells_of_1152": mean_bus_res,
        "min_bulk_d3_lock_every_tick": round(min_blk_o, 5),
    }
    csv_2b.append({
        "subtest": "2b_ii_oneshot_emitter",
        "case": "hPulse_s24_YsA_feedback",
        "n_trials": 16,
        "ignited_or_pass": f"hPulse={pulse_cls} hOut={out_cls}",
        "mean_t_clk": "N/A",
        "mean_t_w2": f"bus_res={mean_bus_res}",
        "bp_clk_mid": "N/A",
        "bulk_d3_every_tick": f"{min_blk_o:.5f}",
    })
    print(
        f"  hPulse_s24_YsA_feedback  | hPulse={pulse_cls} | hOut={out_cls} | "
        f"mean_bus_res={mean_bus_res}/1152 | blk={min_blk_o:.5f}",
        flush=True,
    )

    payload = {
        "experiment": "Phase 12 Exp 2 — 4/4 Exact 0-Cell Wire Extinction & Native Breather-Clocked Stage Gate",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128, "bulk_d3_count_2a": len(bulk_h), "bulk_d3_count_2b_gate": len(bulk_g)},
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": ["Part 2a diagnostic_source_reset_t160 (g[hA]=crystal at t=160, eval T=900 & T=1500)"],
            "every_tick_bulk_and_bp_asserted": True,
        },
        "part_2a_exact_4of4_wire_extinction": res_2a,
        "part_2b_i_native_maj_breather_clock_gate": res_2b_gate,
        "part_2b_ii_self_killing_oneshot_emitter": res_2b_oneshot,
    }
    (DATA / "exp2_exact_extinction_and_clock.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp2a_exact_extinction.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_2a[0].keys()))
        w.writeheader()
        w.writerows(csv_2a)
    with (DATA / "exp2b_clock_and_oneshot.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_2b[0].keys()))
        w.writeheader()
        w.writerows(csv_2b)
    print("\nSaved exp2_exact_extinction_and_clock.json, exp2a_exact_extinction.csv, exp2b_clock_and_oneshot.csv", flush=True)


if __name__ == "__main__":
    run_exp2()
