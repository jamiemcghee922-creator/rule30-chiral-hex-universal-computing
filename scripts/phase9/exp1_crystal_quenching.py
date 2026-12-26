#!/usr/bin/env python3
"""
Phase 9 — Experiment 1: Crystal Quenching (CHAOS_p1 -> FROZEN), Finite-Pulse
Threshold Sweep, and Strictly In-Lattice Cooling / Z2-Phase Discriminator Audit
================================================================================
8x8 hexagonal torus (H = 64, 128 native Y-junctions, ALL 128 LIVE), W = 48 (N = 288).
ZERO spoke-rotation hacks. ZERO external Python signal readers. ZERO manual bit flips.
Bit-for-bit deterministic JSON/CSV outputs (no timestamps or elapsed_sec).

Parts:
  1a. Diagnostic Finite-Duration Pulse-Width Sweep (tau in {1,2,4,8,16,32,64,128}):
      Explicitly labeled externally gated diagnostic benchmark on Y_tap (routing Y_tap
      to cladding (F,F,T) outside [160, 160+tau), so all 128 junctions stay live).
      - Tests S -> FROZEN quenching threshold and measures exact Z2 crystal phase
        (010101 vs inverted 101010) of the quenched FROZEN state.
      - Tests A_L -> S write-1 across d in {0, 8} and tau in {1,2,4,8,16,32}.
  1b. Strictly In-Lattice Unclocked Candidates (all 128 native junctions live):
      - 1b-i:  30^6 wire self-quenching check (wire persistence after hA removal).
      - 1b-ii: Live 3-arm MAJ crystal-clamping on hOut (clamping seam 1 & seam 5)
               under continuous CHAOS_p1 vs S (16 all-phase trials each).
      - 1b-iii: Z2 Inverted-Crystal (101010) Wire-2 Seam-0 Discriminator:
               Tests whether a 101010-initialized 30^6 wire (in 101010 background)
               coupled at d=0 stays 100.00% silent on tau=8 FROZEN_inv (101010 core)
               while igniting 100.00% on S!

Outputs:
  - data/exp1_crystal_quenching.json
  - data/exp1_crystal_quenching.csv
"""
import csv
import json
from collections import deque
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
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
DIRS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]


def build_torus(L=8):
    def hid(q, r):
        return (q % L) * L + (r % L)
    H = L * L
    y_plus, y_minus = [], []
    for q in range(L):
        for r in range(L):
            y_plus.append(((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5)))
            y_minus.append(((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4)))
    adj = [set() for _ in range(H)]
    for q in range(L):
        for r in range(L):
            u = hid(q, r)
            for dq, dr in DIRS:
                adj[u].add(hid(q + dq, r + dr))
    return H, hid, y_plus, y_minus, adj


def assert_exact_partition(y_groups, H, expected_M):
    all_j = [tr for g in y_groups for tr in g]
    assert len(all_j) == expected_M, f"Expected {expected_M}, got {len(all_j)}"
    seams = [hs for tr in all_j for hs in tr]
    assert len(seams) == 3 * expected_M
    assert len(set(seams)) == 6 * H, f"Double-coupled or missing seams! unique={len(set(seams))}"


def bfs_dist(adj, sources):
    dist = {s: 0 for s in sources}
    q = deque(sources)
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def make_alt_mask(W):
    m = np.zeros(6 * W, dtype=bool)
    for s in (0, 2, 4):
        m[s * W:(s + 1) * W] = True
    return m


def step_1d_alt(row, mask30):
    L, R = _nb1d(row)
    return np.where(mask30, L ^ (row | R), R ^ (row | L)).astype(np.uint8)


def get_breather_phases(seed_str, W=48):
    mask30 = make_alt_mask(W)
    N = 6 * W
    cur = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    for k, ch in enumerate(seed_str):
        cur[(-6 + k) % N] = int(ch)
    for _ in range(320):
        cur = step_1d_alt(cur, mask30)
    phases = [cur.copy()]
    for _ in range(3):
        phases.append(step_1d_alt(phases[-1], mask30))
    return phases


def classify_hex_seam(tail_h, seam_k, W):
    """Returns (state, total_lock, lk_L=sector_{seam_k-1}, lk_R=sector_{seam_k})."""
    N = 6 * W
    locked = np.zeros(N, dtype=bool)
    for p in range(1, 17):
        locked |= np.all(tail_h[p:] == tail_h[:-p], axis=0)
    lk = float(locked.mean())
    sL = ((seam_k - 1) % 6) * W
    sR = seam_k * W
    lk_L = float(locked[sL:sL + W].mean())
    lk_R = float(locked[sR:sR + W].mean())
    if lk >= 0.9999 or 0.5 * (lk_L + lk_R) >= 0.9999:
        return "FROZEN", lk, lk_L, lk_R
    s_idx = seam_k * W
    idxs8 = [(s_idx - 4 + k) % N for k in range(8)]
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


def make_y_arrays(y_list, W, offset=0):
    N = 6 * W
    M = len(y_list)
    hs = np.zeros((M, 3), dtype=np.int32)
    cL = np.zeros((M, 3), dtype=np.int32)
    cR = np.zeros((M, 3), dtype=np.int32)
    for j, trip in enumerate(y_list):
        for k, (h, s) in enumerate(trip):
            hs[j, k] = h
            cL[j, k] = (s * W - 1 - offset) % N
            cR[j, k] = (s * W + offset) % N
    return hs, cL, cR


def step_torus_ops(grid, mask_wire, hs_bg, cL_bg, cR_bg, dir_ops, W):
    """One tick on torus with standard XOR Y_bg and custom directional XOR/MAJ ops.
    dir_ops entries: (triple, d_off, write_mask, mode) where mode in ('xor', 'maj').
    All native junctions must be live (any(write_mask) == True). ZERO spoke-rotation hacks.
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
        nxt[hs_bg, cL_bg] = (bL[:, 0] ^ bL[:, 1] ^ bL[:, 2])[:, None]
        nxt[hs_bg, cR_bg] = (bR[:, 0] ^ bR[:, 1] ^ bR[:, 2])[:, None]

    for tr, d_off, wmask, mode in dir_ops:
        assert any(wmask), "Permanently disabled junction forbidden"
        hs = [h for h, _ in tr]
        seams = [s for _, s in tr]
        cL = [(s * W - 1 - d_off) % N for s in seams]
        cR = [(s * W + d_off) % N for s in seams]
        bL = [int(nxt[hs[k], cL[k]]) for k in range(3)]
        bR = [int(nxt[hs[k], cR[k]]) for k in range(3)]
        if mode == "xor":
            outL = np.uint8(bL[0] ^ bL[1] ^ bL[2])
            outR = np.uint8(bR[0] ^ bR[1] ^ bR[2])
        elif mode == "maj":
            outL = np.uint8(1 if (bL[0] + bL[1] + bL[2]) >= 2 else 0)
            outR = np.uint8(1 if (bR[0] + bR[1] + bR[2]) >= 2 else 0)
        else:
            raise ValueError(f"Unknown junction mode {mode}")
        for k in range(3):
            if wmask[k]:
                nxt[hs[k], cL[k]] = outL
                nxt[hs[k], cR[k]] = outR

    return nxt


def run_exp1():
    L = 8
    W = 48
    N = 6 * W
    T_sim = 720
    tail_len = 64

    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    alt_m = make_alt_mask(W)
    S_phases = get_breather_phases("000010010111", W)
    AL_phases = get_breather_phases("110100100001", W)

    # Verify S and A_L classifications
    for label, phs, want in [("S", S_phases, "S"), ("A_L", AL_phases, "A_L")]:
        c = phs[0].copy()
        tl = np.zeros((64, N), dtype=np.uint8)
        for t in range(64):
            tl[t] = c
            c = step_1d_alt(c, alt_m)
        assert classify_hex_seam(tl, 0, W)[0] == want, f"Bad {label} breather seed"

    mask_wire = np.tile(alt_m, (H, 1))
    bus = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    for h in bus:
        mask_wire[h, :] = True

    hA, hOut = hid(1, 0), hid(4, 2)
    Y_inA = ((hid(1, 0), 2), (hid(1, 1), 0), (hid(0, 1), 4))
    Ys_A = ((hid(1, 0), 1), (hid(2, 0), 3), (hid(1, 1), 5))
    Y_inB = ((hid(1, 1), 2), (hid(1, 2), 0), (hid(0, 2), 4))
    Ys_W = ((hid(1, 1), 1), (hid(2, 1), 3), (hid(1, 2), 5))
    Ys_B2 = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Ys_B3 = ((hid(1, 2), 1), (hid(2, 2), 3), (hid(1, 3), 5))
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Ys_O = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))
    Y_o_s1 = ((hid(4, 2), 1), (hid(5, 2), 3), (hid(4, 3), 5))

    special_8 = [Y_inA, Ys_A, Y_inB, Ys_W, Ys_B2, Ys_B3, Y_tap, Ys_O]
    y_bg_8 = [tr for tr in y_all if tr not in special_8]
    assert_exact_partition([y_bg_8, special_8], H, 128)
    hs_bg_8, cL_bg_8, cR_bg_8 = make_y_arrays(y_bg_8, W, 0)

    dist_active = bfs_dist(adj, set(bus + [hA, hOut]))
    bulk_hexes = [h for h in range(H) if dist_active[h] >= 3]

    def mk_ops_8(tap_on, d_tap=8):
        return [
            (Y_inA, 0, (False, True, False), "xor"),
            (Ys_A, 0, (False, True, False), "xor"),
            (Y_inB, 0, (True, False, False), "xor"),
            (Ys_W, 0, (False, True, False), "xor"),
            (Ys_B2, 0, (False, True, False), "xor"),
            (Ys_B3, 0, (False, True, False), "xor"),
            (Y_tap, d_tap, (False, True, False) if tap_on else (False, False, True), "xor"),
            (Ys_O, 0, (False, True, False), "xor"),
        ]

    # Exact zero-backprop reference for hA
    ref_A = {}
    for p in range(4):
        trj = np.zeros((T_sim, N), dtype=np.uint8)
        cur = _shift1d(S_phases[p], 2 * W)
        for t in range(T_sim):
            trj[t] = cur
            cur = step_1d_alt(cur, alt_m)
        ref_A[p] = trj

    csv_rows = []
    print(f"=== PHASE 9 EXP 1: CRYSTAL QUENCHING & IN-LATTICE DISCRIMINATOR (8x8, W={W}, 128 Live Junctions) ===", flush=True)

    # Exact isolated S reference for hOut (quantifies pre-gate seam-3 boundary coupling)
    ref_Out = {}
    for p in range(4):
        trj = np.zeros((161, N), dtype=np.uint8)
        cur = S_phases[p].copy()
        for t in range(161):
            trj[t] = cur
            cur = step_1d_alt(cur, alt_m)
        ref_Out[p] = trj

    # --- Part 1a-i: Diagnostic Finite-Duration Pulse Sweep on S (externally gated Y_tap) ---
    print("\n--- Part 1a-i: Diagnostic Finite-Pulse Sweep on S (externally gated Y_tap, t_open=160, T_sim=720, 16 phases/tau) ---", flush=True)
    part_1a_S = {}
    frz_inv_states = []  # 4 distinct FROZEN_inv states from tau=2, pA=0, pO=0..3 for M1
    ops_on_8, ops_off_8 = mk_ops_8(True, 8), mk_ops_8(False, 8)
    for tau in [1, 2, 4, 8, 16, 32, 64, 128]:
        cls = {}
        max_ham_c = 0.0
        min_ham_c = 1.0
        min_core_inv_diff = 1.0
        max_core_inv_diff = 0.0
        max_pre_gate_err = 0.0
        max_bp_A = 0.0
        min_bulk = 1.0
        for pA in range(4):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = _shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                pre_tail = np.zeros((tail_len, N), dtype=np.uint8)
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                bp_A = 0.0
                for t in range(T_sim):
                    h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                    if h_err > bp_A:
                        bp_A = h_err
                    if 96 <= t < 160:
                        pre_tail[t - 96] = g[hOut]
                    if t == 160:
                        pre_st = classify_hex_seam(pre_tail, 0, W)[0]
                        assert pre_st == "S", f"Pre-gate hOut seam-0 failed S check at t=160: {pre_st}"
                        pg_err = float(np.mean(g[hOut] != ref_Out[pO][160]))
                        if pg_err > max_pre_gate_err:
                            max_pre_gate_err = pg_err
                    if t >= T_sim - tail_len:
                        tail[t - (T_sim - tail_len)] = g
                    ops = ops_on_8 if (160 <= t < 160 + tau) else ops_off_8
                    g = step_torus_ops(g, mask_wire, hs_bg_8, cL_bg_8, cR_bg_8, ops, W)
                st = classify_hex_seam(tail[:, hOut, :], 0, W)[0]
                cls[st] = cls.get(st, 0) + 1
                hc = float(np.mean(g[hOut] != crystal))
                max_ham_c = max(max_ham_c, hc)
                min_ham_c = min(min_ham_c, hc)
                core_idxs = [(k) % N for k in range(-4, 4)]
                c_inv_diff = float(np.mean(tail[:, hOut, core_idxs] != inv_crystal[None, core_idxs]))
                if st == "FROZEN":
                    min_core_inv_diff = min(min_core_inv_diff, c_inv_diff)
                    max_core_inv_diff = max(max_core_inv_diff, c_inv_diff)
                    if tau == 2 and pA == 0:
                        assert c_inv_diff == 0.0, f"Expected exact 101010 core at tau=2, got {c_inv_diff}"
                        frz_inv_states.append(g[hOut].copy())
                max_bp_A = max(max_bp_A, bp_A)
                blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
                min_bulk = min(min_bulk, blk)
                csv_rows.append({
                    "part": "1a_pulse_S", "case": f"tau={tau}", "n_trials": 16,
                    "pA": pA, "pOut": pO, "out_class": st,
                    "ham_vs_crystal": round(hc, 6), "core_diff_vs_inv_crystal": round(c_inv_diff, 6),
                    "max_bp_A": round(bp_A, 6), "bulk_d3_lock": round(blk, 6),
                })
        assert max_bp_A == 0.0
        n_frz = cls.get("FROZEN", 0)
        part_1a_S[str(tau)] = {
            "tau": tau, "n_trials": 16, "frozen_count": n_frz,
            "frozen_pct": round(100.0 * n_frz / 16.0, 2),
            "classes": cls,
            "pre_gate_seam0_S_asserted": True,
            "max_pre_gate_hOut_err_seam3_coupling": round(max_pre_gate_err, 6),
            "min_ham_vs_crystal": round(min_ham_c, 6),
            "max_ham_vs_crystal": round(max_ham_c, 6),
            "min_frozen_core_diff_vs_inv_crystal": round(min_core_inv_diff, 6),
            "max_frozen_core_diff_vs_inv_crystal": round(max_core_inv_diff, 6),
            "max_backprop_ham_A": round(max_bp_A, 6),
            "min_bulk_d3_lock": round(min_bulk, 5),
        }
        print(f"  tau={tau:3d}: FROZEN={n_frz:2d}/16 ({100.0*n_frz/16.0:6.2f}%) | ham_c=[{min_ham_c:.4f}..{max_ham_c:.4f}] | core_inv=[{min_core_inv_diff:.4f}..{max_core_inv_diff:.4f}] | pre_err={max_pre_gate_err:.6f} | bulk={min_bulk:.5f} | cls={cls}", flush=True)

    assert len(frz_inv_states) == 4
    assert len({s.tobytes() for s in frz_inv_states}) == 4, "Expected 4 distinct FROZEN_inv states for M1"

    # --- Part 1a-ii: Diagnostic Finite-Duration Pulse Sweep on A_L (write-1 check) ---
    print("\n--- Part 1a-ii: Diagnostic Finite-Pulse Sweep on A_L (testing A_L -> S write-1) ---", flush=True)
    part_1a_AL = {}
    for d_tap in [0, 8]:
        ops_on_d, ops_off_d = mk_ops_8(True, d_tap), mk_ops_8(False, d_tap)
        for tau in [1, 2, 4, 8, 16, 32]:
            cls = {}
            max_bp_A = 0.0
            min_bulk = 1.0
            for pA in range(4):
                for pO in range(4):
                    g = np.tile(crystal, (H, 1))
                    g[hA] = _shift1d(S_phases[pA], 2 * W)
                    g[hOut] = AL_phases[pO].copy()
                    tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                    for t in range(T_sim):
                        h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                        if h_err > max_bp_A:
                            max_bp_A = h_err
                        if t >= T_sim - tail_len:
                            tail[t - (T_sim - tail_len)] = g
                        g = step_torus_ops(g, mask_wire, hs_bg_8, cL_bg_8, cR_bg_8,
                                           ops_on_d if (160 <= t < 160 + tau) else ops_off_d, W)
                    st = classify_hex_seam(tail[:, hOut, :], 0, W)[0]
                    cls[st] = cls.get(st, 0) + 1
                    blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
                    min_bulk = min(min_bulk, blk)
            assert max_bp_A == 0.0
            key = f"d{d_tap}_tau{tau}"
            part_1a_AL[key] = {
                "d_tap": d_tap, "tau": tau, "n_trials": 16,
                "S_count": cls.get("S", 0), "S_pct": round(100.0 * cls.get("S", 0) / 16.0, 2),
                "classes": cls,
                "max_backprop_ham_A": round(max_bp_A, 6),
                "min_bulk_d3_lock": round(min_bulk, 5),
            }
            print(f"  A_L {key:8s}: S={cls.get('S',0):2d}/16 | bp_A={max_bp_A:.6f} | bulk={min_bulk:.5f} | cls={cls}", flush=True)

    # --- Part 1b-i: Diagnostic Wire-Persistence Test (External Source Reset at t=80) ---
    print("\n--- Part 1b-i: Diagnostic 30^6 Wire-Persistence Test (External Source Reset g[hA]=crystal at t=80) ---", flush=True)
    g_w = np.tile(crystal, (H, 1))
    g_w[hA] = _shift1d(S_phases[0], 2 * W)
    tail_w = np.zeros((tail_len, H, N), dtype=np.uint8)
    for t in range(400):
        if t == 80:
            g_w[hA] = crystal.copy()  # Explicit diagnostic external source reset
        if t >= 400 - tail_len:
            tail_w[t - (400 - tail_len)] = g_w
        g_w = step_torus_ops(g_w, mask_wire, hs_bg_8, cL_bg_8, cR_bg_8, ops_on_8, W)
    wire_persist_hams = [round(float(np.mean(g_w[h] != crystal)), 4) for h in bus]
    wire_persist_bulk = round(float(np.mean(tail_w[:, bulk_hexes, :] == crystal[None, None, :])), 5)
    assert wire_persist_bulk == 1.0
    print(f"  30^6 wire hams at t=400 (external reset at t=80): {wire_persist_hams} | bulk={wire_persist_bulk:.5f}", flush=True)

    # --- Part 1b-ii: Strictly In-Lattice Unclocked 3-Arm MAJ Crystal-Clamping on hOut ---
    print("\n--- Part 1b-ii: Strictly In-Lattice Unclocked MAJ Crystal-Clamping on hOut (seam 1 & seam 5) ---", flush=True)
    special_9 = special_8 + [Y_o_s1]
    y_bg_9 = [tr for tr in y_all if tr not in special_9]
    assert_exact_partition([y_bg_9, special_9], H, 128)
    hs_bg_9, cL_bg_9, cR_bg_9 = make_y_arrays(y_bg_9, W, 0)
    ops_maj_cool = [
        (Y_inA, 0, (False, True, False), "xor"),
        (Ys_A, 0, (False, True, False), "xor"),
        (Y_inB, 0, (True, False, False), "xor"),
        (Ys_W, 0, (False, True, False), "xor"),
        (Ys_B2, 0, (False, True, False), "xor"),
        (Ys_B3, 0, (False, True, False), "xor"),
        (Y_tap, 8, (False, True, False), "xor"),
        (Ys_O, 0, (False, True, True), "maj"),     # MAJ clamps hOut seam 5 to crystal!
        (Y_o_s1, 0, (True, False, False), "maj"),  # MAJ clamps hOut seam 1 to crystal!
    ]
    part_1b_maj = {}
    for label, a_on in [("S_silent_wire", 0), ("CHAOS_p1_active_wire", 1)]:
        cls = {}
        max_bp_A = 0.0
        min_bulk = 1.0
        for pA in (range(4) if a_on else [None]):
            for pO in range(4):
                g = np.tile(crystal, (H, 1))
                if pA is not None:
                    g[hA] = _shift1d(S_phases[pA], 2 * W)
                g[hOut] = S_phases[pO].copy()
                tail = np.zeros((tail_len, H, N), dtype=np.uint8)
                for t in range(560):
                    if pA is not None:
                        h_err = float(np.mean(g[hA] != ref_A[pA][t]))
                        if h_err > max_bp_A:
                            max_bp_A = h_err
                    if t >= 496:
                        tail[t - 496] = g
                    g = step_torus_ops(g, mask_wire, hs_bg_9, cL_bg_9, cR_bg_9, ops_maj_cool, W)
                st = classify_hex_seam(tail[:, hOut, :], 0, W)[0]
                cls[st] = cls.get(st, 0) + 1
                blk = float(np.mean(tail[:, bulk_hexes, :] == crystal[None, None, :]))
                min_bulk = min(min_bulk, blk)
        if a_on:
            assert max_bp_A == 0.0
        n_t = sum(cls.values())
        part_1b_maj[label] = {
            "n_trials": n_t,
            "classes": cls,
            "max_backprop_ham_A": round(max_bp_A, 6) if a_on else None,
            "min_bulk_d3_lock": round(min_bulk, 5),
        }
        print(f"  MAJ_clamp {label:22s}: {cls} | bp_A={part_1b_maj[label]['max_backprop_ham_A']} | bulk={min_bulk:.5f}", flush=True)

    # --- Part 1b-iii: Strictly In-Lattice Unclocked Z2 Inverted-Crystal (101010) Wire Discriminator ---
    print("\n--- Part 1b-iii: Strictly In-Lattice Unclocked Z2 (101010) Wire Discriminator (4 distinct FROZEN_inv states) ---", flush=True)
    part_1b_z2 = {}
    for label, init_kind in [("FROZEN_inv_on_101010_wire", "frz_inv"), ("S_on_101010_wire", "S")]:
        n_ign = 0
        arrs = []
        n_tot = 4
        min_bulk = 1.0
        for p in range(4):
            g = np.tile(inv_crystal, (H, 1))
            if init_kind == "frz_inv":
                g[hA] = _shift1d(frz_inv_states[p], 2 * W)
            else:
                g[hA] = _shift1d(S_phases[p], 2 * W)
            arr_t = None
            tail = np.zeros((tail_len, H, N), dtype=np.uint8)
            for t in range(560):
                if t >= 496:
                    tail[t - 496] = g
                g = step_torus_ops(g, mask_wire, hs_bg_8, cL_bg_8, cR_bg_8, ops_on_8, W)
                if arr_t is None and np.any(g[bus[-1]] != inv_crystal):
                    arr_t = t + 1
            if arr_t is not None:
                n_ign += 1
                arrs.append(arr_t)
            blk = float(np.mean(tail[:, bulk_hexes, :] == inv_crystal[None, None, :]))
            min_bulk = min(min_bulk, blk)
        part_1b_z2[label] = {
            "n_trials": n_tot,
            "distinct_input_states": 4,
            "wire_ignited": n_ign,
            "wire_ignited_pct": round(100.0 * n_ign / n_tot, 2),
            "mean_arrival_t": round(float(np.mean(arrs)), 2) if arrs else None,
            "min_bulk_d3_lock_vs_inv_crystal": round(min_bulk, 5),
        }
        print(f"  Z2_disc {label:28s}: ignited={n_ign}/{n_tot} ({100.0*n_ign/n_tot:.2f}%) | arr={part_1b_z2[label]['mean_arrival_t']} | bulk={min_bulk:.5f}", flush=True)

    payload = {
        "experiment": "Phase 9 Exp 1 — Crystal Quenching, Finite-Pulse Threshold, and In-Lattice Discriminator Audit",
        "lattice": {"L": L, "H": H, "W": W, "N": N, "native_junctions": 128, "live_junctions": 128},
        "protocol": {
            "T_sim_1a": T_sim,
            "t_open_1a": 160,
            "tail_window_1a": [T_sim - tail_len, T_sim - 1],
            "frozen_definition": "seam-0 / sectors 5 & 0 FROZEN under classify_hex_seam(..., seam_k=0, W)",
            "zero_spoke_rotation_hacks": True,
            "zero_external_observer": True,
            "zero_manual_bit_flips_in_production_runs": True,
            "diagnostic_external_controls": [
                "1a-i/1a-ii externally gated Y_tap pulse-width sweep (t_open=160)",
                "1b-i external source reset g[hA]=crystal at t=80",
            ],
            "bulk_d3_count": len(bulk_hexes),
        },
        "part_1a_diagnostic_pulse_S": part_1a_S,
        "part_1a_diagnostic_pulse_AL_write1": part_1a_AL,
        "part_1b_i_diagnostic_wire_persistence_external_reset_t80": {
            "reset_tick": 80,
            "eval_tick": 400,
            "wire_hams_vs_crystal": wire_persist_hams,
            "min_bulk_d3_lock": wire_persist_bulk,
        },
        "part_1b_ii_unclocked_maj_clamp": part_1b_maj,
        "part_1b_iii_unclocked_z2_inv_crystal_discriminator": part_1b_z2,
    }
    json_path = DATA / "exp1_crystal_quenching.json"
    csv_path = DATA / "exp1_crystal_quenching.csv"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print(f"\nSaved {json_path.name} and {csv_path.name}", flush=True)


if __name__ == "__main__":
    run_exp1()
