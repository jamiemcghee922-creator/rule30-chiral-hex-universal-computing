#!/usr/bin/env python3
"""
Phase 9 — Experiment 3: Parallel Chaos-Wire Spacing & Multi-Wire Crosstalk
(d_wall = 1, 2, 3 Crystal Walls on 10x10 Torus, W=48, All 200 Junctions Live)
==============================================================================
10x10 hexagonal torus (H = 100, 200 native Y-junctions, ALL 200 LIVE), W = 48 (N = 288).
ZERO spoke-rotation hacks. ZERO external observer. Completely unclocked. Bit-for-bit deterministic.

Tests two parallel 3-hop chaos wires separated by d_wall in {1, 2, 3} crystal
hexagons (programmatically asserted min_graph_dist(Wire A, Wire B) == d_wall + 1):
  1. Co-propagating Straight (both 30^6 Eastward)
  2. Counter-propagating Straight (Wire A: 30^6 Eastward, Wire B: 86^6 Westward)
  3. Parallel 120-deg Z-Bends (both 30^6 SE Z-bends)

For each geometry x d_wall (16 seeds x 4 target phases = 64 trials per mode):
  - Mode A_ONLY (Wire A seeded, Wire B quiet): measures quiet-wire crosstalk
    leakage (any cell diff on Wire B), quiet-target false-trigger rate on hTgtB,
    wall-hex crystal lock, and d>=3 bulk lock.
  - Mode BOTH_ON (Wire A and Wire B both seeded): measures arrival mean/min/max/std
    (jitter) on both wires, target kill fidelity, wall-hex crystal lock, and d>=3 bulk lock.

Outputs:
  - data/exp3_parallel_wire_crosstalk.json
  - data/exp3_parallel_wire_crosstalk.csv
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


def min_wire_dist(adj, wA, wB):
    dist = e1.bfs_dist(adj, set(wA))
    return min(dist[h] for h in wB)


def run_exp3():
    L = 10
    W = 48
    N = 6 * W
    T_sim = 520
    tail_len = 64
    n_seeds = 16

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 200

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = e1.make_alt_mask(W)
    S_phases = e1.get_breather_phases("000010010111", W)

    rng = np.random.default_rng(20261226)
    seeds_A = [rng.integers(0, 2, size=N, dtype=np.uint8) for _ in range(n_seeds)]
    seeds_B = [rng.integers(0, 2, size=N, dtype=np.uint8) for _ in range(n_seeds)]

    configs = []
    for d_wall in (1, 2, 3):
        shift = d_wall + 1
        # 1. Co-propagating straight (targets outside the wall: A north, B south)
        wA_st = [(1, 1), (2, 1), (3, 1), (4, 1)]
        wB_st = [(1, 1 + shift), (2, 1 + shift), (3, 1 + shift), (4, 1 + shift)]
        configs.append(("CoProp_Straight", d_wall, wA_st, True, (5, 1), "east", wB_st, True, (4, 2 + shift), "south"))

        # 2. Counter-propagating straight: A = 30^6 East on r=1+shift (south target), B = 86^6 West on r=1 (north target)
        #    so Y_side writes strictly into cladding (never into a wire hex!)
        wA_cp = [(1, 1 + shift), (2, 1 + shift), (3, 1 + shift), (4, 1 + shift)]
        wB_cp = [(4, 1), (3, 1), (2, 1), (1, 1)]
        configs.append(("CounterProp_Straight", d_wall, wA_cp, True, (4, 2 + shift), "south", wB_cp, False, (1, 0), "north"))

        # 3. Parallel 120-deg Z-bends: tgtA=(4,2) east of wA[-1]=(3,2), tgtB=(3,3+sz) south of wB[-1]=(3,2+sz)
        #    so dist(tgtA, wB) >= 2 and dist(tgtB, wA) >= 2 even at d_wall = 1 (programmatically asserted below).
        sz = d_wall + 2
        wA_zb = [(1, 1), (2, 1), (2, 2), (3, 2)]
        wB_zb = [(1, 1 + sz), (2, 1 + sz), (2, 2 + sz), (3, 2 + sz)]
        configs.append(("Parallel_120_Zbend", d_wall, wA_zb, True, (4, 2), "east", wB_zb, True, (3, 3 + sz), "south"))

    csv_rows = []
    results = {}
    print(f"=== PHASE 9 EXP 3: PARALLEL CHAOS-WIRE CROSSTALK (10x10, W={W}, 200 Live Junctions, Unclocked) ===", flush=True)

    for gname, d_wall, cA, r30_A, tgtA, dirA, cB, r30_B, tgtB, dirB in configs:
        wA = [hid(q, r) for q, r in cA]
        wB = [hid(q, r) for q, r in cB]
        hTA = hid(*tgtA)
        hTB = hid(*tgtB)

        md = min_wire_dist(adj, wA, wB)
        assert md == d_wall + 1, f"{gname} d={d_wall}: expected min_dist={d_wall+1}, got {md}"
        assert hTA not in wA and hTA not in wB and hTB not in wA and hTB not in wB
        distA_chk = e1.bfs_dist(adj, set(wA))
        distB_chk = e1.bfs_dist(adj, set(wB))
        assert distB_chk[hTA] >= 2 and distA_chk[hTB] >= 2, f"{gname} d={d_wall}: target too close to other wire"
        for h in wA[:-1]:
            assert hTA not in adj[h], f"{gname} d={d_wall}: hTA touches non-terminal wA"
        for h in wB[:-1]:
            assert hTB not in adj[h], f"{gname} d={d_wall}: hTB touches non-terminal wB"

        # Build native tap + side-sink junctions for Wire A (north) and Wire B (south)
        def make_tap_pair(coords_end, tgt_dir):
            qe, re = coords_end
            if tgt_dir == "south":
                Y_tap = ((hid(qe, re), 2), (hid(qe, re + 1), 0), (hid(qe - 1, re + 1), 4))
                Y_side = ((hid(qe, re), 1), (hid(qe + 1, re), 3), (hid(qe, re + 1), 5))
                return (Y_tap, 8, (False, True, False), "xor"), (Y_side, 0, (False, True, False), "xor"), 0
            elif tgt_dir == "east":
                Y_tap = ((hid(qe, re), 1), (hid(qe + 1, re), 3), (hid(qe, re + 1), 5))
                Y_side = ((hid(qe + 1, re - 1), 2), (hid(qe + 1, re), 0), (hid(qe, re), 4))
                return (Y_tap, 8, (False, True, False), "xor"), (Y_side, 0, (True, False, False), "xor"), 3
            else:
                Y_tap = ((hid(qe, re - 1), 2), (hid(qe, re), 0), (hid(qe - 1, re), 4))
                Y_side = ((hid(qe, re - 1), 1), (hid(qe + 1, re - 1), 3), (hid(qe, re), 5))
                return (Y_tap, 8, (True, False, False), "xor"), (Y_side, 0, (False, True, False), "xor"), 2

        op_tA, op_sA, seamA = make_tap_pair(cA[-1], dirA)
        op_tB, op_sB, seamB = make_tap_pair(cB[-1], dirB)
        special = [op_tA[0], op_sA[0], op_tB[0], op_sB[0]]
        assert len(set(special)) == 4
        for Y in special:
            assert Y in y_all, f"Non-native {Y}"
        y_bg = [tr for tr in y_all if tr not in special]
        e1.assert_exact_partition([y_bg, special], H, 200)
        hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)
        dir_ops = [op_tA, op_sA, op_tB, op_sB]
        # Assert Y_side write arms are strictly cladding (never inside wA or wB!)
        for op_s in (op_sA, op_sB):
            w_idx = op_s[2].index(True)
            write_arm_h = op_s[0][w_idx][0]
            assert write_arm_h not in wA and write_arm_h not in wB, f"{gname} d={d_wall}: Y_side writes into wire!"

        mask_w = np.tile(alt_m, (H, 1))
        for h in wA:
            mask_w[h, :] = r30_A
        for h in wB:
            mask_w[h, :] = r30_B

        # Wall hexes = crystal hexes strictly between Wire A and Wire B (distA >= 1, distB >= 1, distA + distB == d_wall + 1)
        distA = e1.bfs_dist(adj, set(wA))
        distB = e1.bfs_dist(adj, set(wB))
        wall_hexes = [h for h in range(H) if distA[h] >= 1 and distB[h] >= 1 and (distA[h] + distB[h] == d_wall + 1) and h not in (hTA, hTB)]
        dist_all = e1.bfs_dist(adj, set(wA + wB + [hTA, hTB]))
        bulk_hexes = [h for h in range(H) if dist_all[h] >= 3]

        key = f"{gname}_d{d_wall}"
        results[key] = {
            "geometry": gname,
            "d_wall": d_wall,
            "min_graph_dist": md,
            "n_wall_hexes": len(wall_hexes),
            "n_bulk_d3_hexes": len(bulk_hexes),
            "modes": {},
        }

        for mode_name, b_active in [("A_ONLY_B_QUIET", False), ("BOTH_ACTIVE", True)]:
            n_tot = 64
            n_wB_leak = 0
            n_tB_false_kill = 0
            n_tA_kill = 0
            n_tB_kill = 0
            arrA_list = []
            arrB_list = []
            wall_locks = []
            bulk_locks = []
            clsA = {}
            clsB = {}

            for phi in range(4):
                for si in range(n_seeds):
                    g = np.tile(crystal, (H, 1))
                    g[wA[0]] = seeds_A[si].copy()
                    if b_active:
                        g[wB[0]] = seeds_B[si].copy()
                    g[hTA] = _shift1d(S_phases[phi], seamA * W)
                    g[hTB] = _shift1d(S_phases[phi], seamB * W)

                    tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                    tA = None
                    tB = None
                    wB_touched = False
                    for t in range(T_sim):
                        if tA is None and np.any(g[wA[-1]] != crystal):
                            tA = t
                        if b_active and tB is None and np.any(g[wB[-1]] != crystal):
                            tB = t
                        if (not b_active) and (not wB_touched) and np.any(g[wB, :] != crystal[None, :]):
                            wB_touched = True
                        if t >= T_sim - tail_len:
                            tail[t - (T_sim - tail_len)] = g
                        g = e1.step_torus_ops(g, mask_w, hs_bg, cL_bg, cR_bg, dir_ops, W)

                    stA = e1.classify_hex_seam(tail[:, hTA, :], seamA, W)[0]
                    stB = e1.classify_hex_seam(tail[:, hTB, :], seamB, W)[0]
                    clsA[stA] = clsA.get(stA, 0) + 1
                    clsB[stB] = clsB.get(stB, 0) + 1
                    if stA != "S":
                        n_tA_kill += 1
                    if stB != "S":
                        n_tB_kill += 1
                        if not b_active:
                            n_tB_false_kill += 1
                    if wB_touched:
                        n_wB_leak += 1
                    if tA is not None:
                        arrA_list.append(tA)
                    if tB is not None:
                        arrB_list.append(tB)
                    wlk = float(np.mean(tail[:, wall_hexes, :] == crystal[None, None, :]))
                    blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :])) if bulk_hexes else 1.0
                    wall_locks.append(wlk)
                    bulk_locks.append(blk)

            mrec = {
                "n_trials": n_tot,
                "wireB_crosstalk_leaked": n_wB_leak if not b_active else None,
                "wireB_crosstalk_pct": round(100.0 * n_wB_leak / n_tot, 2) if not b_active else None,
                "tgtB_false_triggers": n_tB_false_kill if not b_active else None,
                "tgtB_false_trigger_pct": round(100.0 * n_tB_false_kill / n_tot, 2) if not b_active else None,
                "tgtA_kill": n_tA_kill,
                "tgtA_kill_pct": round(100.0 * n_tA_kill / n_tot, 2),
                "tgtB_kill": n_tB_kill,
                "tgtB_kill_pct": round(100.0 * n_tB_kill / n_tot, 2),
                "tgtA_classes": clsA,
                "tgtB_classes": clsB,
                "arrA_mean": round(float(np.mean(arrA_list)), 2) if arrA_list else None,
                "arrA_min": int(min(arrA_list)) if arrA_list else None,
                "arrA_max": int(max(arrA_list)) if arrA_list else None,
                "arrA_std": round(float(np.std(arrA_list)), 3) if arrA_list else None,
                "arrB_mean": round(float(np.mean(arrB_list)), 2) if arrB_list else None,
                "arrB_min": int(min(arrB_list)) if arrB_list else None,
                "arrB_max": int(max(arrB_list)) if arrB_list else None,
                "arrB_std": round(float(np.std(arrB_list)), 3) if arrB_list else None,
                "min_wall_crystal_lock": round(float(np.min(wall_locks)), 5),
                "mean_wall_crystal_lock": round(float(np.mean(wall_locks)), 5),
                "min_bulk_d3_lock": round(float(np.min(bulk_locks)), 5),
            }
            results[key]["modes"][mode_name] = mrec
            csv_rows.append({
                "geometry": gname, "d_wall": d_wall, "mode": mode_name, "n_trials": n_tot,
                "wireB_leak": "" if b_active else n_wB_leak,
                "tgtB_false_trig": "" if b_active else n_tB_false_kill,
                "tgtA_kill": n_tA_kill, "tgtB_kill": n_tB_kill,
                "arrA_mean": mrec["arrA_mean"], "arrA_std": mrec["arrA_std"],
                "arrB_mean": "" if mrec["arrB_mean"] is None else mrec["arrB_mean"],
                "arrB_std": "" if mrec["arrB_std"] is None else mrec["arrB_std"],
                "min_wall_lock": mrec["min_wall_crystal_lock"],
                "min_bulk_d3_lock": mrec["min_bulk_d3_lock"],
            })
            if not b_active:
                print(
                    f"  {key:24s} | A_ONLY | wB_leak={n_wB_leak:2d}/64 ({mrec['wireB_crosstalk_pct']:6.2f}%) "
                    f"| tgtB_false={n_tB_false_kill:2d}/64 | wall_min={mrec['min_wall_crystal_lock']:.5f} | bulk={mrec['min_bulk_d3_lock']:.5f}",
                    flush=True,
                )
            else:
                print(
                    f"  {key:24s} | BOTH   | arrA={mrec['arrA_mean']}±{mrec['arrA_std']} arrB={mrec['arrB_mean']}±{mrec['arrB_std']} "
                    f"| killA={n_tA_kill}/64 killB={n_tB_kill}/64 | wall_min={mrec['min_wall_crystal_lock']:.5f} | bulk={mrec['min_bulk_d3_lock']:.5f}",
                    flush=True,
                )

    payload = {
        "experiment": "Phase 9 Exp 3 — Parallel Chaos-Wire Spacing & Multi-Wire Crosstalk (d=1,2,3 Crystal Walls)",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 200, "live_junctions": 200},
        "protocol": {"T_sim": T_sim, "tail_len": tail_len, "n_seeds": n_seeds, "zero_np_roll": True, "unclocked": True},
        "results": results,
    }
    json_path = ROOT / "data" / "exp3_parallel_wire_crosstalk.json"
    csv_path = ROOT / "data" / "exp3_parallel_wire_crosstalk.csv"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print(f"\nSaved {json_path.name} and {csv_path.name}", flush=True)


if __name__ == "__main__":
    run_exp3()
