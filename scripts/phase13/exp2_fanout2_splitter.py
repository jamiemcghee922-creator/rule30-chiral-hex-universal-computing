#!/usr/bin/env python3
"""
Phase 13, Experiment 2: In-Lattice Fan-Out = 2 Splitter
=======================================================
Author: Jamie McGhee (private offline Rule 30 / Hexfield research)

Pure 2-state {0, 1} Rule 30 / Rule 86 hard mode on a 12x12 torus (H=144,
288/288 live native 3-arm XOR/MAJ Y-junctions, W=48, zero spoke-rotation rolls, zero
Python signal readers or clocks, zero disabled junctions).

Proves that a single S breather source (hSrc) cleanly splits in-lattice
to drive TWO independent downstream NOR gates simultaneously:
  G_top = NOR(Src, B_top) -> hOut_top
  G_bot = NOR(Src, B_bot) -> hOut_bot
with d_wall >= 2 verified safe pitch, 0.000000 every-tick back-propagation
into hSrc, hB_top, hB_bot, 0.000000 branch-to-branch crosstalk, and
1.00000 every-tick bulk d >= 3 crystal integrity across ALL 8 truth-table
rows (Src, B_top, B_bot) in {0, 1}^3 x 16 strength-2 OA(16, 5, 4, 2) phase
trials = 128 trials.
"""

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hexfield_core as hc


def balanced_phases_16(n_axes: int) -> list:
    mul = [
        [0, 0, 0, 0],
        [0, 1, 2, 3],
        [0, 2, 3, 1],
        [0, 3, 1, 2],
    ]
    rows = []
    for a in range(4):
        for b in range(4):
            cols = [a, b, a ^ b, a ^ mul[2][b], a ^ mul[3][b]]
            rows.append(tuple(cols[:n_axes]))
    for j in range(n_axes):
        cnt = [sum(1 for r in rows if r[j] == v) for v in range(4)]
        assert cnt == [4, 4, 4, 4]
    for j1 in range(n_axes):
        for j2 in range(j1 + 1, n_axes):
            assert len({(r[j1], r[j2]) for r in rows}) == 16
    return rows


def build_fanout2_circuit():
    L, W = 12, 48
    N = 6 * W
    H, hid, yp, ym, adj = hc.build_torus(L)
    y_all = yp + ym
    assert len(y_all) == 288

    def yp_tr(q, r):
        return ((hid(q, r), 1), (hid(q + 1, r), 3), (hid(q, r + 1), 5))

    def ym_tr(q, r):
        return ((hid(q, r), 2), (hid(q, r + 1), 0), (hid(q - 1, r + 1), 4))

    hSrc = hid(0, 5)
    hB_top, hOut_top = hid(6, 3), hid(8, 3)
    hB_bot, hOut_bot = hid(6, 7), hid(8, 7)

    trunk = [hid(0, 4), hid(1, 4), hid(2, 4)]
    b_top = [hid(3, 3), hid(4, 2)]
    w_top = [hid(5, 2), hid(6, 2), hid(7, 2), hid(8, 2)]
    b_bot = [hid(2, 5), hid(2, 6), hid(3, 6), hid(4, 6)]
    w_bot = [hid(5, 6), hid(6, 6), hid(7, 6), hid(8, 6)]

    # Verify d_wall >= 2 between TOP branch (b_top+w_top+hB_top+hOut_top) and BOT branch (b_bot+w_bot+hB_bot+hOut_bot)
    top_set = set(b_top + w_top + [hB_top, hOut_top])
    bot_set = set(b_bot + w_bot + [hB_bot, hOut_bot])
    d_from_top = hc.bfs_dist(adj, top_set)
    min_branch_sep = min(d_from_top[h] for h in bot_set)
    assert min_branch_sep >= 2, f"Branch separation < 2: {min_branch_sep}"

    core = [
        # Trunk: hSrc=(0,5) -> (0,4) -> (1,4) -> (2,4)
        (ym_tr(0, 4), 5, (True, False, False), "xor"),
        (yp_tr(0, 4), 0, (False, True, False), "xor"),
        (yp_tr(1, 4), 0, (False, True, False), "xor"),
        (yp_tr(0, 5), 0, (False, True, False), "xor"),
        (ym_tr(0, 5), 0, (False, True, False), "xor"),
        (yp_tr(11, 5), 0, (True, False, False), "xor"),
        (ym_tr(1, 4), 0, (False, True, False), "xor"),
        (ym_tr(1, 5), 0, (False, True, False), "xor"),
        (ym_tr(1, 3), 0, (False, True, False), "xor"),
        (ym_tr(2, 3), 0, (False, True, False), "xor"),

        # Branch TOP: (2,4) -> (3,3) -> (4,2) -> w_top=[(5,2)..(8,2)] -> hOut_top=(8,3)
        (ym_tr(3, 3), 0, (True, False, False), "xor"),
        (yp_tr(2, 3), 0, (True, False, False), "maj"),
        (ym_tr(4, 2), 0, (True, False, False), "xor"),
        (yp_tr(3, 2), 0, (True, False, False), "maj"),
        (yp_tr(4, 2), 0, (False, True, False), "xor"),
        (yp_tr(5, 2), 0, (False, True, False), "xor"),
        (ym_tr(6, 2), 0, (True, False, False), "xor"),
        (yp_tr(6, 2), 0, (False, True, False), "xor"),
        (yp_tr(6, 3), 0, (False, True, True), "xor"),
        (ym_tr(7, 2), 0, (False, True, False), "xor"),
        (yp_tr(5, 3), 0, (False, False, True), "xor"),
        (ym_tr(6, 3), 0, (False, True, False), "xor"),
        (yp_tr(7, 2), 0, (False, True, False), "xor"),
        (ym_tr(5, 1), 0, (False, True, False), "xor"),
        (ym_tr(6, 1), 0, (False, True, False), "xor"),
        (ym_tr(7, 1), 0, (False, True, False), "xor"),
        (ym_tr(8, 1), 0, (False, True, False), "xor"),
        (ym_tr(8, 2), 8, (False, True, False), "xor"),
        (yp_tr(8, 2), 0, (False, True, False), "xor"),  # Ys_O_top: strictly XOR

        # Branch BOT: (2,4) -> (2,5) -> (2,6) -> (3,6) -> (4,6) -> w_bot=[(5,6)..(8,6)] -> hOut_bot=(8,7)
        (ym_tr(2, 4), 0, (False, True, False), "xor"),
        (ym_tr(2, 5), 0, (False, True, False), "xor"),
        (yp_tr(2, 6), 0, (False, True, False), "xor"),
        (yp_tr(3, 6), 0, (False, True, False), "xor"),
        (yp_tr(4, 6), 0, (False, True, False), "xor"),
        (yp_tr(5, 6), 0, (False, True, False), "xor"),
        (ym_tr(6, 6), 0, (True, False, False), "xor"),
        (yp_tr(6, 6), 0, (False, True, False), "xor"),
        (yp_tr(6, 7), 0, (False, True, True), "xor"),
        (ym_tr(7, 6), 0, (False, True, False), "xor"),
        (yp_tr(5, 7), 0, (False, False, True), "xor"),
        (ym_tr(6, 7), 0, (False, True, False), "xor"),
        (yp_tr(7, 6), 0, (False, True, False), "xor"),
        (ym_tr(3, 5), 0, (False, True, False), "xor"),
        (ym_tr(4, 5), 0, (False, True, False), "xor"),
        (ym_tr(5, 5), 0, (False, True, False), "xor"),
        (ym_tr(6, 5), 0, (False, True, False), "xor"),
        (ym_tr(7, 5), 0, (False, True, False), "xor"),
        (ym_tr(8, 5), 0, (False, True, False), "xor"),
        (yp_tr(2, 5), 0, (False, True, False), "xor"),
        (ym_tr(8, 6), 8, (False, True, False), "xor"),
        (yp_tr(8, 6), 0, (False, True, False), "xor"),  # Ys_O_bot: strictly XOR
    ]

    trs = [o[0] for o in core]
    assert len(trs) == len(set(trs))

    wire_set = set(trunk + b_top + w_top + b_bot + w_bot)
    io_set = {hSrc, hB_top, hOut_top, hB_bot, hOut_bot}
    used = set(trs)
    ops = list(core)
    n_sinks = 0
    for tr in y_all:
        if tr in used:
            continue
        hs = {tr[0][0], tr[1][0], tr[2][0]}
        if len(hs & wire_set) == 1 and len(hs & io_set) == 0:
            ops.append((tr, 0, (True, True, True), "maj"))
            used.add(tr)
            n_sinks += 1

    for tr, d, wm, op in ops:
        assert any(wm), f"Forbidden disabled junction: {tr}"
        assert op in ("xor", "maj")
        if tr in (yp_tr(8, 2), yp_tr(8, 6)):
            assert op == "xor", f"Ys_O* must be strictly XOR: {tr}"

    spec = [o[0] for o in ops]
    y_bg = [tr for tr in y_all if tr not in spec]
    hc.assert_exact_partition([y_bg, spec], H, 288)
    hs_bg, cL_bg, cR_bg = hc.make_y_arrays(y_bg, W, 0)
    dist_all = hc.bfs_dist(adj, wire_set | io_set)
    bulk_h = [h for h in range(H) if dist_all[h] >= 3]

    alt_m = hc.make_alt_mask(W)
    s24 = (30, 30, 86, 30, 86, 30)
    sm_s24 = hc.make_sector_mask(W, s24)
    msk = np.tile(alt_m, (H, 1))
    for h in wire_set:
        msk[h, :] = sm_s24
    for h in b_top + b_bot:
        msk[h, :] = True
    msk[hid(4, 2), :] = False  # Rule 86 chiral turn seam 2 -> seam 1

    return {
        "L": L, "W": W, "N": N, "H": H,
        "msk": msk, "alt_m": alt_m,
        "hs_bg": hs_bg, "cL_bg": cL_bg, "cR_bg": cR_bg,
        "ops": ops, "n_sinks": n_sinks, "bulk_h": bulk_h,
        "min_branch_sep": min_branch_sep,
        "ports": {
            "hSrc": hSrc, "hB_top": hB_top, "hOut_top": hOut_top,
            "hB_bot": hB_bot, "hOut_bot": hOut_bot,
        },
        "top_wire": b_top + w_top,
        "bot_wire": b_bot + w_bot,
    }


def main():
    t0 = time.time()
    circ = build_fanout2_circuit()
    L, W, N, H = circ["L"], circ["W"], circ["N"], circ["H"]
    msk, alt_m = circ["msk"], circ["alt_m"]
    hs_bg, cL_bg, cR_bg = circ["hs_bg"], circ["cL_bg"], circ["cR_bg"]
    ops, bulk_h = circ["ops"], circ["bulk_h"]
    p = circ["ports"]
    top_wire, bot_wire = circ["top_wire"], circ["bot_wire"]

    crystal = np.array([i % 2 for i in range(N)], dtype=np.uint8)
    inv_crystal = (1 - crystal).astype(np.uint8)
    S_phases = hc.get_breather_phases("000010010111", W)

    oa = balanced_phases_16(5)  # (p_src, p_bt, p_bb, p_ot, p_ob)
    T_sim = 700
    summary_rows = []

    print(
        f"Exp 2 Fan-Out=2 Splitter on {L}x{L} (288/288 live, ops={len(ops)}, "
        f"MAJ_sinks={circ['n_sinks']}, bulk_d3={len(bulk_h)}, min_branch_sep={circ['min_branch_sep']})"
    )

    for src in (0, 1):
        for bt in (0, 1):
            for bb in (0, 1):
                exp_t = 0 if (src or bt) else 1
                exp_b = 0 if (src or bb) else 1
                label = f"{src},{bt},{bb}"
                cnt_t = {"S": 0, "FROZEN_010101": 0, "FROZEN_101010": 0, "CHAOS_p1": 0, "CHAOS_pNone": 0}
                cnt_b = {"S": 0, "FROZEN_010101": 0, "FROZEN_101010": 0, "CHAOS_p1": 0, "CHAOS_pNone": 0}
                n_pass = 0
                case_max_bp = 0.0
                case_min_blk = 1.0
                case_max_xtalk = 0.0

                for run_idx, (p_s, p_bt, p_bb, p_ot, p_ob) in enumerate(oa):
                    g = np.tile(crystal, (H, 1))
                    if src:
                        g[p["hSrc"]] = S_phases[p_s].copy()
                    if bt:
                        g[p["hB_top"]] = S_phases[p_bt].copy()
                    if bb:
                        g[p["hB_bot"]] = S_phases[p_bb].copy()
                    g[p["hOut_top"]] = S_phases[p_ot].copy()
                    g[p["hOut_bot"]] = S_phases[p_ob].copy()

                    refs = {
                        p["hSrc"]: g[p["hSrc"]].copy(),
                        p["hB_top"]: g[p["hB_top"]].copy(),
                        p["hB_bot"]: g[p["hB_bot"]].copy(),
                    }
                    max_bp = 0.0
                    min_blk = 1.0
                    max_xtalk = 0.0
                    tail_t = np.zeros((32, N), dtype=np.uint8)
                    tail_b = np.zeros((32, N), dtype=np.uint8)

                    for t in range(T_sim):
                        g = hc.step_torus_ops(g, msk, hs_bg, cL_bg, cR_bg, ops, W)
                        blk = float(np.mean(g[bulk_h] == crystal))
                        if blk < min_blk:
                            min_blk = blk
                        for h_in in refs:
                            refs[h_in] = hc.step_1d_alt(refs[h_in], alt_m)
                            bp = float(np.mean(g[h_in] != refs[h_in]))
                            if bp > max_bp:
                                max_bp = bp
                        # Crosstalk check on asymmetric single-branch cases:
                        if src == 0 and bt == 1 and bb == 0:
                            xt = float(np.mean(g[bot_wire] != crystal))
                            if xt > max_xtalk:
                                max_xtalk = xt
                        if src == 0 and bt == 0 and bb == 1:
                            xt = float(np.mean(g[top_wire] != crystal))
                            if xt > max_xtalk:
                                max_xtalk = xt
                        if t >= T_sim - 32:
                            idx = t - (T_sim - 32)
                            tail_t[idx] = g[p["hOut_top"]]
                            tail_b[idx] = g[p["hOut_bot"]]

                    assert max_bp == 0.0, f"Back-prop violation on ({label}) run {run_idx}: {max_bp}"
                    assert min_blk == 1.0, f"Bulk violation on ({label}) run {run_idx}: {min_blk}"
                    assert max_xtalk == 0.0, f"Crosstalk violation on ({label}) run {run_idx}: {max_xtalk}"

                    c_t = hc.classify_hex_seam_z2(tail_t, 0, W, crystal, inv_crystal)[0]
                    c_b = hc.classify_hex_seam_z2(tail_b, 0, W, crystal, inv_crystal)[0]
                    cnt_t[c_t] = cnt_t.get(c_t, 0) + 1
                    cnt_b[c_b] = cnt_b.get(c_b, 0) + 1
                    ok_t = (c_t == "S") if exp_t == 1 else (c_t != "S")
                    ok_b = (c_b == "S") if exp_b == 1 else (c_b != "S")
                    if ok_t and ok_b:
                        n_pass += 1
                    if max_bp > case_max_bp:
                        case_max_bp = max_bp
                    if min_blk < case_min_blk:
                        case_min_blk = min_blk
                    if max_xtalk > case_max_xtalk:
                        case_max_xtalk = max_xtalk

                srow = {
                    "case": label, "expected_top": exp_t, "expected_bot": exp_b,
                    "pass": n_pass, "total": len(oa),
                    "top_S": cnt_t["S"], "top_CHAOS_p1": cnt_t["CHAOS_p1"], "top_CHAOS_pNone": cnt_t["CHAOS_pNone"],
                    "bot_S": cnt_b["S"], "bot_CHAOS_p1": cnt_b["CHAOS_p1"], "bot_CHAOS_pNone": cnt_b["CHAOS_pNone"],
                    "max_bp": f"{case_max_bp:.6f}",
                    "max_crosstalk": f"{case_max_xtalk:.6f}",
                    "min_bulk_d3": f"{case_min_blk:.5f}",
                }
                summary_rows.append(srow)
                print(
                    f"  ({label}) -> ({exp_t},{exp_b}) | {n_pass}/{len(oa)} | "
                    f"top[S={cnt_t['S']},C1={cnt_t['CHAOS_p1']}] bot[S={cnt_b['S']},C1={cnt_b['CHAOS_p1']}] | "
                    f"bp={case_max_bp:.6f} xtalk={case_max_xtalk:.6f} blk={case_min_blk:.5f}"
                )

    tot_pass = sum(r["pass"] for r in summary_rows)
    tot_runs = sum(r["total"] for r in summary_rows)
    elapsed = round(time.time() - t0, 2)
    print(f"Exp 2 TOTAL: {tot_pass}/{tot_runs} ({100.0 * tot_pass / tot_runs:.2f}%) in {elapsed}s")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_json = {
        "experiment": "Exp 2: In-Lattice Fan-Out = 2 Splitter",
        "lattice": {
            "L": L, "W": W, "H": H, "live_junctions": 288,
            "specialized_ops": len(ops), "maj_sinks": circ["n_sinks"],
            "bulk_d3": len(bulk_h), "min_branch_sep": circ["min_branch_sep"],
        },
        "T_sim": T_sim,
        "total_pass": tot_pass,
        "total_runs": tot_runs,
        "summary": summary_rows,
    }
    (data_dir / "exp2_fanout2_splitter.json").write_text(json.dumps(out_json, indent=2) + "\n")

    with (data_dir / "exp2_fanout2_splitter.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "case", "expected_top", "expected_bot", "pass", "total",
            "top_S", "top_CHAOS_p1", "top_CHAOS_pNone",
            "bot_S", "bot_CHAOS_p1", "bot_CHAOS_pNone",
            "max_bp", "max_crosstalk", "min_bulk_d3",
        ])
        w.writeheader()
        for r in summary_rows:
            w.writerow(r)


if __name__ == "__main__":
    main()
