#!/usr/bin/env python3
"""
Phase 9 Figure Generator (Publication-Clean, Combined PNGs < 1.2 MB)
====================================================================
Reads data/exp1_crystal_quenching.json, data/exp2_chiral_corner_filter.json,
and data/exp3_parallel_wire_crosstalk.json and writes:
  - images/fig1_exp1_crystal_quenching.png
  - images/fig2_exp2_chiral_corner_filter.png
  - images/fig3_exp3_parallel_wire_crosstalk.png
All 0% / falsified / failed bars are explicitly hatched and labeled.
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
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "xtick.labelsize": 8.8,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.2,
    "figure.dpi": 140,
})


def make_fig1():
    d = json.loads((DATA / "exp1_crystal_quenching.json").read_text(encoding="utf-8"))
    p1s = d["part_1a_diagnostic_pulse_S"]
    taus = [1, 2, 4, 8, 16, 32, 64, 128]
    frz_pct = [p1s[str(t)]["frozen_pct"] for t in taus]
    max_ham = [p1s[str(t)]["max_ham_vs_crystal"] * 100.0 for t in taus]
    min_ham = [p1s[str(t)]["min_ham_vs_crystal"] * 100.0 for t in taus]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), gridspec_kw={"width_ratios": [1.25, 1.0]})

    # Panel 1: Finite-pulse S -> FROZEN threshold & Z2 crystal-phase Hamming distance
    x = np.arange(len(taus))
    b1 = ax1.bar(x - 0.18, frz_pct, width=0.35, color="#2ca02c", edgecolor="black", linewidth=0.8, label="Strict FROZEN Rate (%) [16 trials/tau]")
    b2 = ax1.bar(x + 0.18, max_ham, width=0.35, color="#ff7f0e", edgecolor="black", linewidth=0.8, label="Max Ham vs 010101 (%) [~34% = 101010 inv]")
    ax1.plot(x + 0.18, min_ham, "ko--", markersize=4.5, linewidth=1.1, label="Min Ham vs 010101 (%) [0.7% at tau>=8]")

    for i, val in enumerate(frz_pct):
        ax1.text(x[i] - 0.18, val + 2.5, f"{val:.0f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"τ={t}" for t in taus])
    ax1.set_ylabel("Percentage (%)")
    ax1.set_ylim(0, 138)
    ax1.set_title("Exp 1a: Diagnostic Finite-Pulse Sweep on S\n(τ>=2 -> 100% FROZEN, but Z2-Inverted 101010 Sectors!)")
    ax1.legend(loc="upper center", ncol=1, frameon=True, fontsize=7.8)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Diagnostic Controls vs Strictly In-Lattice Unclocked Candidate Audit
    z2_arr = d["part_1b_iii_unclocked_z2_inv_crystal_discriminator"]["FROZEN_inv_on_101010_wire"]["mean_arrival_t"]
    cand_labels = [
        "[Diag Gated]\nA_L -> S\n(all τ, d=0,8)",
        "[Diag Reset]\n30^6 Wire\n(hA off t=80)",
        "[In-Lattice]\nMAJ Clamp\n(CHAOS->FRZ)",
        "[In-Lattice]\nZ2 101010 Wire\n(Block FRZ_inv)",
    ]
    notes = [
        "0.0% (0/192)\nFalsified",
        "0.0% (persist\nham~0.46)",
        "0.0% (0/16)\n16/16 CHAOS_p1",
        f"0.0% (0/4)\n4/4 ign @{z2_arr:.0f}t",
    ]
    x2 = np.arange(4)
    bar_cols = ["#fde9d9", "#fde9d9", "#f4cccc", "#f4cccc"]
    bar_ecs = ["#b35900", "#b35900", "#b22222", "#b22222"]
    bars2 = ax2.bar(x2, [10.0] * 4, width=0.52, color=bar_cols, edgecolor=bar_ecs, linewidth=1.0, hatch="///")
    for i in range(4):
        ax2.text(x2[i], 14.0, notes[i], ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=bar_ecs[i])
    ax2.axvline(1.5, color="#555555", linestyle=":", linewidth=1.1)
    ax2.text(0.5, 92.0, "Diagnostic Controls", ha="center", va="center", fontsize=8.0, color="#b35900", fontweight="bold")
    ax2.text(2.5, 92.0, "Strictly In-Lattice\n(Unclocked)", ha="center", va="center", fontsize=8.0, color="#b22222", fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cand_labels)
    ax2.set_ylabel("Target Success Rate (%) [Hatched = 0% Falsified]")
    ax2.set_ylim(0, 105)
    ax2.set_title("Exp 1a-ii & 1b: Diagnostic vs In-Lattice Candidate Audit\n(All 4 Quench / Write-1 / Discriminator Targets = 0.0%)")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 9 Exp 1 — Crystal Quenching Threshold, Z2 Phase Bifurcation, and In-Lattice Candidate Audit (8×8, 128 Live Junctions)", fontsize=11.0, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig1_exp1_crystal_quenching.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig2():
    d = json.loads((DATA / "exp2_chiral_corner_filter.json").read_text(encoding="utf-8"))
    p2a = d["part_2a_chiral_map"]
    p2b = d["part_2b_symmetric_oneway_corner"]

    geoms = ["Straight_0deg", "Bend_120_SE", "Bend_120_NE", "Bend_60_SW", "Bend_60_NE", "Straight_West"]
    glabels = ["Straight\n0° (E)", "120°\nSE Bend", "120°\nNE Bend", "60° SW\n(shadow)", "60° NE\n(W-start)", "Straight\n180° (W)"]

    kill_30 = [p2a[g]["rules"]["30^6"]["active_kill_pct"] for g in geoms]
    arr_30 = [100.0 if p2a[g]["rules"]["30^6"]["mean_arrival_t"] is not None else 0.0 for g in geoms]
    arr_86 = [100.0 if p2a[g]["rules"]["86^6"]["mean_arrival_t"] is not None else 0.0 for g in geoms]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), gridspec_kw={"width_ratios": [1.45, 1.0]})

    x = np.arange(len(geoms))
    w = 0.26
    b1 = ax1.bar(x - w, kill_30, width=w, color="#1f77b4", edgecolor="black", linewidth=0.8, label="30^6 Target Kill (%)")
    b2 = ax1.bar(x, arr_30, width=w, color="#a6cee3", edgecolor="black", linewidth=0.8, label="30^6 Wire Arrival (%)")
    b3 = ax1.bar(x + w, arr_86, width=w, color="#ff7f0e", edgecolor="black", linewidth=0.8, label="86^6 Mirror Wire Arrival (%)")

    # Hatch 0% bars on 30^6 kill where wire arrived (Bend_60_SW chiral shadow!)
    b1[3].set_hatch("///")
    ax1.text(x[3] - w, 4.0, "0%\nshadow", ha="center", va="bottom", fontsize=7.2, color="#b22222", fontweight="bold")
    ax1.text(x[5] + w, 102.5, "100%\n114.25t", ha="center", va="bottom", fontsize=7.2, color="#b35900", fontweight="bold")
    for i in (0, 1, 2):
        ax1.text(x[i] - w, 102.5, "100%", ha="center", va="bottom", fontsize=7.4, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(glabels)
    ax1.set_ylabel("Rate (%) across 64 trials")
    ax1.set_ylim(0, 142)
    ax1.set_title("Exp 2a: 6-Geometry × 2-Rule Chiral Map\n(30^6 East/SE/NE vs 86^6 West Mirror Symmetry)")
    ax1.legend(loc="upper right", frameon=True, fontsize=7.8)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Purely Geometric One-Way Corner (128 Symmetric Native Junctions, ZERO Diodes!)
    k2b = ["30^6_FWD_(1,1)->(0,3)", "30^6_REV_(0,3)->(1,1)", "86^6_FWD_(1,1)->(0,3)", "86^6_REV_(0,3)->(1,1)"]
    l2b = ["30^6 FWD\n(1,1)->(0,3)", "30^6 REV\n(0,3)->(1,1)", "86^6 FWD\n(1,1)->(0,3)", "86^6 REV\n(0,3)->(1,1)"]
    v2b = [100.0 * p2b[k]["arrived"] / p2b[k]["n_seeds"] for k in k2b]
    x2 = np.arange(4)
    bars2 = ax2.bar(x2, v2b, width=0.5, color=["#2ca02c", "#f4cccc", "#f4cccc", "#f4cccc"], edgecolor="black", linewidth=0.8)
    for i in range(1, 4):
        bars2[i].set_hatch("///")
        ax2.text(x2[i], 4.0, "0.0%\n(0/16)", ha="center", va="bottom", fontsize=8.0, color="#b22222", fontweight="bold")
    ax2.text(x2[0], 103.0, "100.0% (16/16)\narr=97.25t\nsec4=0.4886", ha="center", va="bottom", fontsize=7.8, color="#1b5e20", fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(l2b)
    ax2.set_ylabel("Wire Arrival Rate (%) [ZERO Diodes]")
    ax2.set_ylim(0, 134)
    ax2.set_title("Exp 2b: Purely Geometric One-Way Corner\n(128 Symmetric Native Junctions, Zero Diodes)")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 9 Exp 2 — Chiral Corner Shadowing & Purely Geometric One-Way Waveguide (8×8 Torus, W=48)", fontsize=11.3, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig2_exp2_chiral_corner_filter.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig3():
    d = json.loads((DATA / "exp3_parallel_wire_crosstalk.json").read_text(encoding="utf-8"))
    res = d["results"]

    geoms = ["CoProp_Straight", "CounterProp_Straight", "Parallel_120_Zbend"]
    gnames = ["Co-Prop Straight", "Counter-Prop (30^6/86^6)", "Parallel 120° Z-Bend"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    ds = [1, 2, 3]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel 1: Quiet-Wire Crosstalk Leakage (%) vs d_wall
    x = np.arange(len(ds))
    w = 0.25
    for gi, (g, gn, col) in enumerate(zip(geoms, gnames, colors)):
        leaks = [res[f"{g}_d{dw}"]["modes"]["A_ONLY_B_QUIET"]["wireB_crosstalk_pct"] for dw in ds]
        bars = ax1.bar(x + (gi - 1) * w, leaks, width=w, color=col, edgecolor="black", linewidth=0.8, label=gn)
        for di, val in enumerate(leaks):
            if val > 0:
                bars[di].set_hatch("///")
                ax1.text(x[di] + (gi - 1) * w, val + 2.5, "100%\nLEAK", ha="center", va="bottom", fontsize=7.2, color="#b22222", fontweight="bold")
            else:
                ax1.text(x[di] + (gi - 1) * w, 2.5, "0%", ha="center", va="bottom", fontsize=7.4, color="#1b5e20", fontweight="bold")

    ax1.axvline(0.5, color="#b22222", linestyle="--", linewidth=1.1, label="Min Safe Pitch: d_wall >= 2")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["d_wall = 1\n(min_dist=2, UNSAFE)", "d_wall = 2\n(min_dist=3, SAFE)", "d_wall = 3\n(min_dist=4, SAFE)"])
    ax1.set_ylabel("Quiet-Wire Crosstalk Leakage (%) [64 trials]")
    ax1.set_ylim(0, 138)
    ax1.set_title("Exp 3a: Quiet-Wire Crosstalk vs Crystal Wall Width\n(10×10 Torus, 200 Live Junctions, Unclocked)")
    ax1.legend(loc="upper right", frameon=True, fontsize=7.8)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Min Wall Crystal Lock (BOTH_ACTIVE) & Timing Isolation
    offsets = {
        0: [-4.6, -4.6, -4.6],   # Co-Prop (lowest curve): below line
        1: [2.4, 2.4, 2.4],      # Counter-Prop (highest curve): above line
        2: [-4.2, -1.0, -0.8],   # Parallel 120 Z-Bend (middle curve): cleanly offset
    }
    x_nudges = {
        0: [0.0, 0.0, 0.0],
        1: [0.0, 0.0, 0.0],
        2: [0.16, 0.20, -0.18],
    }
    for gi, (g, gn, col) in enumerate(zip(geoms, gnames, colors)):
        wlocks = [res[f"{g}_d{dw}"]["modes"]["BOTH_ACTIVE"]["min_wall_crystal_lock"] * 100.0 for dw in ds]
        ax2.plot(ds, wlocks, marker="o", linewidth=2.0, markersize=6.5, color=col, label=gn)
        for di, (dw, wl) in enumerate(zip(ds, wlocks)):
            ax2.text(dw + x_nudges[gi][di], wl + offsets[gi][di], f"{wl:.1f}%",
                     ha="center", va="center", fontsize=7.6, color=col, fontweight="bold")

    ax2.axvline(1.5, color="#b22222", linestyle="--", linewidth=1.1)
    ax2.annotate("Counter-Prop d=1:\narrA drops 96.3->49.3t!", xy=(1.0, 74.5), xytext=(1.06, 86.5),
                 arrowprops=dict(arrowstyle="->", color="#b22222", lw=1.0), fontsize=7.5, color="#b22222", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#fff5f5", ec="#b22222", lw=0.7))
    ax2.set_xticks(ds)
    ax2.set_xticklabels(["d_wall = 1", "d_wall = 2", "d_wall = 3"])
    ax2.set_ylabel("Min Crystal Lock Inside Wall (%) [Both Active]")
    ax2.set_ylim(45, 104)
    ax2.set_title("Exp 3b: Wall Crystal Integrity (Both Wires Active)\n(All d>=3 Bulk Cladding Lock = 1.00000)")
    ax2.legend(loc="lower right", frameon=True, fontsize=7.8)
    ax2.grid(True, alpha=0.3)

    fig.suptitle("Phase 9 Exp 3 — Parallel Chaos-Wire Spacing & Minimum Safe Routing Pitch (d_wall >= 2)", fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig3_exp3_parallel_wire_crosstalk.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
