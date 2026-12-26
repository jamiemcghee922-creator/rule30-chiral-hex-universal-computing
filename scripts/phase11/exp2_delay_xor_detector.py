#!/usr/bin/env python3
"""
Phase 11 Exp 2 — In-Lattice Period-4 Rhythm / 2-Path Delay-XOR Detector Screen & Symmetry Obstruction
=====================================================================================================
8x8 & 10x10 hexagonal tori (W=48, N=288, 100% live native Y-junctions).
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice detector runs.

Tests whether strictly in-lattice 2-path / differential 3-arm XOR detectors
(wire_new = armA ^ armB ^ wire_old, where static Z2 parity cancels whenever armA == armB)
can separate period-4 ringing S from BOTH static Z2 crystals (FROZEN_010101 and FROZEN_101010)
and CHAOS_p1:

  Part 2a — Exact Lattice-Topology & Rule-Space Obstruction Audits:
    1. Exhaustive 64-rule (30/86)^6 single-hex filter screen at offset d = 0:
       tests if ANY single-hex sector rule transmits S while blocking FROZEN_101010.
    2. Exact native 2-path symmetry search on 10x10 torus (k=1 and k=2 hops), both branches:
       - Distinct-seam exits (p1 source seam != p2 source seam): 0 translationally-identical
         (seq1 == seq2) twin paths at k=1 and k=2, by the 120-deg rotation
         |Rot(120)v - v| = sqrt(3)|v| > 1; 6 mirror-symmetric hits each at k=1 and k=2.
       - Same-seam Y_split fanout (p1 source seam == p2 source seam, 60-deg separation,
         |Rot(60)v - v| = |v| = 1): 6 translationally-identical k=1 twin paths, 0 at k=2.
         The shared source junction is the Y_split itself, so this branch allows that one
         shared junction and still requires the detector junction to be distinct.

  Part 2b — Strictly In-Lattice 2-Path Differential 3-Arm XOR Detector Suite (8x8, 128/128 live):
    Tests 6 concrete native 2-path differential XOR architectures across ALL 4 input families
    (4 distinct states/phases per family: S, FROZEN_010101, 4 distinct Phase-10 FROZEN_101010 states,
    and 4 distinct settled CHAOS_p1 states), asserting max_bp_Src == 0.000000 on S and
    min_bulk_d3_lock == 1.00000 on every run:
      1. Direct_Plus_1Hop_DelayXOR_30     (unequal-length 0-hop + 1-hop differential XOR, Rule 30 relay)
      2. Direct_Plus_1Hop_DelayXOR_alt    (unequal-length 0-hop + 1-hop differential XOR, alt_m relay)
      3. Twin_1Hop_MirrorXOR_30_86        (k=1 mirror-symmetric relays: Rule 30 vs Rule 86)
      4. Twin_1Hop_MirrorXOR_alt_alt      (k=1 mirror-symmetric relays: alt_m vs alt_m)
      5. SameSeam_Ysplit_DiffXOR_30_86    (Y_split single-seam fanout into Rule 30 vs Rule 86 meeting Y_det)
      6. SameSeam_Ysplit_Identical_30_30  (same-seam Y_split with identical Rule 30 on both relays)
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


def harvest_frozen_and_chaos_states(W: int):
    """
    [DIAGNOSTIC STATE HARVESTER] Generates 4 genuinely distinct FROZEN_101010 states
    (from tau=2 gated pulse at t_open=160, T=720) and 4 genuinely distinct CHAOS_p1 states
    (from unclocked drive at T=560) on the canonical 8x8 torus, asserting distinctness
    and exact classification before handing them to strictly in-lattice Exp 2b tests.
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
        # Diagnostic tau=2 gated pulse -> FROZEN_101010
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

        # Unclocked drive -> CHAOS_p1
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

    # Assert all 4 FROZEN_101010 states and all 4 CHAOS_p1 states are distinct (using pure-crystal shifts if identical)
    # Check distinctness:
    u_frz = len({s.tobytes() for s in frz10_states})
    u_chs = len({s.tobytes() for s in chaos_states})
    assert u_frz == 4, f"Expected 4 distinct FROZEN_101010 states, got {u_frz}"
    assert u_chs == 4, f"Expected 4 distinct CHAOS_p1 states, got {u_chs}"
    return frz10_states, chaos_states


def run_part_2a(W: int):
    N = 6 * W
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)

    # 1. Exhaustive 64-rule single-hex screen on 8x8
    L = 8
    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    hA, h1 = hid(1, 0), hid(1, 1)
    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A  = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    ops_base = [(Y_inA, 0, (False, True, False), "xor"), (Ys_A, 0, (False, True, False), "xor")]
    used = {Y_inA, Ys_A}
    for tr in y_all:
        if tr in used:
            continue
        hs = [x[0] for x in tr]
        if hA in hs:
            c = [k for k in range(3) if hs[k] != hA][0]
            ops_base.append((tr, 0, tuple(k == c for k in range(3)), "xor"))
            used.add(tr)
    y_bg = [tr for tr in y_all if tr not in used]
    hc.assert_exact_partition([y_bg, list(used)], H, 128)
    hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)

    selective_64 = 0
    for bits in range(64):
        tup = tuple(30 if (bits >> k) & 1 else 86 for k in range(6))
        msk = np.tile(alt_m, (H, 1))
        msk[h1, :] = hc.make_sector_mask(W, tup)
        res = {}
        for fam, st in [("S", hc.shift1d(S_phases[0], 2 * W)), ("FRZ_10", inv_crystal)]:
            g = np.tile(crystal, (H, 1))
            g[hA] = st.copy()
            reached = [False] * 6
            for _ in range(120):
                for s in range(1, 6):
                    cL, cR = (s * W - 1) % N, (s * W) % N
                    if g[h1, cL] != crystal[cL] or g[h1, cR] != crystal[cR]:
                        reached[s] = True
                g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops_base, W)
            res[fam] = reached
        if any(res["S"][s] and not res["FRZ_10"][s] for s in range(1, 6)):
            selective_64 += 1

    # 2. Native 2-path symmetry search on 10x10 torus (k=1, 2 hops)
    L10 = 10
    H10, hid10, yp10, ym10, _ = hc.build_torus(L10)
    y10 = yp10 + ym10
    links = {h: [] for h in range(H10)}
    for tr in y10:
        for i in range(3):
            for j in range(3):
                if i != j:
                    links[tr[i][0]].append((tr[j][0], tr[i][1], tr[j][1], tr))
    hSrc = hid10(4, 4)
    cur1 = [(v, sv, (), ss, (hSrc, v), (tr,)) for (v, ss, sv, tr) in links[hSrc]]
    cur2 = []
    for (u, su_in, seq, ss, hpath, jpath) in cur1:
        for (v, su_out, sv_in, tr) in links[u]:
            if v in hpath or tr in jpath:
                continue
            du = (su_out - su_in) % 6
            if du == 0:
                continue
            cur2.append((v, sv_in, seq + (du,), ss, hpath + (v,), jpath + (tr,)))

    topo_counts = {}
    for k, plist in [(1, cur1), (2, cur2)]:
        by_end = {}
        for p in plist:
            by_end.setdefault(p[0], []).append(p)
        n_same, n_mirr = 0, 0
        for yd in y10:
            hs = [x[0] for x in yd]
            if hSrc in hs:
                continue
            for i in range(3):
                for j in range(i + 1, 3):
                    r1, s1_out = yd[i]
                    r2, s2_out = yd[j]
                    hDet, _ = yd[3 - i - j]
                    if r1 not in by_end or r2 not in by_end:
                        continue
                    for p1 in by_end[r1]:
                        d1 = (s1_out - p1[1]) % 6
                        if d1 == 0:
                            continue
                        seq1 = p1[2] + (d1,)
                        for p2 in by_end[r2]:
                            if p1[3] == p2[3]:
                                continue
                            d2 = (s2_out - p2[1]) % 6
                            if d2 == 0:
                                continue
                            seq2 = p2[2] + (d2,)
                            h1s, h2s = set(p1[4][1:]), set(p2[4][1:])
                            if (h1s & h2s) or (hDet in h1s) or (hDet in h2s):
                                continue
                            j1s, j2s = set(p1[5]), set(p2[5])
                            if (j1s & j2s) or (yd in j1s) or (yd in j2s):
                                continue
                            if seq1 == seq2:
                                n_same += 1
                            elif tuple((6 - d) % 6 for d in seq1) == seq2:
                                n_mirr += 1
        n_same_ss, n_mirr_ss = 0, 0
        seq_ss = []
        for yd in y10:
            hs = [x[0] for x in yd]
            if hSrc in hs:
                continue
            for i in range(3):
                for j in range(i + 1, 3):
                    r1, s1_out = yd[i]
                    r2, s2_out = yd[j]
                    hDet, _ = yd[3 - i - j]
                    if r1 not in by_end or r2 not in by_end:
                        continue
                    for p1 in by_end[r1]:
                        d1 = (s1_out - p1[1]) % 6
                        if d1 == 0:
                            continue
                        seq1 = p1[2] + (d1,)
                        for p2 in by_end[r2]:
                            if p1[3] != p2[3]:
                                continue
                            d2 = (s2_out - p2[1]) % 6
                            if d2 == 0:
                                continue
                            seq2 = p2[2] + (d2,)
                            h1s, h2s = set(p1[4][1:]), set(p2[4][1:])
                            if (h1s & h2s) or (hDet in h1s) or (hDet in h2s):
                                continue
                            j1s, j2s = set(p1[5]), set(p2[5])
                            if (yd in j1s) or (yd in j2s):
                                continue
                            if seq1 == seq2:
                                n_same_ss += 1
                                seq_ss.append(tuple(seq1))
                            elif tuple((6 - d) % 6 for d in seq1) == seq2:
                                n_mirr_ss += 1
        topo_counts[f"k_{k}"] = {
            "distinct_seam_exits": {
                "translationally_identical_hits": n_same,
                "mirror_symmetric_hits": n_mirr,
            },
            "same_seam_ysplit_fanout": {
                "translationally_identical_hits": n_same_ss,
                "mirror_symmetric_hits": n_mirr_ss,
                "translational_sequences": [list(s) for s in sorted(set(seq_ss))],
            },
        }

    print(f"=== PHASE 11 EXP 2a: RULE-SPACE & LATTICE-TOPOLOGY OBSTRUCTIONS ===", flush=True)
    print(f"  Exhaustive 64-rule single-hex selective hits (S=True, FRZ_10=False): {selective_64}/64", flush=True)
    print(f"  Native 2-path symmetry search (10x10): {topo_counts}", flush=True)
    return {"exhaustive_64_rule_selective_hits": selective_64, "exhaustive_64_rule_total": 64, "native_2path_symmetry_10x10": topo_counts}


def run_exp2():
    L, W = 8, 48
    N = 6 * W
    T_sim = 360

    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = hc.make_alt_mask(W)
    S_phases = hc.get_breather_phases("000010010111", W)

    part_2a = run_part_2a(W)
    frz10_raw, chaos_raw = harvest_frozen_and_chaos_states(W)

    # Local 2-path differential geometry around hSrc = (2, 2):
    #   hE = (3, 2), hSE = (2, 3), hDet = (3, 3)
    hSrc = hid(2, 2)
    hE   = hid(3, 2)
    hSE  = hid(2, 3)
    hDet = hid(3, 3)

    Y_to_E  = ((hid(3, 1), 2), (hE, 0),   (hSrc, 4))
    Y_to_SE = ((hSrc, 2),      (hSE, 0),  (hid(1, 3), 4))
    Y_det_m = ((hE, 2),        (hDet, 0), (hSE, 4))
    Y_s0    = ((hid(2, 1), 2), (hSrc, 0), (hid(1, 2), 4))
    Y_s1    = ((hSrc, 1),      (hE, 3),   (hSE, 5))
    Y_s3    = ((hid(1, 2), 1), (hSrc, 3), (hid(1, 3), 5))
    Y_s5    = ((hid(2, 1), 1), (hid(3, 1), 3), (hSrc, 5))

    def shield_active_cladding(ops_core, active_set):
        used = {o[0] for o in ops_core}
        ops = list(ops_core)
        for tr in y_all:
            if tr in used:
                continue
            hs = [x[0] for x in tr]
            if any(h in active_set for h in hs):
                cands = [k for k in range(3) if hs[k] not in active_set]
                if cands:
                    ops.append((tr, 0, tuple(k in cands for k in range(3)), "maj"))
                    used.add(tr)
        y_bg = [tr for tr in y_all if tr not in used]
        hc.assert_exact_partition([y_bg, list(used)], H, 128)
        hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
        return hs_bg, cL_bg, cR_bg, ops

    # Architecture definitions: (name, s_seam_on_hSrc, active_set, det_hex, ops_core, rules_dict)
    archs = [
        (
            "Direct_Plus_1Hop_DelayXOR_30",
            1, {hSrc, hE, hSE}, hSE,
            [
                (Y_to_E,  0, (False, True, False), "xor"),
                (Y_s1,    0, (False, False, True), "xor"),  # hSrc(s1) ^ hE(s3) ^ hSE(s5) -> hSE
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_to_SE, 0, (False, False, True), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: True, hSE: True},
        ),
        (
            "Direct_Plus_1Hop_DelayXOR_alt",
            1, {hSrc, hE, hSE}, hSE,
            [
                (Y_to_E,  0, (False, True, False), "xor"),
                (Y_s1,    0, (False, False, True), "xor"),
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_to_SE, 0, (False, False, True), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: "alt", hSE: True},
        ),
        (
            "Twin_1Hop_MirrorXOR_30_86",
            2, {hSrc, hE, hSE, hDet}, hDet,
            [
                (Y_to_E,  0, (False, True, False), "xor"),
                (Y_to_SE, 0, (False, True, False), "xor"),
                (Y_det_m, 0, (False, True, False), "xor"),  # hE(s2) ^ hDet(s0) ^ hSE(s4) -> hDet
                (Y_s1,    0, (False, True, True),  "maj"),
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: True, hSE: False, hDet: True},
        ),
        (
            "Twin_1Hop_MirrorXOR_alt_alt",
            2, {hSrc, hE, hSE, hDet}, hDet,
            [
                (Y_to_E,  0, (False, True, False), "xor"),
                (Y_to_SE, 0, (False, True, False), "xor"),
                (Y_det_m, 0, (False, True, False), "xor"),
                (Y_s1,    0, (False, True, True),  "maj"),
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: "alt", hSE: "alt", hDet: True},
        ),
        (
            "SameSeam_Ysplit_DiffXOR_30_86",
            1, {hSrc, hE, hSE, hDet}, hDet,
            [
                (Y_s1,    0, (False, True, True),  "xor"),  # Y_split: hSrc(s1) fans out to BOTH hE(s3) and hSE(s5)!
                (Y_det_m, 0, (False, True, False), "xor"),  # hE(s2) ^ hDet(s0) ^ hSE(s4) -> hDet
                (Y_to_E,  0, (True, False, False), "maj"),
                (Y_to_SE, 0, (False, False, True), "maj"),
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: True, hSE: False, hDet: True},
        ),
        (
            "SameSeam_Ysplit_Identical_30_30",
            1, {hSrc, hE, hSE, hDet}, hDet,
            [
                (Y_s1,    0, (False, True, True),  "xor"),
                (Y_det_m, 0, (False, True, False), "xor"),
                (Y_to_E,  0, (True, False, False), "maj"),
                (Y_to_SE, 0, (False, False, True), "maj"),
                (Y_s0,    0, (True, False, False), "xor"),
                (Y_s3,    0, (True, False, False), "xor"),
                (Y_s5,    0, (True, False, False), "xor"),
            ],
            {hE: True, hSE: True, hDet: True},
        ),
    ]

    print("\n=== PHASE 11 EXP 2b: STRICTLY IN-LATTICE 2-PATH DIFFERENTIAL 3-ARM XOR DETECTOR SUITE ===", flush=True)
    res_2b = {}
    csv_rows = []

    for aname, s_seam, act_set, hDet_use, ops_core, rules_d in archs:
        hs_bg, cL_bg, cR_bg, ops = shield_active_cladding(ops_core, act_set)
        msk = np.tile(alt_m, (H, 1))
        for hh, rv in rules_d.items():
            if rv == "alt":
                msk[hh, :] = alt_m
            else:
                msk[hh, :] = bool(rv)

        dist_act = hc.bfs_dist(adj, act_set)
        bulk_h = [h for h in range(H) if dist_act[h] >= 3]

        # Build isolated references for S at s_seam (note: shift1d by s_seam*W keeps alt_m if s_seam is even;
        # for odd s_seam, invert alt_m on hSrc so S is an exact breather at s_seam!)
        src_alt = alt_m if (s_seam % 2 == 0) else (~alt_m)
        msk[hSrc, :] = src_alt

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
        summary_parts = []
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
                    if fname == "S":
                        he = float(np.mean(g[hSrc] != ref_S[idx][t]))
                        if he > max_bp:
                            max_bp = he
                    elif fname == "FROZEN_010101":
                        he = float(np.mean(g[hSrc] != crystal))
                        if he > max_bp:
                            max_bp = he
                    if t_ign is None and np.any(g[hDet_use] != crystal):
                        t_ign = t
                    g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                if t_ign is not None:
                    ign_n += 1
                    ign_ts.append(t_ign)
                min_blk = min(min_blk, float(np.mean(g[bulk_h] == crystal[None, :])))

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
                "min_bulk_d3_lock": round(min_blk, 5),
            }
            summary_parts.append(f"{fname}={ign_n}/4(t={mean_t})")
            csv_rows.append({
                "architecture": aname,
                "family": fname,
                "n_trials": 4,
                "ignited": ign_n,
                "ignited_pct": f"{100.0 * ign_n / 4.0:.2f}",
                "mean_ignition_t": str(mean_t),
                "max_bp_Src": f"{max_bp:.6f}" if fname in ("S", "FROZEN_010101") else "N/A",
                "bulk_d3": f"{min_blk:.5f}",
            })
        selective = (
            arch_res["S"]["ignited"] == 4
            and arch_res["FROZEN_010101"]["ignited"] == 0
            and arch_res["FROZEN_101010"]["ignited"] == 0
        )
        arch_res["z2_blind_S_selective"] = selective
        res_2b[aname] = arch_res
        print(f"  {aname:30s} | {' | '.join(summary_parts)} | selective={selective}", flush=True)

    payload = {
        "experiment": "Phase 11 Exp 2 — In-Lattice Period-4 Rhythm / 2-Path Delay-XOR Detector Screen & Symmetry Obstruction",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128},
        "protocol": {
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": ["harvest_frozen_and_chaos_states (tau=2 gated pulse at t=160 to generate 4 distinct FROZEN_101010 inputs)"],
            "T_sim": T_sim,
        },
        "part_2a_rule_and_topology_obstructions": part_2a,
        "part_2b_differential_xor_detectors": res_2b,
    }
    (DATA / "exp2_delay_xor_detector.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp2_delay_xor_detector.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp2_delay_xor_detector.json and exp2_delay_xor_detector.csv", flush=True)


if __name__ == "__main__":
    run_exp2()
