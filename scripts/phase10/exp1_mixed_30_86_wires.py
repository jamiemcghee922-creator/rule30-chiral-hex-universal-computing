#!/usr/bin/env python3
"""
Phase 10 Exp 1 — Mixed 30/86 Self-Extinguishing ("Damp Fuse") Wires
====================================================================
8x8 hexagonal torus (W=48, N=288, 128/128 live native Y-junctions).
ZERO spoke-rotation hacks. ZERO external Python signal readers.
ZERO manual mid-run bit flips in all production/in-lattice transmission runs.

Screens 12 mixed Rule-30 / Rule-86 wire compositions along the 4-hex bus
(1,1)->(2,1)->(3,1)->(4,1) tapping hOut=(4,2) at seam 0:
  - Pure baselines: 30^6, 86^6
  - Intra-hex sector mixes: 5:1 (two rotations), 4:2 (alternating & adjacent),
    3:3 (alternating & split)
  - Inter-hex alternating hop chains: (30^6, 86^6, 30^6, 86^6) and (30^6, 30^6, 86^6, 30^6)

For every composition, runs:
  1. Production Unclocked Transmission (16 (pA, pO) phase pairs, zero manual flips):
     measures hop-3 arrival, hOut kill rate, exact final state counts
     (S, FROZEN_010101, FROZEN_101010, CHAOS_p1, CHAOS_p4, CHAOS_pNone, A_L, A_R),
     exact max_backprop_ham_A (asserted == 0.0), and min_bulk_d3_lock (asserted == 1.0).
  2. Diagnostic Source-Removal Self-Extinguishing Control (explicitly labeled
     diagnostic control: external reset g[hA] = crystal at t_cut=160, observed
     through t=600 across 4 pA phases): measures whether the wire ring self-extinguishes
     back to 010101 crystal (max_bus_ham_t600 == 0.0) and min_bulk_d3_lock.
"""
import csv
import json
from collections import deque
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)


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


def build_torus(L: int):
    H = L * L
    hid = lambda q, r: (q % L) + L * (r % L)
    y_plus, y_minus = [], []
    adj = {h: set() for h in range(H)}
    for r in range(L):
        for q in range(L):
            h = hid(q, r)
            yp = ((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5))
            ym = ((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4))
            y_plus.append(yp)
            y_minus.append(ym)
            for tr in (yp, ym):
                hs = [x[0] for x in tr]
                for a in hs:
                    for b in hs:
                        if a != b:
                            adj[a].add(b)
    return H, hid, y_plus, y_minus, adj


def bfs_dist(adj: dict, seeds: set) -> dict:
    dist = {h: 999 for h in adj}
    dq = deque()
    for s in seeds:
        dist[s] = 0
        dq.append(s)
    while dq:
        u = dq.popleft()
        for v in adj[u]:
            if dist[v] > dist[u] + 1:
                dist[v] = dist[u] + 1
                dq.append(v)
    return dist


def make_alt_mask(W: int) -> np.ndarray:
    m = np.zeros(6 * W, dtype=bool)
    for k in range(6):
        m[k * W:(k + 1) * W] = (k % 2 == 0)
    return m


def make_sector_mask(W: int, tuple6: tuple) -> np.ndarray:
    """True = Rule 30, False = Rule 86 for each of the 6 sectors."""
    assert len(tuple6) == 6
    m = np.zeros(6 * W, dtype=bool)
    for k, r in enumerate(tuple6):
        assert r in (30, 86)
        m[k * W:(k + 1) * W] = (r == 30)
    return m


def step_1d_alt(row: np.ndarray, alt_m: np.ndarray) -> np.ndarray:
    L, R = _nb1d(row)
    return np.where(alt_m, L ^ (row | R), R ^ (row | L)).astype(np.uint8)


def get_breather_phases(core_bits: str, W: int) -> list:
    N = 6 * W
    alt_m = make_alt_mask(W)
    row = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    for j, ch in enumerate(core_bits):
        row[(j - len(core_bits) // 2) % N] = int(ch)
    for _ in range(320):
        row = step_1d_alt(row, alt_m)
    phases = []
    for _ in range(4):
        phases.append(row.copy())
        row = step_1d_alt(row, alt_m)
    return phases


def classify_hex_seam_z2(tail_h: np.ndarray, seam_k: int, W: int, crystal: np.ndarray, inv_crystal: np.ndarray):
    """
    Canonical Phase 6-10 seam classifier (unpacking lk_L=sector_{seam_k-1}, lk_R=sector_{seam_k})
    with Z2 crystal split: FROZEN_010101 vs FROZEN_101010 vs FROZEN_other.
    """
    N = 6 * W
    locked = np.zeros(N, dtype=bool)
    for p in range(1, 17):
        locked |= np.all(tail_h[p:] == tail_h[:-p], axis=0)
    lk = float(locked.mean())
    sL = ((seam_k - 1) % 6) * W
    sR = (seam_k % 6) * W
    lk_L = float(locked[sL:sL + W].mean())
    lk_R = float(locked[sR:sR + W].mean())
    s_idx = (seam_k * W) % N
    idxs8 = [(s_idx - 4 + k) % N for k in range(8)]
    if lk >= 0.9999 or 0.5 * (lk_L + lk_R) >= 0.9999:
        d01 = float(np.mean(tail_h[:, idxs8] != crystal[None, idxs8]))
        d10 = float(np.mean(tail_h[:, idxs8] != inv_crystal[None, idxs8]))
        if d01 == 0.0:
            return "FROZEN_010101", lk, lk_L, lk_R
        if d10 == 0.0:
            return "FROZEN_101010", lk, lk_L, lk_R
        return "FROZEN_other", lk, lk_L, lk_R
    win = tail_h[:, idxs8]
    best_p = None
    for p in range(1, 17):
        if np.all(win[p:, 2:6] == win[:-p, 2:6]):
            best_p = p
            break
    if best_p == 4:
        cyc = {"".join(str(x) for x in win[t, :4]) + "|" + "".join(str(x) for x in win[t, 4:]) for t in range(4)}
        if "1000|0001" in cyc or "1100|0011" in cyc:
            return "S", lk, lk_L, lk_R
        if "0000|0010" in cyc or "1100|1100" in cyc:
            return "A_L", lk, lk_L, lk_R
        if "0100|0000" in cyc or "0011|0011" in cyc:
            return "A_R", lk, lk_L, lk_R
    return f"CHAOS_p{best_p}", lk, lk_L, lk_R


def assert_exact_partition(groups: list, H: int, expected_total: int):
    all_j = [tr for g in groups for tr in g]
    assert len(all_j) == expected_total, f"Expected {expected_total} junctions, got {len(all_j)}"
    seams = [hs for tr in all_j for hs in tr]
    assert len(seams) == 3 * expected_total
    assert len(set(seams)) == 6 * H, f"Double-coupled or missing seams! unique={len(set(seams))}"


def make_y_arrays(triples: list, W: int, d: int = 0):
    N = 6 * W
    M = len(triples)
    hs = np.empty((M, 3), dtype=np.int32)
    cL = np.empty((M, 3), dtype=np.int32)
    cR = np.empty((M, 3), dtype=np.int32)
    for i, tr in enumerate(triples):
        for k, (h, s) in enumerate(tr):
            hs[i, k] = h
            cL[i, k] = (s * W - 1 - d) % N
            cR[i, k] = (s * W + d) % N
    return hs, cL, cR


def step_torus_ops(g: np.ndarray, mask: np.ndarray, hs_bg, cL_bg, cR_bg, dir_ops: list, W: int) -> np.ndarray:
    N = 6 * W
    L_nb, R_nb = _nb2d(g)
    nxt = np.where(mask, L_nb ^ (g | R_nb), R_nb ^ (g | L_nb)).astype(np.uint8)

    if hs_bg.shape[0] > 0:
        bL = nxt[hs_bg, cL_bg]
        bR = nxt[hs_bg, cR_bg]
        nxt[hs_bg, cL_bg] = (bL[:, 0] ^ bL[:, 1] ^ bL[:, 2])[:, None]
        nxt[hs_bg, cR_bg] = (bR[:, 0] ^ bR[:, 1] ^ bR[:, 2])[:, None]

    for tr, d, wmask, mode in dir_ops:
        assert any(wmask), f"Disabled (F,F,F) junction forbidden: {tr}"
        hs = [tr[0][0], tr[1][0], tr[2][0]]
        cL = [(tr[k][1] * W - 1 - d) % N for k in range(3)]
        cR = [(tr[k][1] * W + d) % N for k in range(3)]
        bL0, bL1, bL2 = nxt[hs[0], cL[0]], nxt[hs[1], cL[1]], nxt[hs[2], cL[2]]
        bR0, bR1, bR2 = nxt[hs[0], cR[0]], nxt[hs[1], cR[1]], nxt[hs[2], cR[2]]
        if mode == "xor":
            outL = bL0 ^ bL1 ^ bL2
            outR = bR0 ^ bR1 ^ bR2
        elif mode == "maj":
            outL = (bL0 & bL1) | (bL1 & bL2) | (bL0 & bL2)
            outR = (bR0 & bR1) | (bR1 & bR2) | (bR0 & bR2)
        else:
            raise ValueError(f"Unknown mode {mode}")
        for k in range(3):
            if wmask[k]:
                nxt[hs[k], cL[k]] = outL
                nxt[hs[k], cR[k]] = outR

    return nxt


def run_exp1():
    L = 8
    W = 48
    N = 6 * W
    T_prod = 560
    T_diag = 600
    t_cut = 160
    tail_len = 64

    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = make_alt_mask(W)
    S_phases = get_breather_phases("000010010111", W)
    _tl = np.zeros((64, N), dtype=np.uint8)
    _c = S_phases[0].copy()
    for _t in range(64):
        _tl[_t] = _c
        _c = step_1d_alt(_c, alt_m)
    assert classify_hex_seam_z2(_tl, 0, W, crystal, inv_crystal)[0] == "S", "Bad S seed"

    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    hA, hOut = hid(1, 0), hid(4, 2)

    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))

    special_8 = [Y_inA, Ys_A, Y_inB, Ys_W, Ys_B2, Ys_B3, Y_tap, Ys_O]
    y_bg_8 = [tr for tr in y_all if tr not in special_8]
    assert_exact_partition([y_bg_8, special_8], H, 128)
    hs_bg_8, cL_bg_8, cR_bg_8 = make_y_arrays(y_bg_8, W, 0)

    ops_8 = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A, 0, (False, True, False), "xor"),
        (Y_inB, 0, (True, False, False), "xor"),
        (Ys_W, 0, (False, True, False), "xor"),
        (Ys_B2, 0, (False, True, False), "xor"),
        (Ys_B3, 0, (False, True, False), "xor"),
        (Y_tap, 8, (False, True, False), "xor"),
        (Ys_O, 0, (False, True, False), "xor"),
    ]

    Y_h12 = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    Y_h23 = ((hid(3, 1), 1), (hid(4, 1), 3), (hid(3, 2), 5))
    special_10 = special_8 + [Y_h12, Y_h23]
    y_bg_10 = [tr for tr in y_all if tr not in special_10]
    assert_exact_partition([y_bg_10, special_10], H, 128)
    hs_bg_10, cL_bg_10, cR_bg_10 = make_y_arrays(y_bg_10, W, 0)
    ops_10 = ops_8 + [(Y_h12, 0, (False, True, False), "xor"), (Y_h23, 0, (False, True, False), "xor")]

    dist_active = bfs_dist(adj, set(bus + [hA, hOut]))
    bulk_hexes = [h for h in range(H) if dist_active[h] >= 3]

    # Exact isolated single-hex reference trajectories for hA
    ref_A = {}
    for p in range(4):
        trj = np.zeros((T_prod, N), dtype=np.uint8)
        cur = _shift1d(S_phases[p], 2 * W)
        for t in range(T_prod):
            trj[t] = cur
            cur = step_1d_alt(cur, alt_m)
        ref_A[p] = trj

    # 12 mixed 30/86 wire compositions: (name, list of 4 6-tuples for bus[0..3])
    R30 = (30, 30, 30, 30, 30, 30)
    R86 = (86, 86, 86, 86, 86, 86)
    compositions = [
        ("Pure_30x6",        [R30] * 4),
        ("Pure_86x6",        [R86] * 4),
        ("Mix_5_1_sec5_86",  [(30, 30, 30, 30, 30, 86)] * 4),
        ("Mix_5_1_sec3_86",  [(30, 30, 30, 86, 30, 30)] * 4),
        ("Mix_4_2_alt",      [(30, 30, 86, 30, 30, 86)] * 4),
        ("Mix_4_2_adj45",    [(30, 30, 30, 30, 86, 86)] * 4),
        ("Mix_4_2_adj34",    [(30, 30, 30, 86, 86, 30)] * 4),
        ("Mix_3_3_alt",      [(30, 86, 30, 86, 30, 86)] * 4),
        ("Mix_3_3_split",    [(30, 30, 30, 86, 86, 86)] * 4),
        ("HopChain_30_86",   [R30, R86, R30, R86]),
        ("HopChain_30_30_86_30", [R30, R30, R86, R30]),
        ("Mix_4_2_alt_InterHopDiodes", [(30, 30, 86, 30, 30, 86)] * 4),
    ]

    results = {}
    csv_rows = []
    print(f"=== PHASE 10 EXP 1: MIXED 30/86 SELF-EXTINGUISHING WIRES (8x8, W={W}, 128 Live Junctions) ===", flush=True)

    for cname, hop_tuples in compositions:
        use_10 = (cname == "Mix_4_2_alt_InterHopDiodes")
        hs_bg_u, cL_bg_u, cR_bg_u, ops_u = (hs_bg_10, cL_bg_10, cR_bg_10, ops_10) if use_10 else (hs_bg_8, cL_bg_8, cR_bg_8, ops_8)
        mask_w = np.tile(alt_m, (H, 1))
        for hi, h in enumerate(bus):
            mask_w[h, :] = make_sector_mask(W, hop_tuples[hi])

        # --- 1. Production Unclocked Transmission (16 (pA, pO) trials, zero manual flips) ---
        cls = {}
        arrs = []
        n_arr = 0
        n_kill = 0
        max_bp_A = 0.0
        min_bulk = 1.0
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = _shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                t_arr = None
                for t in range(T_prod):
                    h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                    if h_err > max_bp_A:
                        max_bp_A = h_err
                    if t_arr is None and np.any(g[bus[-1]] != crystal):
                        t_arr = t
                    if t >= T_prod - tail_len:
                        tail[t - (T_prod - tail_len)] = g
                    g = step_torus_ops(g, mask_w, hs_bg_u, cL_bg_u, cR_bg_u, ops_u, W)
                if t_arr is not None:
                    n_arr += 1
                    arrs.append(t_arr)
                st = classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
                cls[st] = cls.get(st, 0) + 1
                if st != "S":
                    n_kill += 1
                blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
                if blk < min_bulk:
                    min_bulk = blk
        assert max_bp_A == 0.0, f"{cname}: backprop {max_bp_A}"
        assert min_bulk == 1.0, f"{cname}: bulk lock {min_bulk}"

        # --- 2. Diagnostic Source-Removal Self-Extinguishing Control (external reset g[hA]=crystal at t_cut=160) ---
        n_ext = 0
        max_bus_ham_end = 0.0
        min_bus_ham_end = 1.0
        diag_min_bulk = 1.0
        diag_out_cls = {}
        hop_p1_sum = np.zeros(4)
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = _shift1d(S_phases[pA], 2 * W)
            g[hOut] = S_phases[0].copy()
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(T_diag):
                if t == t_cut:
                    g[hA] = crystal.copy()  # Explicit diagnostic external source reset
                if t >= T_diag - tail_len:
                    tail[t - (T_diag - tail_len)] = g
                g = step_torus_ops(g, mask_w, hs_bg_u, cL_bg_u, cR_bg_u, ops_u, W)
            bus_ham = max(float(np.mean(g[h] != crystal)) for h in bus)
            for hi, h in enumerate(bus):
                hop_p1_sum[hi] += float(np.mean(np.all(tail[1:, h, :] == tail[:-1, h, :], axis=0)))
            max_bus_ham_end = max(max_bus_ham_end, bus_ham)
            min_bus_ham_end = min(min_bus_ham_end, bus_ham)
            if bus_ham == 0.0:
                n_ext += 1
            st_d = classify_hex_seam_z2(tail[:, hOut, :], 0, W, crystal, inv_crystal)[0]
            diag_out_cls[st_d] = diag_out_cls.get(st_d, 0) + 1
            blk_d = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
            if blk_d < diag_min_bulk:
                diag_min_bulk = blk_d
        assert diag_min_bulk == 1.0, f"{cname} diag bulk lock {diag_min_bulk}"

        mean_arr = round(float(np.mean(arrs)), 2) if arrs else None
        results[cname] = {
            "hop_rules": [list(t6) for t6 in hop_tuples],
            "production_unclocked": {
                "n_trials": 16,
                "hop3_arrived": n_arr,
                "hop3_arrived_pct": round(100.0 * n_arr / 16.0, 2),
                "mean_arrival_t": mean_arr,
                "hOut_killed": n_kill,
                "hOut_killed_pct": round(100.0 * n_kill / 16.0, 2),
                "hOut_classes": cls,
                "max_backprop_ham_A": round(max_bp_A, 6),
                "min_bulk_d3_lock": round(min_bulk, 5),
            },
            "diagnostic_source_reset_t160": {
                "n_trials": 4,
                "t_cut": t_cut,
                "T_eval": T_diag,
                "self_extinguished_to_crystal": n_ext,
                "self_extinguished_pct": round(100.0 * n_ext / 4.0, 2),
                "min_max_bus_ham_t600": round(min_bus_ham_end, 6),
                "max_max_bus_ham_t600": round(max_bus_ham_end, 6),
                "hOut_classes_after_cut": diag_out_cls,
                "mean_hop_p1_lock": [round(float(x / 4.0), 4) for x in hop_p1_sum],
                "min_bulk_d3_lock": round(diag_min_bulk, 5),
            },
        }
        csv_rows.append({
            "composition": cname,
            "prod_arr": f"{n_arr}/16",
            "prod_mean_arr_t": mean_arr if mean_arr is not None else "None",
            "prod_kill": f"{n_kill}/16",
            "prod_classes": json.dumps(cls, sort_keys=True),
            "prod_max_bp_A": f"{max_bp_A:.6f}",
            "prod_bulk_d3": f"{min_bulk:.5f}",
            "diag_extinguished": f"{n_ext}/4",
            "diag_max_bus_ham_t600": f"{max_bus_ham_end:.6f}",
            "diag_out_classes": json.dumps(diag_out_cls, sort_keys=True),
            "diag_hop0_p1_lock": f"{hop_p1_sum[0]/4.0:.4f}",
            "diag_hop1_p1_lock": f"{hop_p1_sum[1]/4.0:.4f}",
            "diag_bulk_d3": f"{diag_min_bulk:.5f}",
        })
        hp1 = [round(float(x / 4.0), 3) for x in hop_p1_sum]
        print(f"  {cname:26s} | arr={n_arr:2d}/16 ({str(mean_arr):>6s}t) | kill={n_kill:2d}/16 | cls={cls} | diag_ext={n_ext}/4 p1={hp1}", flush=True)

    payload = {
        "experiment": "Phase 10 Exp 1 — Mixed 30/86 Self-Extinguishing (Damp Fuse) Wires",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128},
        "protocol": {
            "T_prod": T_prod,
            "T_diag": T_diag,
            "t_cut_diag": t_cut,
            "tail_len": tail_len,
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": [
                "diagnostic_source_reset_t160: external g[hA]=crystal reset at t=160 to test wire self-extinguishing"
            ],
            "bulk_d3_count": len(bulk_hexes),
        },
        "compositions": results,
    }
    (DATA / "exp1_mixed_30_86_wires.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (DATA / "exp1_mixed_30_86_wires.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print("\nSaved exp1_mixed_30_86_wires.json and exp1_mixed_30_86_wires.csv", flush=True)


if __name__ == "__main__":
    run_exp1()
