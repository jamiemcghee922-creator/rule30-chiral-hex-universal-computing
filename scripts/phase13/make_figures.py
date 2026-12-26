#!/usr/bin/env python3
"""
Phase 13 Figure Generator (Deterministic, Bit-for-Bit Reproducible PNGs)
========================================================================
Author: Jamie McGhee (private offline Rule 30 / Hexfield research)
Generates 3 clean PNG figures in images/ with combined size < 1.2 MB.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMG = ROOT / "images"
IMG.mkdir(parents=True, exist_ok=True)

# Deterministic PNG metadata (zero timestamps)
PNG_KW = {"dpi": 150, "bbox_inches": "tight", "metadata": {"Software": "Rule30-Hexfield-Phase13"}}


def make_fig1():
    d1 = json.loads((DATA / "exp1_depth3_cascade.json").read_text())
    rows = d1["summary"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    fig.suptitle(
        "Phase 13 Exp 1: Depth-3 Breather-Clocked NOR1 -> NOR2 -> NOR3 Cascade (16x16, 512/512 Live)",
        fontsize=11.5, fontweight="bold", y=1.02,
    )

    labels = [r["case"] for r in rows]
    s_cnt = [r["S"] for r in rows]
    c1_cnt = [r["CHAOS_p1"] for r in rows]
    x = np.arange(len(labels))

    ax1.bar(x, s_cnt, width=0.55, color="#1f77b4", label="S (logical 1)")
    ax1.bar(x, c1_cnt, width=0.55, bottom=s_cnt, color="#d62728", label="CHAOS_p1 (logical 0)")
    for i, r in enumerate(rows):
        ax1.text(i, 16.4, f"{r['pass']}/{r['total']}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=20, ha="right", fontsize=8.5)
    ax1.set_ylim(0, 19)
    ax1.set_ylabel("Trials (OA(16, 5, 4, 2) per row)")
    ax1.set_title("Truth-Table Accuracy: 96/96 (100.00%) | bp=0.000000")
    ax1.legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    ax1.grid(axis="y", alpha=0.3)

    # Right panel: Staggered clock arrival vs chiral seam-1 drainage safety margins
    stages = ["Stage 1 -> 2\n(hMid1 -> Y_in2)", "Stage 2 -> 3\n(hMid2 -> Y_in3)"]
    drain_max = [266, 596]
    clk_min = [293, 678]
    clk_max = [297, 682]
    y = np.arange(len(stages))

    ax2.barh(y - 0.18, drain_max, height=0.32, color="#ff7f0e", label="Max Seam-1 Drainage Tick")
    ax2.barh(y + 0.18, clk_min, height=0.32, color="#2ca02c", label="Min Clock Arrival at Y_in")
    for i in range(len(stages)):
        margin = clk_min[i] - drain_max[i]
        ax2.text(drain_max[i] + 10, y[i] - 0.18, f"t={drain_max[i]}", va="center", fontsize=8.5)
        ax2.text(clk_min[i] + 10, y[i] + 0.18, f"t=[{clk_min[i]},{clk_max[i]}] (+{margin}t margin)", va="center", fontsize=8.5, fontweight="bold", color="#1a6e1a")
    ax2.set_yticks(y)
    ax2.set_yticklabels(stages, fontsize=9)
    ax2.set_xlim(0, 1240)
    ax2.set_xlabel("Simulation Tick (t)")
    ax2.set_title("Single Native hClk Tree: Staggered Taps & Drainage Margins")
    ax2.legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    ax2.grid(axis="x", alpha=0.3)

    fig.tight_layout()
    fig.savefig(IMG / "fig1_depth3_cascade.png", **PNG_KW)
    plt.close(fig)


def make_fig2():
    d2 = json.loads((DATA / "exp2_fanout2_splitter.json").read_text())
    rows = d2["summary"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    fig.suptitle(
        "Phase 13 Exp 2: In-Lattice Fan-Out = 2 Splitter (12x12, 288/288 Live, 128/128 = 100%)",
        fontsize=11.5, fontweight="bold", y=1.02,
    )

    labels = [f"({r['case']})" for r in rows]
    x = np.arange(len(labels))
    w = 0.36
    top_s = [r["top_S"] for r in rows]
    bot_s = [r["bot_S"] for r in rows]

    ax1.bar(x - w / 2, top_s, width=w, color="#1f77b4", label="G_top = NOR(Src, B_top): S count")
    ax1.bar(x + w / 2, bot_s, width=w, color="#2ca02c", label="G_bot = NOR(Src, B_bot): S count")
    for i, r in enumerate(rows):
        ax1.text(i, 16.5, f"({r['expected_top']},{r['expected_bot']})", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=25, ha="right", fontsize=8.5)
    ax1.set_ylim(0, 19.5)
    ax1.set_ylabel("S Breather Count (out of 16)")
    ax1.set_title("Simultaneous Dual-Output Truth Table (Expected Top, Bot)")
    ax1.legend(loc="center right", fontsize=8, framealpha=0.95)
    ax1.grid(axis="y", alpha=0.3)

    # Right panel: Audit invariants summary bar chart (pass rate, bulk integrity, isolation)
    metrics = [
        "Truth-Table\nPass Rate",
        "Bulk d>=3\nCrystal (43 hex)",
        "1 - max_bp\n(Src, B_t, B_b)",
        "1 - Crosstalk\n(Asym Rows)",
    ]
    vals = [100.0, 100.0, 100.0, 100.0]
    colors = ["#1f77b4", "#2ca02c", "#9467bd", "#17becf"]
    y = np.arange(len(metrics))
    ax2.barh(y, vals, height=0.5, color=colors)
    notes = [
        "128/128 (100.00%)",
        "1.00000 every tick",
        "bp = 0.000000 every tick",
        "xtalk = 0.000000 (d_sep = 2)",
    ]
    for i, note in enumerate(notes):
        ax2.text(50, y[i], note, ha="center", va="center", color="white", fontweight="bold", fontsize=9)
    ax2.set_yticks(y)
    ax2.set_yticklabels(metrics, fontsize=8.5)
    ax2.set_xlim(0, 105)
    ax2.set_xlabel("Verified Score (%)")
    ax2.set_title("Every-Tick Audit Invariants Across All 128 Trials")
    ax2.grid(axis="x", alpha=0.3)

    fig.tight_layout()
    fig.savefig(IMG / "fig2_fanout2_splitter.png", **PNG_KW)
    plt.close(fig)


def make_fig3():
    d3 = json.loads((DATA / "exp3_composite_xor.json").read_text())
    rows = d3["summary"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    fig.suptitle(
        "Phase 13 Exp 3: Composite 3-NOR AND(A,B) = NOR(NOT A, NOT B) (16x16, 512/512 Live)",
        fontsize=11.5, fontweight="bold", y=1.02,
    )

    labels = [r["case"] for r in rows]
    x = np.arange(len(labels))
    s_cnt = [r["S"] for r in rows]
    c1_cnt = [r["CHAOS_p1"] for r in rows]
    cn_cnt = [r["CHAOS_pNone"] for r in rows]

    ax1.bar(x, s_cnt, width=0.52, color="#1f77b4", label="S (logical 1)")
    ax1.bar(x, c1_cnt, width=0.52, bottom=s_cnt, color="#d62728", label="CHAOS_p1 (logical 0)")
    ax1.bar(x, cn_cnt, width=0.52, bottom=np.array(s_cnt) + np.array(c1_cnt), color="#ff7f0e", label="CHAOS_pNone (killed, logical 0)")
    for i, r in enumerate(rows):
        ax1.text(i, 16.4, f"{r['pass']}/{r['total']} -> {r['expected']}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(0, 19)
    ax1.set_ylabel("Trials (OA(16, 5, 4, 2) per row)")
    ax1.set_title("Complete 2-Input Truth Table: 64/64 (100.00%) | bp=0.000000")
    ax1.legend(loc="lower left", fontsize=8, framealpha=0.92)
    ax1.grid(axis="y", alpha=0.3)

    # Right panel: 16x16 Torus Footprint Scaling across Phase 12 & Phase 13
    circuits = [
        "Exp 1: Depth-3\nNOR->NOR->NOR\n(3 gates, 2 taps)",
        "Exp 3: Composite\nAND(A, B)\n(3 gates, 2 taps)",
        "Projected 5-NOR\nXOR(A, B)\n(5 gates, 4 taps)",
    ]
    occ_d2 = [256 - 123, 197, 340]  # Exact for Exp1 (133) & Exp3 (197); projected >= 340 for 5-NOR XOR
    y = np.arange(len(circuits))
    bar_cols = ["#2ca02c", "#1f77b4", "#7f7f7f"]
    ax2.barh(y, occ_d2, height=0.48, color=bar_cols)
    ax2.axvline(256, color="#d62728", linestyle="--", linewidth=1.8, label="16x16 Torus Capacity (256 hexes)")
    ax2.text(66, 0, "133/256 (52%)\n123 bulk", ha="center", va="center", color="white", fontweight="bold", fontsize=8)
    ax2.text(98, 1, "197/256 (77.0%)\n59 bulk d>=3", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
    ax2.text(128, 2, "Exceeds 16x16\n(needs >= 20x20)", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
    ax2.set_yticks(y)
    ax2.set_yticklabels(circuits, fontsize=8.5)
    ax2.set_xlim(0, 415)
    ax2.set_xlabel("Torus Footprint (Active + d<=2 Cladding Buffer Hexes)")
    ax2.set_title("16x16 Footprint Limit & 5-NOR XOR Scaling")
    ax2.legend(loc="lower right", fontsize=8, framealpha=0.92)
    ax2.grid(axis="x", alpha=0.3)

    fig.tight_layout()
    fig.savefig(IMG / "fig3_composite_and_footprint.png", **PNG_KW)
    plt.close(fig)


def main():
    make_fig1()
    make_fig2()
    make_fig3()
    total_b = 0
    for name in ["fig1_depth3_cascade.png", "fig2_fanout2_splitter.png", "fig3_composite_and_footprint.png"]:
        sz = (IMG / name).stat().st_size
        total_b += sz
        print(f"  {name}: {sz:,} B")
    print(f"Combined PNG size: {total_b:,} B ({total_b / 1024:.2f} KB)")
    assert total_b < 1_200_000, f"Combined PNG size exceeds 1.2 MB: {total_b}"


if __name__ == "__main__":
    main()
