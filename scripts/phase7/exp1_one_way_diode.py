#!/usr/bin/env python3
"""Phase 7 — Exp 1: In-Lattice One-Way Valve (Diode) at a Native Y-Junction (6x6 Torus, W=32).
Tests:
  (a) Native undirected / symmetric Y-junctions (uniform d=8 baseline + asymmetric offsets d=(8,0,8))
  (b) Modified directional (one-way) local Y-junctions:
      - Single-junction directional Y_test = Y-(2,1) (leaving shared side-junction Y+(2,1) symmetric -> exposes 1-cell flank leak!)
      - Full-edge directional (both shared junctions Y-(2,1) & Y+(2,1) protect upstream hA -> tests exact 0.00000 back-prop!)
All 72 native torus Y-junctions are live and asserted to form an exact partition of all 216 seams.
"""
import csv, json, time
from collections import deque
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DIRS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

def build_torus(L=6):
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
    assert len(all_j) == expected_M, f"Expected {expected_M} junctions, got {len(all_j)}"
    seams = [hs for tr in all_j for hs in tr]
    assert len(seams) == 3 * expected_M
    assert len(set(seams)) == 6 * H, f"Double-coupled or missing seams! unique={len(set(seams))}, expected={6*H}"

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

def step_torus_diode(cur, mask30, hs_bg, cL_bg, cR_bg, Y_test, Y_side, W, rule_spec):
    N = 6 * W
    L = np.roll(cur, 1, axis=1); R = np.roll(cur, -1, axis=1)
    nxt = np.where(mask30, L ^ (cur | R), R ^ (cur | L))
    # 70 background native junctions: standard symmetric XOR d=0
    vL = nxt[hs_bg, cL_bg]; vR = nxt[hs_bg, cR_bg]
    nxt[hs_bg, cL_bg] = (vL[:, 0] ^ vL[:, 1] ^ vL[:, 2])[:, None]
    nxt[hs_bg, cR_bg] = (vR[:, 0] ^ vR[:, 1] ^ vR[:, 2])[:, None]

    # Shared side junction Y_side = Y+(2,1) = ((hA, 1), (hid(3,1), 3), (hB, 5))
    (sa_h, sa_s), (sb_h, sb_s), (sc_h, sc_s) = Y_side
    pL = [(sa_s * W - 1) % N, (sb_s * W - 1) % N, (sc_s * W - 1) % N]
    pR = [(sa_s * W) % N,     (sb_s * W) % N,     (sc_s * W) % N]
    svL = int(nxt[sa_h, pL[0]]) ^ int(nxt[sb_h, pL[1]]) ^ int(nxt[sc_h, pL[2]])
    svR = int(nxt[sa_h, pR[0]]) ^ int(nxt[sb_h, pR[1]]) ^ int(nxt[sc_h, pR[2]])
    if rule_spec.get("shield_side", False):
        # Also protect hA at Y_side (read-only for hA; downstream hB and neighbor (3,1) still update)
        nxt[sb_h, pL[1]] = svL; nxt[sb_h, pR[1]] = svR
        nxt[sc_h, pL[2]] = svL; nxt[sc_h, pR[2]] = svR
    else:
        nxt[sa_h, pL[0]] = svL; nxt[sa_h, pR[0]] = svR
        nxt[sb_h, pL[1]] = svL; nxt[sb_h, pR[1]] = svR
        nxt[sc_h, pL[2]] = svL; nxt[sc_h, pR[2]] = svR

    # Primary test native junction Y_test = Y-(2,1) = ((hA, 2), (hB, 0), (hC, 4))
    (hA, sA), (hB, sB), (hC, sC) = Y_test
    dA, dB, dC = rule_spec["offsets"]
    aL, aR = (sA * W - 1 - dA) % N, (sA * W + dA) % N
    bL, bR = (sB * W - 1 - dB) % N, (sB * W + dB) % N
    cL, cR = (sC * W - 1 - dC) % N, (sC * W + dC) % N
    vaL, vaR = int(nxt[hA, aL]), int(nxt[hA, aR])
    vbL, vbR = int(nxt[hB, bL]), int(nxt[hB, bR])
    vcL, vcR = int(nxt[hC, cL]), int(nxt[hC, cR])

    op = rule_spec["op"]
    if op == "xor":
        oL, oR = vaL ^ vbL ^ vcL, vaR ^ vbR ^ vcR
    elif op == "maj":
        oL, oR = (1 if (vaL + vbL + vcL) >= 2 else 0), (1 if (vaR + vbR + vcR) >= 2 else 0)
    elif op == "copy_A":
        oL, oR = vaL, vaR
    else:
        raise ValueError(op)

    if rule_spec["kind"] == "native_symmetric":
        nxt[hA, aL] = oL; nxt[hA, aR] = oR
        nxt[hB, bL] = oL; nxt[hB, bR] = oR
        nxt[hC, cL] = oL; nxt[hC, cR] = oR
    elif rule_spec["kind"] == "modified_directional":
        nxt[hB, bL] = oL; nxt[hB, bR] = oR
    else:
        raise ValueError(rule_spec["kind"])
    return nxt

def main():
    t0 = time.time()
    L = 6; W = 32; N = 6 * W
    H, hid, y_plus, y_minus, adj = build_torus(L)
    y_all = y_plus + y_minus
    Y_test = ((hid(2, 1), 2), (hid(2, 2), 0), (hid(1, 2), 4))
    Y_side = ((hid(2, 1), 1), (hid(3, 1), 3), (hid(2, 2), 5))
    assert Y_test in y_minus and Y_side in y_plus
    y_bg = [tr for tr in y_all if tr != Y_test and tr != Y_side]
    assert_exact_partition([y_bg, [Y_test], [Y_side]], H, 72)

    (hA, sA), (hB, sB), (hC, sC) = Y_test
    dist = distances_from_set(H, adj, [hA, hB, hC])
    d3_hexes = [h for h in range(H) if dist[h] >= 3]
    assert len(d3_hexes) > 0

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    mask30 = np.tile(make_alt_mask(W), (H, 1))
    hs_bg, cL_bg, cR_bg = make_y_arrays(y_bg, W, 0)
    S_phases = get_S_phases(W)

    rules = [
        ("SYM_XOR_d8_uniform",    {"kind": "native_symmetric",     "op": "xor",    "offsets": (8, 8, 8), "shield_side": False}),
        ("SYM_XOR_asym_d8_0_8",   {"kind": "native_symmetric",     "op": "xor",    "offsets": (8, 0, 8), "shield_side": False}),
        ("SYM_MAJ_asym_d8_0_8",   {"kind": "native_symmetric",     "op": "maj",    "offsets": (8, 0, 8), "shield_side": False}),
        ("DIR_XOR_d8_1junc",      {"kind": "modified_directional", "op": "xor",    "offsets": (8, 8, 8), "shield_side": False}),
        ("DIR_XOR_d8_2junc",      {"kind": "modified_directional", "op": "xor",    "offsets": (8, 8, 8), "shield_side": True}),
        ("DIR_XOR_d0_2junc",      {"kind": "modified_directional", "op": "xor",    "offsets": (0, 0, 0), "shield_side": True}),
        ("DIR_MAJ_d0_2junc",      {"kind": "modified_directional", "op": "maj",    "offsets": (0, 0, 0), "shield_side": True}),
        ("DIR_COPY_d0_2junc",     {"kind": "modified_directional", "op": "copy_A", "offsets": (0, 0, 0), "shield_side": True}),
    ]

    T_sim = 240; T_tail = 64
    out_data = {
        "params": {"L": L, "W": W, "n_y_junctions": 72, "n_d3_hexes": len(d3_hexes),
                   "Y_test": "Y-(2,1): ((2,1,2),(2,2,0),(1,2,4))",
                   "Y_side": "Y+(2,1): ((2,1,1),(3,1,3),(2,2,5))", "T_sim": T_sim},
        "rules": {}
    }
    csv_rows = []

    print(f"=== PHASE 7 EXP 1: ONE-WAY DIODE SCAN (6x6 Torus, W=32, 72 Native Junctions, n_d3={len(d3_hexes)}) ===")
    for rname, rspec in rules:
        g0 = np.tile(crystal, (H, 1))
        hist0 = np.zeros((T_sim, N), dtype=np.uint8)
        for t in range(T_sim):
            hist0[t] = g0[hA]
            g0 = step_torus_diode(g0, mask30, hs_bg, cL_bg, cR_bg, Y_test, Y_side, W, rspec)

        fwd_drive_A, fwd_drive_B = {}, {}
        histA_alone = []
        d3_min = 1.0
        for pA in range(4):
            g = np.tile(crystal, (H, 1))
            g[hA] = np.roll(S_phases[pA], sA * W)
            hA_traj = np.zeros((T_sim, N), dtype=np.uint8)
            tail = np.zeros((T_tail, H, N), dtype=np.uint8)
            for t in range(T_sim):
                hA_traj[t] = g[hA]
                if t >= T_sim - T_tail: tail[t - (T_sim - T_tail)] = g
                g = step_torus_diode(g, mask30, hs_bg, cL_bg, cR_bg, Y_test, Y_side, W, rspec)
            histA_alone.append(hA_traj)
            stA, _, lkAL, lkAR = classify_hex_seam(tail[:, hA, :], sA, W)
            stB, _, lkBL, lkBR = classify_hex_seam(tail[:, hB, :], sB, W)
            fwd_drive_A[stA] = fwd_drive_A.get(stA, 0) + 1
            fwd_drive_B[stB] = fwd_drive_B.get(stB, 0) + 1
            td3 = tail[:, d3_hexes, :]
            lk3 = np.zeros((len(d3_hexes), N), dtype=bool)
            for p in range(1, 17): lk3 |= np.all(td3[p:] == td3[:-p], axis=0)
            d3_min = min(d3_min, float(lk3.mean()))
            csv_rows.append([rname, rspec["kind"], "FWD_DRIVE_A1_B0", pA, -1, stA, stB, 0.0, round(lkAL,4), round(lkAR,4), round(lkBL,4), round(lkBR,4), round(float(lk3.mean()),5)])

        rev_iso_A, rev_iso_B = {}, {}
        max_rev_ham_A0 = 0.0
        rev_A_lkL, rev_A_lkR = [], []
        for pB in range(4):
            g = np.tile(crystal, (H, 1))
            g[hB] = np.roll(S_phases[pB], sB * W)
            tail = np.zeros((T_tail, H, N), dtype=np.uint8)
            ham_max = 0.0
            for t in range(T_sim):
                hm = float(np.mean(g[hA] != hist0[t]))
                if hm > ham_max: ham_max = hm
                if t >= T_sim - T_tail: tail[t - (T_sim - T_tail)] = g
                g = step_torus_diode(g, mask30, hs_bg, cL_bg, cR_bg, Y_test, Y_side, W, rspec)
            max_rev_ham_A0 = max(max_rev_ham_A0, ham_max)
            stA, _, lkAL, lkAR = classify_hex_seam(tail[:, hA, :], sA, W)
            stB, _, lkBL, lkBR = classify_hex_seam(tail[:, hB, :], sB, W)
            rev_A_lkL.append(lkAL); rev_A_lkR.append(lkAR)
            rev_iso_A[stA] = rev_iso_A.get(stA, 0) + 1
            rev_iso_B[stB] = rev_iso_B.get(stB, 0) + 1
            td3 = tail[:, d3_hexes, :]
            lk3 = np.zeros((len(d3_hexes), N), dtype=bool)
            for p in range(1, 17): lk3 |= np.all(td3[p:] == td3[:-p], axis=0)
            d3_min = min(d3_min, float(lk3.mean()))
            csv_rows.append([rname, rspec["kind"], "REV_ISO_A0_B1", -1, pB, stA, stB, round(ham_max,5), round(lkAL,4), round(lkAR,4), round(lkBL,4), round(lkBR,4), round(float(lk3.mean()),5)])

        both_A, both_B, both_pairs = {}, {}, {}
        max_backprop_ham_A = 0.0
        sync_A_S = 0; sync_B_FRZ = 0; sync_B_notS = 0
        for pA in range(4):
            for pB in range(4):
                g = np.tile(crystal, (H, 1))
                g[hA] = np.roll(S_phases[pA], sA * W)
                g[hB] = np.roll(S_phases[pB], sB * W)
                tail = np.zeros((T_tail, H, N), dtype=np.uint8)
                ham_max = 0.0
                for t in range(T_sim):
                    hm = float(np.mean(g[hA] != histA_alone[pA][t]))
                    if hm > ham_max: ham_max = hm
                    if t >= T_sim - T_tail: tail[t - (T_sim - T_tail)] = g
                    g = step_torus_diode(g, mask30, hs_bg, cL_bg, cR_bg, Y_test, Y_side, W, rspec)
                max_backprop_ham_A = max(max_backprop_ham_A, ham_max)
                stA, _, lkAL, lkAR = classify_hex_seam(tail[:, hA, :], sA, W)
                stB, _, lkBL, lkBR = classify_hex_seam(tail[:, hB, :], sB, W)
                both_A[stA] = both_A.get(stA, 0) + 1
                both_B[stB] = both_B.get(stB, 0) + 1
                pk = f"A:{stA}|B:{stB}"
                both_pairs[pk] = both_pairs.get(pk, 0) + 1
                if pA == pB:
                    if stA == "S": sync_A_S += 1
                    if stB == "FROZEN": sync_B_FRZ += 1
                    if stB != "S": sync_B_notS += 1
                td3 = tail[:, d3_hexes, :]
                lk3 = np.zeros((len(d3_hexes), N), dtype=bool)
                for p in range(1, 17): lk3 |= np.all(td3[p:] == td3[:-p], axis=0)
                d3_min = min(d3_min, float(lk3.mean()))
                csv_rows.append([rname, rspec["kind"], "BOTH_A1_B1", pA, pB, stA, stB, round(ham_max,5), round(lkAL,4), round(lkAR,4), round(lkBL,4), round(lkBR,4), round(float(lk3.mean()),5)])

        rec = {
            "kind": rspec["kind"], "op": rspec["op"], "offsets": list(rspec["offsets"]),
            "shield_side_Y_plus": rspec["shield_side"],
            "fwd_drive_A1_B0_n4": {"A": fwd_drive_A, "B": fwd_drive_B},
            "rev_iso_A0_B1_n4": {
                "A": rev_iso_A, "B": rev_iso_B, "max_rev_ham_A": round(max_rev_ham_A0, 5),
                "A_sector1_lock_mean": round(float(np.mean(rev_A_lkL)), 5),
                "A_sector2_lock_mean": round(float(np.mean(rev_A_lkR)), 5),
            },
            "both_A1_B1_n16": {
                "A": both_A, "B": both_B, "pairs": both_pairs,
                "A_S_all16": both_A.get("S", 0), "B_FROZEN_all16": both_B.get("FROZEN", 0),
                "B_notS_all16": 16 - both_B.get("S", 0),
                "sync_A_S_of_4": sync_A_S, "sync_B_FROZEN_of_4": sync_B_FRZ, "sync_B_notS_of_4": sync_B_notS,
                "max_backprop_ham_on_A": round(max_backprop_ham_A, 5),
            },
            "d3_cladding_lock_min": round(d3_min, 5),
        }
        out_data["rules"][rname] = rec
        print(f"  {rname:20s} [{rspec['kind'][:6]}] | FWD A={fwd_drive_A} B={fwd_drive_B} | REV A={rev_iso_A} maxHamA={max_rev_ham_A0:.5f}")
        print(f"      BOTH(n=16): A_S={both_A.get('S',0):2d}/16 B_FRZ={both_B.get('FROZEN',0):2d}/16 B_notS={16-both_B.get('S',0):2d}/16 | backpropA={max_backprop_ham_A:.5f} | d3={d3_min:.5f} | B={both_B}")

    out_json = OUT_DIR / "exp1_one_way_diode.json"
    with open(out_json, "w") as f: json.dump(out_data, f, indent=2)
    out_csv = OUT_DIR / "exp1_diode_phase_matrix.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "kind", "test", "pA", "pB", "class_A", "class_B", "max_backprop_ham_A", "A_sec1_lk", "A_sec2_lk", "B_sec5_lk", "B_sec0_lk", "d3_lock"])
        w.writerows(csv_rows)
    print(f"\nElapsed: {time.time()-t0:.1f}s | Saved: {out_json} & {out_csv}")

if __name__ == "__main__":
    main()
