#!/usr/bin/env python3
"""
Phase 13 Shared Hexfield Core Engine
====================================
100% offline. ZERO spoke-rotation hacks. ZERO external Python signal readers.
Canonical Phases 6-13 hexagonal torus geometry, Rule 30 / Rule 86 sector dynamics,
native Y-junction operators (xor / maj), and Z2-split seam classifier.
"""
from collections import deque
import numpy as np


def shift1d(arr: np.ndarray, k: int) -> np.ndarray:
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
