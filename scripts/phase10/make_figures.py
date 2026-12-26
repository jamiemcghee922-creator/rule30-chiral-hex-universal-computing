#!/usr/bin/env python3
"""
Phase 10 Figure Generator (Publication-Clean, Combined PNGs < 1.2 MB)
=====================================================================
Generates:
  - images/fig1_exp1_mixed_30_86_wires.png
  - images/fig2_exp2_z2_phase_locking.png
  - images/fig3_exp3_cascade_and_zero_diode.png
All 0% / falsified / stuck-at bars are explicitly hatched and labeled;
diagnostic controls are visually separated from strictly in-lattice runs.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMGS = ROOT / "images"
IMGS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.8,
    "axes.titlesize": 10.8,
    "axes.labelsize": 9.8,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.8,
    "legend.fontsize": 8.0,
    "figure.dpi": 140,
})


def make_fig1():
    d = json.loads((DATA / "exp1_mixed_30_86_wires.json").read_text(encoding="utf-8"))
    comps = d["compositions"]
    keys = [
        "Pure_30x6", "Mix_5_1_sec5_86", "Mix_4_2_adj45", "Mix_4_2_alt",
        "Mix_4_2_alt_InterHopDiodes", "Mix_5_1_sec3_86", "Mix_3_3_alt", "HopChain_30_86",
    ]
    labels = [
        "Pure\n30^6", "5:1\ns5=86", "4:2\ns4,5=86", "4:2 alt\n(8d)",
        "4:2 alt\n(10d)", "5:1\ns3=86", "3:3\nalt", "Hop\n30-86",
    ]
    kill_pct = [comps[k]["production_unclocked"]["hOut_killed_pct"] for k in keys]
    hop0_p1 = [comps[k]["diagnostic_source_reset_t160"]["mean_hop_p1_lock"][0] * 100.0 for k in keys]
    hop1_p1 = [comps[k]["diagnostic_source_reset_t160"]["mean_hop_p1_lock"][1] * 100.0 for k in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), gridspec_kw={"width_ratios": [1.35, 1.0]})

    x = np.arange(len(keys))
    w = 0.27
    b1 = ax1.bar(x - w, kill_pct, width=w, color="#1f77b4", edgecolor="black", linewidth=0.75, label="[In-Lattice] hOut Kill (%)")
    b2 = ax1.bar(x, hop0_p1, width=w, color="#ff7f0e", edgecolor="black", linewidth=0.75, label="[Diag Reset t=160] Hop 0 p1-Lock (%)")
    b3 = ax1.bar(x + w, hop1_p1, width=w, color="#2ca02c", edgecolor="black", linewidth=0.75, label="[Diag Reset t=160] Hop 1 p1-Lock (%)")

    for i, val in enumerate(kill_pct):
        if val == 0:
            b1[i].set_hatch("///")
            ax1.text(x[i] - w, 3.0, "0%", ha="center", va="bottom", fontsize=7.0, color="#b22222", fontweight="bold")
    ax1.text(x[4] - 0.05, hop0_p1[4] + 7.5, "99.4%", ha="center", va="bottom", fontsize=7.0, color="#b35900", fontweight="bold")
    ax1.text(x[4] + w + 0.08, hop1_p1[4] + 2.5, "98.2%", ha="center", va="bottom", fontsize=7.0, color="#1b5e20", fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Rate / Lock Percentage (%)")
    ax1.set_ylim(0, 138)
    ax1.set_title("Exp 1a: Transmission vs Diagnostic Self-Extinction\n(Mix_4_2_alt Transmits 100% & Extinguishes Hops 0–1)")
    ax1.legend(loc="upper right", frameon=True, fontsize=7.5)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Per-hop p1-lock profile after Diagnostic Source Reset (t=160 -> t=600)
    hops = [0, 1, 2, 3]
    for k, lbl, col, mk in [
        ("Pure_30x6", "Pure 30^6 (no extinction)", "#1f77b4", "s"),
        ("Mix_4_2_alt", "Mix_4_2_alt (8 diodes)", "#ff7f0e", "o"),
        ("Mix_4_2_alt_InterHopDiodes", "Mix_4_2_alt (10 diodes, +Y_h12/23)", "#2ca02c", "^"),
        ("Mix_5_1_sec5_86", "Mix_5_1 (sec5=86)", "#9467bd", "d"),
    ]:
        prof = [v * 100.0 for v in comps[k]["diagnostic_source_reset_t160"]["mean_hop_p1_lock"]]
        ax2.plot(hops, prof, marker=mk, linewidth=2.0, markersize=6.0, color=col, label=lbl)
    ax2.annotate("Cladding echoes keep\nhop 3 chaotic (0.7%)", xy=(3, 0.7), xytext=(0.45, 36.0),
                 arrowprops=dict(arrowstyle="->", color="#b22222", lw=1.0), fontsize=7.6, color="#b22222", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#fff5f5", ec="#b22222", lw=0.7))
    ax2.set_xticks(hops)
    ax2.set_xticklabels(["Hop 0\n(1,1)", "Hop 1\n(2,1)", "Hop 2\n(3,1)", "Hop 3\n(4,1)"])
    ax2.set_ylabel("Period-1 Crystal Lock at t=536..599 (%)")
    ax2.set_ylim(-4, 112)
    ax2.set_title("Exp 1b: [Diagnostic Reset t=160] Per-Hop Extinction\n(Full 4-Hop Extinction = 0/4 on All Transmitting Wires)")
    ax2.legend(loc="upper right", frameon=True, fontsize=7.4)
    ax2.grid(True, alpha=0.3)

    fig.suptitle("Phase 10 Exp 1 — Mixed 30/86 Damp-Fuse Wire Screen (8×8 Torus, W=48, 128 Live Native Junctions)", fontsize=11.0, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig1_exp1_mixed_30_86_wires.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig2():
    d = json.loads((DATA / "exp2_z2_phase_locking.json").read_text(encoding="utf-8"))
    p2a = d["part_2a_010101_crystal_anchors"]
    p2b = d["part_2b_wire2_entry_discriminators"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"width_ratios": [1.05, 1.25]})

    # Panel 1: Part 2a Diagnostic finite-pulse tau=8, pure cladding-only MAJ anchors.
    # Ys_O stays XOR; anchors are Y_o_s1..Y_o_s4 only.
    ancs = [0, 1, 2, 4]
    x = np.arange(len(ancs))
    f01 = [p2a[f"anchors_{a}"]["diagnostic_pulses"]["8"]["classes"].get("FROZEN_010101", 0) * 100.0 / 16.0 for a in ancs]
    f10 = [p2a[f"anchors_{a}"]["diagnostic_pulses"]["8"]["classes"].get("FROZEN_101010", 0) * 100.0 / 16.0 for a in ancs]
    chp = [p2a[f"anchors_{a}"]["diagnostic_pulses"]["8"]["classes"].get("CHAOS_p1", 0) * 100.0 / 16.0 for a in ancs]
    assert all(c == 0 for c in chp), chp

    ax1.bar(x, f01, width=0.52, color="#2ca02c", edgecolor="black", linewidth=0.8, label="FROZEN_010101 (4/16 = 25%)")
    ax1.bar(x, f10, bottom=f01, width=0.52, color="#ff7f0e", edgecolor="black", linewidth=0.8, label="FROZEN_101010 (12/16 = 75%)")
    for i in range(len(ancs)):
        ax1.text(x[i], 12.5, "25%", ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")
        ax1.text(x[i], 62.5, "75%\nFRZ_10", ha="center", va="center", fontsize=7.8, color="#5c2d00", fontweight="bold")
    ax1.text(1.5, 112.0, "CHAOS_p1 = 0/16 on every cladding-anchor count", ha="center", va="center", fontsize=7.6, color="#1b5e20", fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{a} cladding\nMAJ anchor" + ("s" if a != 1 else "") for a in ancs])
    ax1.set_ylabel("Outcome Share at tau=8 (%) [16 trials]")
    ax1.set_ylim(0, 128)
    ax1.set_title("Exp 2a: [Diag Pulse tau=8] Pure Cladding MAJ Anchors\n(Ys_O stays XOR; FROZEN_101010 is not flipped)")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.98), frameon=True, fontsize=7.4, ncol=2)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Part 2b Strictly In-Lattice Unclocked Wire-2 Entry Selectivity
    archs = ["Baseline_30x6_XOR", "Mix_4_2_alt_XOR", "Offset_d8_XOR_Entry", "Chiral_60_SW_Entry", "MAJ_Crystal_Gated_Entry"]
    albls = ["Baseline\n30^6 XOR", "Mix_4_2\nalt XOR", "Offset\nd=8 XOR", "60° Chiral\nShadow", "MAJ\nGated"]
    x2 = np.arange(len(archs))
    w = 0.20
    fams = [("S", "#1f77b4", "Input: S (want 100%)"), ("FROZEN_010101", "#2ca02c", "Input: FRZ_010101 (want 0%)"),
            ("FROZEN_101010", "#ff7f0e", "Input: FRZ_101010 (want 0%)"), ("CHAOS_p1", "#d62728", "Input: CHAOS_p1 (want 0%)")]
    for fi, (fn, col, flbl) in enumerate(fams):
        vals = [p2b[a][fn]["wire_ignited_pct"] for a in archs]
        bars = ax2.bar(x2 + (fi - 1.5) * w, vals, width=w, color=col, edgecolor="black", linewidth=0.7, label=flbl)
        for ai, v in enumerate(vals):
            if fn == "FROZEN_101010" and v > 0:
                bars[ai].set_hatch("///")
            if fn == "S" and v == 0:
                bars[ai].set_hatch("///")
    ax2.text(3.5, 18.0, "0% on ALL inputs\n(blocks S too!)", ha="center", va="center", fontsize=7.8, color="#b22222", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.2", fc="#fff5f5", ec="#b22222", lw=0.7))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(albls)
    ax2.set_ylabel("Wire-2 Ignition Rate (%) [4 trials/family]")
    ax2.set_ylim(0, 142)
    ax2.set_title("Exp 2b: [In-Lattice Unclocked] Wire-2 Entry Selectivity\n(Every Entry That Passes S Also Ignites 100% on FRZ_101010)")
    ax2.legend(loc="upper right", frameon=True, fontsize=7.2)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 10 Exp 2 — Z2 Phase-Locking Obstruction & Wire-2 Entry No-Go Boundary (8×8, 128 Live Junctions)", fontsize=11.0, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig2_exp2_z2_phase_locking.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig3():
    d = json.loads((DATA / "exp3_cascade_and_zero_diode.json").read_text(encoding="utf-8"))
    p3a = d["part_3a_diode_minimization_and_60deg_corner"]
    p3b = d["part_3b_10x10_cascade_head_to_head"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.3), gridspec_kw={"width_ratios": [1.35, 1.05]})

    keys = [
        "Baseline_Straight_8diodes", "Reduced_Straight_5diodes", "Reduced_Straight_4diodes",
        "Reduced_Straight_2diodes", "Hybrid_60deg_Corner_2diodes",
        "ZeroDiode_Straight_0diodes", "ZeroDiode_60deg_Corner_0diodes",
    ]
    lbls = ["8d\nBase", "5d\nStr", "4d\nStr", "2d\nStr", "2d\n60°", "0d\nStr", "0d\n60°"]
    pass_p = [p3a[k]["total_pass_pct"] for k in keys]
    bp_p = [p3a[k]["max_backprop_ham_A"] * 100.0 for k in keys]
    fwd = [p3a[k]["true_fwd_wire_arr_of_16"] for k in keys]
    vac = [p3a[k]["not1_vacuous_stuck_at_0"] for k in keys]

    x = np.arange(len(keys))
    w = 0.36
    b1 = ax1.bar(x - w / 2, pass_p, width=w, color="#1f77b4", edgecolor="black", linewidth=0.8, label="NOT truth-table pass (%) [20 trials]")
    b2 = ax1.bar(x + w / 2, bp_p, width=w, color="#d62728", edgecolor="black", linewidth=0.8, label="Max back-prop into hA (%) [want 0%]")
    for i in range(len(keys)):
        if vac[i] or pass_p[i] < 100:
            b1[i].set_hatch("///")
        if bp_p[i] > 0:
            b2[i].set_hatch("///")
            ax1.text(x[i] + w / 2, bp_p[i] + 2.0, f"{bp_p[i]:.1f}%", ha="center", va="bottom", fontsize=6.8, color="#b22222", fontweight="bold")
    ax1.text(x[0], 118.0, "100% (20/20)\ntrue fwd 16/16", ha="center", va="bottom", fontsize=6.4, color="#1b5e20", fontweight="bold")
    for i in range(1, len(keys)):
        if vac[i]:
            ax1.text(x[i] - w / 2, pass_p[i] + 2.0, f"fwd {fwd[i]}/16\nvacuous stuck-0", ha="center", va="bottom", fontsize=5.8, color="#7a1f1f", fontweight="bold")
        else:
            ax1.text(x[i] - w / 2, pass_p[i] + 2.0, f"20%\nNOT1=0\nfwd {fwd[i]}/16", ha="center", va="bottom", fontsize=5.8, color="#b22222", fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls)
    ax1.set_ylabel("Percentage (%)")
    ax1.set_ylim(0, 148)
    ax1.set_title("Exp 3a: [In-Lattice] NOT Diode Minimization\nTrue forward arrival uses hOut = crystal; hatched NOT1 on NOT0=0/4 is vacuous stuck-at-0")
    ax1.legend(loc="upper right", frameon=True, fontsize=7.0)
    ax1.grid(axis="y", alpha=0.3)

    c_names = ["Baseline_30x6_Cascade", "BestMixed_4_2_alt_MAJ_Cascade"]
    c_lbls = ["Baseline 30^6\n(Stuck-at-0)", "Mix_4_2_alt + cladding MAJ\n(Stuck-at-1)"]
    cases = [
        ("NOR_NOR_0_0_0_exp0", "#2ca02c", "NOR_NOR(0,0;0) exact 16 (pM, pO)"),
        ("NOR_NOR_1_0_0_exp1", "#ff7f0e", "NOR_NOR(1,0;0) full-factorial 64 (pA, pM, pO)"),
        ("NOR_NOR_1_1_0_exp1", "#9467bd", "NOR_NOR(1,1;0) balanced OA(64,4,4,3)"),
    ]
    x2 = np.arange(2)
    w2 = 0.24
    offsets = [-w2, 0.0, w2]
    drawn = []
    for ci, (ck, col, lab) in enumerate(cases):
        vals = [p3b[c][ck]["pass_pct"] for c in c_names]
        bars = ax2.bar(x2 + offsets[ci], vals, width=w2, color=col, edgecolor="black", linewidth=0.8)
        drawn.append(bars)
        for ai, c in enumerate(c_names):
            rec = p3b[c][ck]
            n_tot = rec["n_trials"]
            n_pass = rec["pass_count"]
            xpos = x2[ai] + offsets[ci]
            if n_pass == 0:
                bars[ai].set_hatch("///")
                pole = "stuck-0" if c.startswith("Baseline") else "stuck-1"
                ax2.text(xpos, 3.0, f"0/{n_tot}\n{pole}", ha="center", va="bottom", fontsize=6.2, color="#b22222", fontweight="bold", rotation=90)
            else:
                ax2.text(xpos, 101.5, f"{n_pass}/{n_tot}", ha="center", va="bottom", fontsize=6.6, fontweight="bold")

    handles = [Patch(facecolor=col, edgecolor="black", label=lab) for _, col, lab in cases]
    ax2.legend(handles=handles, loc="upper center", frameon=True, fontsize=6.6)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(c_lbls)
    ax2.set_ylabel("Truth-Table Pass Rate (%)")
    ax2.set_ylim(0, 145)
    ax2.set_title("Exp 3b: 10×10 2-Stage NOR->NOR\n(200 Live, 18 Diodes incl. Ys_B23; opposite stuck poles)")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 10 Exp 3 — Diode Minimization, 60° Corner Integration, & Unclocked 2-Stage No-Go Boundary", fontsize=11.0, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig3_exp3_cascade_and_zero_diode.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
