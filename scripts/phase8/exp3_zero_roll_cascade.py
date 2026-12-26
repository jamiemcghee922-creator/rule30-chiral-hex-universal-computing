#!/usr/bin/env python3
"""
Phase 8 — Experiment 3: Zero-np.roll 2-Stage Cascade (NOT->NOT & NOR->NOR)
& Exact Regeneration Boundary Audit (10x10 Torus, W=48, All 200 Junctions Live)
================================================================================
10x10 hexagonal torus (H = 100, 200 native Y-junctions), W = 48 (N = 288).
ZERO np.roll spoke rotations. ZERO external signal readers or manual bit flips.
ALL 200 native Y-junctions remain LIVE on every tick (zero (F,F,F) junctions).

Geometry:
  - Stage 1 Inputs: hA1=(1,0) [seam 2], hB1=(1,2) [seam 0, used in NOR->NOR]
  - Chaos Wire 1:   (1,1) -> (2,1) -> (3,1) -> (4,1)  (3-hop 30^6 bus)
  - Stage 2 Pad:    hMid=(4,2) [seam 0 tapped by Wire 1 at d=8; seam 1 drives Wire 2]
  - Stage 2 Aux In: hB2=(5,3)  [seam 0, used in NOR->NOR; crystal 0 in NOT->NOT]
  - Chaos Wire 2:   (5,2) -> (6,2) -> (7,2) -> (8,2)  (3-hop 30^6 bus)
  - Stage 3 Output: hOut=(8,3) [seam 0 tapped by Wire 2 at d=8]
  - Cross-talk shielding on Y+(5,1) and Y-(6,1) with mask (T,F,F) blocks any
    cladding bounce from Ys_O1 -> (5,1) into Wire 2 hop 0 (5,2).

Regimes tested (all independent phases swept; 256-tuple NOR->NOR rows use
exact balanced orthogonal-array OA(64,4,4,3) slice with 16-per-phase on every axis):
  3a. Purely Unclocked (Always-Live) NOT->NOT & NOR->NOR.
  3b. Unclocked In-Lattice Offset/Filter Sweep (d_in2 in {8, 16} on Y_in2).
  3c. Explicitly Labeled Clock-Gated Control (Y_in2 -> cladding (F,F,T) for
      t < t_gate=560, then -> Wire 2 (F,T,F) for t >= 560; asserts exact
      zero pre-gate leakage on w2[0] at t == t_gate and settled CHAOS_p1 on hMid).
  3d. Strict-FROZEN Stage-2 Control (hMid initialized to FROZEN vs S, Wire 2 unclocked).

Outputs:
  - data/exp3_zero_roll_cascade.json
  - data/exp3_cascade_phase_matrix.csv
"""
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import exp1_corner_wire_bus as e1  # noqa: E402
import exp2_breather_wire_not_nor as e2  # noqa: E402


def run_exp3():
    t0 = time.time()
    L = 10
    W = 48
    N = 6 * W
    T_sim = 1110
    tail_len = 64
    t_gate = 560

    H, hid, y_plus, y_minus, adj = e1.build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 200

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    mask_wire = np.tile(e1.make_alt_mask(W), (H, 1))
    w1 = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    w2 = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    for h in w1 + w2:
        mask_wire[h, :] = True

    S_phases = e1.get_S_phases(W)

    hA1 = hid(1, 0)
    hB1 = hid(1, 2)
    hMid = hid(4, 2)
    hB2 = hid(5, 3)
    hOut = hid(8, 3)

    # Wire 1 directional junctions (8, including hB1 shield Ys_B13)
    Y_inA1 = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A1 = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB1 = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W1 = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B12 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B13 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap1 = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O1 = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    # Cross-talk shields blocking Ys_O1 -> (5,1) -> Wire 2 hop 0 (5,2) (2)
    Ys_X1 = ((hid(5, 1), 1), (hid(6, 1), 3), (hid(5, 2), 5))
    Ys_X2 = ((hid(6, 1), 2), (hid(6, 2), 0), (hid(5, 2), 4))

    # Wire 2 directional junctions (7)
    Y_in2 = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))
    Ys_M2 = ((hid(5, 1), 2), (hid(5, 2), 0), (hid(4, 2), 4))
    Y_inB2 = ((hid(5, 2), 2), (hid(5, 3), 0), (hid(4, 3), 4))
    Ys_W2 = ((hid(5, 2), 1), (hid(6, 2), 3), (hid(5, 3), 5))
    Ys_B22 = ((hid(6, 2), 2), (hid(6, 3), 0), (hid(5, 3), 4))
    Y_tap2 = ((hid(8, 2), 2), (hid(8, 3), 0), (hid(7, 3), 4))
    Ys_O2 = ((hid(8, 2), 1), (hid(9, 2), 3), (hid(8, 3), 5))

    special = [
        Y_inA1, Ys_A1, Y_inB1, Ys_W1, Ys_B12, Ys_B13, Y_tap1, Ys_O1,
        Ys_X1, Ys_X2,
        Y_in2, Ys_M2, Y_inB2, Ys_W2, Ys_B22, Y_tap2, Ys_O2,
    ]
    assert len(set(special)) == 17
    for Y in special:
        assert Y in y_all, f"Non-native junction {Y}"

    y_bg = [tr for tr in y_all if tr not in special]
    e1.assert_exact_partition([y_bg, special], H, 200)
    hs_bg, cL_bg, cR_bg = e1.make_y_arrays(y_bg, W, 0)

    active_all = set(w1 + w2 + [hA1, hB1, hMid, hB2, hOut])
    dist_all = e2.bfs_dist(adj, active_all)
    bulk_hexes = [h for h in range(H) if dist_all[h] >= 3]

    print(
        f"Phase 8 Exp 3: 10x10 torus (W={W}, 200 live native Y-junctions, 17 directional diodes, zero np.roll) | "
        f"T_sim={T_sim}, t_gate={t_gate}, bulk d>=3: {len(bulk_hexes)} hexes",
        flush=True,
    )

    def make_ops(d_in2=0, gate_closed=False):
        y_in2_mask = (False, False, True) if gate_closed else (False, True, False)
        return [
            (Y_inA1, 0, (False, True, False)),
            (Ys_A1, 0, (False, True, False)),
            (Y_inB1, 0, (True, False, False)),
            (Ys_W1, 0, (False, True, False)),
            (Ys_B12, 0, (False, True, False)),
            (Ys_B13, 0, (False, True, False)),
            (Y_tap1, 8, (False, True, False)),
            (Ys_O1, 0, (False, True, False)),
            (Ys_X1, 0, (True, False, False)),
            (Ys_X2, 0, (True, False, False)),
            (Y_in2, d_in2, y_in2_mask),
            (Ys_M2, 0, (True, False, False)),
            (Y_inB2, 0, (True, False, False)),
            (Ys_W2, 0, (False, True, False)),
            (Ys_B22, 0, (False, True, False)),
            (Y_tap2, 8, (False, True, False)),
            (Ys_O2, 0, (False, True, False)),
        ]

    csv_rows = []

    def eval_case(regime_name, gate_label, a1, b1, b2, exp_mid, exp_out, d_in2=0, clock_gated=False, mid_init_S=True, phase_subset="full"):
        ops_open = make_ops(d_in2=d_in2, gate_closed=False)
        ops_closed = make_ops(d_in2=d_in2, gate_closed=True)

        pA1_list = list(range(4)) if a1 == 1 else [None]
        pB1_list = list(range(4)) if b1 == 1 else [None]
        pB2_list = list(range(4)) if b2 == 1 else [None]
        pM_list = list(range(4)) if mid_init_S else [None]
        pO_list = list(range(4))

        tuples = [
            (pA1, pB1, pB2, pM, pO)
            for pA1 in pA1_list
            for pB1 in pB1_list
            for pB2 in pB2_list
            for pM in pM_list
            for pO in pO_list
        ]
        slice_note = "full_all_phase"
        if phase_subset == "oa64" and len(tuples) > 64:
            # Orthogonal-array OA(64, k, 4, 3) balanced hyperplane slice: sum(active_phases) % 4 == 0
            # Guarantees exact 16 occurrences of each {0,1,2,3} on EVERY active phase axis.
            total_full = len(tuples)
            tuples = [
                tup for tup in tuples
                if sum(x for x in tup if x is not None) % 4 == 0
            ]
            assert len(tuples) == 64, f"Expected 64 OA tuples, got {len(tuples)}"
            for axis_idx in range(5):
                vals = [tup[axis_idx] for tup in tuples if tup[axis_idx] is not None]
                if vals:
                    cnt = Counter(vals)
                    assert cnt == {0: 16, 1: 16, 2: 16, 3: 16}, f"Unbalanced phase axis {axis_idx}: {cnt}"
            slice_note = f"balanced_OA64_of_{total_full}"

        mid_cls = {}
        out_cls = {}
        n_tot = len(tuples)
        n_mid_pass = 0
        n_out_pass = 0
        w1_arrs = []
        w2_hop0_arrs = []
        w2_arrs = []
        bulk_locks = []
        pre_gate_counts = {}

        for pA1, pB1, pB2, pM, pO in tuples:
            g = np.tile(crystal, (H, 1))
            if pA1 is not None:
                g[hA1] = np.roll(S_phases[pA1], 2 * W)
            if pB1 is not None:
                g[hB1] = np.roll(S_phases[pB1], 0 * W)
            if pB2 is not None:
                g[hB2] = np.roll(S_phases[pB2], 0 * W)
            if pM is not None:
                g[hMid] = S_phases[pM].copy()
            g[hOut] = S_phases[pO].copy()

            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            pre_tail = np.zeros((tail_len, N), dtype=np.uint8)
            pre_state = None
            arr1 = None
            arr2_hop0 = None
            arr2 = None
            for t in range(T_sim):
                if clock_gated and t_gate - tail_len < t <= t_gate:
                    pre_tail[t - (t_gate - tail_len) - 1] = g[hMid]
                if clock_gated and t == t_gate:
                    assert np.all(g[w2[0]] == crystal), (
                        f"Pre-gate cross-talk into Wire 2 hop 0 at t={t_gate} in {gate_label}!"
                    )
                    # 64-tick window of hMid states at times (t_gate-63 .. t_gate), all before the gate opens.
                    pre_state = e1.classify_hex_seam(pre_tail, 0, W)[0]
                    want_mid = "S" if exp_mid == 1 else "CHAOS_p1"
                    assert pre_state == want_mid, (
                        f"hMid not settled to {want_mid} at t={t_gate} in {gate_label}: got {pre_state}"
                    )
                    pre_gate_counts[pre_state] = pre_gate_counts.get(pre_state, 0) + 1
                if t >= T_sim - tail_len:
                    tail[t - (T_sim - tail_len)] = g
                ops_now = ops_closed if (clock_gated and t < t_gate) else ops_open
                g = e2.step_torus_custom(g, mask_wire, hs_bg, cL_bg, cR_bg, ops_now, W)
                if arr1 is None and np.any(g[w1[-1]] != crystal):
                    arr1 = t + 1
                if arr2_hop0 is None and np.any(g[w2[0]] != crystal):
                    arr2_hop0 = t + 1
                if arr2 is None and np.any(g[w2[-1]] != crystal):
                    arr2 = t + 1

            stM, _, _, _ = e1.classify_hex_seam(tail[:, hMid, :], 0, W)
            # classify_hex_seam(..., seam_k=0) returns (state, lk, lk_L=sector5_flank, lk_R=sector0_seam0)
            stO, _, flkO, s0O = e1.classify_hex_seam(tail[:, hOut, :], 0, W)
            ok_mid = (stM == "S") if exp_mid == 1 else (stM != "S")
            ok_out = (stO == "S") if exp_out == 1 else (stO != "S")
            if ok_mid:
                n_mid_pass += 1
            if ok_out:
                n_out_pass += 1
            mid_cls[stM] = mid_cls.get(stM, 0) + 1
            out_cls[stO] = out_cls.get(stO, 0) + 1
            if arr1 is not None:
                w1_arrs.append(arr1)
            if arr2_hop0 is not None:
                w2_hop0_arrs.append(arr2_hop0)
            if arr2 is not None:
                w2_arrs.append(arr2)
            blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
            bulk_locks.append(blk)

            csv_rows.append(
                {
                    "regime": regime_name,
                    "case": gate_label,
                    "clock_gated": int(clock_gated),
                    "d_in2": d_in2,
                    "slice_type": slice_note,
                    "exp_mid": exp_mid,
                    "exp_out": exp_out,
                    "pA1": "" if pA1 is None else pA1,
                    "pB1": "" if pB1 is None else pB1,
                    "pB2": "" if pB2 is None else pB2,
                    "pMid": "" if pM is None else pM,
                    "pOut": pO,
                    "mid_class": stM,
                    "out_class": stO,
                    "pass_mid": int(ok_mid),
                    "pass_out": int(ok_out),
                    "w1_arr_t": "" if arr1 is None else arr1,
                    "w2_hop0_t": "" if arr2_hop0 is None else arr2_hop0,
                    "w2_arr_t": "" if arr2 is None else arr2,
                    "pre_gate_mid_state": "" if pre_state is None else pre_state,
                    "out_seam0_lock": round(s0O, 6),
                    "out_flank_lock": round(flkO, 6),
                    "bulk_d3_lock": round(blk, 6),
                }
            )

        res = {
            "exp_mid": exp_mid,
            "exp_out": exp_out,
            "n_trials": n_tot,
            "slice_type": slice_note,
            "mid_pass": n_mid_pass,
            "mid_pass_pct": round(100.0 * n_mid_pass / n_tot, 2),
            "out_pass": n_out_pass,
            "out_pass_pct": round(100.0 * n_out_pass / n_tot, 2),
            "mid_classes": mid_cls,
            "out_classes": out_cls,
            "w1_mean_arr_t": round(float(np.mean(w1_arrs)), 2) if w1_arrs else None,
            "w2_hop0_mean_t": round(float(np.mean(w2_hop0_arrs)), 2) if w2_hop0_arrs else None,
            "w2_mean_arr_t": round(float(np.mean(w2_arrs)), 2) if w2_arrs else None,
            "min_bulk_d3_lock": round(float(np.min(bulk_locks)), 5),
        }
        if clock_gated:
            res["pre_gate_window"] = f"hMid states at t={t_gate - tail_len + 1}..{t_gate} (64 ticks, before gate opens)"
            res["pre_gate_mid_states"] = pre_gate_counts
            res["pre_gate_settled_asserted"] = True
            res["pre_gate_w2_hop0_crystal_asserted"] = True
        print(
            f"  [{regime_name}] {gate_label:16s} exp_out={exp_out}: mid={n_mid_pass}/{n_tot} ({res['mid_pass_pct']:6.2f}%) "
            f"| out={n_out_pass}/{n_tot} ({res['out_pass_pct']:6.2f}%) | w1={res['w1_mean_arr_t']} w2h0={res['w2_hop0_mean_t']} w2={res['w2_mean_arr_t']} "
            f"| bulk={res['min_bulk_d3_lock']:.5f} | out_cls={out_cls}",
            flush=True,
        )
        return res

    results = {}

    print("\n--- Regime 3a: Purely Unclocked (Always-Live) NOT->NOT & NOR->NOR ---", flush=True)
    r3a = {}
    r3a["NOT_NOT(0)"] = eval_case("3a_unclocked", "NOT_NOT(0)", 0, 0, 0, 1, 0, d_in2=0, clock_gated=False)
    r3a["NOT_NOT(1)"] = eval_case("3a_unclocked", "NOT_NOT(1)", 1, 0, 0, 0, 1, d_in2=0, clock_gated=False)
    r3a["NOR_NOR(0,0;0)"] = eval_case("3a_unclocked", "NOR_NOR(0,0;0)", 0, 0, 0, 1, 0, d_in2=0, clock_gated=False, phase_subset="oa64")
    r3a["NOR_NOR(1,0;0)"] = eval_case("3a_unclocked", "NOR_NOR(1,0;0)", 1, 0, 0, 0, 1, d_in2=0, clock_gated=False, phase_subset="oa64")
    r3a["NOR_NOR(0,1;0)"] = eval_case("3a_unclocked", "NOR_NOR(0,1;0)", 0, 1, 0, 0, 1, d_in2=0, clock_gated=False, phase_subset="oa64")
    r3a["NOR_NOR(1,1;0)"] = eval_case("3a_unclocked", "NOR_NOR(1,1;0)", 1, 1, 0, 0, 1, d_in2=0, clock_gated=False, phase_subset="oa64")
    r3a["NOR_NOR(1,0;1)"] = eval_case("3a_unclocked", "NOR_NOR(1,0;1)", 1, 0, 1, 0, 0, d_in2=0, clock_gated=False, phase_subset="oa64")
    results["regime_3a_unclocked"] = r3a

    print("\n--- Regime 3b: In-Lattice Spatial-Offset Filter Sweep (Unclocked, d_in2 in {8, 16}) ---", flush=True)
    r3b = {}
    for d_off in (8, 16):
        r3b[f"NOT_NOT(0)_d{d_off}"] = eval_case("3b_offset_filter", f"NOT_NOT(0)_d{d_off}", 0, 0, 0, 1, 0, d_in2=d_off, clock_gated=False)
        r3b[f"NOT_NOT(1)_d{d_off}"] = eval_case("3b_offset_filter", f"NOT_NOT(1)_d{d_off}", 1, 0, 0, 0, 1, d_in2=d_off, clock_gated=False)
    results["regime_3b_offset_filter"] = r3b

    print("\n--- Regime 3c: Explicitly Labeled Clock-Gated Control (t_gate=560, Cross-Talk Shielded, Zero np.roll) ---", flush=True)
    r3c = {}
    r3c["NOT_NOT(0)_clk"] = eval_case("3c_clock_gated", "NOT_NOT(0)_clk", 0, 0, 0, 1, 0, d_in2=0, clock_gated=True)
    r3c["NOT_NOT(1)_clk"] = eval_case("3c_clock_gated", "NOT_NOT(1)_clk", 1, 0, 0, 0, 1, d_in2=0, clock_gated=True)
    r3c["NOR_NOR(0,0;0)_clk"] = eval_case("3c_clock_gated", "NOR_NOR(0,0;0)_clk", 0, 0, 0, 1, 0, d_in2=0, clock_gated=True, phase_subset="oa64")
    r3c["NOR_NOR(1,0;0)_clk"] = eval_case("3c_clock_gated", "NOR_NOR(1,0;0)_clk", 1, 0, 0, 0, 1, d_in2=0, clock_gated=True, phase_subset="oa64")
    r3c["NOR_NOR(1,1;0)_clk"] = eval_case("3c_clock_gated", "NOR_NOR(1,1;0)_clk", 1, 1, 0, 0, 1, d_in2=0, clock_gated=True, phase_subset="oa64")
    results["regime_3c_clock_gated"] = r3c

    print("\n--- Regime 3d: Strict-FROZEN Stage-2 Control (Wire 2 Unclocked Hardware Check) ---", flush=True)
    r3d = {}
    r3d["Stage2_FROZEN_to_Out"] = eval_case("3d_strict_frozen_ctrl", "Mid=FROZEN", 0, 0, 0, 0, 1, d_in2=0, clock_gated=False, mid_init_S=False)
    r3d["Stage2_S_to_Out"] = eval_case("3d_strict_frozen_ctrl", "Mid=S", 0, 0, 0, 1, 0, d_in2=0, clock_gated=False, mid_init_S=True)
    results["regime_3d_strict_frozen_ctrl"] = r3d

    out_dir = ROOT / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "exp3_zero_roll_cascade.json"
    csv_path = out_dir / "exp3_cascade_phase_matrix.csv"

    payload = {
        "experiment": "Phase 8 Exp 3 — Zero-np.roll 2-Stage Cascade & Exact CHAOS_p1 Regeneration Boundary",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 200, "live_junctions": 200, "directional_diodes": 17},
        "protocol": {
            "T_sim": T_sim,
            "tail_len": tail_len,
            "t_gate_clock_control": t_gate,
            "zero_np_roll": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips": True,
            "cross_talk_shielded_Y_5_1_and_6_1": True,
            "w1_coords": [(1, 1), (2, 1), (3, 1), (4, 1)],
            "w2_coords": [(5, 2), (6, 2), (7, 2), (8, 2)],
            "pads": {"hA1": [1, 0], "hB1": [1, 2], "hMid": [4, 2], "hB2": [5, 3], "hOut": [8, 3]},
            "bulk_d3_count": len(bulk_hexes),
        },
        "results": results,
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"\nSaved {json_path.name} and {csv_path.name} in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    run_exp3()
