#!/usr/bin/env python3
"""
Phase 12 Exp 1 — Unequal-Length Temporal Delay-XOR Detectors & Z2 Relay-Ignition Obstruction
============================================================================================
8x8 & 10x10 hexagonal tori (W=48, N=288, 100% live native Y-junctions).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice detector runs.

Tests whether unequal-length 2-path delay-XOR detectors (L1 != L2) or speed-asymmetric
same-seam Y_split detectors (Pure_30x6 vs Mix_4_2_s24) can break Phase 11's equal-length
symmetry wall and selectively detect period-4 breather S while rejecting BOTH static Z2
crystals (FROZEN_010101 and FROZEN_101010) and CHAOS_p1:

  Part 1a — Exact Unequal-Length Topology Enumeration (10x10, 200/200 live) &
            64-Rule Single-Hop FROZEN_101010 Propagation Diagnosis (8x8, 128/128 live):
    1. Enumerates all native unequal-length 2-path pairs (L1, L2) in
       {(0,1), (0,2), (1,2), (1,3), (2,3)} meeting a native 3-arm Y_det (distinct-seam
       and same-seam Y_split branches).
    2. Exhaustively tests all 64 (30/86)^6 sector rules on a 1-hop relay driven by
       FROZEN_101010 (d = 0) to determine whether ANY rule propagates 101010 statically
       (period-1, p1 > 0.99) without igniting chaos at the 101010 | 010101 seam boundary.

  Part 1b — Strictly In-Lattice Unequal-Length & Speed-Asymmetric 2-Path Differential
            3-Arm XOR Detector Suite (8x8, 128/128 live):
    Tests 6 concrete native 2-path differential XOR architectures across ALL 4 input families
    (4 states/phases per family: S, FROZEN_010101, 4 genuinely distinct FROZEN_101010 states
    harvested via [DIAGNOSTIC CONTROL] tau=2 pulse, and 4 genuinely distinct CHAOS_p1 states),
    computing and asserting max_bp_Src == 0.000000 (on S and FROZEN_010101) and
    min_bulk_d3_lock == 1.00000 on EVERY tick:
      1. Direct_Plus_2Hop_30               ((0,2) distinct-seam, Pure_30x6 relays)
      2. Direct_Plus_2Hop_s24              ((0,2) distinct-seam, Mix_4_2_s24 relays)
      3. SameSeam_Ysplit_1Hop_vs_2Hop_30   ((1,2) same-seam Y_split, Pure_30x6 relays)
      4. SameSeam_Ysplit_1Hop_vs_2Hop_s24  ((1,2) same-seam Y_split, Mix_4_2_s24 relays)
      5. SameSeam_Ysplit_SpeedAsym_30_s24  ((1,1) same-seam Y_split, Pure_30x6 vs Mix_4_2_s24)
      6. SameSeam_Ysplit_Chiral_s24_s24    ((1,1) same-seam Y_split, Mix_4_2_s24 vs Mix_4_2_s24)
"""
import csv
import json
from pathlib import Path
import numpy as np
import hexfield_core as hc

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)


def harvest_frozen_and_chaos_states(W: int):
    """
    [DIAGNOSTIC CONTROL] Generates 4 genuinely distinct FROZEN_101010 states
    (tau=2 gated pulse at t_open=160, T=720) and 4 genuinely distinct CHAOS_p1 states
    (unclocked drive at T=560) on the canonical 8x8 torus, asserting exact distinctness
    and classification before handing them to strictly in-lattice Exp 1b tests.
    """
    L = 8
    N = 6 * W
    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)

    hA = hid(1, 0)
    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hOut = hid(4, 2)
    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A  = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W  = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O  = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    ops_on = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A,  0, (False, True, False), "xor"),
        (Y_inB, 0, (True, False, False), "xor"),
        (Ys_W,  0, (False, True, False), "xor"),
        (Ys_B2, 0, (False, True, False), "xor"),
        (Ys_B3, 0, (False, True, False), "xor"),
        (Y_tap, 8, (False, True, False), "xor"),
        (Ys_O,  0, (False, True, False), "xor"),
    ]
    ops_off = ops_on[:-2] + [
        (Y_tap, 8, (False, False, True), "xor"),
        (Ys_O,  0, (False, True, False), "xor"),
    ]
    spec = [o[0] for o in ops_on]
    y_bg = [tr for tr in y_all if tr not in spec]
    hc.assert_exact_partition([y_bg, spec], H, 128)
    hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
    msk = np.tile(alt_m, (H, 1))
    for h in bus:
        msk[h, :] = True

    frz10_states = []
    chaos_states = []
    for pO in range(4):
        g = np.tile(crystal, (H, 1))
        g[hA] = hc.shift1d(S_phases[0], 2 * W)
        g[hOut] = S_phases[pO].copy()
        tail = np.zeros((64, N), dtype=np.uint8)
        for t in range(720):
            if t >= 656:
                tail[t - 656] = g[hOut]
            g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops_on if (160 <= t < 162) else ops_off, W)
        st = hc.classify_hex_seam_z2(tail, 0, W, crystal, inv_crystal)[0]
        assert st == "FROZEN_101010", f"Expected FROZEN_101010, got {st}"
        frz10_states.append(g[hOut].copy())

        g = np.tile(crystal, (H, 1))
        g[hA] = hc.shift1d(S_phases[0], 2 * W)
        g[hOut] = S_phases[pO].copy()
        tail = np.zeros((64, N), dtype=np.uint8)
        for t in range(560):
            if t >= 496:
                tail[t - 496] = g[hOut]
            g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops_on, W)
        st = hc.classify_hex_seam_z2(tail, 0, W, crystal, inv_crystal)[0]
        assert st == "CHAOS_p1", f"Expected CHAOS_p1, got {st}"
        chaos_states.append(g[hOut].copy())

    assert len({s.tobytes() for s in frz10_states}) == 4
    assert len({s.tobytes() for s in chaos_states}) == 4
    return frz10_states, chaos_states


def run_part_1a(W: int):
    print("=== PHASE 12 EXP 1a: UNEQUAL-LENGTH TOPOLOGY (10x10) & 64-RULE Z2 RELAY DIAGNOSIS ===", flush=True)
    # 1. Exact unequal-length 2-path topology enumeration on 10x10 (200/200 live)
    L10 = 10
    H10, hid10, yp10, ym10, _ = hc.build_torus(L10)
    y_all10 = yp10 + ym10
    assert len(y_all10) == 200
    jmap = {}
    for tr in y_all10:
        for i in range(3):
            for j in range(3):
                if i != j:
                    jmap.setdefault(tr[i], []).append((tr[j][0], tr[j][1], tr))
    det_map = {}
    for tr in y_all10:
        for a in tr:
            det_map.setdefault(a, []).append(tr)

    hSrc10 = hid10(2, 2)
    by_len = {k: [] for k in range(4)}
    for s0 in range(6):
        by_len[0].append((hSrc10, s0, (hSrc10,), (), (), s0))
    frontier = []
    for s0 in range(6):
        for h1, s1, tr1 in jmap.get((hSrc10, s0), []):
            if h1 != hSrc10:
                frontier.append((h1, s1, (hSrc10, h1), (tr1,), (), s0))
    for k in range(1, 4):
        nf = []
        for ch, sin, hp, jp, ts, s0 in frontier:
            for turn in range(1, 6):
                sout = (sin + turn) % 6
                by_len[k].append((ch, sout, hp, jp, ts + (turn,), s0))
                if k < 3:
                    for nh, nsin, ntr in jmap.get((ch, sout), []):
                        if nh not in hp and ntr not in jp:
                            nf.append((nh, nsin, hp + (nh,), jp + (ntr,), ts + (turn,), s0))
        frontier = nf

    unequal_topo = {}
    for L1, L2 in [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]:
        m1, m2 = {}, {}
        for p in by_len[L1]:
            for tr in det_map.get((p[0], p[1]), []):
                if tr not in p[3]:
                    m1.setdefault(tr, []).append(p)
        for p in by_len[L2]:
            for tr in det_map.get((p[0], p[1]), []):
                if tr not in p[3]:
                    m2.setdefault(tr, []).append(p)
        d_hits = 0
        s_hits = 0
        for tr in set(m1) & set(m2):
            for p1 in m1[tr]:
                for p2 in m2[tr]:
                    if (p1[0], p1[1]) == (p2[0], p2[1]):
                        continue
                    if set(p1[2][1:]) & set(p2[2][1:]):
                        continue
                    if p1[5] != p2[5]:
                        if set(p1[3]) & set(p2[3]):
                            continue
                        d_hits += 1
                    else:
                        j1_rest = set(p1[3][1:]) if L1 >= 1 else set()
                        j2_rest = set(p2[3][1:]) if L2 >= 1 else set()
                        if (j1_rest & set(p2[3])) or (j2_rest & set(p1[3])):
                            continue
                        s_hits += 1
        key = f"L{L1}_L{L2}"
        unequal_topo[key] = {"L1": L1, "L2": L2, "distinct_seam_hits": d_hits, "same_seam_ysplit_hits": s_hits}
        print(f"  10x10 unequal-length ({L1},{L2}): distinct_seam={d_hits}, same_seam_ysplit={s_hits}", flush=True)

    # 2. Exhaustive 64-rule (30/86)^6 single-hop FROZEN_101010 propagation diagnosis (8x8, 128/128 live)
    L8 = 8
    N = 6 * W
    H8, hid8, yp8, ym8, adj8 = hc.build_torus(L8)
    y_all8 = yp8 + ym8
    assert len(y_all8) == 128
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)

    hSrc = hid8(1, 0)
    hRel = hid8(1, 1)
    Y_in = ((hid8(1, 0), 2), (hid8(1, 1), 0), (hid8(0, 1), 4))
    spec = [Y_in]
    y_bg = [tr for tr in y_all8 if tr not in spec]
    hc.assert_exact_partition([y_bg, spec], H8, 128)
    hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
    ops = [(Y_in, 0, (False, True, False), "xor")]

    dist_act = hc.bfs_dist(adj8, {hSrc, hRel})
    bulk_h = [h for h in range(H8) if dist_act[h] >= 3]

    static_count = 0
    spread_count = 0
    p1_vals = []
    min_blk_all = 1.0
    for bits in range(64):
        tup = tuple(30 if ((bits >> s) & 1) else 86 for s in range(6))
        msk = np.tile(alt_m, (H8, 1))
        msk[hRel, :] = hc.make_sector_mask(W, tup)
        g = np.tile(crystal, (H8, 1))
        g[hSrc] = inv_crystal.copy()
        tail = np.zeros((32, N), dtype=np.uint8)
        min_blk = 1.0
        for t in range(180):
            blk = float(np.mean(g[bulk_h] == crystal[None, :]))
            if blk < min_blk:
                min_blk = blk
            if t >= 148:
                tail[t - 148] = g[hRel]
            g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
        assert min_blk == 1.0, f"1a bulk={min_blk}"
        min_blk_all = min(min_blk_all, min_blk)
        p1 = float(np.mean(tail[1:] == tail[:-1]))
        p1_vals.append(p1)
        if p1 > 0.99:
            static_count += 1
        if np.any(g[hRel, W:] != crystal[W:]):
            spread_count += 1

    diag = {
        "total_rules_tested": 64,
        "static_p1_gt_0p99_count": static_count,
        "spreads_to_other_seams_count": spread_count,
        "min_p1_lock": round(min(p1_vals), 4),
        "max_p1_lock": round(max(p1_vals), 4),
        "min_bulk_d3_lock_every_tick": round(min_blk_all, 5),
    }
    print(
        f"  64-rule 1-hop FROZEN_101010 diagnosis: static(p1>0.99)={static_count}/64, "
        f"spreads_to_other_seams={spread_count}/64, p1=[{diag['min_p1_lock']}, {diag['max_p1_lock']}], "
        f"bulk={min_blk_all:.5f}",
        flush=True,
    )
    return {
        "unequal_length_2path_topology_10x10": unequal_topo,
        "single_hop_frozen101010_relay_diagnosis_64_rules": diag,
    }


def run_exp1():
    W = 48
    N = 6 * W
    L = 8
    T_sim = 360

    part1a = run_part_1a(W)

    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)
    s24 = (30, 30, 86, 30, 86, 30)
    r30 = (30, 30, 30, 30, 30, 30)

    frz10_raw, chaos_raw = harvest_frozen_and_chaos_states(W)

    # ------------------------------------------------------------------
    # Define 6 concrete strictly in-lattice unequal-length & speed-asymmetric
    # 2-path differential 3-arm XOR detectors on 8x8 (128/128 live)
    # ------------------------------------------------------------------
    hSrc = hid(2, 2)

    # Geometry A: (0, 2) Direct + 2-Hop distinct-seam
    # p1: hSrc=(2,2) seam 0 -> Y_det=((2,1),2), ((2,2),0), ((1,2),4) -> writes hDet=(2,1)
    # p2: hSrc=(2,2) seam 2 -> Y_a=((2,2),2),((2,3),0),((1,3),4) -> (1,3) -> Y_b=((1,2),1),((2,2),3),((1,3),5) -> (1,2) -> Y_det
    hDet_02 = hid(2, 1)
    Y_02_a   = ((hid(2, 2), 2), (hid(2, 3), 0), (hid(1, 3), 4))  # writes (1,3)
    Y_02_b   = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))  # writes (1,2)
    Y_02_det = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))  # writes (2,1) = arm1(hSrc) ^ arm2((1,2)) ^ hDet
    # Shield hSrc from all other junctions touching hSrc=(2,2) so bp_Src == 0.000000
    Y_02_s1  = ((hid(2, 2), 1), (hid(3, 2), 3), (hid(2, 3), 5))  # writes (3,2)
    Y_02_s4  = ((hid(3, 1), 2), (hid(3, 2), 0), (hid(2, 2), 4))  # writes (3,1)
    Y_02_s5  = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))  # writes (3,1) -> shields both hSrc and hDet!
    ops_02 = [
        (Y_02_a,   0, (False, False, True), "xor"),
        (Y_02_b,   0, (True, False, False), "xor"),
        (Y_02_det, 0, (True, False, False), "xor"),
        (Y_02_s1,  0, (False, True, False), "xor"),
        (Y_02_s4,  0, (True, False, False), "xor"),
        (Y_02_s5,  0, (False, True, False), "xor"),
    ]

    # Geometry B: (1, 2) Same-Seam Y_split (1-hop vs 2-hop)
    # Y_split = ((2,1),2), ((2,2),0), ((1,2),4) -> writes (2,1) AND (1,2) from hSrc=(2,2) seam 0
    # Y_mid   = ((1,1),1), ((2,1),3), ((1,2),5) -> writes (1,1) ONLY from (1,2)
    # Y_det   = ((2,0),2), ((2,1),0), ((1,1),4) -> writes hDet=(2,0) = (2,1) ^ (1,1) ^ hDet
    hDet_12 = hid(2, 0)
    Y_12_spl = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))  # writes (2,1) & (1,2)
    Y_12_mid = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))  # writes (1,1)
    Y_12_det = ((hid(2, 0), 2), (hid(2, 1), 0), (hid(1, 1), 4))  # writes (2,0)
    # Shield hSrc=(2,2) seams 1..5 so bp_Src == 0.000000
    Y_12_s1  = ((hid(2, 2), 1), (hid(3, 2), 3), (hid(2, 3), 5))  # writes (3,2)
    Y_12_s2  = ((hid(2, 2), 2), (hid(2, 3), 0), (hid(1, 3), 4))  # writes (2,3)
    Y_12_s3  = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))  # writes (1,3)
    Y_12_s4  = ((hid(3, 1), 2), (hid(3, 2), 0), (hid(2, 2), 4))  # writes (3,1)
    Y_12_s5  = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))  # writes (3,1)
    # Shield (2,1) <-> (2,0) extra seam if any: Y_p(2,0)=((2,0),1),((3,0),3),((2,1),5) -> writes (3,0)
    Y_12_sh0 = ((hid(2, 0), 1), (hid(3, 0), 3), (hid(2, 1), 5))  # writes (3,0)
    ops_12 = [
        (Y_12_spl, 0, (True, False, True),  "xor"),
        (Y_12_mid, 0, (True, False, False), "xor"),
        (Y_12_det, 0, (True, False, False), "xor"),
        (Y_12_s1,  0, (False, True, False), "xor"),
        (Y_12_s2,  0, (False, True, False), "xor"),
        (Y_12_s3,  0, (False, False, True), "xor"),
        (Y_12_s4,  0, (True, False, False), "xor"),
        (Y_12_s5,  0, (False, True, False), "xor"),
        (Y_12_sh0, 0, (False, True, False), "xor"),
    ]

    # Geometry C: (1, 1) Same-Seam Y_split Speed-Asymmetric / Chiral
    # hSrc=(2,2) seam 1 -> Y_split=((2,2),1),((3,2),3),((2,3),5) -> hE=(3,2), hSE=(2,3) -> Y_det -> hDet=(3,3)
    hE, hSE, hDet_ys = hid(3, 2), hid(2, 3), hid(3, 3)
    Y_ys_spl = ((hid(2, 2), 1), (hid(3, 2), 3), (hid(2, 3), 5))
    Y_ys_det = ((hid(3, 2), 2), (hid(3, 3), 0), (hid(2, 3), 4))
    Y_ys_s0  = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Y_ys_s2  = ((hid(2, 2), 2), (hid(2, 3), 0), (hid(1, 3), 4))
    Y_ys_s3  = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_ys_s4  = ((hid(3, 1), 2), (hid(3, 2), 0), (hid(2, 2), 4))
    Y_ys_s5  = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    ops_ys = [
        (Y_ys_spl, 0, (False, True, True),  "xor"),
        (Y_ys_det, 0, (False, True, False), "xor"),
        (Y_ys_s0,  0, (True, False, False), "xor"),
        (Y_ys_s2,  0, (False, False, True), "xor"),
        (Y_ys_s3,  0, (False, False, True), "xor"),
        (Y_ys_s4,  0, (True, False, False), "xor"),
        (Y_ys_s5,  0, (False, True, False), "xor"),
    ]

    archs = [
        (
            "Direct_Plus_2Hop_30",
            0, hDet_02, ops_02,
            {hid(1, 3): r30, hid(1, 2): r30, hDet_02: r30},
            {hSrc, hid(1, 3), hid(1, 2), hDet_02},
        ),
        (
            "Direct_Plus_2Hop_s24",
            0, hDet_02, ops_02,
            {hid(1, 3): s24, hid(1, 2): s24, hDet_02: s24},
            {hSrc, hid(1, 3), hid(1, 2), hDet_02},
        ),
        (
            "SameSeam_Ysplit_1Hop_vs_2Hop_30",
            0, hDet_12, ops_12,
            {hid(2, 1): r30, hid(1, 2): r30, hid(1, 1): r30, hDet_12: r30},
            {hSrc, hid(2, 1), hid(1, 2), hid(1, 1), hDet_12},
        ),
        (
            "SameSeam_Ysplit_1Hop_vs_2Hop_s24",
            0, hDet_12, ops_12,
            {hid(2, 1): s24, hid(1, 2): s24, hid(1, 1): s24, hDet_12: s24},
            {hSrc, hid(2, 1), hid(1, 2), hid(1, 1), hDet_12},
        ),
        (
            "SameSeam_Ysplit_SpeedAsym_30_s24",
            1, hDet_ys, ops_ys,
            {hE: r30, hSE: s24, hDet_ys: r30},
            {hSrc, hE, hSE, hDet_ys},
        ),
        (
            "SameSeam_Ysplit_Chiral_s24_s24",
            1, hDet_ys, ops_ys,
            {hE: s24, hSE: s24, hDet_ys: s24},
            {hSrc, hE, hSE, hDet_ys},
        ),
    ]

    print("\n=== PHASE 12 EXP 1b: STRICTLY IN-LATTICE UNEQUAL-LENGTH & SPEED-ASYMMETRIC DELAY-XOR SUITE ===", flush=True)
    part1b = {}
    csv_rows = []
    for aname, s_seam, hDet, ops, rule_map, act_set in archs:
        spec = [o[0] for o in ops]
        y_bg = [tr for tr in y_all if tr not in spec]
        hc.assert_exact_partition([y_bg, spec], H, 128)
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)

        dist_act = hc.bfs_dist(adj, act_set)
        bulk_h = [h for h in range(H) if dist_act[h] >= 3]
        assert len(bulk_h) > 0

        msk = np.tile(alt_m, (H, 1))
        src_alt = alt_m if (s_seam % 2 == 0) else (~alt_m)
        msk[hSrc, :] = src_alt
        for h_r, tup in rule_map.items():
            msk[h_r, :] = hc.make_sector_mask(W, tup)

        ref_S = {}
        for p in range(4):
            trj = np.zeros((T_sim, N), dtype=np.uint8)
            cur = hc.shift1d(S_phases[p], s_seam * W)
            for t in range(T_sim):
                trj[t] = cur
                cur = hc.step_1d_alt(cur, src_alt)
            ref_S[p] = trj

        families = {
            "S": [hc.shift1d(S_phases[p], s_seam * W) for p in range(4)],
            "FROZEN_010101": [crystal.copy() for _ in range(4)],
            "FROZEN_101010": [hc.shift1d(st, s_seam * W) for st in frz10_raw],
            "CHAOS_p1": [hc.shift1d(st, s_seam * W) for st in chaos_raw],
        }

        arch_res = {"n_specialized_junctions": len(ops), "bulk_d3_count": len(bulk_h)}
        parts = []
        for fname, states in families.items():
            ign_n = 0
            ign_ts = []
            max_bp = 0.0
            min_blk = 1.0
            for idx, st_init in enumerate(states):
                g = np.tile(crystal, (H, 1))
                g[hSrc] = st_init.copy()
                t_ign = None
                for t in range(T_sim):
                    blk = float(np.mean(g[bulk_h] == crystal[None, :]))
                    if blk < min_blk:
                        min_blk = blk
                    if fname == "S":
                        he = float(np.mean(g[hSrc] != ref_S[idx][t]))
                        if he > max_bp:
                            max_bp = he
                    elif fname == "FROZEN_010101":
                        he = float(np.mean(g[hSrc] != crystal))
                        if he > max_bp:
                            max_bp = he
                    if t_ign is None and np.any(g[hDet] != crystal):
                        t_ign = t
                    g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                if t_ign is not None:
                    ign_n += 1
                    ign_ts.append(t_ign)

            if fname in ("S", "FROZEN_010101"):
                assert max_bp == 0.0, f"{aname} {fname} bp={max_bp}"
            assert min_blk == 1.0, f"{aname} {fname} bulk={min_blk}"

            mean_t = round(float(np.mean(ign_ts)), 2) if ign_ts else None
            arch_res[fname] = {
                "n_trials": 4,
                "ignited": ign_n,
                "ignited_pct": round(100.0 * ign_n / 4.0, 2),
                "mean_ignition_t": mean_t,
                "max_backprop_ham_Src": round(max_bp, 6) if fname in ("S", "FROZEN_010101") else None,
                "min_bulk_d3_lock_every_tick": round(min_blk, 5),
            }
            parts.append(f"{fname}={ign_n}/4(t={mean_t})")
            csv_rows.append({
                "architecture": aname,
                "family": fname,
                "n_trials": 4,
                "ignited": ign_n,
                "ignited_pct": f"{100.0 * ign_n / 4.0:.2f}",
                "mean_ignition_t": str(mean_t),
                "max_bp_Src": f"{max_bp:.6f}" if fname in ("S", "FROZEN_010101") else "N/A",
                "bulk_d3_every_tick": f"{min_blk:.5f}",
            })
        selective = (
            arch_res["S"]["ignited"] == 4
            and arch_res["FROZEN_010101"]["ignited"] == 0
            and arch_res["FROZEN_101010"]["ignited"] == 0
            and arch_res["CHAOS_p1"]["ignited"] == 0
        )
        arch_res["z2_blind_S_selective"] = selective
        part1b[aname] = arch_res
        print(f"  {aname:34s} | {' | '.join(parts)} | sel={selective}", flush=True)

    payload = {
        "experiment": "Phase 12 Exp 1 — Unequal-Length Temporal Delay-XOR Detectors & Z2 Relay-Ignition Obstruction",
        "lattice": {"L_1b": L, "H_1b": H, "W": W, "N": N, "live_junctions_1b": 128, "L_topo": 10, "live_junctions_topo": 200},
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": ["harvest_frozen_and_chaos_states (tau=2 gated pulse at t=160 to generate 4 distinct FROZEN_101010 inputs)"],
            "T_sim": T_sim,
            "every_tick_bulk_and_bp_asserted": True,
        },
        "part_1a_topology_and_relay_diagnosis": part1a,
        "part_1b_unequal_delay_xor_detectors": part1b,
        "selective_count": sum(1 for v in part1b.values() if v["z2_blind_S_selective"]),
        "total_detectors_tested": len(part1b),
    }
    (DATA / "exp1_unequal_delay_xor.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp1_unequal_delay_xor.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp1_unequal_delay_xor.json and exp1_unequal_delay_xor.csv", flush=True)


if __name__ == "__main__":
    run_exp1()
