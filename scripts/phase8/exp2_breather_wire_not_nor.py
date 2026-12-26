#!/usr/bin/env python3
"""
Phase 8 — Experiment 2: All-In-Lattice Breather -> Chaos-Wire Ignition
& Remote NOT / NOR Gate (Zero np.roll, Unclocked, All 128 Native Junctions Live)
=================================================================================
8x8 hexagonal torus (H = 64, 128 native Y-junctions), W = 48 (N = 288).
ZERO np.roll spoke rotations. ZERO external observers or bit flips.
COMPLETELY UNCLOCKED: every junction is live on every tick t = 0..559.

Bus: 3-hop straight 30^6 wire (1,1) -> (2,1) -> (3,1) -> (4,1), tapped into
downstream breather pad hOut = (4,2) (seam 0) via 2-junction directional diode:
  - Y_tap = Y-(4,1) = ((4,1,2), (4,2,0), (3,2,4)) at d=8, mask=(F,T,F)
  - Ys_O  = Y+(4,1) = ((4,1,1), (5,1,3), (4,2,5)) at d=0, mask=(F,T,F)

8-diode directional confinement & zero-back-propagation hardware (shared by NOT & NOR):
  - Y_inA = Y-(1,0), mask=(F,T,F)  [hA=(1,0) seam 2 -> (1,1) seam 0]
  - Ys_A  = Y+(1,0), mask=(F,T,F)  [shields hA seam 1 -> cladding (2,0)]
  - Y_inB = Y-(1,1), mask=(T,F,F)  [hB=(1,2) seam 0 -> (1,1) seam 2]
  - Ys_W  = Y+(1,1), mask=(F,T,F)  [hop 0 -> hop 1 (2,1); shields hB seam 5]
  - Ys_B2 = Y-(2,1), mask=(F,T,F)  [shields hB seam 4 -> cladding (2,2)]
  - Ys_B3 = Y+(1,2), mask=(F,T,F)  [shields hB seam 1 from (2,2) bounce-back]
  - Y_tap = Y-(4,1), d=8, mask=(F,T,F)
  - Ys_O  = Y+(4,1), mask=(F,T,F)
Programmatically asserts exact 0.000000 back-propagation Hamming distance on
BOTH hA and hB across all ticks and all 120 phase trials (20 NOT + 100 NOR).

Outputs:
  - data/exp2_breather_wire_not_nor.json
  - data/exp2_not_nor_phase_matrix.csv
"""
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import exp1_corner_wire_bus as e1  # noqa: E402


def bfs_dist(adj, sources):
    dist = {s: 0 for s in sources}
    q = list(sources)
    while q:
        u = q.pop(0)
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def step_torus_custom(grid, mask_wire, hs_bg, cL_bg, cR_bg, dir_ops, W):
    """One tick on torus: intra-hex (30,86)^3 / 30^6 update, standard Y_bg, and directional Y ops.
    Every native junction is live (at least one True in write_mask). ZERO np.roll.
    """
    H, N = grid.shape
    L_nb = np.empty_like(grid)
    R_nb = np.empty_like(grid)
    L_nb[:, 1:] = grid[:, :-1]
    L_nb[:, 0] = grid[:, -1]
    R_nb[:, :-1] = grid[:, 1:]
    R_nb[:, -1] = grid[:, 0]

    r30 = (L_nb ^ (grid | R_nb)).astype(np.uint8)
    r86 = (R_nb ^ (grid | L_nb)).astype(np.uint8)
    nxt = np.where(mask_wire, r30, r86)

    if len(hs_bg) > 0:
        bL = nxt[hs_bg, cL_bg]
        bR = nxt[hs_bg, cR_bg]
        xorL = (bL[:, 0] ^ bL[:, 1] ^ bL[:, 2])[:, None]
        xorR = (bR[:, 0] ^ bR[:, 1] ^ bR[:, 2])[:, None]
        nxt[hs_bg, cL_bg] = xorL
        nxt[hs_bg, cR_bg] = xorR

    for tr, d_off, wmask in dir_ops:
        assert any(wmask), "Permanently disabled junction forbidden"
        hs = np.array([h for h, _ in tr], dtype=np.int32)
        seams = np.array([s for _, s in tr], dtype=np.int32)
        cL = (seams * W - 1 - d_off) % N
        cR = (seams * W + d_off) % N
        bL = nxt[hs, cL]
        bR = nxt[hs, cR]
        xorL = np.uint8(int(bL[0]) ^ int(bL[1]) ^ int(bL[2]))
        xorR = np.uint8(int(bR[0]) ^ int(bR[1]) ^ int(bR[2]))
        for k in range(3):
            if wmask[k]:
                nxt[hs[k], cL[k]] = xorL
                nxt[hs[k], cR[k]] = xorR

    return nxt


def precompute_isolated_pad_traj(init_row, alt_mask, T_sim):
    """Exact isolated single-hex trajectory in quiet crystal cladding (zero back-prop reference)."""
    traj = np.zeros((T_sim, len(init_row)), dtype=np.uint8)
    cur = init_row.copy()
    for t in range(T_sim):
        traj[t] = cur
        cur = e1.step_1d_alt(cur, alt_mask)
    return traj


def run_exp2():
    t0 = time.time()
    L = 8
    W = 48
    N = 6 * W
    T_sim = 560
    tail_len = 64

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_mask = e1.make_alt_mask(W)
    mask_wire = np.tile(alt_mask, (H, 1))
    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    for h in bus:
        mask_wire[h, :] = True

    S_phases = e1.get_S_phases(W)

    # Precompute exact zero-backprop reference trajectories for hA (seam 2) and hB (seam 0)
    ref_A = {p: precompute_isolated_pad_traj(np.roll(S_phases[p], 2 * W), alt_mask, T_sim) for p in range(4)}
    ref_A[None] = np.tile(crystal, (T_sim, 1))
    ref_B = {p: precompute_isolated_pad_traj(S_phases[p], alt_mask, T_sim) for p in range(4)}
    ref_B[None] = np.tile(crystal, (T_sim, 1))

    hA = hid(1, 0)
    hB = hid(1, 2)
    hOut = hid(4, 2)

    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    special = [Y_inA, Ys_A, Y_inB, Ys_W, Ys_B2, Ys_B3, Y_tap, Ys_O]
    assert len(set(special)) == 8
    for Y in special:
        assert Y in y_all, f"Non-native junction {Y}"

    y_bg = [tr for tr in y_all if tr not in special]
    e1.assert_exact_partition([y_bg, special], H, 128)
    hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)
    ops_shared = [
        (Y_inA, 0, (False, True, False)),
        (Ys_A, 0, (False, True, False)),
        (Y_inB, 0, (True, False, False)),
        (Ys_W, 0, (False, True, False)),
        (Ys_B2, 0, (False, True, False)),
        (Ys_B3, 0, (False, True, False)),
        (Y_tap, 8, (False, True, False)),
        (Ys_O, 0, (False, True, False)),
    ]

    active_not = set(bus + [hA, hOut])
    dist_not = bfs_dist(adj, active_not)
    bulk_not = [h for h in range(H) if dist_not[h] >= 3]

    active_nor = set(bus + [hA, hB, hOut])
    dist_nor = bfs_dist(adj, active_nor)
    bulk_nor = [h for h in range(H) if dist_nor[h] >= 3]

    print(
        f"Phase 8 Exp 2: 8x8 torus (W={W}, 128 live native Y-junctions, 8 directional diodes, unclocked, zero np.roll) | "
        f"bulk d>=3: NOT={len(bulk_not)} hexes, NOR={len(bulk_nor)} hexes",
        flush=True,
    )

    csv_rows = []

    def run_gate(gate_name, cases, bulk_hexes, has_B):
        summary = {}
        for label, a_val, b_val, exp_out in cases:
            pA_list = list(range(4)) if a_val == 1 else [None]
            pB_list = (list(range(4)) if b_val == 1 else [None]) if has_B else [None]
            pO_list = list(range(4))

            cls_counts = {}
            n_tot = 0
            n_pass = 0
            n_inA_ok = 0
            n_inB_ok = 0
            max_bp_A = 0.0
            max_bp_B = 0.0
            arr_list = []
            bulk_locks = []
            seam0_locks = []
            flank_locks = []

            for pA in pA_list:
                for pB in pB_list:
                    for pO in pO_list:
                        n_tot += 1
                        g = np.tile(crystal, (H, 1))
                        if pA is not None:
                            g[hA] = np.roll(S_phases[pA], 2 * W)
                        if has_B and pB is not None:
                            g[hB] = np.roll(S_phases[pB], 0 * W)
                        g[hOut] = S_phases[pO].copy()

                        tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                        arr_t = None
                        bp_A = 0.0
                        bp_B = 0.0
                        rA = ref_A[pA]
                        rB = ref_B[pB] if has_B else None
                        for t in range(T_sim):
                            hamA = float(np.mean(g[hA] != rA[t]))
                            if hamA > bp_A:
                                bp_A = hamA
                            if has_B:
                                hamB = float(np.mean(g[hB] != rB[t]))
                                if hamB > bp_B:
                                    bp_B = hamB
                            if t >= T_sim - tail_len:
                                tail[t - (T_sim - tail_len)] = g
                            g = step_torus_custom(g, mask_wire, hs_bg, cL_bg, cR_bg, ops_shared, W)
                            if arr_t is None and np.any(g[bus[-1]] != crystal):
                                arr_t = t + 1

                        if bp_A > max_bp_A:
                            max_bp_A = bp_A
                        if bp_B > max_bp_B:
                            max_bp_B = bp_B

                        # classify_hex_seam(..., seam_k=0) returns (state, lk, lk_L=sector5_flank, lk_R=sector0_seam0)
                        stO, lockO, flkO, s0O = e1.classify_hex_seam(tail[:, hOut, :], 0, W)
                        stA, _, _, _ = e1.classify_hex_seam(tail[:, hA, :], 2, W)
                        stB = "N/A"
                        if has_B:
                            stB, _, _, _ = e1.classify_hex_seam(tail[:, hB, :], 0, W)

                        ok_out = (stO == "S") if exp_out == 1 else (stO != "S")
                        ok_A = stA == ("S" if a_val == 1 else "FROZEN")
                        ok_B = True if not has_B else (stB == ("S" if b_val == 1 else "FROZEN"))

                        if ok_out:
                            n_pass += 1
                        if ok_A:
                            n_inA_ok += 1
                        if ok_B:
                            n_inB_ok += 1
                        cls_counts[stO] = cls_counts.get(stO, 0) + 1
                        if arr_t is not None:
                            arr_list.append(arr_t)
                        blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
                        bulk_locks.append(blk)
                        seam0_locks.append(s0O)
                        flank_locks.append(flkO)

                        csv_rows.append(
                            {
                                "gate": gate_name,
                                "input_case": label,
                                "exp_out": exp_out,
                                "pA": "" if pA is None else pA,
                                "pB": "" if pB is None else pB,
                                "pOut": pO,
                                "out_class": stO,
                                "pass_notS_or_S": int(ok_out),
                                "inA_class": stA,
                                "inA_preserved": int(ok_A),
                                "max_backprop_ham_A": round(bp_A, 6),
                                "inB_class": stB,
                                "inB_preserved": int(ok_B),
                                "max_backprop_ham_B": "" if not has_B else round(bp_B, 6),
                                "wire_arrival_t": "" if arr_t is None else arr_t,
                                "out_seam0_lock": round(s0O, 6),
                                "out_flank_lock": round(flkO, 6),
                                "bulk_d3_lock": round(blk, 6),
                            }
                        )

            assert max_bp_A == 0.0, f"Non-zero back-prop on hA in {gate_name}({label}): {max_bp_A}"
            if has_B:
                assert max_bp_B == 0.0, f"Non-zero back-prop on hB in {gate_name}({label}): {max_bp_B}"

            summary[label] = {
                "exp_out": exp_out,
                "n_trials": n_tot,
                "n_pass": n_pass,
                "pass_pct": round(100.0 * n_pass / n_tot, 2),
                "inA_preserved": n_inA_ok,
                "inA_preserved_pct": round(100.0 * n_inA_ok / n_tot, 2),
                "max_backprop_ham_A": round(max_bp_A, 6),
                "inB_preserved": n_inB_ok if has_B else None,
                "inB_preserved_pct": round(100.0 * n_inB_ok / n_tot, 2) if has_B else None,
                "max_backprop_ham_B": round(max_bp_B, 6) if has_B else None,
                "classes": cls_counts,
                "mean_arrival_t": round(float(np.mean(arr_list)), 2) if arr_list else None,
                "min_arrival_t": int(min(arr_list)) if arr_list else None,
                "max_arrival_t": int(max(arr_list)) if arr_list else None,
                "mean_seam0_lock": round(float(np.mean(seam0_locks)), 5),
                "mean_flank_lock": round(float(np.mean(flank_locks)), 5),
                "min_bulk_d3_lock": round(float(np.min(bulk_locks)), 5),
            }
            print(
                f"  {gate_name}({label}) exp={exp_out}: pass={n_pass}/{n_tot} ({100.0*n_pass/n_tot:.2f}%) | "
                f"bpA={max_bp_A:.6f}"
                + (f" bpB={max_bp_B:.6f}" if has_B else "")
                + f" | arr={summary[label]['mean_arrival_t']} | s0={summary[label]['mean_seam0_lock']:.5f} "
                f"s5={summary[label]['mean_flank_lock']:.5f} | bulk={summary[label]['min_bulk_d3_lock']:.5f} | cls={cls_counts}",
                flush=True,
            )
        return summary

    print("\n--- Part 2a: All-In-Lattice Remote NOT Gate ---", flush=True)
    not_summary = run_gate("NOT", [("0", 0, 0, 1), ("1", 1, 0, 0)], bulk_not, has_B=False)

    print("\n--- Part 2b: All-In-Lattice Dual-Input NOR Gate ---", flush=True)
    nor_summary = run_gate("NOR", [("00", 0, 0, 1), ("01", 0, 1, 0), ("10", 1, 0, 0), ("11", 1, 1, 0)], bulk_nor, has_B=True)

    out_dir = ROOT / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "exp2_breather_wire_not_nor.json"
    csv_path = out_dir / "exp2_not_nor_phase_matrix.csv"

    payload = {
        "experiment": "Phase 8 Exp 2 — All-In-Lattice Breather -> Chaos-Wire Ignition & Remote NOT/NOR Gate",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128, "directional_diodes": 8},
        "protocol": {
            "T_sim": T_sim,
            "tail_len": tail_len,
            "zero_np_roll": True,
            "zero_external_observer": True,
            "unclocked_always_live": True,
            "bus_coords": [(1, 1), (2, 1), (3, 1), (4, 1)],
            "hA_coord": [1, 0],
            "hB_coord": [1, 2],
            "hOut_coord": [4, 2],
            "bulk_d3_count_NOT": len(bulk_not),
            "bulk_d3_count_NOR": len(bulk_nor),
        },
        "part_2a_NOT": not_summary,
        "part_2b_NOR": nor_summary,
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"\nSaved {json_path.name} and {csv_path.name} in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    run_exp2()
