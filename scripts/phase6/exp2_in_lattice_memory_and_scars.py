#!/usr/bin/env python3
"""Phase 6 — Exp 2 (Round 2 Revised): In-Lattice MAJ Clone SET + Crystal-Scar Phase Law & Finite-Size Check.
Fixes applied from Round 1 Audit:
  - B4: Adds finite-size verification across W in {24, 32, 48} (confirming breakdown at W=24,
        holding at W=32, 48) and T_after=2000 permanence check proving 0.13%--0.52% residuals
        are permanent 1--3 cell Y-junction-pinned crystal defects (not transient).
  - B6: Portable relative paths via Path(__file__).resolve().parent.parent.
  - M3: Explicitly records passing_pairs_detail in Part 2a (showing hA|hB = CHAOS_p1|CHAOS_p1).
"""
import csv, json, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def build_torus_6x6():
    L = 6; H = L * L
    def hid(q, r): return (q % L) * L + (r % L)
    y_minus, y_plus = [], []
    for q in range(L):
        for r in range(L):
            y_minus.append(((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4)))
            y_plus.append(((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5)))
    return L, H, hid, y_minus, y_plus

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
    if lk >= 0.9999:
        return "FROZEN", 2, lk
    s_idx = seam_k * W
    idxs8 = [(s_idx - 4 + k) % N for k in range(8)]
    win = tail_h[:, idxs8]
    sL = ((seam_k - 1) % 6) * W; sR = seam_k * W
    if 0.5 * (locked[sL:sL+W].mean() + locked[sR:sR+W].mean()) >= 0.9999:
        return "FROZEN", 2, lk
    best_p = None
    for p in range(1, 17):
        if np.all(win[p:, 2:6] == win[:-p, 2:6]):
            best_p = p; break
    if best_p == 4:
        cyc = {"".join(str(x) for x in win[t, :4]) + "|" + "".join(str(x) for x in win[t, 4:]) for t in range(4)}
        if "1000|0001" in cyc or "1100|0011" in cyc: return "S", 4, lk
        if "0000|0010" in cyc or "1100|1100" in cyc: return "A_L", 4, lk
        if "0100|0000" in cyc or "0011|0011" in cyc: return "A_R", 4, lk
    return f"CHAOS_p{best_p}", best_p, lk

def get_S_phases(W=32):
    mask30 = make_alt_mask(W); N = 6 * W
    cur = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    for k, ch in enumerate("000010010111"): cur[(-6 + k) % N] = int(ch)
    for _ in range(320): cur = step_1d_alt(cur, mask30)
    phases = [cur.copy()]
    for _ in range(3): phases.append(step_1d_alt(phases[-1], mask30))
    return phases

def rot(row, seam_k, W):
    return np.roll(row, seam_k * W)

def make_y_arrays(y_list, W, offset):
    N = 6 * W; M = len(y_list)
    hs = np.zeros((M, 3), dtype=np.int32)
    cL = np.zeros((M, 3), dtype=np.int32)
    cR = np.zeros((M, 3), dtype=np.int32)
    for j, trip in enumerate(y_list):
        for k, (h, s) in enumerate(trip):
            hs[j, k] = h; cL[j, k] = (s * W - 1 - offset) % N; cR[j, k] = (s * W + offset) % N
    return hs, cL, cR

def apply_y_arrays(nxt, hs, cL, cR, mode):
    vL = nxt[hs, cL]; vR = nxt[hs, cR]
    if mode == "xor":
        nxt[hs, cL] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
        nxt[hs, cR] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]
    else:
        nxt[hs, cL] = ((vL[:, 0] + vL[:, 1] + vL[:, 2]) >= 2).astype(np.uint8)[:, None]
        nxt[hs, cR] = ((vR[:, 0] + vR[:, 1] + vR[:, 2]) >= 2).astype(np.uint8)[:, None]

def apply_triplet(nxt, trip, W, offset, mode):
    N = 6 * W
    hs = [h for h, _ in trip]
    cL = [(s * W - 1 - offset) % N for _, s in trip]
    cR = [(s * W + offset) % N for _, s in trip]
    vL = [int(nxt[hs[k], cL[k]]) for k in range(3)]
    vR = [int(nxt[hs[k], cR[k]]) for k in range(3)]
    if mode == "xor":
        oL = vL[0] ^ vL[1] ^ vL[2]; oR = vR[0] ^ vR[1] ^ vR[2]
    else:
        oL = 1 if sum(vL) >= 2 else 0; oR = 1 if sum(vR) >= 2 else 0
    for k in range(3):
        nxt[hs[k], cL[k]] = oL; nxt[hs[k], cR[k]] = oR

def step_1d_all(cur, mask30):
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    return np.where(mask30, L ^ (cur | R), R ^ (cur | L))

def scar_fraction(row, t, W):
    N = 6 * W
    ref_even = np.array([(i + t) % 2 for i in range(N)], dtype=np.uint8)
    d_even = float(np.mean(row != ref_even))
    return round(d_even, 5), round(min(d_even, 1.0 - d_even), 5)

def run_scar_sweep(W, protos=("1bit_dx0", "1bit_dx_m1", "xor_collision_S_p0"), T_after=500):
    N = 6 * W
    L, H, hid, y_minus, y_plus = build_torus_6x6()
    mask30 = np.tile(make_alt_mask(W), (H, 1))
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    S_ph = get_S_phases(W)
    hA, sA = hid(2, 2), 0; hB, sB = hid(2, 1), 2; hC, sC = hid(1, 2), 4
    hs_all8, cL_all8, cR_all8 = make_y_arrays(y_minus + y_plus, W, 8)

    res = {}
    csv_rows = []
    for proto in protos:
        rec_p = []; scar_free_cnt = 0; set2_xor_pass = 0; set2_abs_pass = 0
        dt_sum = {ep: {"scar_free": 0, "dw_hA": [], "dw_torus": [], "set2_xor": 0, "set2_abs": 0} for ep in range(4)}
        for phi0 in range(4):
            for dt in range(4):
                t_reset = 600 + dt; t_chk = t_reset + T_after
                grid = np.tile(crystal, (H, 1))
                grid[hA] = rot(S_ph[phi0], sA, W)
                for t in range(t_chk):
                    if t == t_reset:
                        if proto == "1bit_dx0":       grid[hA, (sA * W) % N] ^= 1
                        elif proto == "1bit_dx_m1":   grid[hA, (sA * W - 1) % N] ^= 1
                        elif proto == "xor_collision_S_p0":
                            for k, ch in enumerate("000010010111"):
                                grid[hB, (sB * W - 6 + k) % N] = int(ch)
                    grid = step_1d_all(grid, mask30)
                    apply_y_arrays(grid, hs_all8, cL_all8, cR_all8, "xor")

                tail = np.zeros((64, H, N), dtype=np.uint8); g_tmp = grid.copy()
                for k in range(64):
                    tail[k] = g_tmp; g_tmp = step_1d_all(g_tmp, mask30)
                    apply_y_arrays(g_tmp, hs_all8, cL_all8, cR_all8, "xor")
                stA, _, _ = classify_hex_seam(tail[:, hA, :], sA, W)
                stB, _, _ = classify_hex_seam(tail[:, hB, :], sB, W)
                stC, _, _ = classify_hex_seam(tail[:, hC, :], sC, W)

                sA_ref, sA_dw = scar_fraction(grid[hA], t_chk, W)
                _, sB_dw = scar_fraction(grid[hB], t_chk, W)
                _, sC_dw = scar_fraction(grid[hC], t_chk, W)
                torus_dw = float(np.mean([scar_fraction(grid[h], t_chk, W)[1] for h in range(H)]))

                g_xor = grid.copy()
                for dx in (-6, -3, -1, 0): g_xor[hA, (sA * W + dx) % N] ^= 1
                t_xor = np.zeros((64, H, N), dtype=np.uint8)
                for k in range(400):
                    if k >= 336: t_xor[k - 336] = g_xor
                    g_xor = step_1d_all(g_xor, mask30)
                    apply_y_arrays(g_xor, hs_all8, cL_all8, cR_all8, "xor")
                st2_xor, _, _ = classify_hex_seam(t_xor[:, hA, :], sA, W)

                g_abs = grid.copy()
                for k, ch in enumerate("000010010111"): g_abs[hA, (sA * W - 6 + k) % N] = int(ch)
                t_abs = np.zeros((64, H, N), dtype=np.uint8)
                for k in range(400):
                    if k >= 336: t_abs[k - 336] = g_abs
                    g_abs = step_1d_all(g_abs, mask30)
                    apply_y_arrays(g_abs, hs_all8, cL_all8, cR_all8, "xor")
                st2_abs, _, _ = classify_hex_seam(t_abs[:, hA, :], sA, W)

                is_sf = (stA == "FROZEN" and sA_dw == 0.0 and torus_dw == 0.0)
                scar_free_cnt += int(is_sf); set2_xor_pass += int(st2_xor == "S"); set2_abs_pass += int(st2_abs == "S")
                ep = (phi0 + dt) % 4
                dt_sum[ep]["scar_free"] += int(is_sf); dt_sum[ep]["dw_hA"].append(sA_dw)
                dt_sum[ep]["dw_torus"].append(torus_dw); dt_sum[ep]["set2_xor"] += int(st2_xor == "S")
                dt_sum[ep]["set2_abs"] += int(st2_abs == "S")

                rec_p.append({
                    "W": W, "proto": proto, "phi0": phi0, "dt": dt, "eff_reset_phase": ep,
                    "post_reset_hA": stA, "post_reset_hB": stB, "post_reset_hC": stC,
                    "hA_domain_wall": sA_dw, "hB_domain_wall": sB_dw, "hC_domain_wall": sC_dw,
                    "torus_mean_dw": round(torus_dw, 5), "scar_free": is_sf,
                    "set2_xor_4bit": st2_xor, "set2_abs_12bit": st2_abs,
                })
                if W == 32:
                    csv_rows.append([W, proto, phi0, dt, ep, stA, sA_dw, sB_dw, sC_dw, round(torus_dw, 5), is_sf, st2_xor, st2_abs])

        phase_law = {}
        for ep in range(4):
            d = dt_sum[ep]
            phase_law[str(ep)] = {
                "scar_free_of_4": d["scar_free"],
                "mean_hA_dw": round(float(np.mean(d["dw_hA"])), 4),
                "mean_torus_dw": round(float(np.mean(d["dw_torus"])), 5),
                "set2_xor_of_4": d["set2_xor"], "set2_abs_of_4": d["set2_abs"],
            }
        res[proto] = {"scar_free_of_16": scar_free_cnt, "set2_xor_of_16": set2_xor_pass,
                      "set2_abs_of_16": set2_abs_pass, "by_eff_phase": phase_law, "matrix": rec_p}
    return res, csv_rows

def main():
    t0 = time.time()
    W = 32; N = 6 * W
    L, H, hid, y_minus, y_plus = build_torus_6x6()
    mask30 = np.tile(make_alt_mask(W), (H, 1))
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    S_ph = get_S_phases(W)
    hA, sA = hid(2, 2), 0; hB, sB = hid(2, 1), 2; hC, sC = hid(1, 2), 4
    Y1 = ((hB, sB), (hA, sA), (hC, sC))
    y_all = y_minus + y_plus
    y_bg = [tr for tr in y_all if tr != Y1]
    hs_bg, cL_bg, cR_bg = make_y_arrays(y_bg, W, 8)
    hs_all8, cL_all8, cR_all8 = make_y_arrays(y_all, W, 8)

    # === PART 2a: IN-LATTICE MAJ d=0 CLONE + CLOCKED SWITCH + EXTERNAL HELPER QUENCH (M3) ===
    print("=== PART 2a: IN-LATTICE MAJ d=0 CLONE SET (WITH CLOCKED SWITCH & EXTERNAL HELPER QUENCH) ===")
    res_2a = {}
    for T_set in (8, 16, 32, 64, 128):
        cls_C = {}; cls_AB = {}; sync_S = 0; all_S = 0; passing_detail = []
        for pA in range(4):
            for pB in range(4):
                grid = np.tile(crystal, (H, 1))
                grid[hA] = rot(S_ph[pA], sA, W); grid[hB] = rot(S_ph[pB], sB, W)
                T_tot = T_set + 2000
                tail = np.zeros((64, H, N), dtype=np.uint8)
                for t in range(T_tot):
                    if t >= T_tot - 64: tail[t - (T_tot - 64)] = grid
                    if t == T_set:
                        grid[hA, (sA * W) % N] ^= 1
                        grid[hB, (sB * W) % N] ^= 1
                    grid = step_1d_all(grid, mask30)
                    apply_y_arrays(grid, hs_bg, cL_bg, cR_bg, "xor")
                    apply_triplet(grid, Y1, W, 0 if t < T_set else 8, "maj" if t < T_set else "xor")
                stC, _, _ = classify_hex_seam(tail[:, hC, :], sC, W)
                stA, _, _ = classify_hex_seam(tail[:, hA, :], sA, W)
                stB, _, _ = classify_hex_seam(tail[:, hB, :], sB, W)
                cls_C[stC] = cls_C.get(stC, 0) + 1
                cls_AB[f"{stA}|{stB}"] = cls_AB.get(f"{stA}|{stB}", 0) + 1
                if stC == "S":
                    all_S += 1
                    if pA == pB: sync_S += 1
                    passing_detail.append({"pA": pA, "pB": pB, "hA": stA, "hB": stB, "hC": stC})
        res_2a[str(T_set)] = {"all_16_S": all_S, "sync_4_S": sync_S, "hC_classes": cls_C,
                              "hA_hB_classes": cls_AB, "passing_pairs_detail": passing_detail}
        print(f"  T_set={T_set:3d} | hC=S: ALL={all_S:2d}/16 ({all_S/16*100:5.2f}%) SYNC={sync_S}/4 ({sync_S/4*100:5.2f}%) | passing={passing_detail}")

    # === PART 2b: PRIMARY W=32 SCAR SWEEP ===
    print("\n=== PART 2b: CRYSTAL-SCAR PHASE LAW AT W=32 (ALL 16 (phi0, dt) CELLS) ===")
    res_2b_W32, csv_rows = run_scar_sweep(32)
    for proto, d in res_2b_W32.items():
        print(f"  -- W=32 {proto} | SCAR_FREE={d['scar_free_of_16']}/16 | SET2_XOR={d['set2_xor_of_16']}/16 | SET2_ABS={d['set2_abs_of_16']}/16 --")
        for ep in range(4):
            p = d["by_eff_phase"][str(ep)]
            print(f"     eff_phase={ep} | scar_free={p['scar_free_of_4']}/4 | hA_dw={p['mean_hA_dw']*100:5.2f}% | torus_dw={p['mean_torus_dw']*100:5.3f}% | SET2_ABS={p['set2_abs_of_4']}/4")

    # === PART 2b-ii: PERMANENT DEFECT CHECK (T_after=500 vs 2000) & FINITE-SIZE CHECK (W=24, 32, 48) [B4] ===
    print("\n=== PART 2b-ii: DEFECT PERMANENCE (T=500 vs T=2000) & FINITE-SIZE SWEEP (W=24, 32, 48) ===")
    perm_chk = {}
    for proto, phi0, dt in [("1bit_dx0", 2, 2), ("1bit_dx_m1", 2, 3)]:
        grid = np.tile(crystal, (H, 1))
        grid[hA] = rot(S_ph[phi0], sA, W)
        t_reset = 600 + dt
        snap = {}
        for t in range(t_reset + 2001):
            if t == t_reset:
                grid[hA, (sA * W + (0 if proto == "1bit_dx0" else -1)) % N] ^= 1
            if t in (t_reset + 500, t_reset + 2000):
                _, dwA = scar_fraction(grid[hA], t, W)
                n_def = int(round(dwA * N))
                snap[f"T_after_{t - t_reset}"] = {"hA_dw": dwA, "hA_defect_cells": n_def}
            grid = step_1d_all(grid, mask30)
            apply_y_arrays(grid, hs_all8, cL_all8, cR_all8, "xor")
        perm_chk[f"{proto}_phi0_{phi0}_dt_{dt}"] = snap
        print(f"  Permanence {proto} (phi0={phi0}, dt={dt}): {snap}")

    fsize = {}
    for W_test in (24, 48):
        rW, _ = run_scar_sweep(W_test, protos=("1bit_dx0", "1bit_dx_m1"), T_after=500)
        fsize[f"W{W_test}"] = {
            p: {"scar_free_of_16": rW[p]["scar_free_of_16"], "set2_abs_of_16": rW[p]["set2_abs_of_16"],
                "by_eff_phase": rW[p]["by_eff_phase"]}
            for p in ("1bit_dx0", "1bit_dx_m1")
        }
        print(f"  W={W_test:2d} | dx=0: SET2={rW['1bit_dx0']['set2_abs_of_16']}/16 (sf={rW['1bit_dx0']['scar_free_of_16']}/16) | dx=-1: SET2={rW['1bit_dx_m1']['set2_abs_of_16']}/16 (sf={rW['1bit_dx_m1']['scar_free_of_16']}/16)")

    out_json = OUT_DIR / "exp2_in_lattice_memory_and_scars.json"
    with open(out_json, "w") as f:
        json.dump({"params": {"L": 6, "W_primary": 32},
                   "part_2a_in_lattice_SET": res_2a,
                   "part_2b_scar_phase_law_W32": res_2b_W32,
                   "part_2b_defect_permanence_W32": perm_chk,
                   "part_2b_finite_size": fsize}, f, indent=2)
    out_csv = OUT_DIR / "exp2_scar_phase_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["W", "proto", "phi0", "dt", "eff_phase", "post_hA", "hA_dw", "hB_dw", "hC_dw", "torus_dw", "scar_free", "set2_xor_4bit", "set2_abs_12bit"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
