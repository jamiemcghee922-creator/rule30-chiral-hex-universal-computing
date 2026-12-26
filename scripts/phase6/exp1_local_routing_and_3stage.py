#!/usr/bin/env python3
"""Phase 6 — Exp 1 (Round 2 Revised): Real Local 2D Routing & 3-Stage Cascading (NAND -> NAND & SR Latch).
Fixes applied from Round 1 Audit:
  - B2: Uses ONLY true native torus Y-junctions (asserting exact partition of all 72 junctions,
        zero double-coupling, Y3 kept active at t >= T3, native Y4 = Y-(5,1) excluded from hs_bg).
  - B5: Sweeps ALL 4x4=16 (phi_Q, phi_Qb) pairs on SR Latch CONFLICT_11; explicitly labels
        HOLD_Q1/HOLD_Q0 as static-hold-only tests.
  - B6: Portable relative paths via Path(__file__).resolve().parent.parent.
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

def copy_spoke_intra_hex(nxt, h, s_src, s_dst, W, half_width=10):
    N = 6 * W
    for dx in range(-half_width, half_width):
        nxt[h, (s_dst * W + dx) % N] = nxt[h, (s_src * W + dx) % N]

def step_1d_all(cur, mask30):
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    return np.where(mask30, L ^ (cur | R), R ^ (cur | L))

def main():
    t0 = time.time()
    W = 32; N = 6 * W
    L, H, hid, y_minus, y_plus = build_torus_6x6()
    y_all = y_minus + y_plus
    mask30_alt = np.tile(make_alt_mask(W), (H, 1))
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    S_ph = get_S_phases(W)

    # True native 4-junction local chain on the 6x6 torus (B2 verified!):
    # Y1 = Y-(2,1): ((2,1,2), (2,2,0), (1,2,4))
    # Y2 = Y-(1,1): ((1,1,2), (1,2,0), (0,2,4))
    # Y3 = Y-(0,1): ((0,1,2), (0,2,0), (5,2,4))
    # Y4 = Y-(5,1): ((5,1,2), (5,2,0), (4,2,4))
    hA, sA = hid(2, 2), 0
    hB, sB = hid(2, 1), 2
    hC, sC_in, sC_out = hid(1, 2), 4, 0
    hD, sD_in, sD_out = hid(0, 2), 4, 0
    hE, sE_in, sE_out = hid(5, 2), 4, 0
    hF, sF = hid(1, 1), 2
    hG, sG = hid(0, 1), 2
    hH, sH = hid(5, 1), 2
    hI, sI = hid(4, 2), 4

    Y1 = ((hB, sB), (hA, sA), (hC, sC_in))
    Y2 = ((hF, sF), (hC, sC_out), (hD, sD_in))
    Y3 = ((hG, sG), (hD, sD_out), (hE, sE_in))
    Y4 = ((hH, sH), (hE, sE_out), (hI, sI))
    active_4 = [Y1, Y2, Y3, Y4]
    for Yk in active_4:
        assert Yk in y_minus, f"Non-native junction {Yk}!"

    # Partition ALL 72 junctions with ZERO double-coupling (asserted!)
    y_bg_all = [tr for tr in y_all if tr not in active_4]
    assert len(y_bg_all) + len(active_4) == 72
    all_seams = [pair for tr in (y_bg_all + active_4) for pair in tr]
    assert len(all_seams) == 6 * H and len(set(all_seams)) == 6 * H, "Double-coupled or missing seam!"
    print("Verified exact 72-junction native partition (0 double-coupled seams): Y1 -> Y2 -> Y3 -> Y4")

    hs_bg, cL_bg, cR_bg = make_y_arrays(y_bg_all, W, 8)
    hs_all8, cL_all8, cR_all8 = make_y_arrays(y_all, W, 8)

    csv_rows = []
    out_data = {"params": {"L": 6, "W": W, "n_y_junctions_total": 72}, "part_1a_nand_audit": {},
                "part_1b_local_routing": {}, "part_1c_3stage_and_sr": {}}

    # =========================================================================
    # PART 1a: FULL ALL-PHASE AUDIT OF 2-STAGE NAND (ALL 4x4x4=64 PHASES ON (1,1))
    # =========================================================================
    print("\n=== PART 1a: FULL ALL-PHASE AUDIT OF 2-STAGE NAND (ALL 64 PHASES ON (1,1)) ===")
    for cfg_name in ("ISOLATED_CONTROL_sim", "ISOLATED_CONTROL_clk", "FULLY_COUPLED_LOCAL_BRIDGE_sim", "FULLY_COUPLED_LOCAL_BRIDGE_clk"):
        is_iso = cfg_name.startswith("ISOLATED")
        is_clk = cfg_name.endswith("_clk")
        rec = {}
        print(f"  -- {cfg_name} --")
        for (a, b) in [(0, 0), (0, 1), (1, 0), (1, 1)]:
            exp = 0 if (a == 1 and b == 1) else 1
            pA_l = range(4) if a == 1 else [None]
            pB_l = range(4) if b == 1 else [None]
            tot = 0; pass_strict = 0; pass_notS = 0
            sync_tot = 0; sync_strict = 0; sync_notS = 0
            cls_counts = {}
            for pA in pA_l:
                for pB in pB_l:
                    for pBias in range(4):
                        grid = np.tile(crystal, (H, 1))
                        if pA is not None: grid[hA] = rot(S_ph[pA], sA, W)
                        if pB is not None: grid[hB] = rot(S_ph[pB], sB, W)
                        grid[hD] = rot(S_ph[pBias], sD_in, W)
                        T1 = 256; T2 = 512; Ttot = T1 + T2
                        tail = np.zeros((64, H, N), dtype=np.uint8)
                        for t in range(Ttot):
                            if t >= Ttot - 64: tail[t - (Ttot - 64)] = grid
                            grid = step_1d_all(grid, mask30_alt)
                            if is_iso:
                                Y2_iso = ((hC, sC_in), (hD, sD_in), (hF, sF))
                                if not is_clk:
                                    apply_triplet(grid, Y1, W, 0, "maj")
                                    apply_triplet(grid, Y2_iso, W, 8, "xor")
                                else:
                                    if t < T1: apply_triplet(grid, Y1, W, 0, "maj")
                                    else:      apply_triplet(grid, Y2_iso, W, 8, "xor")
                            else:
                                apply_y_arrays(grid, hs_bg, cL_bg, cR_bg, "xor")
                                apply_triplet(grid, Y3, W, 8, "xor")
                                apply_triplet(grid, Y4, W, 8, "xor")
                                if not is_clk:
                                    apply_triplet(grid, Y1, W, 0, "maj")
                                    copy_spoke_intra_hex(grid, hC, sC_in, sC_out, W, half_width=10)
                                    apply_triplet(grid, Y2, W, 8, "xor")
                                else:
                                    if t < T1:
                                        apply_triplet(grid, Y1, W, 0, "maj")
                                        apply_triplet(grid, Y2, W, 8, "xor")
                                    else:
                                        if t == T1:
                                            copy_spoke_intra_hex(grid, hC, sC_in, sC_out, W, half_width=10)
                                        apply_triplet(grid, Y1, W, 8, "xor")
                                        apply_triplet(grid, Y2, W, 8, "xor")
                        stD, _, _ = classify_hex_seam(tail[:, hD, :], sD_in, W)
                        cls_counts[stD] = cls_counts.get(stD, 0) + 1
                        ok_strict = (stD == "S") if exp == 1 else (stD == "FROZEN")
                        ok_notS   = (stD == "S") if exp == 1 else (stD != "S")
                        tot += 1; pass_strict += int(ok_strict); pass_notS += int(ok_notS)
                        if (pA is None or pB is None or pA == pB):
                            sync_tot += 1; sync_strict += int(ok_strict); sync_notS += int(ok_notS)
            rec[f"{a}{b}"] = {
                "expected": exp, "total": tot,
                "strict_FROZEN_pass": pass_strict, "strict_FROZEN_acc": round(pass_strict/tot, 4),
                "notS_pass": pass_notS, "notS_acc": round(pass_notS/tot, 4),
                "sync_total": sync_tot, "sync_strict_pass": sync_strict, "sync_notS_pass": sync_notS,
                "exact_output_classes": cls_counts,
            }
            csv_rows.append([cfg_name, f"({a},{b})", exp, tot, pass_strict, round(pass_strict/tot,4), pass_notS, round(pass_notS/tot,4), json.dumps(cls_counts)])
            print(f"    ({a},{b})->exp {exp} | ALL strict={pass_strict:2d}/{tot:2d} ({pass_strict/tot*100:6.2f}%) notS={pass_notS:2d}/{tot:2d} ({pass_notS/tot*100:6.2f}%) | SYNC strict={sync_strict:2d}/{sync_tot:2d} | classes={cls_counts}")
        out_data["part_1a_nand_audit"][cfg_name] = rec

    # =========================================================================
    # PART 1b: LOCAL ROUTING ACROSS hC (seam 4 -> seam 0, ALL 72 JUNCTIONS ACTIVE)
    # =========================================================================
    print("\n=== PART 1b: LOCAL ROUTING ACROSS hC (seam 4 -> seam 0, ALL 72 JUNCTIONS ACTIVE) ===")
    r1b = {}
    for rmode in ("native_alt_hC", "chaos_30_6_bridge_hC", "intra_hex_spoke_copy_hC"):
        mask_r = mask30_alt.copy()
        if rmode == "chaos_30_6_bridge_hC": mask_r[hC, :] = True
        row_out = {}
        for active_in in (0, 1):
            cls_s0 = {}
            for phi in (range(4) if active_in == 1 else [0]):
                grid = np.tile(crystal, (H, 1))
                if active_in == 1:
                    grid[hA] = rot(S_ph[phi], sA, W); grid[hB] = rot(S_ph[phi], sB, W)
                tail = np.zeros((64, H, N), dtype=np.uint8)
                for t in range(512):
                    if t >= 448: tail[t - 448] = grid
                    grid = step_1d_all(grid, mask_r)
                    apply_y_arrays(grid, hs_bg, cL_bg, cR_bg, "xor")
                    apply_triplet(grid, Y1, W, 0, "maj")
                    if rmode == "intra_hex_spoke_copy_hC" and t == 256:
                        copy_spoke_intra_hex(grid, hC, sC_in, sC_out, W, half_width=10)
                    apply_triplet(grid, Y2, W, 8, "xor")
                    apply_triplet(grid, Y3, W, 8, "xor")
                    apply_triplet(grid, Y4, W, 8, "xor")
                st0, _, _ = classify_hex_seam(tail[:, hC, :], sC_out, W)
                cls_s0[st0] = cls_s0.get(st0, 0) + 1
            row_out[f"in_{active_in}"] = cls_s0
        r1b[rmode] = row_out
        print(f"  {rmode:25s} | in=0 -> {row_out['in_0']} | in=1 -> {row_out['in_1']}")
    out_data["part_1b_local_routing"] = r1b

    # =========================================================================
    # PART 1c: 3-STAGE CASCADE NAND2(NAND1(A,B), C) [STRICTLY NATIVE 72 JUNCTIONS, B2 FIXED!]
    # =========================================================================
    print("\n=== PART 1c: 3-STAGE LOCAL CASCADE NAND2(NAND1(A,B), C) [STRICTLY NATIVE 72 JUNCTIONS] ===")
    r_3stage = {}
    for delay in (0, 1):
        rec3 = {}
        print(f"  -- 3-Stage NAND->NAND (intra-hex delay={delay} step, 72 native junctions, 0 double-coupling) --")
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    nand1 = 0 if (a == 1 and b == 1) else 1
                    exp_nand2 = 0 if (nand1 == 1 and c == 1) else 1
                    tot = 0; p_strict = 0; p_notS = 0; cls_H = {}
                    for phi_in in range(4):
                        for phi_b in range(4):
                            grid = np.tile(crystal, (H, 1))
                            if a == 1: grid[hA] = rot(S_ph[phi_in], sA, W)
                            if b == 1: grid[hB] = rot(S_ph[phi_in], sB, W)
                            grid[hD] = rot(S_ph[phi_b], sD_in, W)
                            if c == 1: grid[hG] = rot(S_ph[phi_in], sG, W)
                            grid[hH] = rot(S_ph[phi_b], sH, W)
                            T1, T2, T3, T4 = 256, 512, 768, 1280
                            tail = np.zeros((64, H, N), dtype=np.uint8)
                            buf_hD = None
                            for t in range(T4):
                                if t >= T4 - 64: tail[t - (T4 - 64)] = grid
                                grid = step_1d_all(grid, mask30_alt)
                                # All 68 background junctions active EVERY step
                                apply_y_arrays(grid, hs_bg, cL_bg, cR_bg, "xor")
                                # All 4 native chain junctions Y1, Y2, Y3, Y4 active EVERY step (zero omission/double-coupling!)
                                if t < T1:
                                    apply_triplet(grid, Y1, W, 0, "maj")
                                    apply_triplet(grid, Y2, W, 8, "xor")
                                    apply_triplet(grid, Y3, W, 8, "xor")
                                    apply_triplet(grid, Y4, W, 8, "xor")
                                elif t < T2:
                                    if t == T1:
                                        copy_spoke_intra_hex(grid, hC, sC_in, sC_out, W, 10)
                                    apply_triplet(grid, Y1, W, 8, "xor")
                                    apply_triplet(grid, Y2, W, 8, "xor")
                                    apply_triplet(grid, Y3, W, 8, "xor")
                                    apply_triplet(grid, Y4, W, 8, "xor")
                                elif t < T3:
                                    if t == T2: buf_hD = grid[hD].copy()
                                    if t == T2 + delay:
                                        for dx in range(-10, 10):
                                            grid[hD, (sD_out * W + dx) % N] = buf_hD[(sD_in * W + dx) % N]
                                    apply_triplet(grid, Y1, W, 8, "xor")
                                    apply_triplet(grid, Y2, W, 8, "xor")
                                    apply_triplet(grid, Y3, W, 0, "maj")
                                    apply_triplet(grid, Y4, W, 8, "xor")
                                else:
                                    if t == T3:
                                        copy_spoke_intra_hex(grid, hE, sE_in, sE_out, W, 10)
                                    apply_triplet(grid, Y1, W, 8, "xor")
                                    apply_triplet(grid, Y2, W, 8, "xor")
                                    apply_triplet(grid, Y3, W, 8, "xor")
                                    apply_triplet(grid, Y4, W, 8, "xor")
                            stH, _, _ = classify_hex_seam(tail[:, hH, :], sH, W)
                            cls_H[stH] = cls_H.get(stH, 0) + 1
                            ok_s = (stH == "S") if exp_nand2 == 1 else (stH == "FROZEN")
                            ok_n = (stH == "S") if exp_nand2 == 1 else (stH != "S")
                            tot += 1; p_strict += int(ok_s); p_notS += int(ok_n)
                    rec3[f"{a}{b}{c}"] = {"expected": exp_nand2, "total": tot,
                                          "strict_FROZEN_pass": p_strict, "strict_FROZEN_acc": round(p_strict/tot, 4),
                                          "notS_pass": p_notS, "notS_acc": round(p_notS/tot, 4),
                                          "exact_output_classes": cls_H}
                    csv_rows.append([f"NAND3_delay{delay}", f"({a},{b},{c})", exp_nand2, tot, p_strict, round(p_strict/tot,4), p_notS, round(p_notS/tot,4), json.dumps(cls_H)])
                    print(f"    ({a},{b},{c})->exp {exp_nand2} | strict={p_strict:2d}/{tot:2d} ({p_strict/tot*100:6.2f}%) notS={p_notS:2d}/{tot:2d} ({p_notS/tot*100:6.2f}%) | classes={cls_H}")
        r_3stage[f"delay_{delay}"] = rec3
    out_data["part_1c_3stage_and_sr"]["three_stage_NAND"] = r_3stage

    # =========================================================================
    # PART 1c-ii: CROSS-COUPLED SR LATCH (STATIC HOLD ONLY; ALL 16 PHASES ON CONFLICT_11 — B5 FIXED!)
    # =========================================================================
    print("\n=== PART 1c-ii: CROSS-COUPLED SR LATCH (STATIC HOLD; ALL 16 PHASES ON CONFLICT_11) ===")
    sr_res = {}
    for state_name, init_Q, init_Qb in [("HOLD_Q1", 1, 0), ("HOLD_Q0", 0, 1), ("CONFLICT_11", 1, 1), ("ZERO_00", 0, 0)]:
        cls_pair = {}; stable = 0; tot = 0
        pQ_list  = range(4) if init_Q == 1 else [None]
        pQb_list = range(4) if init_Qb == 1 else [None]
        for pQ in pQ_list:
            for pQb in pQb_list:
                grid = np.tile(crystal, (H, 1))
                if pQ is not None:  grid[hC] = rot(S_ph[pQ], sC_out, W)
                if pQb is not None: grid[hD] = rot(S_ph[pQb], sD_in, W)
                tail = np.zeros((64, H, N), dtype=np.uint8)
                for t in range(1024):
                    if t >= 960: tail[t - 960] = grid
                    grid = step_1d_all(grid, mask30_alt)
                    apply_y_arrays(grid, hs_all8, cL_all8, cR_all8, "xor")
                stQ, _, _  = classify_hex_seam(tail[:, hC, :], sC_out, W)
                stQb, _, _ = classify_hex_seam(tail[:, hD, :], sD_in, W)
                k = f"Q:{stQ}|Qb:{stQb}"
                cls_pair[k] = cls_pair.get(k, 0) + 1
                tot += 1
                if (init_Q == 1 and init_Qb == 0 and stQ == "S" and stQb != "S") or (init_Q == 0 and init_Qb == 1 and stQ != "S" and stQb == "S"):
                    stable += 1
        sr_res[state_name] = {"total": tot, "bistable_static_hold_notS": stable, "exact_pair_classes": cls_pair}
        csv_rows.append(["SR_static_hold", state_name, "-", tot, "-", "-", stable, round(stable/tot,4), json.dumps(cls_pair)])
        print(f"  {state_name:12s} (n={tot:2d}) | pairs={cls_pair}")
    out_data["part_1c_3stage_and_sr"]["cross_coupled_SR_latch_static_hold"] = sr_res

    out_json = OUT_DIR / "exp1_local_routing_and_3stage.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp1_phase_matrices.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["circuit", "inputs", "expected", "total", "strict_FROZEN_pass", "strict_FROZEN_acc", "notS_pass", "notS_acc", "exact_classes"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
