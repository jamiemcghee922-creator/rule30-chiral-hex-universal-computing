#!/usr/bin/env python3
"""Phase 7 — Exp 3 (Round 2 Revised): Fully Coupled 72-Junction 2-Stage NAND,
3-Stage NAND->NAND Cascade (Stage-Synchronized + Unlocked All-Phase Audit), and
Dynamic SR Latch on 6x6 Torus (W=32).

Explicit Protocol Disclosures (B1–B4):
  - B1: Side junctions Ys1 (3a) and Ys1–Ys3 (3b) use LIVE directional sinks (False, True, False)
        rather than permanently disabled (False, False, False). Part 3a reports BOTH clock-gated
        Y2 settling (DIR_72_clk_2phase) AND always-live Y2 settling (DIR_72_liveY2_settle).
        External clock-gating of Y1–Y4 outside their 64-step windows is explicitly documented.
  - B2: Part 3b labels the 16-trial sweep as stage-synchronized/phase-locked (pA=pB=p1,
        pOut1=pInC=pOut2-delay=p2) and adds an unlocked all-phase audit (full 4^3=64 on (001),
        unlocked 64-trial sweeps on (011),(101),(111), and full 4^2=16 on (000)).
  - B3: Explicitly documents external clocked non-local whole-hexagon np.roll spoke rotations
        at t=64 (Part 3a) and t=64, 128, 192 (Part 3b).
  - B4: Explicitly documents all 4 external control steps in Part 3c dynamic SR latch (t=120
        hC injection, Y_side_sr disabled during 120<=t<184, dual-offset Y1 XOR d=8 + manual d=0
        copy, t=184 hC quench) and logs exact passing phase pairs.
"""
import csv, json, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def build_torus(L=6):
    def hid(q, r): return (q % L) * L + (r % L)
    H = L * L
    y_plus, y_minus = [], []
    for q in range(L):
        for r in range(L):
            y_plus.append(((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5)))
            y_minus.append(((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4)))
    return H, hid, y_plus, y_minus

def assert_exact_partition(y_groups, H, expected_M):
    all_j = [tr for g in y_groups for tr in g]
    assert len(all_j) == expected_M, f"Expected {expected_M}, got {len(all_j)}"
    seams = [hs for tr in all_j for hs in tr]
    assert len(seams) == 3 * expected_M
    assert len(set(seams)) == 6 * H, f"Double-coupled or missing seams! unique={len(set(seams))}"

def make_alt_mask(W):
    m = np.zeros(6 * W, dtype=bool)
    for s in (0, 2, 4): m[s * W:(s + 1) * W] = True
    return m

def step_1d_alt(row, mask30):
    L = np.roll(row, 1); R = np.roll(row, -1)
    return np.where(mask30, L ^ (row | R), R ^ (row | L))

def get_S_phases(W=32):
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

def apply_custom_junction(nxt, trip, W, offset, op, write_mask):
    N = 6 * W
    idxsL = [(s * W - 1 - offset) % N for _, s in trip]
    idxsR = [(s * W + offset) % N for _, s in trip]
    vL = [int(nxt[h, iL]) for (h, _), iL in zip(trip, idxsL)]
    vR = [int(nxt[h, iR]) for (h, _), iR in zip(trip, idxsR)]
    if op == "xor":
        oL = vL[0] ^ vL[1] ^ vL[2]; oR = vR[0] ^ vR[1] ^ vR[2]
    elif op == "maj":
        oL = 1 if sum(vL) >= 2 else 0; oR = 1 if sum(vR) >= 2 else 0
    else:
        raise ValueError(op)
    for (h, _), iL, iR, wm in zip(trip, idxsL, idxsR, write_mask):
        if wm:
            nxt[h, iL] = oL; nxt[h, iR] = oR

def step_torus_custom(cur, mask30, hs_bg, cL_bg, cR_bg, custom_ops, W):
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    nxt = np.where(mask30, L ^ (cur | R), R ^ (cur | L))
    vL = nxt[hs_bg, cL_bg]; vR = nxt[hs_bg, cR_bg]
    nxt[hs_bg, cL_bg] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
    nxt[hs_bg, cR_bg] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]
    for trip, offset, op, wmask in custom_ops:
        apply_custom_junction(nxt, trip, W, offset, op, wmask)
    return nxt

def run_3stage_trial(a, b, c, pA, pB, pO1, pC, pO2, do_bridge,
                     H, N, W, crystal, mask30, S_phases,
                     hs_bg3, cL_bg3, cR_bg3,
                     hA, hB, hC, hOut1, hInC, hMid2, hOut2,
                     Y1, Y2, Y3, Y4, Ys1, Ys2, Ys3, T_tail=64):
    g = np.tile(crystal, (H, 1))
    if a: g[hA] = np.roll(S_phases[pA], 2 * W)
    if b: g[hB] = np.roll(S_phases[pB], 0 * W)
    g[hOut1] = np.roll(S_phases[pO1], 0 * W)
    if c: g[hInC] = np.roll(S_phases[pC], 0 * W)
    g[hOut2] = np.roll(S_phases[pO2], 0 * W)

    T_tot = 416
    tail = np.zeros((T_tail, H, N), dtype=np.uint8)
    for t in range(T_tot):
        if do_bridge:
            # External clocked non-local whole-hexagon np.roll spoke rotations (B3 disclosed!)
            if t == 64:  g[hC]    = np.roll(g[hC], -2 * W)
            if t == 128: g[hOut1] = np.roll(g[hOut1], 2 * W)
            if t == 192: g[hMid2] = np.roll(g[hMid2], -2 * W)
        # B1 fixed: Ys1, Ys2, Ys3 are LIVE directional sinks (False, True, False), never permanently disabled!
        # Y1..Y4 are externally clock-gated active during their 64-step windows and gated OFF outside.
        ops = [
            (Y1, 0, "maj", (False, False, True))  if (0   <= t < 64)  else (Y1, 0, "xor", (False, False, False)),
            (Y2, 8, "xor", (False, True,  False)) if (64  <= t < 128) else (Y2, 0, "xor", (False, False, False)),
            (Y3, 0, "maj", (False, False, True))  if (128 <= t < 192) else (Y3, 0, "xor", (False, False, False)),
            (Y4, 8, "xor", (False, True,  False)) if (192 <= t < 256) else (Y4, 0, "xor", (False, False, False)),
            (Ys1, 0, "xor", (False, True, False)),
            (Ys2, 0, "xor", (False, True, False)),
            (Ys3, 0, "xor", (False, True, False)),
        ]
        if t >= T_tot - T_tail:
            tail[t - (T_tot - T_tail)] = g
        g = step_torus_custom(g, mask30, hs_bg3, cL_bg3, cR_bg3, ops, W)
    st, _, lk5, lk0 = classify_hex_seam(tail[:, hOut2, :], 0, W)
    return st, lk0, lk5

def main():
    t0 = time.time()
    L = 6; W = 32; N = 6 * W
    H, hid, y_plus, y_minus = build_torus(L)
    y_all = y_plus + y_minus
    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    mask30 = np.tile(make_alt_mask(W), (H, 1))
    S_phases = get_S_phases(W)

    Y1  = ((hid(2,1), 2), (hid(2,2), 0), (hid(1,2), 4))
    Y2  = ((hid(1,2), 2), (hid(1,3), 0), (hid(0,3), 4))
    Y3  = ((hid(1,3), 2), (hid(1,4), 0), (hid(0,4), 4))
    Y4  = ((hid(0,4), 2), (hid(0,5), 0), (hid(5,5), 4))
    Ys1 = ((hid(1,2), 1), (hid(2,2), 3), (hid(1,3), 5))
    Ys2 = ((hid(0,4), 1), (hid(1,4), 3), (hid(0,5), 5))
    Ys3 = ((hid(1,3), 1), (hid(2,3), 3), (hid(1,4), 5))

    special_2s = [Y1, Y2, Ys1]
    special_3s = [Y1, Y2, Y3, Y4, Ys1, Ys2, Ys3]
    for j in [Y1, Y2, Y3, Y4]: assert j in y_minus
    for j in [Ys1, Ys2, Ys3]: assert j in y_plus
    y_bg_2s = [tr for tr in y_all if tr not in special_2s]
    y_bg_3s = [tr for tr in y_all if tr not in special_3s]
    assert_exact_partition([y_bg_2s, special_2s], H, 72)
    assert_exact_partition([y_bg_3s, special_3s], H, 72)

    hs_bg2, cL_bg2, cR_bg2 = make_y_arrays(y_bg_2s, W, 0)
    hs_bg3, cL_bg3, cR_bg3 = make_y_arrays(y_bg_3s, W, 0)

    hA, hB, hC, hOut1 = hid(2,1), hid(2,2), hid(1,2), hid(1,3)
    hInC, hMid2, hOut2 = hid(1,4), hid(0,4), hid(0,5)

    out_data = {
        "params": {
            "L": L, "W": W, "n_y_junctions_partitioned": 72,
            "external_controls_disclosed": {
                "part_3a": "External clocked non-local np.roll(g[hC], -2*W) at t=64; Ys1 is live directional sink (F,T,F); Y1/Y2 clock-gated in DIR_72_clk_2phase vs Y2 kept live (F,T,F) during settling in DIR_72_liveY2_settle.",
                "part_3b": "Three external clocked non-local np.roll spoke rotations at t=64, 128, 192; Ys1-Ys3 are live directional sinks (F,T,F); Y1-Y4 externally clock-gated outside 64-step windows.",
                "part_3c_dynamic": "External mid-run S injection into hC at t=120; Y_side_sr disabled (F,F,F) during 120<=t<184; dual-offset Y1 XOR d=8 + manual d=0 seam copy during 120<=t<184; external hC=crystal quench at t=184.",
            },
        },
        "part_3a_2stage_nand": {},
        "part_3b_3stage_stage_sync": {},
        "part_3b_3stage_unlocked_audit": {},
        "part_3c_dynamic_sr_latch": {},
    }
    csv_rows = []

    # =========================================================================
    # PART 3a: 2-STAGE NAND (ALL 100 PHASE COMBINATIONS; LIVE Ys1 SINK + LIVE-Y2 VS CLOCK-GATED Y2)
    # =========================================================================
    print("=== PART 3a: 2-STAGE NAND ON 72-JUNCTION TORUS (LIVE Ys1 SINK + LIVE-Y2 VS CLOCK-GATED Y2) ===")
    T1 = 64; T2 = 64; T_settle = 160; T_tail = 64

    for arch_name, mode_3a in [
        ("BIDIR_72_clk_baseline", "bidir"),
        ("DIR_72_sim_continuous", "dir_sim"),
        ("DIR_72_liveY2_settle",  "dir_liveY2"),
        ("DIR_72_clk_2phase",     "dir_clk"),
    ]:
        arch_rec = {}
        for ab_str, a_bit, b_bit, exp_bit in [("00",0,0,1), ("01",0,1,1), ("10",1,0,1), ("11",1,1,0)]:
            pA_list = range(4) if a_bit else [None]
            pB_list = range(4) if b_bit else [None]
            pO_list = range(4)
            tot = 0; strict_pass = 0; notS_pass = 0; sync_tot = 0; sync_strict = 0; sync_notS = 0
            cls_cnt = {}
            for pA in pA_list:
                for pB in pB_list:
                    for pO in pO_list:
                        tot += 1
                        is_sync = (pA is None or pA == pO) and (pB is None or pB == pO)
                        if is_sync: sync_tot += 1
                        g = np.tile(crystal, (H, 1))
                        if pA is not None: g[hA] = np.roll(S_phases[pA], 2 * W)
                        if pB is not None: g[hB] = np.roll(S_phases[pB], 0 * W)
                        g[hOut1] = np.roll(S_phases[pO], 0 * W)

                        T_tot = T1 + T2 + T_settle
                        tail = np.zeros((T_tail, H, N), dtype=np.uint8)
                        for t in range(T_tot):
                            if t == T1:
                                g[hC] = np.roll(g[hC], -2 * W)  # External clocked non-local spoke rotation (B3)
                            if mode_3a == "bidir":
                                ops = [
                                    (Y1, 0, "maj" if t < T1 else "xor", (True, True, True)),
                                    (Y2, 8 if (T1 <= t < T1 + T2) else 0, "xor", (True, True, True)),
                                    (Ys1, 0, "xor", (True, True, True)),
                                ]
                            elif mode_3a == "dir_sim":
                                ops = [
                                    (Y1, 0, "maj", (False, False, True)),
                                    (Y2, 8, "xor", (False, True, False)),
                                    (Ys1, 0, "xor", (False, True, False)),
                                ]
                            elif mode_3a == "dir_liveY2":
                                # Y1 clock-gated after T1, but Y2 stays LIVE (F,T,F) during settling t >= 128!
                                y1_op = (Y1, 0, "maj", (False, False, True)) if t < T1 else (Y1, 0, "xor", (False, False, False))
                                y2_op = (Y2, 8, "xor", (False, True, False)) if (T1 <= t < T1 + T2) else (Y2, 0, "xor", (False, True, False))
                                ops = [y1_op, y2_op, (Ys1, 0, "xor", (False, True, False))]
                            else:  # dir_clk
                                # Y1 active [0,64), Y2 active [64,128) then clock-gated OFF during settling t >= 128
                                y1_op = (Y1, 0, "maj", (False, False, True)) if t < T1 else (Y1, 0, "xor", (False, False, False))
                                y2_op = (Y2, 8, "xor", (False, True, False)) if (T1 <= t < T1 + T2) else (Y2, 0, "xor", (False, False, False))
                                ops = [y1_op, y2_op, (Ys1, 0, "xor", (False, True, False))]
                            if t >= T_tot - T_tail:
                                tail[t - (T_tot - T_tail)] = g
                            g = step_torus_custom(g, mask30, hs_bg2, cL_bg2, cR_bg2, ops, W)

                        st, _, lk5, lk0 = classify_hex_seam(tail[:, hOut1, :], 0, W)
                        cls_cnt[st] = cls_cnt.get(st, 0) + 1
                        ok_s = (st == "S") if exp_bit == 1 else (st == "FROZEN")
                        ok_n = (st == "S") if exp_bit == 1 else (st != "S")
                        if ok_s: strict_pass += 1
                        if ok_n: notS_pass += 1
                        if is_sync:
                            if ok_s: sync_strict += 1
                            if ok_n: sync_notS += 1
                        csv_rows.append(["3a_2stage", arch_name, ab_str, exp_bit, str(pA), str(pB), str(pO), st, round(lk0,4), round(lk5,4)])
            arch_rec[ab_str] = {
                "expected": exp_bit, "total": tot,
                "strict_FROZEN_pass": strict_pass, "strict_FROZEN_pct": round(100.0 * strict_pass / tot, 2),
                "notS_pass": notS_pass, "notS_pct": round(100.0 * notS_pass / tot, 2),
                "sync_total": sync_tot, "sync_strict_pass": sync_strict, "sync_notS_pass": sync_notS,
                "exact_classes": cls_cnt,
            }
        out_data["part_3a_2stage_nand"][arch_name] = arch_rec
        p_exp1 = sum(arch_rec[ab]["strict_FROZEN_pass"] for ab in ("00","01","10"))
        print(f"  {arch_name:24s} | exp=1: {p_exp1:2d}/36 ({100*p_exp1/36:6.2f}%) | (1,1) FRZ={arch_rec['11']['strict_FROZEN_pass']:2d}/64 ({arch_rec['11']['strict_FROZEN_pct']:6.2f}%) notS={arch_rec['11']['notS_pass']:2d}/64 ({arch_rec['11']['notS_pct']:6.2f}%) | sync11_FRZ={arch_rec['11']['sync_strict_pass']}/4 | cls11={arch_rec['11']['exact_classes']}")

    # =========================================================================
    # PART 3b-1: STAGE-SYNCHRONIZED 3-STAGE NAND->NAND (pA=pB=p1, pOut1=pInC=pOut2-delay=p2)
    # =========================================================================
    print("\n=== PART 3b-1: 3-STAGE NAND->NAND (STAGE-SYNCHRONIZED / PHASE-LOCKED, n=16/input) ===")
    for mode_3s, do_bridge, delay in [
        ("DIR_3stage_no_bridge_RR",  False, 0),
        ("DIR_3stage_bridge_delay0", True,  0),
        ("DIR_3stage_bridge_delay1", True,  1),
    ]:
        rec_3s = {}
        tot_exp1_pass = 0; tot_exp1 = 0; tot_exp0_frz = 0; tot_exp0_notS = 0; tot_exp0 = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    abc = f"{a}{b}{c}"
                    n1 = 0 if (a and b) else 1
                    exp_out = 0 if (n1 and c) else 1
                    strict_p = 0; notS_p = 0; cls_cnt = {}
                    for p1 in range(4):
                        for p2 in range(4):
                            st, _, _ = run_3stage_trial(
                                a, b, c, p1, p1, p2, p2, (p2 + delay) % 4, do_bridge,
                                H, N, W, crystal, mask30, S_phases, hs_bg3, cL_bg3, cR_bg3,
                                hA, hB, hC, hOut1, hInC, hMid2, hOut2, Y1, Y2, Y3, Y4, Ys1, Ys2, Ys3)
                            cls_cnt[st] = cls_cnt.get(st, 0) + 1
                            if ((st == "S") if exp_out == 1 else (st == "FROZEN")): strict_p += 1
                            if ((st == "S") if exp_out == 1 else (st != "S")): notS_p += 1
                    if exp_out == 1:
                        tot_exp1_pass += strict_p; tot_exp1 += 16
                    else:
                        tot_exp0_frz += strict_p; tot_exp0_notS += notS_p; tot_exp0 += 16
                    rec_3s[abc] = {"expected": exp_out, "total": 16, "strict_FROZEN_pass": strict_p,
                                   "strict_FROZEN_pct": round(100.0 * strict_p / 16.0, 2),
                                   "notS_pass": notS_p, "notS_pct": round(100.0 * notS_p / 16.0, 2),
                                   "exact_classes": cls_cnt}
                    csv_rows.append(["3b_stage_sync", mode_3s, abc, exp_out, "p1", "p1", f"p2+d={delay}", json.dumps(cls_cnt), strict_p, notS_p])
        out_data["part_3b_3stage_stage_sync"][mode_3s] = {
            "sweep_type": "stage_synchronized_phase_locked (pA=pB=p1, pOut1=pInC=pOut2-delay=p2)",
            "summary": {"exp1_strict": f"{tot_exp1_pass}/{tot_exp1} ({100*tot_exp1_pass/tot_exp1:.2f}%)",
                        "exp0_strict_FRZ": f"{tot_exp0_frz}/{tot_exp0} ({100*tot_exp0_frz/tot_exp0:.2f}%)",
                        "exp0_notS": f"{tot_exp0_notS}/{tot_exp0} ({100*tot_exp0_notS/tot_exp0:.2f}%)"},
            "by_input": rec_3s,
        }
        print(f"  {mode_3s:26s} | exp=1: {tot_exp1_pass:2d}/{tot_exp1} ({100*tot_exp1_pass/tot_exp1:6.2f}%) | exp=0 FRZ: {tot_exp0_frz:2d}/{tot_exp0} ({100*tot_exp0_frz/tot_exp0:6.2f}%) | exp=0 notS: {tot_exp0_notS:2d}/{tot_exp0} ({100*tot_exp0_notS/tot_exp0:6.2f}%)")

    # =========================================================================
    # PART 3b-2: UNLOCKED ALL-PHASE AUDIT (B2 FIXED: TRUE INDEPENDENT PHASE SWEEPS)
    # =========================================================================
    print("\n=== PART 3b-2: 3-STAGE UNLOCKED ALL-PHASE AUDIT (DIR_3stage_bridge_delay0) ===")
    unlocked = {}
    # 1. (000): full 4^2 = 16 independent (pO1, pO2)
    # 2. (001): full 4^3 = 64 independent (pO1, pC, pO2)
    # 3. (011): unlocked 4^3 = 64 independent (pO1, pC, pO2) with pB=0
    # 4. (101): unlocked 4^3 = 64 independent (pO1, pC, pO2) with pA=0
    # 5. (111): unlocked 4^3 = 64 independent (pA, pB, pO1) with pC=pO2=pO1
    audit_specs = [
        ("000_full_4x4",         0,0,0, 1, [(0,0,pO1,0,pO2) for pO1 in range(4) for pO2 in range(4)]),
        ("001_full_4x4x4",       0,0,1, 0, [(0,0,pO1,pC,pO2) for pO1 in range(4) for pC in range(4) for pO2 in range(4)]),
        ("011_unlocked_O1_C_O2", 0,1,1, 0, [(0,0,pO1,pC,pO2) for pO1 in range(4) for pC in range(4) for pO2 in range(4)]),
        ("101_unlocked_O1_C_O2", 1,0,1, 0, [(0,0,pO1,pC,pO2) for pO1 in range(4) for pC in range(4) for pO2 in range(4)]),
        ("111_unlocked_A_B_O1",  1,1,1, 1, [(pA,pB,pO1,pO1,pO1) for pA in range(4) for pB in range(4) for pO1 in range(4)]),
    ]
    for aname, a, b, c, exp_out, tuples in audit_specs:
        strict_p = 0; notS_p = 0; cls_cnt = {}
        for pA, pB, pO1, pC, pO2 in tuples:
            st, _, _ = run_3stage_trial(
                a, b, c, pA, pB, pO1, pC, pO2, True,
                H, N, W, crystal, mask30, S_phases, hs_bg3, cL_bg3, cR_bg3,
                hA, hB, hC, hOut1, hInC, hMid2, hOut2, Y1, Y2, Y3, Y4, Ys1, Ys2, Ys3)
            cls_cnt[st] = cls_cnt.get(st, 0) + 1
            if ((st == "S") if exp_out == 1 else (st == "FROZEN")): strict_p += 1
            if ((st == "S") if exp_out == 1 else (st != "S")): notS_p += 1
        tot = len(tuples)
        unlocked[aname] = {
            "expected": exp_out, "total": tot,
            "strict_FROZEN_pass": strict_p, "strict_FROZEN_pct": round(100.0 * strict_p / tot, 2),
            "notS_pass": notS_p, "notS_pct": round(100.0 * notS_p / tot, 2),
            "exact_classes": cls_cnt,
        }
        csv_rows.append(["3b_unlocked", aname, f"{a}{b}{c}", exp_out, "unlocked", "unlocked", f"n={tot}", json.dumps(cls_cnt), strict_p, notS_p])
        print(f"  {aname:22s} (exp={exp_out}, n={tot:2d}) | strict={strict_p:2d}/{tot} ({100*strict_p/tot:6.2f}%) | notS={notS_p:2d}/{tot} ({100*notS_p/tot:6.2f}%) | cls={cls_cnt}")
    out_data["part_3b_3stage_unlocked_audit"] = unlocked

    # =========================================================================
    # PART 3c: 2-JUNCTION DIRECTIONAL CROSS-COUPLED SR LATCH (STATIC + EXTERNALLY-GATED DYNAMIC)
    # =========================================================================
    print("\n=== PART 3c: 2-JUNCTION DIRECTIONAL SR LATCH (STATIC + EXTERNALLY-GATED DYNAMIC) ===")
    Y_side_sr = ((hid(2,1), 1), (hid(3,1), 3), (hid(2,2), 5))
    assert Y_side_sr in y_plus
    y_bg_sr = [tr for tr in y_all if tr != Y1 and tr != Y_side_sr]
    assert_exact_partition([y_bg_sr, [Y1, Y_side_sr]], H, 72)
    hs_sr, cL_sr, cR_sr = make_y_arrays(y_bg_sr, W, 0)

    sr_rec = {}
    for sname, q_on, qb_on in [("HOLD_Q1", True, False), ("HOLD_Q0", False, True), ("CONFLICT_11", True, True), ("ZERO_00", False, False)]:
        pQ_l = range(4) if q_on else [None]
        pQb_l = range(4) if qb_on else [None]
        pairs = {}
        for pQ in pQ_l:
            for pQb in pQb_l:
                g = np.tile(crystal, (H, 1))
                if pQ is not None:  g[hA] = np.roll(S_phases[pQ], 2 * W)
                if pQb is not None: g[hB] = np.roll(S_phases[pQb], 0 * W)
                tail = np.zeros((T_tail, H, N), dtype=np.uint8)
                for t in range(240):
                    if t >= 240 - T_tail: tail[t - (240 - T_tail)] = g
                    ops = [(Y1, 8, "xor", (False, True, False)), (Y_side_sr, 8, "xor", (True, False, False))]
                    g = step_torus_custom(g, mask30, hs_sr, cL_sr, cR_sr, ops, W)
                stQ, _, _, _  = classify_hex_seam(tail[:, hA, :], 2, W)
                stQb, _, _, _ = classify_hex_seam(tail[:, hB, :], 0, W)
                pk = f"Q:{stQ}|Qb:{stQb}"
                pairs[pk] = pairs.get(pk, 0) + 1
        sr_rec[sname] = {"total": sum(pairs.values()), "exact_pair_classes": pairs}
        print(f"  SR_STATIC  {sname:12s} (n={sum(pairs.values()):2d}) | {pairs}")

    dyn_reset = {}; reset_pass_pairs = []
    for pQ in range(4):
        for pR in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = np.roll(S_phases[pQ], 2 * W)
            tail = np.zeros((T_tail, H, N), dtype=np.uint8)
            for t in range(360):
                if t == 120:
                    g[hC] = np.roll(S_phases[pR], 4 * W)  # External mid-run S injection (B4)
                if 120 <= t < 184:
                    # Y_side_sr temporarily disabled (F,F,F) + dual-offset Y1 XOR d=8 & manual d=0 copy (B4)
                    ops = [(Y1, 8, "xor", (True, False, False)), (Y_side_sr, 0, "xor", (False, False, False))]
                    g = step_torus_custom(g, mask30, hs_sr, cL_sr, cR_sr, ops, W)
                    g[hB, (0 * W - 1) % N] = g[hC, (4 * W - 1) % N]
                    g[hB, (0 * W) % N]     = g[hC, (4 * W) % N]
                else:
                    if t == 184:
                        g[hC] = crystal.copy()  # External hC quench (B4)
                    ops = [(Y1, 8, "xor", (False, True, False)), (Y_side_sr, 8, "xor", (True, False, False))]
                    g = step_torus_custom(g, mask30, hs_sr, cL_sr, cR_sr, ops, W)
                if t >= 360 - T_tail:
                    tail[t - (360 - T_tail)] = g
            stQ, _, _, _  = classify_hex_seam(tail[:, hA, :], 2, W)
            stQb, _, _, _ = classify_hex_seam(tail[:, hB, :], 0, W)
            pk = f"Q:{stQ}|Qb:{stQb}"
            dyn_reset[pk] = dyn_reset.get(pk, 0) + 1
            if pk == "Q:CHAOS_p1|Qb:S": reset_pass_pairs.append([pQ, pR])
    sr_rec["DYNAMIC_HOLD_Q1_to_Q0_n16"] = {"total": 16, "exact_pair_classes": dyn_reset, "passing_pairs_pQ_pR": reset_pass_pairs}
    print(f"  SR_DYNAMIC HOLD_Q1->RESET->Q0 (n=16) | {dyn_reset} | pass_pairs={reset_pass_pairs}")

    dyn_set = {}; set_pass_pairs = []
    for pQb in range(4):
        for pS in range(4):
            g = np.tile(crystal, (H, 1))
            g[hB] = np.roll(S_phases[pQb], 0 * W)
            tail = np.zeros((T_tail, H, N), dtype=np.uint8)
            for t in range(360):
                if t == 120:
                    g[hC] = np.roll(S_phases[pS], 4 * W)
                if 120 <= t < 184:
                    ops = [(Y1, 8, "xor", (False, True, False)), (Y_side_sr, 0, "xor", (False, False, False))]
                    g = step_torus_custom(g, mask30, hs_sr, cL_sr, cR_sr, ops, W)
                    g[hA, (2 * W - 1) % N] = g[hC, (4 * W - 1) % N]
                    g[hA, (2 * W) % N]     = g[hC, (4 * W) % N]
                else:
                    if t == 184:
                        g[hC] = crystal.copy()
                    ops = [(Y1, 8, "xor", (False, True, False)), (Y_side_sr, 8, "xor", (True, False, False))]
                    g = step_torus_custom(g, mask30, hs_sr, cL_sr, cR_sr, ops, W)
                if t >= 360 - T_tail:
                    tail[t - (360 - T_tail)] = g
            stQ, _, _, _  = classify_hex_seam(tail[:, hA, :], 2, W)
            stQb, _, _, _ = classify_hex_seam(tail[:, hB, :], 0, W)
            pk = f"Q:{stQ}|Qb:{stQb}"
            dyn_set[pk] = dyn_set.get(pk, 0) + 1
            if pk == "Q:S|Qb:CHAOS_p1": set_pass_pairs.append([pQb, pS])
    sr_rec["DYNAMIC_HOLD_Q0_to_Q1_n16"] = {"total": 16, "exact_pair_classes": dyn_set, "passing_pairs_pQb_pS": set_pass_pairs}
    print(f"  SR_DYNAMIC HOLD_Q0->SET->Q1   (n=16) | {dyn_set} | pass_pairs={set_pass_pairs}")
    out_data["part_3c_dynamic_sr_latch"] = sr_rec

    out_json = OUT_DIR / "exp3_diode_cascade_and_sr.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp3_cascade_phase_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "arch", "input", "expected", "pA", "pB", "pO_or_delay", "class_or_summary", "metric1", "metric2"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
