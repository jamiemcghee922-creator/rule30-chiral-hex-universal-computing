#!/usr/bin/env python3
"""
Phase 11 Figure Generator (Publication-Clean, Combined PNGs < 1.2 MB)
=====================================================================
Generates:
  - images/fig1_exp1_full_damp_fuse.png
  - images/fig2_exp2_delay_xor_detector.png
  - images/fig3_exp3_cascade_integration.png
All 0% / falsified / stuck-at bars are explicitly hatched and labeled;
diagnostic controls are visually separated from strictly in-lattice runs.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMGS = ROOT / "images"
IMGS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.4,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 8.6,
    "legend.fontsize": 7.4,
    "figure.dpi": 140,
})


def make_fig1():
    d = json.loads((DATA / "exp1_full_damp_fuse.json").read_text(encoding="utf-8"))
    feat = d["featured_configurations"]

    keys = [
        "Pure_30x6_Base8",
        "Mix_4_2_alt_Base8",
        "Mix_4_2_alt_InterHop10",
        "Mix_4_2_alt_FullSinks19",
        "Mix_5_1_sec2_FullSinks19",
        "Mix_4_2_s24_FullSinks19",
        "Mix_3_3_s125_FullSinks19",
        "Mix_2_4_s1245_FullSinks19",
    ]
    lbls = [
        "Pure 30^6\n(8d)",
        "Mix42 alt\n(8d)",
        "Mix42 alt\n(10d)",
        "Mix42 alt\n(19s)",
        "Mix51 s2\n(19s)",
        "Mix42 s24\n(19s) ★",
        "Mix33 s125\n(19s)",
        "Mix24 s1245\n(19s)",
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0), gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Panel 1: [DIAGNOSTIC CONTROL] Mean 4-Hop Bus Crystal Return (%) at t=900 after t_cut=160
    xtal_pct = [feat[k]["diagnostic_source_reset_t160"]["mean_bus_crystal_pct"] for k in keys]
    ext_cnt = [feat[k]["diagnostic_source_reset_t160"]["exact_full_4hop_crystal_ext"] for k in keys]
    x = np.arange(len(keys))
    cols = ["#7f7f7f", "#ff7f0e", "#ff9896", "#1f77b4", "#17becf", "#2ca02c", "#9467bd", "#8c564b"]
    bars = ax1.bar(x, xtal_pct, width=0.62, color=cols, edgecolor="black", linewidth=0.8)
    for i, (pct, ec) in enumerate(zip(xtal_pct, ext_cnt)):
        if ec == 0:
            bars[i].set_hatch("///")
        tag = f"{pct:.2f}%\n({ec}/4 exact)"
        ax1.text(x[i], pct + 1.8, tag, ha="center", va="bottom", fontsize=6.6,
                 color="#1b5e20" if i == 5 else "#222222", fontweight="bold" if i == 5 else "normal")
    ax1.axhline(100.0, color="#1b5e20", linestyle="--", linewidth=0.8, alpha=0.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls)
    ax1.set_ylabel("Mean 4-Hop Bus Crystal Return (%) [1,152 cells]")
    ax1.set_ylim(0, 130)
    ax1.set_title("Exp 1b: [DIAGNOSTIC CONTROL t_cut=160, T=900]\n4-Hop Self-Extinction (All 8 Pass Prod NOT 20/20, bp=0.000000)")
    handles1 = [
        Patch(facecolor="#2ca02c", edgecolor="black", label="Exact 0-cell 4-hop extinction achieved (unhatched)"),
        Patch(facecolor="#d9d9d9", edgecolor="black", hatch="///", label="0/4 exact 0-cell full-bus extinction (hatched)"),
    ]
    ax1.legend(handles=handles1, loc="upper left", frameon=True, fontsize=6.9)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Per-Hop Residual Hamming Distance to 010101 Crystal (Hops 0-3)
    hops = np.arange(4)
    compare = [
        ("Pure_30x6_Base8",          "Pure 30^6 (8d): 50.35% xtal",      "#7f7f7f", "o--"),
        ("Mix_4_2_alt_InterHop10",   "Phase 10 Mix42_alt (10d): 61.39%", "#d62728", "s-."),
        ("Mix_4_2_alt_FullSinks19",  "Mix42_alt + Sinks (19s): 77.56%",  "#1f77b4", "^-"),
        ("Mix_5_1_sec2_FullSinks19", "Mix51_sec2 + Sinks (19s): 93.82%", "#17becf", "D-"),
        ("Mix_4_2_s24_FullSinks19",  "Mix42_s24 + Sinks (19s): 99.96%",  "#2ca02c", "*-"),
    ]
    for ck, clab, ccol, mfmt in compare:
        hams = [h * 100.0 for h in feat[ck]["diagnostic_source_reset_t160"]["mean_hop_ham_to_crystal"]]
        ax2.plot(hops, hams, mfmt, color=ccol, linewidth=2.0, markersize=6.5, label=clab)
    ax2.set_xticks(hops)
    ax2.set_xticklabels(["Hop 0\n(1,1)", "Hop 1\n(2,1)", "Hop 2\n(3,1)", "Hop 3\n(4,1)"])
    ax2.set_ylabel("Mean Residual Hamming vs 010101 (%)")
    ax2.set_ylim(-3.0, 86)
    ax2.set_title("Exp 1b: [DIAGNOSTIC CONTROL] Per-Hop Residual Defect\n(Mix42_s24 Drains to [0, 1, 1, 0] Cells of 1,152)")
    ax2.legend(loc="upper left", frameon=True, fontsize=6.8, ncol=1)
    ax2.grid(True, alpha=0.3)

    fig.suptitle("Phase 11 Exp 1 — Full 4-Hop Self-Extinguishing Wire via Asymmetric MAJ Cladding Echo Sinks (8×8, 128 Live)", fontsize=10.8, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig1_exp1_full_damp_fuse.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig2():
    d = json.loads((DATA / "exp2_delay_xor_detector.json").read_text(encoding="utf-8"))
    p2a = d["part_2a_rule_and_topology_obstructions"]
    p2b = d["part_2b_differential_xor_detectors"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0), gridspec_kw={"width_ratios": [0.95, 1.35]})

    # Panel 1: Exact Rule-Space & 10x10 Lattice-Topology Obstruction Counts
    topo = p2a["native_2path_symmetry_10x10"]
    cats = [
        "Single-Hex\n(30/86)^6\nSelective",
        "k=1 distinct\nseam transl.",
        "k=1 distinct\nseam mirror",
        "k=2 distinct\nseam transl.",
        "k=2 distinct\nseam mirror",
        "k=1 same-seam\nY_split transl.",
        "k=2 same-seam\nY_split transl.",
    ]
    vals = [
        p2a["exhaustive_64_rule_selective_hits"],
        topo["k_1"]["distinct_seam_exits"]["translationally_identical_hits"],
        topo["k_1"]["distinct_seam_exits"]["mirror_symmetric_hits"],
        topo["k_2"]["distinct_seam_exits"]["translationally_identical_hits"],
        topo["k_2"]["distinct_seam_exits"]["mirror_symmetric_hits"],
        topo["k_1"]["same_seam_ysplit_fanout"]["translationally_identical_hits"],
        topo["k_2"]["same_seam_ysplit_fanout"]["translationally_identical_hits"],
    ]
    x1 = np.arange(len(cats))
    c1 = ["#d62728", "#d62728", "#ff7f0e", "#d62728", "#ff7f0e", "#1f77b4", "#d62728"]
    b1 = ax1.bar(x1, vals, width=0.56, color=c1, edgecolor="black", linewidth=0.8)
    for i, v in enumerate(vals):
        if v == 0:
            b1[i].set_hatch("///")
            lbl = "0/64" if i == 0 else "0 hits"
            ax1.text(x1[i], 0.18, lbl, ha="center", va="bottom", fontsize=6.4, color="#b22222", fontweight="bold", rotation=90)
        else:
            note = "same-seam" if i == 5 else "mirror"
            ax1.text(x1[i], v + 0.18, f"{v} hits\n({note})", ha="center", va="bottom", fontsize=6.6, color="#7a3b00", fontweight="bold")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(cats, fontsize=6.3)
    ax1.set_ylabel("Count of Native Geometries / Rules")
    ax1.set_ylim(0, 8.2)
    ax1.set_title("Exp 2a: Rule & Lattice-Topology Obstructions\n(Distinct-seam transl. = 0; same-seam Y_split k=1 = 6)")
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Strictly In-Lattice 2-Path Differential 3-Arm XOR Detector Suite
    archs = [
        "Direct_Plus_1Hop_DelayXOR_30",
        "Direct_Plus_1Hop_DelayXOR_alt",
        "Twin_1Hop_MirrorXOR_30_86",
        "Twin_1Hop_MirrorXOR_alt_alt",
        "SameSeam_Ysplit_DiffXOR_30_86",
        "SameSeam_Ysplit_Identical_30_30",
    ]
    albls = ["Direct+1Hop\nRule 30", "Direct+1Hop\nalt_m", "Twin Mirror\n30 vs 86", "Twin Mirror\nalt vs alt", "Y_split\n30 vs 86", "Y_split\n30 vs 30"]
    fams = [
        ("S", "#1f77b4", "Input: S (want 100%)"),
        ("FROZEN_010101", "#2ca02c", "Input: FRZ_010101 (want 0%)"),
        ("FROZEN_101010", "#ff7f0e", "Input: FRZ_101010 (want 0%)"),
        ("CHAOS_p1", "#d62728", "Input: CHAOS_p1 (want 0%)"),
    ]
    x2 = np.arange(len(archs))
    w = 0.20
    for fi, (fn, col, _) in enumerate(fams):
        fvals = [p2b[a][fn]["ignited_pct"] for a in archs]
        bars = ax2.bar(x2 + (fi - 1.5) * w, fvals, width=w, color=col, edgecolor="black", linewidth=0.7)
        for ai, v in enumerate(fvals):
            if fn == "FROZEN_101010" and v > 0:
                bars[ai].set_hatch("///")
            if fn == "S" and v == 0:
                bars[ai].set_hatch("///")
    ax2.text(3.0, 30.0, "0/4\nblocks S", ha="center", va="center", fontsize=7.0, color="#b22222", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.2", fc="#fff5f5", ec="#b22222", lw=0.7))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(albls)
    ax2.set_ylabel("Detector Wire Ignition Rate (%) [4 trials/family]")
    ax2.set_ylim(0, 142)
    ax2.set_title("Exp 2b: [In-Lattice Unclocked] 2-Path Differential 3-Arm XOR\n(0/6 Selective: identical same-seam Y_split cancels S too)")
    handles2 = [Patch(facecolor=col, edgecolor="black", label=lab) for _, col, lab in fams]
    handles2.append(Patch(facecolor="#ffffff", edgecolor="black", hatch="///", label="Hatched = false FRZ_101010 ignition or failed S"))
    ax2.legend(handles=handles2, loc="upper right", frameon=True, fontsize=6.7)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 11 Exp 2 — 2-Path Delay-XOR Detector Screen & Exact Lattice Symmetry Obstruction (8×8 & 10×10)", fontsize=10.8, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig2_exp2_delay_xor_detector.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig3():
    d = json.loads((DATA / "exp3_cascade_integration.json").read_text(encoding="utf-8"))
    p3a = d["part_3a_unclocked_10x10_cascade"]
    p3b = d["part_3b_diagnostic_w2_quench"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.1), gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Panel 1: Strictly In-Lattice Unclocked 10x10 2-Stage NOR->NOR Head-to-Head
    archs = ["Baseline_30x6_Cascade", "Phase10_Mix42_alt_Cascade", "Phase11_DampFuse_s24_Cascade"]
    albls = ["Baseline 30^6\n(18d, Stuck-0)", "Phase 10 Mix42_alt\n(18d, Stuck-1)", "Phase 11 DampFuse s24\n(38s, Stuck-0, w2 Fast)"]
    cases = [
        ("NOR_NOR_0_0_0_exp0", "#2ca02c", "NOR_NOR(0,0;0) exact 16 (pM, pO)"),
        ("NOR_NOR_1_0_0_exp1", "#ff7f0e", "NOR_NOR(1,0;0) full-factorial 64 (pA, pM, pO)"),
        ("NOR_NOR_1_1_0_exp1", "#9467bd", "NOR_NOR(1,1;0) balanced OA(64,4,4,3)"),
    ]
    x1 = np.arange(len(archs))
    w1 = 0.24
    offsets = [-w1, 0.0, w1]
    for ci, (ck, col, _) in enumerate(cases):
        vals = [p3a[a][ck]["pass_pct"] for a in archs]
        bars = ax1.bar(x1 + offsets[ci], vals, width=w1, color=col, edgecolor="black", linewidth=0.8)
        for ai, a in enumerate(archs):
            rec = p3a[a][ck]
            n_p, n_t = rec["pass_count"], rec["n_trials"]
            xp = x1[ai] + offsets[ci]
            if n_p == 0:
                bars[ai].set_hatch("///")
                pole = "stuck-1" if "Mix42" in a else "stuck-0"
                ax1.text(xp, 3.0, f"0/{n_t}\n{pole}", ha="center", va="bottom", fontsize=6.1, color="#b22222", fontweight="bold", rotation=90)
            else:
                ax1.text(xp, 101.5, f"{n_p}/{n_t}", ha="center", va="bottom", fontsize=6.5, fontweight="bold")
    handles1 = [Patch(facecolor=col, edgecolor="black", label=lab) for _, col, lab in cases]
    ax1.legend(handles=handles1, loc="upper center", frameon=True, fontsize=6.6)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(albls)
    ax1.set_ylabel("Truth-Table Pass Rate (%)")
    ax1.set_ylim(0, 146)
    ax1.set_title("Exp 3a: [In-Lattice Unclocked] 10×10 2-Stage NOR->NOR\n(200/200 Live; bp_A=bp_B1=bp_B2=0.000000; DampFuse Unblocks w2)")
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: [DIAGNOSTIC CONTROL] Stage-1 Quench Wire-2 Self-Extinction (10x10)
    hops = np.arange(4)
    h_base = [h * 100.0 for h in p3b["Baseline_30x6_Cascade"]["mean_w2_hop_ham_to_crystal"]]
    h_df   = [h * 100.0 for h in p3b["Phase11_DampFuse_s24_Cascade"]["mean_w2_hop_ham_to_crystal"]]
    w2 = 0.34
    b_b = ax2.bar(hops - w2 / 2, h_base, width=w2, color="#d62728", edgecolor="black", linewidth=0.8, hatch="///")
    b_d = ax2.bar(hops + w2 / 2, h_df,   width=w2, color="#2ca02c", edgecolor="black", linewidth=0.8)
    for i in range(4):
        ax2.text(hops[i] - w2 / 2, h_base[i] + 1.5, f"{h_base[i]:.1f}%", ha="center", va="bottom", fontsize=6.8, color="#b22222", fontweight="bold")
        ax2.text(hops[i] + w2 / 2, h_df[i] + 1.5,   f"{h_df[i]:.1f}%",   ha="center", va="bottom", fontsize=6.8, color="#1b5e20", fontweight="bold")
    handles2 = [
        Patch(facecolor="#d62728", edgecolor="black", hatch="///", label="Baseline 30^6 w2: 50.89% crystal (chaotic)"),
        Patch(facecolor="#2ca02c", edgecolor="black", label="Phase 11 DampFuse s24 w2: 89.67% crystal"),
    ]
    ax2.legend(handles=handles2, loc="upper right", frameon=True, fontsize=6.8)
    ax2.set_xticks(hops)
    ax2.set_xticklabels(["w2[0]\n(5,2)", "w2[1]\n(6,2)", "w2[2]\n(7,2)", "w2[3]\n(8,2)"])
    ax2.set_ylabel("Mean Wire-2 Residual Hamming vs 010101 (%)")
    ax2.set_ylim(0, 68)
    ax2.set_title("Exp 3b: [DIAGNOSTIC CONTROL t_cut=160, T=900]\n10×10 Wire-2 Self-Extinction After hMid Quench")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 11 Exp 3 — 10×10 2-Stage NOR->NOR Integration & Wire-2 Self-Extinction (200/200 Live)", fontsize=10.8, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig3_exp3_cascade_integration.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
