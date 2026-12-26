#!/usr/bin/env python3
"""
Phase 12 Figure Generator — 3 Publication-Clean PNGs (< 1.2 MB Combined)
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMGS = ROOT / "images"
IMGS.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.size": 8.5,
    "axes.titlesize": 9.3,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.4,
})


def make_fig1():
    d = json.loads((DATA / "exp1_unequal_delay_xor.json").read_text(encoding="utf-8"))
    p1a = d["part_1a_topology_and_relay_diagnosis"]
    p1b = d["part_1b_unequal_delay_xor_detectors"]
    topo = p1a["unequal_length_2path_topology_10x10"]
    diag = p1a["single_hop_frozen101010_relay_diagnosis_64_rules"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [0.95, 1.35]})

    # Panel 1: Unequal-length topology counts (log scale) + 64-rule static relay diagnosis callout
    keys = ["L0_L1", "L0_L2", "L1_L2", "L1_L3", "L2_L3"]
    xlbls = ["(0,1)", "(0,2)", "(1,2)", "(1,3)", "(2,3)"]
    d_vals = [topo[k]["distinct_seam_hits"] for k in keys]
    s_vals = [topo[k]["same_seam_ysplit_hits"] for k in keys]
    x = np.arange(len(keys))
    w = 0.36
    b1 = ax1.bar(x - w / 2, d_vals, width=w, color="#1f77b4", edgecolor="black", linewidth=0.7, label="Distinct-seam exits")
    b2 = ax1.bar(x + w / 2, [max(v, 0.5) for v in s_vals], width=w, color="#ff7f0e", edgecolor="black", linewidth=0.7, label="Same-seam Y_split")
    ax1.set_yscale("log")
    ax1.set_ylim(0.5, 90000)
    for i, v in enumerate(d_vals):
        ax1.text(x[i] - w / 2, v * 1.15, str(v), ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#104e8b")
    for i, v in enumerate(s_vals):
        if v == 0:
            b2[i].set_hatch("///")
            ax1.text(x[i] + w / 2, 0.62, "0", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#b22222")
        else:
            ax1.text(x[i] + w / 2, v * 1.15, str(v), ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#8b4500")
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlbls)
    ax1.set_xlabel("Unequal Path Lengths (L1, L2) [hops]")
    ax1.set_ylabel("Native 2-Path Pairs on 10×10 (log scale)")
    ax1.set_title("Exp 1a: Abundant Unequal-Length 2-Path Geometries\nYet 0/64 Rules Propagate FRZ_101010 Statically")
    ax1.legend(loc="upper left", frameon=True)
    ax1.grid(axis="y", alpha=0.3)
    ax1.text(
        0.28, 0.78,
        f"64-Rule 1-Hop FRZ_101010 Diagnosis:\n"
        f"Static (p1 > 0.99): {diag['static_p1_gt_0p99_count']}/64\n"
        f"Spreads chaos: {diag['spreads_to_other_seams_count']}/64\n"
        f"p1 lock range: [{diag['min_p1_lock']}, {diag['max_p1_lock']}]",
        transform=ax1.transAxes, ha="center", va="top", fontsize=7.1,
        bbox=dict(boxstyle="round,pad=0.3", fc="#fff5f5", ec="#b22222", lw=0.8),
    )

    # Panel 2: 6 Concrete Unequal-Length & Speed-Asymmetric Differential XOR Detectors
    archs = [
        "Direct_Plus_2Hop_30",
        "Direct_Plus_2Hop_s24",
        "SameSeam_Ysplit_1Hop_vs_2Hop_30",
        "SameSeam_Ysplit_1Hop_vs_2Hop_s24",
        "SameSeam_Ysplit_SpeedAsym_30_s24",
        "SameSeam_Ysplit_Chiral_s24_s24",
    ]
    albls = ["(0,2)\n30^6", "(0,2)\ns24", "Y_split (1,2)\n30^6", "Y_split (1,2)\ns24", "Y_split (1,1)\n30 vs s24", "Y_split (1,1)\ns24 vs s24"]
    fams = [
        ("S", "#1f77b4", "Input: S (want 100%)"),
        ("FROZEN_010101", "#2ca02c", "Input: FRZ_010101 (want 0%)"),
        ("FROZEN_101010", "#ff7f0e", "Input: FRZ_101010 (want 0%)"),
        ("CHAOS_p1", "#d62728", "Input: CHAOS_p1 (want 0%)"),
    ]
    x2 = np.arange(len(archs))
    w2 = 0.20
    for fi, (fn, col, _) in enumerate(fams):
        fvals = [p1b[a][fn]["ignited_pct"] for a in archs]
        bars = ax2.bar(x2 + (fi - 1.5) * w2, fvals, width=w2, color=col, edgecolor="black", linewidth=0.7)
        for ai, v in enumerate(fvals):
            if fn == "FROZEN_101010" and v > 0:
                bars[ai].set_hatch("///")
    ax2.text(3.0, 26.0, "0/4 on ALL\n(blocks S)", ha="center", va="center", fontsize=7.0, color="#b22222", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.22", fc="#fff5f5", ec="#b22222", lw=0.7))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(albls, fontsize=7.2)
    ax2.set_ylabel("Detector Wire Ignition Rate (%) [4 trials/family]")
    ax2.set_ylim(0, 144)
    ax2.set_title("Exp 1b: [In-Lattice Unclocked] Unequal-Length & Speed-Asymmetric XOR\n(0/6 Selective: 101010|010101 Seam Chaos Breaks Differential Cancellation)")
    handles2 = [Patch(facecolor=col, edgecolor="black", label=lab) for _, col, lab in fams]
    handles2.append(Patch(facecolor="#ffffff", edgecolor="black", hatch="///", label="Hatched = false FRZ_101010 ignition"))
    ax2.legend(handles=handles2, loc="upper right", frameon=True, fontsize=6.7)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 12 Exp 1 — Unequal-Length Delay-XOR Detectors & Z2 Relay-Ignition Obstruction (8×8 & 10×10)", fontsize=10.6, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig1_exp1_unequal_delay_xor.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig2():
    d = json.loads((DATA / "exp2_exact_extinction_and_clock.json").read_text(encoding="utf-8"))
    p2a = d["part_2a_exact_4of4_wire_extinction"]
    p2b = d["part_2b_i_native_maj_breather_clock_gate"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel 1: 4/4 Exact 0-Cell Wire Extinction Breakthrough (Exp 2a)
    cfgs = [
        ("Pure_30x6_Base8", "Pure 30^6\nBase8"),
        ("Mix_4_2_s24_FullSinks19_d0", "Mix42 s24\nd_inA=0 (Ph11)"),
        ("Mix_4_2_s24_FullSinks19_d23_8", "Mix42 s24\nd_h23=8"),
        ("Mix_4_2_s24_FullSinks19_dInA5", "Mix42 s24\nd_inA=5 (Ph12) ★"),
    ]
    x1 = np.arange(len(cfgs))
    xtals = [p2a[k]["diagnostic_source_reset_t160"]["mean_bus_crystal_pct_900"] for k, _ in cfgs]
    exacts = [p2a[k]["diagnostic_source_reset_t160"]["exact_ext_1500"] for k, _ in cfgs]
    cols = ["#7f7f7f", "#1f77b4", "#17becf", "#2ca02c"]
    bars = ax1.bar(x1, xtals, width=0.55, color=cols, edgecolor="black", linewidth=0.8)
    for i, (xt, ex) in enumerate(zip(xtals, exacts)):
        if ex < 4:
            bars[i].set_hatch("///")
        lbl = f"{xt:.3f}%\n({ex}/4 exact 0-cell)"
        col_t = "#006400" if ex == 4 else "#222222"
        ax1.text(x1[i], xt + 2.2, lbl, ha="center", va="bottom", fontsize=7.2, fontweight="bold" if ex == 4 else "normal", color=col_t)
    ax1.axhline(100.0, color="#555555", linestyle="--", linewidth=0.8, alpha=0.6)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([lbl for _, lbl in cfgs], fontsize=7.4)
    ax1.set_ylabel("Mean 4-Hop Bus Crystal Return (%) [1,152 cells]")
    ax1.set_ylim(0, 122)
    ax1.set_title("Exp 2a: [DIAGNOSTIC CONTROL t_cut=160, T=900 & 1500]\n4/4 Exact 0-Cell Full 4-Hop Extinction (bp=0.000000, blk=1.00000)")
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Native Breather-Clocked MAJ Delayed-Launch Gate (Exp 2b-i)
    gcases = [
        ("clk_OFF_hMid_S",       "clk OFF\nhMid = S\n(4 trials)"),
        ("clk_ON_hMid_FRZ01",    "clk ON\nhMid = FRZ01\n(4 trials)"),
        ("clk_ON_hMid_S",        "clk ON\nhMid = S\n(16 trials)"),
        ("clk_ON_hMid_FRZ10",    "clk ON\nhMid = FRZ10\n(16 trials)"),
        ("clk_ON_hMid_CHAOS_p1", "clk ON\nhMid = CHAOS_p1\n(16 trials)"),
    ]
    x2 = np.arange(len(gcases))
    pcts = [p2b[k]["w2_ignited_pct"] for k, _ in gcases]
    c2 = ["#2ca02c", "#2ca02c", "#1f77b4", "#ff7f0e", "#d62728"]
    b2 = ax2.bar(x2, pcts, width=0.55, color=c2, edgecolor="black", linewidth=0.8)
    for i, (k, _) in enumerate(gcases):
        ign = p2b[k]["w2_ignited"]
        nt = p2b[k]["n_trials"]
        tw = p2b[k]["mean_t_w2_ign"]
        lbl = f"{ign}/{nt}\n(t={tw}t)" if tw is not None else f"{ign}/{nt}\n(HELD SILENT)"
        ax2.text(x2[i], pcts[i] + 2.5, lbl, ha="center", va="bottom", fontsize=7.1, fontweight="bold",
                 color="#006400" if ign == 0 else "#1a1a1a")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([lbl for _, lbl in gcases], fontsize=7.2)
    ax2.set_ylabel("Stage-2 Wire (hW2) Ignition Rate (%)")
    ax2.set_ylim(0, 126)
    ax2.set_title("Exp 2b-i: [In-Lattice, ZERO Python Clock] Native MAJ Clock Gate\n(Holds Stage 2 Off Until t_clk=143.5t; Launches hMid=S at 193.0t)")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 12 Exp 2 — 4/4 Exact 0-Cell Damp-Fuse Wire & Native Breather-Clocked MAJ Stage Gate (8×8, 128 Live)", fontsize=10.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig2_exp2_exact_extinction_and_clock.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig3():
    d = json.loads((DATA / "exp3_cascade_phase12.json").read_text(encoding="utf-8"))
    res = d["results"]
    clk = res["Phase12_BreatherClocked_MAJ_12x12"]
    unc = res["Unclocked_Baseline_12x12"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.25, 1.0]})

    # Panel 1: All 5 Truth-Table Cases Pass Rate (Clocked vs Unclocked contrast)
    cases = [
        ("NOR_NOR_0_0_0_exp0",          "NOR_NOR(0,0;0)\nexp 0 [ff 64]"),
        ("NOR_NOR_1_0_0_exp1",          "NOR_NOR(1,0;0)\nexp 1 [OA64]"),
        ("NOR_NOR_0_1_0_exp1",          "NOR_NOR(0,1;0)\nexp 1 [OA64]"),
        ("NOR_NOR_1_1_0_exp1",          "NOR_NOR(1,1;0)\nexp 1 [OA64-5]"),
        ("NOR_NOR_1_0_1_exp0_hB2_live", "NOR_NOR(1,0;1)\nexp 0 hB2 [OA64-5]"),
    ]
    x1 = np.arange(len(cases))
    clk_pct = [clk[k]["pass_pct"] for k, _ in cases]
    bars1 = ax1.bar(x1, clk_pct, width=0.55, color="#2ca02c", edgecolor="black", linewidth=0.85,
                    label="Phase 12 Breather-Clocked MAJ (320/320 = 100%)")
    for i, (k, _) in enumerate(cases):
        p = clk[k]["pass"]
        n = clk[k]["n_trials"]
        w2i = clk[k]["w2_ignited"]
        ax1.text(x1[i], 102.0, f"{p}/{n} PASS\n(w2_ign={w2i}/{n})", ha="center", va="bottom",
                 fontsize=7.0, fontweight="bold", color="#006400")
    ax1.set_xticks(x1)
    ax1.set_xticklabels([lbl for _, lbl in cases], fontsize=7.1)
    ax1.set_ylabel("Truth-Table Pass Rate (%)")
    ax1.set_ylim(0, 138)
    ax1.set_title("Exp 3: [100% All-In-Lattice, ZERO Python Clock] 12×12 2-Stage NOR->NOR\n(288/288 Live; bp_A1=bp_B1=bp_B2=bp_Clk=0.000000; blk=1.00000)")
    ax1.legend(loc="upper center", frameon=True)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Direct Contrast — Unclocked Race vs Breather-Clocked Delayed Launch Timing
    cats = ["Unclocked\n(0,0;0)\npass=0/16", "Unclocked\n(1,0;0)\npass=64/64", "Clocked MAJ\n(0,0;0)\npass=64/64", "Clocked MAJ\n(1,0;0)\npass=64/64"]
    t_vals = [
        unc["NOR_NOR_0_0_0_exp0"]["mean_t_w2_ign"],
        unc["NOR_NOR_1_0_0_exp1"]["mean_t_w2_ign"],
        clk["NOR_NOR_0_0_0_exp0"]["mean_t_w2_ign"],
        0.0,
    ]
    c2 = ["#d62728", "#ff7f0e", "#1f77b4", "#2ca02c"]
    x2 = np.arange(len(cats))
    b2 = ax2.bar(x2, t_vals, width=0.55, color=c2, edgecolor="black", linewidth=0.8)
    ax2.axhline(148.5, color="#8b4500", linestyle="--", linewidth=1.1, label="Clock arrival at clk_end (148.5t)")
    ax2.text(0, 8, "t=1.0t\n(race!)", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#b22222")
    ax2.text(1, 8, "t=1.0t\n(race!)", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#8b4500")
    ax2.text(2, 294.75 + 8, "t=294.75t\n(clean launch)", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#104e8b")
    ax2.text(3, 12, "0/64 ign\n(HELD SILENT!\nseam 1 drained)", ha="center", va="bottom", fontsize=7.1, fontweight="bold", color="#006400",
             bbox=dict(boxstyle="round,pad=0.22", fc="#f0fff0", ec="#006400", lw=0.7))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=7.2)
    ax2.set_ylabel("Mean Stage-2 Wire (w2[0]) Ignition Tick (t)")
    ax2.set_ylim(0, 355)
    ax2.set_title("Race Elimination: Unclocked (t=1.0t) vs Breather-Clocked MAJ\n(Stage 1 Kills hMid & Drains Seam 1 Before t_w2=294.75t)")
    ax2.legend(loc="upper left", frameon=True)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 12 Exp 3 — 320/320 (100%) All-In-Lattice Zero-Roll 2-Stage NOR->NOR Cascade Breakthrough (12×12)", fontsize=10.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig3_exp3_cascade_phase12.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
