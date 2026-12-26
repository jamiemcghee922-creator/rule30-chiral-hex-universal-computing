#!/usr/bin/env python3
"""
Phase 8 Figure Generator (Publication-Clean, Combined PNGs < 1.2 MB)
====================================================================
Reads data/exp1_corner_wire_bus.json, data/exp2_breather_wire_not_nor.json,
and data/exp3_zero_roll_cascade.json and writes:
  - images/fig1_exp1_corner_wire_bus.png
  - images/fig2_exp2_breather_wire_not_nor.png
  - images/fig3_exp3_zero_roll_cascade.png
All stuck-at-0 / 0%-pass / vacuous bars are explicitly hatched and labeled.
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
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "figure.dpi": 140,
})


def make_fig1():
    d = json.loads((DATA / "exp1_corner_wire_bus.json").read_text(encoding="utf-8"))
    buses = d["buses"]
    names = ["Straight_3hop", "Corner_120deg_Zbend", "Corner_60deg_Sharp"]
    labels = ["Straight 3-hop\n(1,1)->(4,1)", "120° Z-Bend\n(1,1)->(2,1)->(2,2)->(3,2)", "60° Sharp Turn\n(1,1)->(2,1)->(1,2)->(0,3)"]

    act_kill = [100.0 * buses[n]["modes"]["ACTIVE_WIRE_S"]["notS_of_64"] / 64.0 for n in names]
    sil_stay = [100.0 * buses[n]["modes"]["SILENT_CTRL_S"]["S_of_64"] / 64.0 for n in names]
    arr_mean = [buses[n]["modes"]["ACTIVE_WIRE_S"]["mean_arrive_t"] for n in names]
    arr_min = [buses[n]["modes"]["ACTIVE_WIRE_S"]["min_arrive_t"] for n in names]
    arr_max = [buses[n]["modes"]["ACTIVE_WIRE_S"]["max_arrive_t"] for n in names]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4), gridspec_kw={"width_ratios": [1.35, 1.0]})
    x = np.arange(len(names))
    w = 0.34

    b1 = ax1.bar(x - w / 2, act_kill, width=w, color=["#1f77b4", "#2ca02c", "#d62728"], edgecolor="black", linewidth=0.8, label="Active Wire Kill (S -> CHAOS_p1)")
    b2 = ax1.bar(x + w / 2, sil_stay, width=w, color="#a6cee3", edgecolor="black", linewidth=0.8, label="Silent Wire Stay S (0/64 false triggers)")

    b1[2].set_hatch("///")
    b1[2].set_facecolor("#f4cccc")

    for i, rect in enumerate(b1):
        val = act_kill[i]
        if val == 0:
            ax1.text(rect.get_x() + rect.get_width() / 2 - 0.03, 5.0, "0.0%\n(chiral\nshadow)", ha="center", va="bottom", fontsize=7.8, color="#b22222", fontweight="bold")
        else:
            ax1.text(rect.get_x() + rect.get_width() / 2, val + 2.5, f"{val:.1f}%\n(64/64)", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    for i, rect in enumerate(b2):
        val = sil_stay[i]
        ax1.text(rect.get_x() + rect.get_width() / 2, val + 2.5, f"{val:.1f}%\n(64/64)", ha="center", va="bottom", fontsize=8.2)

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Fidelity (%) across 64 trials")
    ax1.set_ylim(0, 144)
    ax1.set_title("Exp 1a: Active Kill vs Silent Preservation\n(Unclocked, Zero np.roll, 128 Live Junctions)")
    ax1.legend(loc="upper center", ncol=1, frameon=True, fontsize=8.3)
    ax1.grid(axis="y", alpha=0.3)

    yerr_lo = [arr_mean[i] - arr_min[i] for i in range(3)]
    yerr_hi = [arr_max[i] - arr_mean[i] for i in range(3)]
    ax2.bar(x, arr_mean, width=0.48, color=["#1f77b4", "#2ca02c", "#999999"], edgecolor="black", linewidth=0.8, yerr=[yerr_lo, yerr_hi], capsize=5)
    for i, m in enumerate(arr_mean):
        ax2.text(x[i], arr_max[i] + 1.8, f"{m:.2f} ticks\n[{arr_min[i]}..{arr_max[i]}]", ha="center", va="bottom", fontsize=8.2)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Straight\n3-hop", "120°\nZ-Bend", "60° Sharp\n(shadowed)"])
    ax2.set_ylabel("Autonomous Wire Arrival Time (ticks)")
    ax2.set_ylim(0, 118)
    ax2.set_title("Exp 1b: 3-Hop Chaos-Wire Latency\n(All Bulk d>=3 Cladding Lock = 1.00000)")
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 8 Exp 1 — Zero-np.roll 2D Corner-Turning Chaos-Wire Bus (8×8 Torus, W=48)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig1_exp1_corner_wire_bus.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig2():
    d = json.loads((DATA / "exp2_breather_wire_not_nor.json").read_text(encoding="utf-8"))
    not_d = d["part_2a_NOT"]
    nor_d = d["part_2b_NOR"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.5), gridspec_kw={"width_ratios": [1.0, 1.55]})

    not_keys = ["0", "1"]
    not_pass = [not_d[k]["pass_pct"] for k in not_keys]
    not_in = [not_d[k]["inA_preserved_pct"] for k in not_keys]
    x1 = np.arange(2)
    w = 0.34
    b1 = ax1.bar(x1 - w / 2, not_pass, width=w, color=["#2ca02c", "#1f77b4"], edgecolor="black", linewidth=0.8, label="Output Truth-Table Pass")
    b2 = ax1.bar(x1 + w / 2, not_in, width=w, color="#b2df8a", edgecolor="black", linewidth=0.8, label="Input A Preserved (bpA=0.000000)")
    for i, k in enumerate(not_keys):
        cls_s = "S" if not_d[k]["exp_out"] == 1 else "CHAOS_p1"
        n_t = not_d[k]["n_trials"]
        ax1.text(b1[i].get_x() + w / 2, not_pass[i] + 2.5, f"100.0%\n{n_t}/{n_t}\n{cls_s}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
        ax1.text(b2[i].get_x() + w / 2, not_in[i] + 2.5, f"100.0%\n({n_t}/{n_t})", ha="center", va="bottom", fontsize=8.0)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(["NOT(0) -> 1\n(arr=None)", "NOT(1) -> 0\n(arr=146.0t)"])
    ax1.set_ylabel("All-Phase Fidelity (%)")
    ax1.set_ylim(0, 136)
    ax1.set_title("Part 2a: Single-Stage Remote NOT\n(20/20 trials, Bulk d>=3 = 1.00000)")
    ax1.legend(loc="lower right", frameon=True, fontsize=8.0)
    ax1.grid(axis="y", alpha=0.3)

    nor_keys = ["00", "01", "10", "11"]
    nor_pass = [nor_d[k]["pass_pct"] for k in nor_keys]
    nor_inA = [nor_d[k]["inA_preserved_pct"] for k in nor_keys]
    nor_inB = [nor_d[k]["inB_preserved_pct"] for k in nor_keys]
    x2 = np.arange(4)
    w2 = 0.25
    r1 = ax2.bar(x2 - w2, nor_pass, width=w2, color=["#2ca02c", "#1f77b4", "#1f77b4", "#1f77b4"], edgecolor="black", linewidth=0.8, label="NOR Output Pass (S vs CHAOS_p1)")
    r2 = ax2.bar(x2, nor_inA, width=w2, color="#b2df8a", edgecolor="black", linewidth=0.8, label="Input A Preserved (bpA=0.000000)")
    r3 = ax2.bar(x2 + w2, nor_inB, width=w2, color="#a6cee3", edgecolor="black", linewidth=0.8, label="Input B Preserved (bpB=0.000000)")
    for i, k in enumerate(nor_keys):
        cls_s = "S" if nor_d[k]["exp_out"] == 1 else "CHAOS_p1"
        n_t = nor_d[k]["n_trials"]
        ax2.text(r1[i].get_x() + w2 / 2, nor_pass[i] + 2.5, f"100%\n{n_t}/{n_t}\n{cls_s}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    xlabels = [
        f"NOR({k})->{nor_d[k]['exp_out']}\n(arr={nor_d[k]['mean_arrival_t']})"
        for k in nor_keys
    ]
    ax2.set_xticks(x2)
    ax2.set_xticklabels(xlabels)
    ax2.set_ylim(0, 136)
    ax2.set_title("Part 2b: Single-Stage Dual-Input NOR (Non-Restoring)\n(100/100 trials, 8 Diodes, Bulk d>=3 = 1.00000)")
    ax2.legend(loc="lower right", frameon=True, fontsize=8.0)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 8 Exp 2 — Unclocked Breather -> Chaos-Wire Single-Stage NOT & NOR (8×8 Torus, 128 Live Junctions)", fontsize=11.3, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig2_exp2_breather_wire_not_nor.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


def make_fig3():
    d = json.loads((DATA / "exp3_zero_roll_cascade.json").read_text(encoding="utf-8"))
    r3a = d["results"]["regime_3a_unclocked"]
    r3b = d["results"]["regime_3b_offset_filter"]
    r3c = d["results"]["regime_3c_clock_gated"]
    r3d = d["results"]["regime_3d_strict_frozen_ctrl"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.8), gridspec_kw={"width_ratios": [1.3, 1.05]})

    reg_labels = [
        "3a. Unclocked\n(Always-Live)",
        "3b. Offset Filter\n(d_in2=8,16)",
        "3c. Clock-Gated\n(t_gate=560)",
        "3d. Strict-FROZEN\nStage-2 Control",
    ]
    exp0_vals = [
        r3a["NOT_NOT(0)"]["out_pass_pct"],
        r3b["NOT_NOT(0)_d8"]["out_pass_pct"],
        r3c["NOT_NOT(0)_clk"]["out_pass_pct"],
        r3d["Stage2_S_to_Out"]["out_pass_pct"],
    ]
    exp1_vals = [
        r3a["NOT_NOT(1)"]["out_pass_pct"],
        r3b["NOT_NOT(1)_d8"]["out_pass_pct"],
        r3c["NOT_NOT(1)_clk"]["out_pass_pct"],
        r3d["Stage2_FROZEN_to_Out"]["out_pass_pct"],
    ]
    x = np.arange(4)
    w = 0.34
    b0 = ax1.bar(x - w / 2, exp0_vals, width=w, color="#1f77b4", edgecolor="black", linewidth=0.8)
    b1 = ax1.bar(x + w / 2, exp1_vals, width=w, color=["#f4cccc", "#f4cccc", "#f4cccc", "#2ca02c"], edgecolor="black", linewidth=0.8)

    for i in range(3):
        b0[i].set_hatch("...")
        b1[i].set_hatch("///")
        ax1.text(b0[i].get_x() + w / 2, 102.5, "100%\n(vacuous\nstuck-0)", ha="center", va="bottom", fontsize=7.4, color="#333333")
        ax1.text(b1[i].get_x() + w / 2, 3.0, "0.0%\n(0/64)\nstuck-0", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#b22222")
    ax1.text(b0[3].get_x() + w / 2, 102.5, "100.0%\n(16/16)", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax1.text(b1[3].get_x() + w / 2, 102.5, "100.0%\n(4/4 S)", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#1b5e20")

    legend_handles = [
        Patch(facecolor="#1f77b4", edgecolor="black", label="Exp Out=0 (CHAOS_p1; dotted=vacuous)"),
        Patch(facecolor="#2ca02c", edgecolor="black", label="Exp Out=1 (S; hatched=0% stuck-0)"),
    ]
    ax1.set_xticks(x)
    ax1.set_xticklabels(reg_labels)
    ax1.set_ylabel("Stage 3 Output Pass Rate (%)")
    ax1.set_ylim(0, 156)
    ax1.set_title("Exp 3a–3d: NOT->NOT Cascade & Regeneration Boundary\n(Stage 1->Mid = 100.0% in ALL Regimes; Bulk d>=3 = 1.00000)")
    ax1.legend(handles=legend_handles, loc="upper center", ncol=1, frameon=True, fontsize=8.0)
    ax1.grid(axis="y", alpha=0.3)

    # Panel 2: Wire 1 vs Wire 2 Arrival Times (updated for t_gate=560 & cross-talk shielded)
    t_labels = ["3a Unclocked\nNOT(NOT(1))", "3c Clock-Gated\nNOT(NOT(1))", "3c Clock-Gated\nNOR(1,1;0)", "3d Control\nMid=FROZEN"]
    w1_t = [r3a["NOT_NOT(1)"]["w1_mean_arr_t"], r3c["NOT_NOT(1)_clk"]["w1_mean_arr_t"], r3c["NOR_NOR(1,1;0)_clk"]["w1_mean_arr_t"], 0.0]
    w2_t = [r3a["NOT_NOT(1)"]["w2_mean_arr_t"], r3c["NOT_NOT(1)_clk"]["w2_mean_arr_t"], r3c["NOR_NOR(1,1;0)_clk"]["w2_mean_arr_t"], 0.0]
    x2 = np.arange(4)
    r_w1 = ax2.bar(x2 - w / 2, w1_t, width=w, color="#ff7f0e", edgecolor="black", linewidth=0.8, label="Wire 1 Arrival (kills hMid)")
    r_w2 = ax2.bar(x2 + w / 2, w2_t, width=w, color="#d62728", edgecolor="black", linewidth=0.8, label="Wire 2 False Ignition Arrival")
    ax2.axhline(560, color="#555555", linestyle="--", linewidth=1.0, label="Clock Gate Opens (t=560; hMid settled)")

    ax2.text(r_w1[0].get_x() + w / 2, w1_t[0] + 14, f"{w1_t[0]:.0f}t", ha="center", va="bottom", fontsize=7.6)
    ax2.text(r_w2[0].get_x() + w / 2, w2_t[0] + 14, f"{w2_t[0]:.2f}t\n(w2h0=1t race!)", ha="center", va="bottom", fontsize=7.2, color="#b22222", fontweight="bold")
    ax2.text(r_w1[1].get_x() + w / 2, w1_t[1] + 14, f"{w1_t[1]:.0f}t", ha="center", va="bottom", fontsize=7.6)
    ax2.text(r_w2[1].get_x() + w / 2, w2_t[1] + 14, f"{w2_t[1]:.1f}t\n(CHAOS_p1!)", ha="center", va="bottom", fontsize=7.4, color="#b22222", fontweight="bold")
    ax2.text(r_w1[2].get_x() + w / 2, w1_t[2] + 14, f"{w1_t[2]:.1f}t", ha="center", va="bottom", fontsize=7.6)
    ax2.text(r_w2[2].get_x() + w / 2, w2_t[2] + 14, f"{w2_t[2]:.2f}t\n(CHAOS_p1!)", ha="center", va="bottom", fontsize=7.4, color="#b22222", fontweight="bold")
    ax2.text(x2[3], 24, "Wire 2 SILENT\n(4/4 S, 100%)", ha="center", va="bottom", fontsize=7.8, color="#1b5e20", fontweight="bold")

    ax2.set_xticks(x2)
    ax2.set_xticklabels(t_labels)
    ax2.set_ylabel("Wire Arrival Time (ticks)")
    ax2.set_ylim(0, 1120)
    ax2.set_title("Timing Separation: t=0 Race vs CHAOS_p1 Barrier\n(10×10 Torus, 200 Live Junctions, Cross-Talk Shielded)")
    ax2.legend(loc="upper right", frameon=True, fontsize=7.6)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("Phase 8 Exp 3 — Zero-np.roll 2-Stage Cascade: Exact Isolation of the CHAOS_p1 Regeneration Barrier", fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = IMGS / "fig3_exp3_zero_roll_cascade.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"Wrote {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
