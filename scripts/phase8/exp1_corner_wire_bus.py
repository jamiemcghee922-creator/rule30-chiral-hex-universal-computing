#!/usr/bin/env python3
"""Phase 8 — Exp 1: Zero-np.roll 2D Corner-Turning Chaos-Wire Bus (8x8 Torus, W=48).
All 128 native Y-junctions are live at all t (0 disabled junctions, 0 external control,
0 mid-run np.roll, completely unclocked).
Tests 3 wire geometries across 16 seeds x 4 target phases = 64 trials each:
  1. Straight_3hop:        (1,1) -> (2,1) -> (3,1) -> (4,1)  => tap (4,2)
  2. Corner_120deg_Zbend:  (1,1) -> (2,1) -> (2,2) -> (3,2)  => tap (3,3)
  3. Corner_60deg_Sharp:   (1,1) -> (2,1) -> (1,2) -> (0,3)  => tap (0,4)
Noise is seeded ONLY on hop 0 (1,1) at t=0; target S is initialized at t=0.
"""
import csv, json, time
from collections import deque
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DIRS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

def build_torus(L=8):
    def hid(q, r): return (q % L) * L + (r % L)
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
            for dq, dr in DIRS: adj[u].add(hid(q + dq, r + dr))
    return H, hid, y_plus, y_minus, adj

def assert_exact_partition(y_groups, H, expected_M):
    all_j = [tr for g in y_groups for tr in g]
    assert len(all_j) == expected_M, f"Expected {expected_M}, got {len(all_j)}"
    seams = [hs for tr in all_j for hs in tr]
    assert len(seams) == 3 * expected_M
    assert len(set(seams)) == 6 * H, f"Double-coupled or missing seams! unique={len(set(seams))}"

def distances_from_set(H, adj, sources):
    dist = [-1] * H; dq = deque(sources)
    for s in sources: dist[s] = 0
    while dq:
        u = dq.popleft()
        for v in adj[u]:
            if dist[v] == -1: dist[v] = dist[u] + 1; dq.append(v)
    return dist

def make_alt_mask(W):
    m = np.zeros(6 * W, dtype=bool)
    for s in (0, 2, 4): m[s * W:(s + 1) * W] = True
    return m

def step_1d_alt(row, mask30):
    L = np.roll(row, 1); R = np.roll(row, -1)
    return np.where(mask30, L ^ (row | R), R ^ (row | L))

def get_S_phases(W=48):
    mask30 = make_alt_mask(W); N = 6 * W
    cur = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    for k, ch in enumerate("000010010111"): cur[(-6 + k) % N] = int(ch)
    for _ in range(320): cur = step_1d_alt(cur, mask30)
    phases = [cur.copy()]
    for _ in range(3): phases.append(step_1d_alt(phases[-1], mask30))
    return phases

def classify_hex_seam(tail_h, seam_k, W):
    N = 6 * W
    locked = np.zeros(N, dtype=bool)
    for p in range(1, 17):
        locked |= np.all(tail_h[p:] == tail_h[:-p], axis=0)
    lk = float(locked.mean())
    sL = ((seam_k - 1) % 6) * W; sR = seam_k * W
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
            best_p = p; break
    if best_p == 4:
        cyc = {"".join(str(x) for x in win[t, :4]) + "|" + "".join(str(x) for x in win[t, 4:]) for t in range(4)}
        if "1000|0001" in cyc or "1100|0011" in cyc: return "S", lk, lk_L, lk_R
        if "0000|0010" in cyc or "1100|1100" in cyc: return "A_L", lk, lk_L, lk_R
        if "0100|0000" in cyc or "0011|0011" in cyc: return "A_R", lk, lk_L, lk_R
    return f"CHAOS_p{best_p}", lk, lk_L, lk_R

def make_y_arrays(y_list, W, offset):
    N = 6 * W; M = len(y_list)
    hs = np.zeros((M, 3), dtype=np.int32)
    cL = np.zeros((M, 3), dtype=np.int32)
    cR = np.zeros((M, 3), dtype=np.int32)
    for j, trip in enumerate(y_list):
        for k, (h, s) in enumerate(trip):
            hs[j, k] = h; cL[j, k] = (s * W - 1 - offset) % N; cR[j, k] = (s * W + offset) % N
    return hs, cL, cR

def step_torus_bus(cur, mask30, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tap_d=8):
    N = 6 * W
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    nxt = np.where(mask30, L ^ (cur | R), R ^ (cur | L))
    vL = nxt[hs_bg, cL_bg]; vR = nxt[hs_bg, cR_bg]
    nxt[hs_bg, cL_bg] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
    nxt[hs_bg, cR_bg] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]

    # Live directional side sink Y_side = Y+(q_end, r_end): (False, True, False)
    (sa_h, sa_s), (sb_h, sb_s), (sc_h, sc_s) = Y_side
    pL = [(sa_s * W - 1) % N, (sb_s * W - 1) % N, (sc_s * W - 1) % N]
    pR = [(sa_s * W) % N,     (sb_s * W) % N,     (sc_s * W) % N]
    svL = int(nxt[sa_h, pL[0]]) ^ int(nxt[sb_h, pL[1]]) ^ int(nxt[sc_h, pL[2]])
    svR = int(nxt[sa_h, pR[0]]) ^ int(nxt[sb_h, pR[1]]) ^ int(nxt[sc_h, pR[2]])
    nxt[sb_h, pL[1]] = svL; nxt[sb_h, pR[1]] = svR

    # Live directional write tap Y_tap = Y-(q_end, r_end): (False, True, False) at offset tap_d
    (hW, sW), (hT, sT), (hC, sC) = Y_tap
    wL, wR = (sW * W - 1 - tap_d) % N, (sW * W + tap_d) % N
    tL, tR = (sT * W - 1 - tap_d) % N, (sT * W + tap_d) % N
    cL, cR = (sC * W - 1 - tap_d) % N, (sC * W + tap_d) % N
    nxt[hT, tL] = int(nxt[hW, wL]) ^ int(nxt[hT, tL]) ^ int(nxt[hC, cL])
    nxt[hT, tR] = int(nxt[hW, wR]) ^ int(nxt[hT, tR]) ^ int(nxt[hC, cR])
    return nxt

def main():
    t0 = time.time()
    L = 8; W = 48; N = 6 * W
    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = make_alt_mask(W)
    S_phases = get_S_phases(W)

    rng = np.random.default_rng(20261226)
    n_seeds = 16
    seed_rows = [rng.integers(0, 2, size=N, dtype=np.uint8) for _ in range(n_seeds)]

    bus_configs = [
        ("Straight_3hop",       [(1,1), (2,1), (3,1), (4,1)], (4,2)),
        ("Corner_120deg_Zbend", [(1,1), (2,1), (2,2), (3,2)], (3,3)),
        ("Corner_60deg_Sharp",  [(1,1), (2,1), (1,2), (0,3)], (0,4)),
    ]

    T_sim = 520; T_tail = 64
    out_data = {"params": {"L": L, "W": W, "n_y_junctions": 128, "n_seeds": n_seeds, "T_sim": T_sim, "tap_offset": 8}, "buses": {}}
    csv_rows = []

    print(f"=== PHASE 8 EXP 1: ZERO-ROLL 2D CORNER-TURNING CHAOS-WIRE BUSES (8x8 Torus, W=48, 128 Live Junctions) ===")
    for bname, coords, tgt_coord in bus_configs:
        bus_hexes = [hid(q, r) for q, r in coords]
        h_tgt = hid(*tgt_coord)
        # Assert consecutive native adjacency and zero side-touch between target and earlier hops
        for i in range(len(bus_hexes) - 1):
            assert bus_hexes[i+1] in adj[bus_hexes[i]], f"Non-adjacent wire hops {coords[i]} -> {coords[i+1]}"
        assert h_tgt in adj[bus_hexes[-1]]
        for i in range(len(bus_hexes) - 1):
            assert h_tgt not in adj[bus_hexes[i]], f"Target {tgt_coord} touches non-terminal wire hop {coords[i]}"

        qe, re = coords[-1]
        Y_tap  = ((hid(qe, re), 2), (hid(qe, re + 1), 0), (hid(qe - 1, re + 1), 4))
        Y_side = ((hid(qe, re), 1), (hid(qe + 1, re), 3), (hid(qe, re + 1), 5))
        assert Y_tap in y_minus and Y_side in y_plus
        assert Y_tap[1][0] == h_tgt
        y_bg = [tr for tr in y_all if tr != Y_tap and tr != Y_side]
        assert_exact_partition([y_bg, [Y_tap, Y_side]], H, 128)

        dist = distances_from_set(H, adj, bus_hexes + [h_tgt])
        d3_hexes = [h for h in range(H) if dist[h] >= 3]
        hs_bg, cL_bg, cR_bg = make_y_arrays(y_bg, W, 0)
        mask_wire = np.tile(alt_m, (H, 1))
        for h in bus_hexes: mask_wire[h, :] = True

        brec = {"wire_coords": coords, "target_coord": list(tgt_coord), "n_d3_hexes": len(d3_hexes), "modes": {}}
        for mname, wire_on in [("ACTIVE_WIRE_S", True), ("SILENT_CTRL_S", False)]:
            tot_cls = {}; by_phi = {}
            arr_ts = []; s0_lks = []; s5_lks = []; d3_min = 1.0
            for phi in range(4):
                cls_p = {}
                for si in range(n_seeds):
                    g = np.tile(crystal, (H, 1))
                    if wire_on:
                        g[bus_hexes[0]] = seed_rows[si].copy()
                    g[h_tgt] = S_phases[phi].copy()
                    tail = np.zeros((T_tail, H, N), dtype=np.uint8)
                    t_arr = None
                    for t in range(T_sim):
                        if wire_on and t_arr is None and np.any(g[bus_hexes[-1]] != crystal):
                            t_arr = t
                        if t >= T_sim - T_tail:
                            tail[t - (T_sim - T_tail)] = g
                        g = step_torus_bus(g, mask_wire, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tap_d=8)
                    if t_arr is not None: arr_ts.append(t_arr)
                    st, _, lk5, lk0 = classify_hex_seam(tail[:, h_tgt, :], 0, W)
                    s0_lks.append(lk0); s5_lks.append(lk5)
                    cls_p[st] = cls_p.get(st, 0) + 1
                    tot_cls[st] = tot_cls.get(st, 0) + 1
                    td3 = tail[:, d3_hexes, :]
                    lk3 = np.zeros((len(d3_hexes), N), dtype=bool)
                    for p in range(1, 17): lk3 |= np.all(td3[p:] == td3[:-p], axis=0)
                    d3_min = min(d3_min, float(lk3.mean()))
                by_phi[str(phi)] = cls_p
                csv_rows.append([bname, mname, phi, n_seeds, json.dumps(cls_p),
                                 round(float(np.mean(s0_lks[-n_seeds:])), 5), round(float(np.mean(s5_lks[-n_seeds:])), 5), round(d3_min, 5)])
            mrec = {
                "total_classes_of_64": tot_cls,
                "notS_of_64": 64 - tot_cls.get("S", 0),
                "S_of_64": tot_cls.get("S", 0),
                "mean_arrive_t": round(float(np.mean(arr_ts)), 2) if arr_ts else None,
                "min_arrive_t": int(min(arr_ts)) if arr_ts else None,
                "max_arrive_t": int(max(arr_ts)) if arr_ts else None,
                "seam0_lock_mean": round(float(np.mean(s0_lks)), 5),
                "flank_s5_lock_mean": round(float(np.mean(s5_lks)), 5),
                "d3_cladding_lock_min": round(d3_min, 5),
                "by_phase": by_phi,
            }
            brec["modes"][mname] = mrec
            print(f"  {bname:20s} | {mname:13s} | arr={mrec['mean_arrive_t']} [{mrec['min_arrive_t']}..{mrec['max_arrive_t']}] | cls={tot_cls} | s0={mrec['seam0_lock_mean']:.4f} s5={mrec['flank_s5_lock_mean']:.4f} | d3={d3_min:.5f}")
        out_data["buses"][bname] = brec

    out_json = OUT_DIR / "exp1_corner_wire_bus.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp1_corner_bus_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bus_name", "mode", "phi", "n_seeds", "exact_classes", "seam0_lock_mean", "flank_s5_lock_mean", "d3_min_lock"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json.name} & {out_csv.name}")

if __name__ == "__main__":
    main()
