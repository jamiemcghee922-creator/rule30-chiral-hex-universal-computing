#!/usr/bin/env python3
"""Phase 7 — Exp 2: All-In-Lattice Chaos-Wire Rectifier / Write Tap (8x8 Torus, W=48).
ZERO external Python signal computation, ZERO external bit flips, ZERO mid-run injection:
  - Random chaos is initialized ONLY on hop 0 (1,1) at t=0; hops (2,1),(3,1),(4,1) start as pure crystal.
  - Target breather (A_L or S) is initialized on target hex at t=0.
  - All 128 native Y-junctions are live and asserted to form an exact partition of all 384 seams.
  - Evaluates genuinely in-lattice tap families across 16 seeds x 4 phases = 64 trials each:
      1. Native symmetric Y_tap (Tap1a_SYM_XOR_d0, Tap1b_SYM_XOR_d8)
      2. Modified directional 1-junction tap (Tap2a_DIR_XOR_d8_1junc)
      3. Modified directional 2-junction shielded tap (Tap2b_DIR_XOR_d8_2junc, Tap2c_DIR_XOR_d0_2junc)
         — protects wire (4,1) on BOTH Y-(4,1) and Y+(4,1) so live target on (4,2) cannot ignite silent wire!
      4. Sacrificial 1-hex frozen crystal buffer (Tap3_BUFFER_1HEX_SYM: (4,1) -> (4,2)[buf] -> (4,3)[target])
      5. Modified directional majority/threshold tap (Tap4a_DIR_MAJ_d0_2junc, Tap4b_DIR_MAJ_d8_2junc)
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

def get_breather_phases(species, W=48):
    mask30 = make_alt_mask(W); N = 6 * W
    cur = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    if species == "S":
        for k, ch in enumerate("000010010111"): cur[(-6 + k) % N] = int(ch)
    elif species == "A_L":
        for k, ch in enumerate("1011000"): cur[(-7 + k) % N] = int(ch)
        for k, ch in enumerate("01101"):   cur[k] = int(ch)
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

def step_torus_tap(cur, mask30, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tap_spec):
    N = 6 * W
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    nxt = np.where(mask30, L ^ (cur | R), R ^ (cur | L))
    # 126 background native junctions: symmetric XOR d=0
    vL = nxt[hs_bg, cL_bg]; vR = nxt[hs_bg, cR_bg]
    nxt[hs_bg, cL_bg] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
    nxt[hs_bg, cR_bg] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]

    # Shared side junction Y_side = Y+(4,1) = ((4,1,1), (5,1,3), (4,2,5))
    (sa_h, sa_s), (sb_h, sb_s), (sc_h, sc_s) = Y_side
    pL = [(sa_s * W - 1) % N, (sb_s * W - 1) % N, (sc_s * W - 1) % N]
    pR = [(sa_s * W) % N,     (sb_s * W) % N,     (sc_s * W) % N]
    svL = int(nxt[sa_h, pL[0]]) ^ int(nxt[sb_h, pL[1]]) ^ int(nxt[sc_h, pL[2]])
    svR = int(nxt[sa_h, pR[0]]) ^ int(nxt[sb_h, pR[1]]) ^ int(nxt[sc_h, pR[2]])
    if tap_spec.get("shield_side", False):
        # Shield wire (4,1) from target (4,2) feedback at Y+(4,1); also shield target (4,2) from side chaos
        nxt[sb_h, pL[1]] = svL; nxt[sb_h, pR[1]] = svR
    else:
        nxt[sa_h, pL[0]] = svL; nxt[sa_h, pR[0]] = svR
        nxt[sb_h, pL[1]] = svL; nxt[sb_h, pR[1]] = svR
        nxt[sc_h, pL[2]] = svL; nxt[sc_h, pR[2]] = svR

    # Primary tap native junction Y_tap = Y-(4,1) = ((4,1,2), (4,2,0), (3,2,4))
    (hW, sW), (hT, sT), (hC, sC) = Y_tap
    d = tap_spec["offset"]
    wL, wR = (sW * W - 1 - d) % N, (sW * W + d) % N
    tL, tR = (sT * W - 1 - d) % N, (sT * W + d) % N
    cL, cR = (sC * W - 1 - d) % N, (sC * W + d) % N
    vwL, vwR = int(nxt[hW, wL]), int(nxt[hW, wR])
    vtL, vtR = int(nxt[hT, tL]), int(nxt[hT, tR])
    vcL, vcR = int(nxt[hC, cL]), int(nxt[hC, cR])

    if tap_spec["op"] == "xor":
        oL, oR = vwL ^ vtL ^ vcL, vwR ^ vtR ^ vcR
    elif tap_spec["op"] == "maj":
        oL, oR = (1 if (vwL + vtL + vcL) >= 2 else 0), (1 if (vwR + vtR + vcR) >= 2 else 0)
    else:
        raise ValueError(tap_spec["op"])

    if tap_spec["kind"] == "native_symmetric":
        nxt[hW, wL] = oL; nxt[hW, wR] = oR
        nxt[hT, tL] = oL; nxt[hT, tR] = oR
        nxt[hC, cL] = oL; nxt[hC, cR] = oR
    elif tap_spec["kind"] == "modified_directional":
        nxt[hT, tL] = oL; nxt[hT, tR] = oR
    else:
        raise ValueError(tap_spec["kind"])
    return nxt

def main():
    t0 = time.time()
    L = 8; W = 48; N = 6 * W
    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    bus_hexes = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    Y_tap  = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    Y_side = ((hid(4, 1), 1), (hid(5, 1), 3), (hid(4, 2), 5))
    assert Y_tap in y_minus and Y_side in y_plus
    y_bg = [tr for tr in y_all if tr != Y_tap and tr != Y_side]
    assert_exact_partition([y_bg, [Y_tap], [Y_side]], H, 128)

    dist = distances_from_set(H, adj, bus_hexes)
    d3_hexes = [h for h in range(H) if dist[h] >= 3]
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = make_alt_mask(W)
    mask_wire = np.tile(alt_m, (H, 1))
    for h in bus_hexes: mask_wire[h, :] = True

    hs_bg, cL_bg, cR_bg = make_y_arrays(y_bg, W, 0)
    phase_bank = {"S": get_breather_phases("S", W=W), "A_L": get_breather_phases("A_L", W=W)}

    rng = np.random.default_rng(20261226)
    n_seeds = 16
    seed_rows = [rng.integers(0, 2, size=N, dtype=np.uint8) for _ in range(n_seeds)]

    taps = [
        ("Tap1a_SYM_XOR_d0",       {"kind": "native_symmetric",     "op": "xor", "offset": 0, "shield_side": False, "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap1b_SYM_XOR_d8",       {"kind": "native_symmetric",     "op": "xor", "offset": 8, "shield_side": False, "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap2a_DIR_XOR_d8_1junc", {"kind": "modified_directional", "op": "xor", "offset": 8, "shield_side": False, "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap2b_DIR_XOR_d8_2junc", {"kind": "modified_directional", "op": "xor", "offset": 8, "shield_side": True,  "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap2c_DIR_XOR_d0_2junc", {"kind": "modified_directional", "op": "xor", "offset": 0, "shield_side": True,  "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap3_BUFFER_1HEX_SYM",   {"kind": "native_symmetric",     "op": "xor", "offset": 0, "shield_side": False, "target_hex": hid(4, 3), "target_label": "(4,3) via buf (4,2)"}),
        ("Tap4a_DIR_MAJ_d0_2junc", {"kind": "modified_directional", "op": "maj", "offset": 0, "shield_side": True,  "target_hex": hid(4, 2), "target_label": "(4,2)"}),
        ("Tap4b_DIR_MAJ_d8_2junc", {"kind": "modified_directional", "op": "maj", "offset": 8, "shield_side": True,  "target_hex": hid(4, 2), "target_label": "(4,2)"}),
    ]

    T_sim = 520; T_tail = 64
    out_data = {
        "params": {"L": L, "W": W, "n_y_junctions": 128, "n_seeds": n_seeds, "T_sim": T_sim,
                   "seed_hex_only": "(1,1)", "bus_hexes": ["(1,1)","(2,1)","(3,1)","(4,1)"], "n_d3_hexes": len(d3_hexes)},
        "taps": {}
    }
    csv_rows = []

    print(f"=== PHASE 7 EXP 2: ALL-IN-LATTICE CHAOS-WIRE TAPS (8x8 Torus, W=48, 128 Junctions, T={T_sim}) ===")
    for tname, tspec in taps:
        h_tgt = tspec["target_hex"]
        t_rec = {"kind": tspec["kind"], "op": tspec["op"], "offset": tspec["offset"], "shield_side": tspec["shield_side"], "target": tspec["target_label"], "tests": {}}
        for mode_name, target_sp, wire_on in [("AL_ON", "A_L", True), ("S_ON", "S", True), ("S_OFF_CTRL", "S", False)]:
            tot_cls = {}; by_phi = {}
            s0_lks, s5_lks, arr_ts = [], [], []
            d3_min = 1.0
            for phi in range(4):
                cls_p = {}
                for si in range(n_seeds):
                    grid = np.tile(crystal, (H, 1))
                    if wire_on:
                        grid[bus_hexes[0]] = seed_rows[si].copy()
                    grid[h_tgt] = phase_bank[target_sp][phi].copy()
                    tail = np.zeros((T_tail, H, N), dtype=np.uint8)
                    t_arr = None
                    for t in range(T_sim):
                        if wire_on and t_arr is None and np.any(grid[bus_hexes[3]] != crystal):
                            t_arr = t
                        if t >= T_sim - T_tail:
                            tail[t - (T_sim - T_tail)] = grid
                        grid = step_torus_tap(grid, mask_wire, hs_bg, cL_bg, cR_bg, Y_tap, Y_side, W, tspec)
                    if t_arr is not None: arr_ts.append(t_arr)
                    st, _, lk_s5, lk_s0 = classify_hex_seam(tail[:, h_tgt, :], 0, W)
                    s0_lks.append(lk_s0); s5_lks.append(lk_s5)
                    cls_p[st] = cls_p.get(st, 0) + 1
                    tot_cls[st] = tot_cls.get(st, 0) + 1
                    td3 = tail[:, d3_hexes, :]
                    lk3 = np.zeros((len(d3_hexes), N), dtype=bool)
                    for p in range(1, 17): lk3 |= np.all(td3[p:] == td3[:-p], axis=0)
                    d3_min = min(d3_min, float(lk3.mean()))
                by_phi[str(phi)] = cls_p
                csv_rows.append([tname, tspec["kind"], mode_name, target_sp, wire_on, phi, n_seeds, json.dumps(cls_p),
                                 round(float(np.mean(s0_lks[-n_seeds:])), 5), round(float(np.mean(s5_lks[-n_seeds:])), 5), round(d3_min, 5)])
            t_rec["tests"][mode_name] = {
                "total_classes_of_64": tot_cls,
                "by_phase": by_phi,
                "mean_hop3_arrive_t": round(float(np.mean(arr_ts)), 2) if arr_ts else None,
                "seam0_sector0_lock_mean": round(float(np.mean(s0_lks)), 5),
                "flank_sector5_lock_mean": round(float(np.mean(s5_lks)), 5),
                "d3_cladding_lock_min": round(d3_min, 5),
            }
            print(f"  {tname:22s} | {mode_name:10s} | arr={t_rec['tests'][mode_name]['mean_hop3_arrive_t']} | cls={tot_cls} | s0={t_rec['tests'][mode_name]['seam0_sector0_lock_mean']:.4f} s5={t_rec['tests'][mode_name]['flank_sector5_lock_mean']:.4f} | d3={d3_min:.5f}")
        out_data["taps"][tname] = t_rec

    out_json = OUT_DIR / "exp2_in_lattice_wire_tap.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp2_tap_phase_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tap_name", "kind", "mode", "target_sp", "wire_on", "phi", "n_seeds", "exact_classes", "seam0_lock_mean", "flank_s5_lock_mean", "d3_min_lock"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
