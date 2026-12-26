#!/usr/bin/env python3
"""Phase 6 — Exp 3 (Round 2 Revised): Clean Signal Buses on 8x8 Torus (W=48).
Fixes applied from Round 1 Audit:
  - B1: Bus C initializes random noise ONLY on hop 0 (1,1) (hops 1..3 start as pure crystal),
        evolves the 127-junction torus autonomously for T_prop=300 steps (no artificial clamping
        of h_target during propagation; chaos genuinely propagates 3 hops to (4,1) seam 2 at
        t ~ 192-195), and explicitly labels Bus C as an external-observer 7-step OR readout +
        external 1-bit write on a 127-junction torus (Y_tap permanently disabled).
  - B3: Bus B seeds S on seam 4 of (1,1) (asserting native Y-(2,0) connection to (2,1) seam 0)
        and classifies seam 4 on hop 0, seam 0 on hops 1..3.
  - B6: Portable relative paths via Path(__file__).resolve().parent.parent.
  - M2: Logs exact sector-0 vs sector-5 lock on h_target in C3 to document the 1-cell sector-5
        artifact behind CHAOS_p1.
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

def classify_hex_seam(tail_h, seam_k, W):
    N = 6 * W
    locked = np.zeros(N, dtype=bool)
    for p in range(1, 17):
        locked |= np.all(tail_h[p:] == tail_h[:-p], axis=0)
    lk = float(locked.mean())
    sL = ((seam_k - 1) % 6) * W; sR = seam_k * W
    lk_L = float(locked[sL:sL+W].mean())
    lk_R = float(locked[sR:sR+W].mean())
    if lk >= 0.9999 or 0.5 * (lk_L + lk_R) >= 0.9999:
        return "FROZEN", 2, lk, lk_L, lk_R
    s_idx = seam_k * W
    idxs8 = [(s_idx - 4 + k) % N for k in range(8)]
    win = tail_h[:, idxs8]
    best_p = None
    for p in range(1, 17):
        if np.all(win[p:, 2:6] == win[:-p, 2:6]):
            best_p = p; break
    if best_p == 4:
        cyc = {"".join(str(x) for x in win[t, :4]) + "|" + "".join(str(x) for x in win[t, 4:]) for t in range(4)}
        if "1000|0001" in cyc or "1100|0011" in cyc: return "S", 4, lk, lk_L, lk_R
        if "0000|0010" in cyc or "1100|1100" in cyc: return "A_L", 4, lk, lk_L, lk_R
        if "0100|0000" in cyc or "0011|0011" in cyc: return "A_R", 4, lk, lk_L, lk_R
    return f"CHAOS_p{best_p}", best_p, lk, lk_L, lk_R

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

def make_y_arrays(y_list, W, offset):
    N = 6 * W; M = len(y_list)
    hs = np.zeros((M, 3), dtype=np.int32)
    cL = np.zeros((M, 3), dtype=np.int32)
    cR = np.zeros((M, 3), dtype=np.int32)
    for j, trip in enumerate(y_list):
        for k, (h, s) in enumerate(trip):
            hs[j, k] = h; cL[j, k] = (s * W - 1 - offset) % N; cR[j, k] = (s * W + offset) % N
    return hs, cL, cR

def step_torus(cur, mask30, hs, cL, cR, mode="xor"):
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    nxt = np.where(mask30, L ^ (cur | R), R ^ (cur | L))
    vL = nxt[hs, cL]; vR = nxt[hs, cR]
    if mode == "xor":
        nxt[hs, cL] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
        nxt[hs, cR] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]
    else:
        nxt[hs, cL] = ((vL[:, 0] + vL[:, 1] + vL[:, 2]) >= 2).astype(np.uint8)[:, None]
        nxt[hs, cR] = ((vR[:, 0] + vR[:, 1] + vR[:, 2]) >= 2).astype(np.uint8)[:, None]
    return nxt

def main():
    t0 = time.time()
    L = 8; W = 48; N = 6 * W
    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    assert len(y_all) == 128

    bus_hexes = [hid(1, 1), hid(2, 1), hid(3, 1), hid(4, 1)]
    h_target, s_target = hid(4, 2), 0
    dist = distances_from_set(H, adj, bus_hexes)
    d3_hexes = [h for h in range(H) if dist[h] >= 3]
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    alt_m = make_alt_mask(W)
    mask_all_alt = np.tile(alt_m, (H, 1))
    mask_wire = mask_all_alt.copy()
    for h in bus_hexes: mask_wire[h, :] = True

    hs_all0, cL_all0, cR_all0 = make_y_arrays(y_all, W, 0)
    hs_all8, cL_all8, cR_all8 = make_y_arrays(y_all, W, 8)

    out_data = {"params": {"L": L, "W": W, "n_y_junctions_full": 128, "n_y_junctions_busC_control": 127,
                           "T_prop_busC": 300, "bus_hexes": ["(1,1)","(2,1)","(3,1)","(4,1)"], "target_hex": "(4,2)"}}
    csv_rows = []

    # =========================================================================
    # BUS A: PERIODIC / PINHOLE PULSE IN FROZEN (30/86)^3 CRYSTAL (ALL 128 JUNCTIONS)
    # =========================================================================
    print("=== BUS A: PERIODIC / PINHOLE PULSE IN FROZEN (30/86)^3 CRYSTAL (ALL 128 JUNCTIONS ACTIVE) ===")
    busA = {}
    for pname in ("single_1bit_impulse", "period4_pulse_train_64"):
        g_base = np.tile(crystal, (H, 1))
        g_pert = np.tile(crystal, (H, 1))
        max_ham_by_hop = [0.0, 0.0, 0.0, 0.0]
        final_ham_by_hop = [0.0, 0.0, 0.0, 0.0]
        for t in range(300):
            if pname == "single_1bit_impulse" and t == 0:
                g_pert[bus_hexes[0], W // 2] ^= 1
            elif pname == "period4_pulse_train_64" and t < 64 and t % 4 == 0:
                g_pert[bus_hexes[0], W // 2] ^= 1
            for hi, h in enumerate(bus_hexes):
                hm = float(np.mean(g_pert[h] != g_base[h]))
                if hm > max_ham_by_hop[hi]: max_ham_by_hop[hi] = hm
                if t == 299: final_ham_by_hop[hi] = hm
            g_base = step_torus(g_base, mask_all_alt, hs_all0, cL_all0, cR_all0, "xor")
            g_pert = step_torus(g_pert, mask_all_alt, hs_all0, cL_all0, cR_all0, "xor")
        busA[pname] = {"max_ham_by_hop": [round(x, 5) for x in max_ham_by_hop],
                       "final_ham_by_hop": [round(x, 5) for x in final_ham_by_hop]}
        print(f"  {pname:24s} | max_ham_hops={busA[pname]['max_ham_by_hop']} | final_ham={busA[pname]['final_ham_by_hop']}")
    out_data["bus_A_crystal_pinhole"] = busA

    # =========================================================================
    # BUS B: BREATHER-RELAY CHAIN (B3 FIXED: S SEEDED ON SEAM 4 OF (1,1) -> (2,1) SEAM 0!)
    # =========================================================================
    print("\n=== BUS B: BREATHER-RELAY CHAIN (B3 FIXED: (1,1) SEAM 4 -> (2,1) SEAM 0, ALL 128 JUNCTIONS) ===")
    Y_hop01 = ((hid(2, 0), 2), (hid(2, 1), 0), (hid(1, 1), 4))
    assert Y_hop01 in y_minus, "Native Y-(2,0) must connect (1,1) seam 4 to (2,1) seam 0!"
    phase_bank = {"S": get_breather_phases("S", W=W), "A_L": get_breather_phases("A_L", W=W)}
    busB = {}
    for mode, off in [("xor", 8), ("maj", 0)]:
        hs_m, cL_m, cR_m = (hs_all8, cL_all8, cR_all8) if off == 8 else (hs_all0, cL_all0, cR_all0)
        hop_S_counts = [0, 0, 0, 0]
        hop_classes = [{} for _ in range(4)]
        for phi in range(4):
            grid = np.tile(crystal, (H, 1))
            grid[bus_hexes[0]] = np.roll(phase_bank["S"][phi], 4 * W)  # seam 4 of (1,1)!
            tail = np.zeros((64, H, N), dtype=np.uint8)
            for t in range(400):
                if t >= 336: tail[t - 336] = grid
                grid = step_torus(grid, mask_all_alt, hs_m, cL_m, cR_m, mode)
            for hi, h in enumerate(bus_hexes):
                seam_chk = 4 if hi == 0 else 0
                st, _, _, _, _ = classify_hex_seam(tail[:, h, :], seam_chk, W)
                hop_classes[hi][st] = hop_classes[hi].get(st, 0) + 1
                if st == "S": hop_S_counts[hi] += 1
        busB[f"{mode}_d{off}"] = {"seed_seam_hop0": 4, "hop_S_counts_of_4": hop_S_counts, "hop_classes": hop_classes}
        print(f"  {mode}_d{off:2d} | S_by_hop={hop_S_counts} | classes={hop_classes}")
    out_data["bus_B_breather_relay"] = busB

    # =========================================================================
    # BUS C: EXTERNAL-OBSERVER 7-STEP OR READOUT + EXTERNAL 1-BIT WRITE (127 JUNCTIONS, Y_tap DISABLED)
    # B1 FIXED: Random noise initialized ONLY on hop 0 (1,1); hops 1..3 start as pure crystal!
    # Autonomous 127-junction propagation for T_prop=300 steps (no h_target clamping during propagation!).
    # =========================================================================
    print("\n=== BUS C: EXTERNAL-OBSERVER 7-STEP OR READOUT + EXTERNAL 1-BIT WRITE (127 JUNCTIONS; 3-HOP PROPAGATION FROM (1,1)) ===")
    Y_tap = ((hid(4, 1), 2), (hid(4, 2), 0), (hid(3, 2), 4))
    assert Y_tap in y_minus
    y_no_tap = [tr for tr in y_all if tr != Y_tap]
    assert len(y_no_tap) == 127
    hs_nt, cL_nt, cR_nt = make_y_arrays(y_no_tap, W, 0)

    rng = np.random.default_rng(20261226)
    n_seeds = 16
    T_prop = 300
    busC = {}

    for cname, target_sp, rectifier_steps, wire_active in [
        ("C1_ext_unfiltered_1step_AL",     "A_L", 1, True),
        ("C2_ext_rectified_7stepOR_AL",    "A_L", 7, True),
        ("C3_ext_rectified_7stepOR_S_ON",  "S",   7, True),
        ("C4_ext_rectified_7stepOR_S_OFF", "S",   7, False),
    ]:
        by_phase = {}
        d3_min_all = 1.0
        tot_classes = {}
        arrive_times = []
        s0_lks_fired, s5_lks_fired = [], []
        for phi in range(4):
            cls_p = {}; fired_cnt = 0
            for s_i in range(n_seeds):
                grid = np.tile(crystal, (H, 1))
                if wire_active:
                    # B1 FIXED: Seed random chaos ONLY on hop 0 (1,1); hops (2,1),(3,1),(4,1) start as pure crystal!
                    grid[bus_hexes[0]] = rng.integers(0, 2, size=N, dtype=np.uint8)
                recent_bits = []
                hist_corner = []
                t_arr = None
                for t in range(T_prop):
                    grid = step_torus(grid, mask_wire, hs_nt, cL_nt, cR_nt, "xor")
                    b_now = int(grid[hid(4, 1), 2 * W])
                    hist_corner.append(b_now)
                    if t >= 2:
                        act_b = b_now ^ hist_corner[-3]
                        if t_arr is None and act_b == 1:
                            t_arr = t
                        if t >= T_prop - rectifier_steps:
                            recent_bits.append(act_b)
                if t_arr is not None: arrive_times.append(t_arr)
                # External-observer protocol: inject target breather at t=T_prop and apply external 1-bit write!
                grid[h_target] = phase_bank[target_sp][phi].copy()
                tap_val = 1 if any(recent_bits) else 0
                fired_cnt += tap_val
                if tap_val == 1:
                    grid[h_target, 0] ^= 1

                tail = np.zeros((64, H, N), dtype=np.uint8)
                for t in range(360):
                    if t >= 296: tail[t - 296] = grid
                    grid = step_torus(grid, mask_wire, hs_nt, cL_nt, cR_nt, "xor")
                st_t, _, _, lk_s5, lk_s0 = classify_hex_seam(tail[:, h_target, :], s_target, W)
                if tap_val == 1:
                    s0_lks_fired.append(lk_s0); s5_lks_fired.append(lk_s5)
                cls_p[st_t] = cls_p.get(st_t, 0) + 1
                tot_classes[st_t] = tot_classes.get(st_t, 0) + 1
                locked_d3 = np.zeros((len(d3_hexes), N), dtype=bool)
                td3 = tail[:, d3_hexes, :]
                for p in range(1, 17): locked_d3 |= np.all(td3[p:] == td3[:-p], axis=0)
                d3_min_all = min(d3_min_all, float(locked_d3.mean()))

            by_phase[str(phi)] = {"n_seeds": n_seeds, "tap_fired": fired_cnt, "classes": cls_p}
            csv_rows.append([cname, target_sp, rectifier_steps, wire_active, phi, n_seeds, fired_cnt, json.dumps(cls_p), round(d3_min_all, 5)])
        rec_c = {
            "protocol": "external_observer_readout_and_external_1bit_write_on_127_junctions_Y_tap_disabled",
            "seed_hex_only": "(1,1)", "target": target_sp, "rectifier_steps": rectifier_steps,
            "wire_active": wire_active,
            "mean_3hop_arrive_t": round(float(np.mean(arrive_times)), 2) if arrive_times else None,
            "min_3hop_arrive_t": int(min(arrive_times)) if arrive_times else None,
            "max_3hop_arrive_t": int(max(arrive_times)) if arrive_times else None,
            "total_classes_of_64": tot_classes, "d3_cladding_lock_min": round(d3_min_all, 5),
            "fired_target_sector0_lock_mean": round(float(np.mean(s0_lks_fired)), 5) if s0_lks_fired else None,
            "fired_target_sector5_lock_mean": round(float(np.mean(s5_lks_fired)), 5) if s5_lks_fired else None,
            "by_phase": by_phase,
        }
        busC[cname] = rec_c
        print(f"  {cname:30s} | arr_3hop={rec_c['mean_3hop_arrive_t']} [{rec_c['min_3hop_arrive_t']}..{rec_c['max_3hop_arrive_t']}] | ALL_64={tot_classes} | s0_lk={rec_c['fired_target_sector0_lock_mean']} s5_lk={rec_c['fired_target_sector5_lock_mean']} | d3_min={d3_min_all:.5f}")
        for phi in range(4):
            bp = by_phase[str(phi)]
            print(f"     phi={phi} | fired={bp['tap_fired']:2d}/{n_seeds} | classes={bp['classes']}")
    out_data["bus_C_external_rectified_chaos_wire"] = busC

    out_json = OUT_DIR / "exp3_clean_signal_buses.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp3_bus_phase_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bus_name", "target_sp", "rect_steps", "wire_active", "phi", "n_seeds", "tap_fired", "exact_classes", "d3_min_lk"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
