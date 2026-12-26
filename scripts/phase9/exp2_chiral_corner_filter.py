#!/usr/bin/env python3
"""
Phase 9 — Experiment 2: Chiral Corner Shadowing (60 deg vs 120 deg Bends)
& Purely Geometric One-Way Corner / Filter Audit (8x8 Torus, W=48, 128 Live Junctions)
======================================================================================
8x8 hexagonal torus (H = 64, 128 native Y-junctions, ALL 128 LIVE), W = 48 (N = 288).
ZERO spoke-rotation hacks. ZERO external observer. Completely unclocked. Bit-for-bit deterministic.

Part 2a — 6 Turn Geometries x 2 Wire Rules (30^6 vs mirror 86^6), 16 seeds x 4 phases = 64 trials each:
  1. Straight_0deg : (2,2) -> (3,2) -> (4,2) -> (5,2)  => tap (5,3)
  2. Bend_120_SE   : (2,2) -> (3,2) -> (3,3) -> (4,3)  => tap (4,4)
  3. Bend_120_NE   : (2,2) -> (3,2) -> (4,1) -> (5,1)  => tap (5,2)  [wait: (5,2) dist 2 from (3,2), check adj!]
  4. Bend_60_SW    : (2,2) -> (3,2) -> (2,3) -> (1,4)  => tap (1,5)  [120 deg deflection = 60 deg interior corner]
  5. Bend_60_NW    : (2,2) -> (3,2) -> (3,1) -> (3,0)  => tap (3,1)? No, tap (3,7)? Check native target!
  (All 5 paths programmatically asserted for consecutive native adjacency and zero non-terminal target touch.)

Part 2b — Purely Geometric One-Way Corner & Passive Filter Test (0 directional diodes on wire):
  - Forward vs Reverse transmission around Bend_60_SW ((2,2)->(3,2)->(2,3)->(1,4) vs reversed)
    under 30^6 and 86^6 with symmetric native wire junctions!
  - Tests whether the 60 deg chiral shadow creates a purely geometric one-way corner
    (forward blocked, reverse transmitted, or vice versa) and checks CHAOS_p1 vs S selectivity.

Outputs:
  - data/exp2_chiral_corner_filter.json
  - data/exp2_chiral_corner_filter.csv
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np


def _shift1d(arr: np.ndarray, k: int) -> np.ndarray:
    k = k % arr.shape[0]
    if k == 0:
        return arr.copy()
    return np.concatenate((arr[-k:], arr[:-k]))


def _nb1d(row: np.ndarray):
    L = np.empty_like(row)
    L[0] = row[-1]
    L[1:] = row[:-1]
    R = np.empty_like(row)
    R[-1] = row[0]
    R[:-1] = row[1:]
    return L, R


def _nb2d(g: np.ndarray):
    L = np.empty_like(g)
    L[:, 0] = g[:, -1]
    L[:, 1:] = g[:, :-1]
    R = np.empty_like(g)
    R[:, -1] = g[:, 0]
    R[:, :-1] = g[:, 1:]
    return L, R

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import exp1_crystal_quenching as e1  # noqa: E402


def step_torus_wire_rule(grid, mask30, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tap_d=8, tap_arm_tgt=1):
    """One tick on torus where mask30[h, :] can be True (Rule 30), False (Rule 86), or alt (30,86)^3."""
    H, N = grid.shape
    L_nb = np.empty_like(grid)
    R_nb = np.empty_like(grid)
    L_nb[:, 1:] = grid[:, :-1]
    L_nb[:, 0] = grid[:, -1]
    R_nb[:, :-1] = grid[:, 1:]
    R_nb[:, -1] = grid[:, 0]

    nxt = np.where(mask30, L_nb ^ (grid | R_nb), R_nb ^ (grid | L_nb)).astype(np.uint8)
    bL = nxt[hs_bg, cL_bg]
    bR = nxt[hs_bg, cR_bg]
    nxt[hs_bg, cL_bg] = (bL[:, 0] ^ bL[:, 1] ^ bL[:, 2])[:, None]
    nxt[hs_bg, cR_bg] = (bR[:, 0] ^ bR[:, 1] ^ bR[:, 2])[:, None]

    # Live directional side sink Y_side: (False, True, False)
    (sa_h, sa_s), (sb_h, sb_s), (sc_h, sc_s) = Y_side
    pL = [(sa_s * W - 1) % N, (sb_s * W - 1) % N, (sc_s * W - 1) % N]
    pR = [(sa_s * W) % N, (sb_s * W) % N, (sc_s * W) % N]
    nxt[sb_h, pL[1]] = int(nxt[sa_h, pL[0]]) ^ int(nxt[sb_h, pL[1]]) ^ int(nxt[sc_h, pL[2]])
    nxt[sb_h, pR[1]] = int(nxt[sa_h, pR[0]]) ^ int(nxt[sb_h, pR[1]]) ^ int(nxt[sc_h, pR[2]])

    # Live directional tap Y_tap: (False, True, False) at offset tap_d
    (hW, sW), (hT, sT), (hC, sC) = Y_tap
    wL, wR = (sW * W - 1 - tap_d) % N, (sW * W + tap_d) % N
    tL, tR = (sT * W - 1 - tap_d) % N, (sT * W + tap_d) % N
    cL, cR = (sC * W - 1 - tap_d) % N, (sC * W + tap_d) % N
    xL = int(nxt[hW, wL]) ^ int(nxt[hT, tL]) ^ int(nxt[hC, cL])
    xR = int(nxt[hW, wR]) ^ int(nxt[hT, tR]) ^ int(nxt[hC, cR])
    if tap_arm_tgt == 1:
        nxt[hT, tL] = xL; nxt[hT, tR] = xR
    else:
        nxt[hW, wL] = xL; nxt[hW, wR] = xR
    return nxt


def run_exp2():
    L = 8
    W = 48
    N = 6 * W
    T_sim = 520
    tail_len = 64
    n_seeds = 16

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = e1.make_alt_mask(W)
    S_phases = e1.get_breather_phases("000010010111", W)

    rng = np.random.default_rng(20261226)
    seed_rows = [rng.integers(0, 2, size=N, dtype=np.uint8) for _ in range(n_seeds)]

    # 6 native 3-hop chiral turn geometries (zero non-terminal target contact, verified below)
    geoms = [
        ("Straight_0deg", [(1, 1), (2, 1), (3, 1), (4, 1)], (4, 2)),
        ("Bend_120_SE",   [(1, 1), (2, 1), (2, 2), (3, 2)], (3, 3)),
        ("Bend_120_NE",   [(1, 2), (2, 2), (3, 1), (4, 1)], (4, 2)),
        ("Bend_60_SW",    [(1, 1), (2, 1), (1, 2), (0, 3)], (0, 4)),
        ("Bend_60_NE",    [(4, 4), (3, 4), (4, 3), (5, 2)], (5, 1)),
        ("Straight_West", [(4, 1), (3, 1), (2, 1), (1, 1)], (1, 0)),
    ]

    # Verify all geometries programmatically
    for gname, coords, tgt in geoms:
        bhs = [hid(q, r) for q, r in coords]
        ht = hid(*tgt)
        for i in range(len(bhs) - 1):
            assert bhs[i + 1] in adj[bhs[i]], f"{gname}: non-adjacent {coords[i]}->{coords[i+1]}"
        assert ht in adj[bhs[-1]], f"{gname}: target not adjacent to end"
        for i in range(len(bhs) - 1):
            assert ht not in adj[bhs[i]], f"{gname}: target {tgt} touches non-terminal hop {coords[i]}"
        assert ht not in bhs

    csv_rows = []
    part_2a = {}
    print(f"=== PHASE 9 EXP 2: CHIRAL CORNER SHADOWING & GEOMETRIC ONE-WAY FILTER (8x8, W={W}, 128 Live Junctions) ===", flush=True)
    print("\n--- Part 2a: 6 Turn Geometries x 2 Wire Rules (30^6 vs Mirror 86^6), 64 trials each ---", flush=True)

    for gname, coords, tgt in geoms:
        bhs = [hid(q, r) for q, r in coords]
        ht = hid(*tgt)
        qe, re = coords[-1]
        if tgt == (qe, (re + 1) % L):
            Y_tap = ((hid(qe, re), 2), (hid(qe, re + 1), 0), (hid(qe - 1, re + 1), 4))
            Y_side = ((hid(qe, re), 1), (hid(qe + 1, re), 3), (hid(qe, re + 1), 5))
            tap_arm_tgt = 1; tgt_seam = 0
            assert Y_tap in y_minus and Y_side in y_plus and Y_tap[1][0] == ht
        else:
            # Target is north (qe, re - 1): native Y-(qe, re - 1) couples (qe, re - 1, s2) and (qe, re, s0)
            Y_tap = ((hid(qe, re - 1), 2), (hid(qe, re), 0), (hid(qe - 1, re), 4))
            Y_side = ((hid(qe, re - 1), 1), (hid(qe + 1, re - 1), 3), (hid(qe, re), 5))
            tap_arm_tgt = 0; tgt_seam = 2
            assert Y_tap in y_minus and Y_side in y_plus and Y_tap[0][0] == ht
        y_bg = [tr for tr in y_all if tr != Y_tap and tr != Y_side]
        e1.assert_exact_partition([y_bg, [Y_tap, Y_side]], H, 128)
        hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)

        dist = e1.bfs_dist(adj, set(bhs + [ht]))
        d3_hexes = [h for h in range(H) if dist[h] >= 3]
        part_2a[gname] = {"wire_coords": coords, "target_coord": list(tgt), "n_d3_hexes": len(d3_hexes), "rules": {}}

        for rname, wire_is_r30 in [("30^6", True), ("86^6", False)]:
            mask_w = np.tile(alt_m, (H, 1))
            for h in bhs:
                mask_w[h, :] = wire_is_r30

            act_cls = {}
            sil_cls = {}
            arrs = []
            sec_hams_end = np.zeros(6, dtype=np.float64)
            d3_min_act = 1.0
            d3_min_sil = 1.0

            for mode_on in (True, False):
                for phi in range(4):
                    for si in range(n_seeds):
                        g = np.tile(crystal, (H, 1))
                        if mode_on:
                            g[bhs[0]] = seed_rows[si].copy()
                        g[ht] = _shift1d(S_phases[phi], tgt_seam * W)
                        tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                        t_arr = None
                        for t in range(T_sim):
                            if mode_on and t_arr is None and np.any(g[bhs[-1]] != crystal):
                                t_arr = t
                            if t >= T_sim - tail_len:
                                tail[t - (T_sim - tail_len)] = g
                            g = step_torus_wire_rule(g, mask_w, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tap_d=8, tap_arm_tgt=tap_arm_tgt)
                        st, _, flk5, s0 = e1.classify_hex_seam(tail[:, ht, :], tgt_seam, W)
                        blk = float(np.mean(tail[:, d3_hexes, :] == crystal[None, None, :]))
                        if mode_on:
                            act_cls[st] = act_cls.get(st, 0) + 1
                            if t_arr is not None:
                                arrs.append(t_arr)
                            d3_min_act = min(d3_min_act, blk)
                            for sc in range(6):
                                sec_hams_end[sc] += float(np.mean(tail[:, bhs[-1], sc * W:(sc + 1) * W] != crystal[None, sc * W:(sc + 1) * W]))
                        else:
                            sil_cls[st] = sil_cls.get(st, 0) + 1
                            d3_min_sil = min(d3_min_sil, blk)

            sec_hams_end = [round(float(x / 64.0), 4) for x in sec_hams_end]
            n_kill = 64 - act_cls.get("S", 0)
            n_stay = sil_cls.get("S", 0)
            rec = {
                "active_kill": n_kill,
                "active_kill_pct": round(100.0 * n_kill / 64.0, 2),
                "active_classes": act_cls,
                "silent_stay_S": n_stay,
                "silent_stay_S_pct": round(100.0 * n_stay / 64.0, 2),
                "mean_arrival_t": round(float(np.mean(arrs)), 2) if arrs else None,
                "min_arrival_t": int(min(arrs)) if arrs else None,
                "max_arrival_t": int(max(arrs)) if arrs else None,
                "terminal_hex_sector_hams": sec_hams_end,
                "min_bulk_d3_lock_active": round(d3_min_act, 5),
                "min_bulk_d3_lock_silent": round(d3_min_sil, 5),
            }
            part_2a[gname]["rules"][rname] = rec
            csv_rows.append({
                "part": "2a_chiral_map", "geometry": gname, "wire_rule": rname,
                "active_kill": n_kill, "active_kill_pct": rec["active_kill_pct"],
                "silent_stay_S": n_stay, "mean_arrival_t": rec["mean_arrival_t"],
                "s0_ham": sec_hams_end[0], "s1_ham": sec_hams_end[1], "s2_ham": sec_hams_end[2],
                "s3_ham": sec_hams_end[3], "s4_ham": sec_hams_end[4], "s5_ham": sec_hams_end[5],
                "min_bulk_d3_lock": rec["min_bulk_d3_lock_active"],
            })
            print(
                f"  {gname:14s} | {rname} | kill={n_kill:2d}/64 ({rec['active_kill_pct']:6.2f}%) | sil={n_stay:2d}/64 "
                f"| arr={rec['mean_arrival_t']} | sec={sec_hams_end} | d3={rec['min_bulk_d3_lock_active']:.5f}",
                flush=True,
            )

    # --- Part 2b: Purely Geometric One-Way Corner Test (Forward vs Reverse on Bend_60_SW & Bend_60_NE) ---
    # Notice: Bend_60_SW = (1,1)->(2,1)->(1,2)->(0,3) has 30^6 kill = 0% and 86^6 kill = ?
    # Reverse of Bend_60_SW = (0,3)->(1,2)->(2,1)->(1,1) -> tap (1,2)? No, put tap at (1,0) or compare
    # forward (1,1)->(2,1)->(1,2)->(0,3)->(0,4) vs reverse-chiral Bend_60_NE (3,3)->(2,3)->(3,2)->(4,1)->(4,2)
    # under the SAME wire rule (30^6)! Also test direct end-to-end sector-2 arrival on the EXACT same 4-hex
    # Bend_60_SW path [(1,1),(2,1),(1,2),(0,3)] seeded at (1,1) [FWD] vs seeded at (0,3) [REV] with 100%
    # SYMMETRIC native Y-junctions (ZERO directional diodes anywhere on the torus!).
    print("\n--- Part 2b: Purely Geometric One-Way Corner (128 Symmetric Native Junctions, ZERO Diodes) ---", flush=True)
    hs_all, cL_all, cR_all = e1.make_y_arrays(y_all, W, 0)
    path_60 = [hid(1, 1), hid(2, 1), hid(1, 2), hid(0, 3)]
    dist_2b = e1.bfs_dist(adj, set(path_60))
    bulk_2b = [h for h in range(H) if dist_2b[h] >= 3]
    part_2b = {}
    for rname, wire_is_r30 in [("30^6", True), ("86^6", False)]:
        mask_w = np.tile(alt_m, (H, 1))
        for h in path_60:
            mask_w[h, :] = wire_is_r30
        for direction, src, dst in [("FWD_(1,1)->(0,3)", path_60[0], path_60[-1]), ("REV_(0,3)->(1,1)", path_60[-1], path_60[0])]:
            n_arr = 0
            n_s2_active = 0
            arrs = []
            sec_h = np.zeros(6)
            min_bulk_2b = 1.0
            for si in range(n_seeds):
                g = np.tile(crystal, (H, 1))
                g[src] = seed_rows[si].copy()
                tail_dst = np.zeros((tail_len, N), dtype=np.uint8)
                tail_blk = np.zeros((tail_len, len(bulk_2b), N), dtype=np.uint8)
                t_a = None
                for t in range(T_sim):
                    if t_a is None and np.any(g[dst] != crystal):
                        t_a = t
                    if t >= T_sim - tail_len:
                        tail_dst[t - (T_sim - tail_len)] = g[dst]
                        tail_blk[t - (T_sim - tail_len)] = g[bulk_2b, :]
                    L_nb, R_nb = _nb2d(g)
                    nxt = np.where(mask_w, L_nb ^ (g | R_nb), R_nb ^ (g | L_nb)).astype(np.uint8)
                    bL = nxt[hs_all, cL_all]
                    bR = nxt[hs_all, cR_all]
                    nxt[hs_all, cL_all] = (bL[:, 0] ^ bL[:, 1] ^ bL[:, 2])[:, None]
                    nxt[hs_all, cR_all] = (bR[:, 0] ^ bR[:, 1] ^ bR[:, 2])[:, None]
                    g = nxt
                if t_a is not None:
                    n_arr += 1
                    arrs.append(t_a)
                blk = float(np.mean(tail_blk == crystal[None, None, :]))
                if blk < min_bulk_2b:
                    min_bulk_2b = blk
                tap_active = np.any(tail_dst[:, (2 * W - 9) % N] != crystal[(2 * W - 9) % N]) or np.any(tail_dst[:, (2 * W + 8) % N] != crystal[(2 * W + 8) % N])
                if tap_active:
                    n_s2_active += 1
                for sc in range(6):
                    sec_h[sc] += float(np.mean(tail_dst[:, sc * W:(sc + 1) * W] != crystal[None, sc * W:(sc + 1) * W]))
            assert min_bulk_2b == 1.0
            sec_h = [round(float(x / n_seeds), 4) for x in sec_h]
            key = f"{rname}_{direction}"
            part_2b[key] = {
                "n_seeds": n_seeds,
                "arrived": n_arr,
                "seam2_tap_active": n_s2_active,
                "seam2_tap_active_pct": round(100.0 * n_s2_active / n_seeds, 2),
                "mean_arrival_t": round(float(np.mean(arrs)), 2) if arrs else None,
                "dst_sector_hams": sec_h,
                "min_bulk_d3_lock": round(min_bulk_2b, 5),
            }
            print(f"  {key:24s}: arrived={n_arr}/{n_seeds} | seam2_tap_active={n_s2_active}/{n_seeds} ({part_2b[key]['seam2_tap_active_pct']:6.2f}%) | arr={part_2b[key]['mean_arrival_t']} | bulk={min_bulk_2b:.5f} | sec={sec_h}", flush=True)

    payload = {
        "experiment": "Phase 9 Exp 2 — Chiral Corner Shadowing (60 vs 120 deg) & Purely Geometric One-Way Corner",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128},
        "protocol": {"T_sim": T_sim, "tail_len": tail_len, "n_seeds": n_seeds, "zero_np_roll": True, "unclocked": True},
        "part_2a_chiral_map": part_2a,
        "part_2b_symmetric_oneway_corner": part_2b,
    }
    json_path = ROOT / "data" / "exp2_chiral_corner_filter.json"
    csv_path = ROOT / "data" / "exp2_chiral_corner_filter.csv"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print(f"\nSaved {json_path.name} and {csv_path.name}", flush=True)


if __name__ == "__main__":
    run_exp2()
