#!/usr/bin/env python3
"""Phase 7 (Round 2 Revised): Publication-quality figures (3 PNGs, combined < 1.2 MB).
Fixes M1 (zero legend/label overlaps) and B1-B3 disclosures on Fig 3.
Portable relative paths via Path(__file__).resolve().parent.parent.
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
IMG  = ROOT / "images"
IMG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.2, "axes.titlesize": 10.2, "axes.titleweight": "bold",
    "axes.labelsize": 9.1, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0,
    "legend.fontsize": 7.4, "figure.dpi": 150,
})

# =========================================================================
# FIGURE 1: Exp 1 — One-Way Valve (Diode) Scan on 6x6 Torus (72 Junctions)
# =========================================================================
d1 = json.load(open(DATA / "exp1_one_way_diode.json"))
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9), constrained_layout=True)

r_keys = ["SYM_XOR_d8_uniform", "SYM_XOR_asym_d8_0_8", "SYM_MAJ_asym_d8_0_8",
          "DIR_XOR_d8_1junc", "DIR_XOR_d8_2junc", "DIR_XOR_d0_2junc", "DIR_MAJ_d0_2junc", "DIR_COPY_d0_2junc"]
r_lbls = ["SYM XOR\nd=8", "SYM XOR\nd=(8,0,8)", "SYM MAJ\nd=(8,0,8)",
          "DIR XOR\nd=8 (1j)", "DIR XOR\nd=8 (2j)", "DIR XOR\nd=0 (2j)", "DIR MAJ\nd=0 (2j)", "DIR COPY\nd=0 (2j)"]

ax = axes[0]
a_surv = [100.0 * d1["rules"][k]["both_A1_B1_n16"]["A_S_all16"] / 16.0 for k in r_keys]
b_kill = [100.0 * d1["rules"][k]["both_A1_B1_n16"]["B_notS_all16"] / 16.0 for k in r_keys]
x = np.arange(len(r_keys)); w = 0.36
b1 = ax.bar(x - w/2, a_surv, w, color="#1f77b4")
b2 = ax.bar(x + w/2, b_kill, w, color="#ff7f0e")
for i in range(len(r_keys)):
    if a_surv[i] == 0.0:
        b2[i].set_facecolor("#bdbdbd"); b2[i].set_edgecolor("#424242"); b2[i].set_hatch("///")
        ax.text(x[i] + w/2, b_kill[i] + 2.0, "Mutual\nkill\n(A=0%)", ha="center", va="bottom", fontsize=6.2, color="#b71c1c", fontweight="bold")
    elif a_surv[i] == 100.0 and b_kill[i] == 100.0:
        ax.text(x[i], 102.0, "100% / 100%", ha="center", va="bottom", fontsize=6.3, fontweight="bold")
    else:
        ax.text(x[i] - w/2, a_surv[i] + 1.8, f"{a_surv[i]:.0f}%", ha="center", va="bottom", fontsize=6.5)
        ax.text(x[i] + w/2, b_kill[i] + 1.8, f"{b_kill[i]:.1f}%", ha="center", va="bottom", fontsize=6.3)
ax.axvline(2.5, color="#424242", ls="--", lw=1.1)
ax.text(1.0, 128, "Native Symmetric\n(All Fail as Diode)", ha="center", va="top", fontsize=7.6, color="#b71c1c", fontweight="bold")
ax.text(5.3, 128, "Modified Directional Local Rules", ha="center", va="top", fontsize=7.6, color="#1b5e20", fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(r_lbls, fontsize=7.3)
ax.set_ylim(0, 155); ax.set_ylabel("All-Phase Rate (%, n=16)")
ax.set_title("(a) Both-Side Collision (A=S, B=S): Survival vs Kill")
ax.legend(handles=[
    Patch(color="#1f77b4", label="Upstream A survives as S (n=16)"),
    Patch(color="#ff7f0e", label="Downstream B -> not-S (n=16)"),
    Patch(facecolor="#bdbdbd", edgecolor="#424242", hatch="///", label="Mutual kill (A=0%)"),
], loc="upper center", ncol=2, fontsize=6.9, framealpha=0.95)
ax.grid(axis="y", alpha=0.3)

ax = axes[1]
bp_both = [100.0 * d1["rules"][k]["both_A1_B1_n16"]["max_backprop_ham_on_A"] for k in r_keys]
bp_rev  = [100.0 * d1["rules"][k]["rev_iso_A0_B1_n4"]["max_rev_ham_A"] for k in r_keys]
ax.bar(x - w/2, bp_both, w, color="#d62728", label="Max back-prop Hamming on A (A=S, B=S)")
ax.bar(x + w/2, bp_rev,  w, color="#9467bd", label="Max reverse leak on A (A=0, B=S)")
for i in range(len(r_keys)):
    if bp_both[i] == 0.0 and bp_rev[i] == 0.0:
        ax.text(x[i], 0.8, "0.00%", ha="center", va="bottom", fontsize=7.0, color="#1b5e20", fontweight="bold")
    else:
        ax.text(x[i] - w/2, bp_both[i] + 0.5, f"{bp_both[i]:.1f}%", ha="center", va="bottom", fontsize=6.3)
ax.axvline(2.5, color="#424242", ls="--", lw=1.1)
ax.set_xticks(x); ax.set_xticklabels(r_lbls, fontsize=7.3)
ax.set_ylim(0, 33); ax.set_ylabel("Max Back-Propagation on hA (%)")
ax.set_title("(b) Reverse Isolation: Exact 0.00% Back-Prop on 2-Junc. Diodes")
ax.legend(loc="upper right", framealpha=0.95); ax.grid(axis="y", alpha=0.3)

fig.suptitle("Phase 7 Exp 1: Native Symmetric vs Modified Directional One-Way Y-Junction Diodes (6x6 Torus, W=32, 72 Junctions)", fontweight="bold")
p1 = IMG / "fig1_exp1_one_way_diode.png"
fig.savefig(p1, dpi=150, bbox_inches="tight")
plt.close(fig)

# =========================================================================
# FIGURE 2: Exp 2 — All-In-Lattice Chaos-Wire Tap Shootout (8x8, W=48)
# =========================================================================
d2 = json.load(open(DATA / "exp2_in_lattice_wire_tap.json"))
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9), constrained_layout=True)

t_keys = ["Tap1a_SYM_XOR_d0", "Tap1b_SYM_XOR_d8", "Tap2a_DIR_XOR_d8_1junc",
          "Tap2b_DIR_XOR_d8_2junc", "Tap2c_DIR_XOR_d0_2junc", "Tap3_BUFFER_1HEX_SYM",
          "Tap4a_DIR_MAJ_d0_2junc", "Tap4b_DIR_MAJ_d8_2junc"]
t_lbls = ["Tap1a\nSYM d=0", "Tap1b\nSYM d=8", "Tap2a\nDIR d=8 (1j)",
          "Tap2b\nDIR d=8 (2j)", "Tap2c\nDIR d=0 (2j)", "Tap3\n1-Hex Buf",
          "Tap4a\nMAJ d=0", "Tap4b\nMAJ d=8"]

ax = axes[0]
s_off_ok  = [100.0 * d2["taps"][k]["tests"]["S_OFF_CTRL"]["total_classes_of_64"].get("S", 0) / 64.0 for k in t_keys]
s_on_kill = [100.0 * (64 - d2["taps"][k]["tests"]["S_ON"]["total_classes_of_64"].get("S", 0)) / 64.0 for k in t_keys]
al_to_s   = [100.0 * d2["taps"][k]["tests"]["AL_ON"]["total_classes_of_64"].get("S", 0) / 64.0 for k in t_keys]

x = np.arange(len(t_keys)); w = 0.27
b_off = ax.bar(x - w, s_off_ok,  w, color="#2ca02c")
b_on  = ax.bar(x,     s_on_kill, w, color="#ff7f0e")
b_al  = ax.bar(x + w, al_to_s,   w, color="#1f77b4")

for i in range(len(t_keys)):
    if s_off_ok[i] == 0.0 and s_on_kill[i] == 100.0:
        b_on[i].set_facecolor("#bdbdbd"); b_on[i].set_edgecolor("#424242"); b_on[i].set_hatch("///")
        ax.text(x[i], 103, "STUCK-AT-0\n(0% silent)", ha="center", va="bottom", fontsize=5.9, color="#b71c1c", fontweight="bold")
    elif s_off_ok[i] == 100.0 and s_on_kill[i] == 0.0:
        ax.text(x[i], 103, "Inert\n(0% kill)", ha="center", va="bottom", fontsize=6.1, color="#424242", fontweight="bold")
    else:
        ax.text(x[i] - w/2, 103, "100% Silent\n100% Kill\n0% A_L->S", ha="center", va="bottom", fontsize=5.9, color="#1b5e20", fontweight="bold")

ax.set_xticks(x); ax.set_xticklabels(t_lbls, fontsize=7.2)
ax.set_ylim(0, 152); ax.set_ylabel("Outcome Rate (%, n=64)")
ax.set_title("(a) All-In-Lattice Tap Outcomes (Zero External Control)")
ax.legend(handles=[
    Patch(color="#2ca02c", label="Silent Wire: S preserved (n=64)"),
    Patch(color="#ff7f0e", label="Active Wire: S -> not-S kill (n=64)"),
    Patch(color="#1f77b4", label="Active Wire: A_L -> S write-1 (n=64)"),
    Patch(facecolor="#bdbdbd", edgecolor="#424242", hatch="///", label="STUCK-AT-0 (0% silent)"),
], loc="upper center", ncol=2, fontsize=6.8, framealpha=0.95)
ax.grid(axis="y", alpha=0.3)

ax = axes[1]
arr_t = [d2["taps"][k]["tests"]["S_ON"]["mean_hop3_arrive_t"] for k in t_keys]
colors_arr = ["#d62728" if t < 20 else "#1f77b4" for t in arr_t]
ax.bar(x, arr_t, 0.55, color=colors_arr)
for i, v in enumerate(arr_t):
    tag = "Self-ignited\n(back-leak)" if v < 20 else "True 3-hop"
    ax.text(x[i], v + 2.0, f"t={v:.1f}\n{tag}", ha="center", va="bottom", fontsize=6.3,
            color="#b71c1c" if v < 20 else "#0d47a1", fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(t_lbls, fontsize=7.2)
ax.set_ylim(0, 122); ax.set_ylabel("Mean Arrival Time at Hop 3 (4,1) [steps]")
ax.set_title("(b) 3-Hop Propagation Integrity vs Breather Back-Leak Ignition")
ax.grid(axis="y", alpha=0.3)

fig.suptitle("Phase 7 Exp 2: All-In-Lattice Chaos-Wire Write Taps (8x8 Torus, W=48, 128 Junctions, Seed on (1,1) Only)", fontweight="bold")
p2 = IMG / "fig2_exp2_in_lattice_wire_tap.png"
fig.savefig(p2, dpi=150, bbox_inches="tight")
plt.close(fig)

# =========================================================================
# FIGURE 3: Exp 3 — 2-Stage & 3-Stage NAND (B1-B3 Disclosures + M1 Fixed)
# =========================================================================
d3 = json.load(open(DATA / "exp3_diode_cascade_and_sr.json"))
fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.0), constrained_layout=True)

ax = axes[0]
a_keys = ["BIDIR_72_clk_baseline", "DIR_72_sim_continuous", "DIR_72_liveY2_settle", "DIR_72_clk_2phase"]
a_lbls = ["Bidir. Clocked\n(Phase 6 Base)", "Dir. Diode\nContinuous", "Dir. Diode\nLive-Y2 Settle", "Dir. Diode\nClock-Gated Y2"]
exp1_r = [100.0 * sum(d3["part_3a_2stage_nand"][k][ab]["strict_FROZEN_pass"] for ab in ("00","01","10")) / 36.0 for k in a_keys]
frz11  = [d3["part_3a_2stage_nand"][k]["11"]["strict_FROZEN_pct"] for k in a_keys]
notS11 = [d3["part_3a_2stage_nand"][k]["11"]["notS_pct"] for k in a_keys]

x3 = np.arange(len(a_keys)); w3 = 0.25
b_e1 = ax.bar(x3 - w3, exp1_r, w3, color="#1f77b4")
b_fz = ax.bar(x3,      frz11,  w3, color="#2ca02c")
b_ns = ax.bar(x3 + w3, notS11, w3, color="#ff7f0e")

b_fz[0].set_facecolor("#bdbdbd"); b_fz[0].set_edgecolor("#424242"); b_fz[0].set_hatch("///")
b_ns[0].set_facecolor("#bdbdbd"); b_ns[0].set_edgecolor("#424242"); b_ns[0].set_hatch("///")
ax.text(x3[0] + w3/2, 102, "STUCK-AT-0\n(0% on exp=1)", ha="center", va="bottom", fontsize=6.4, color="#b71c1c", fontweight="bold")
for i in (1, 2, 3):
    ax.text(x3[i] - w3, exp1_r[i] + 1.5, f"{exp1_r[i]:.0f}%", ha="center", va="bottom", fontsize=6.7, fontweight="bold")
    ax.text(x3[i],      frz11[i] + 1.5,  f"{frz11[i]:.2f}%", ha="center", va="bottom", fontsize=6.3)
    ax.text(x3[i] + w3, notS11[i] + 1.5, f"{notS11[i]:.2f}%", ha="center", va="bottom", fontsize=6.3)
ax.set_xticks(x3); ax.set_xticklabels(a_lbls, fontsize=7.6)
ax.set_ylim(0, 146); ax.set_ylabel("All-Phase Pass Rate (%)")
ax.set_title("(a) 2-Stage NAND (Live Ys1 Sink + External np.roll at t=64)")
ax.legend(handles=[
    Patch(color="#1f77b4", label="NAND=1 rows (n=36, S)"),
    Patch(color="#2ca02c", label="NAND(1,1)=0 strict FROZEN (n=64)"),
    Patch(color="#ff7f0e", label="NAND(1,1)=0 not-S (n=64)"),
    Patch(facecolor="#bdbdbd", edgecolor="#424242", hatch="///", label="STUCK-AT-0 baseline"),
], loc="upper center", ncol=2, fontsize=6.8, framealpha=0.95)
ax.grid(axis="y", alpha=0.3)

ax = axes[1]
in_keys = ["000", "010", "100", "110", "111", "001", "011", "101"]
in_lbls = ["(000)\ne=1", "(010)\ne=1", "(100)\ne=1", "(110)\ne=1", "(111)\ne=1", "(001)\ne=0", "(011)\ne=0", "(101)\ne=0"]
m_nb = [d3["part_3b_3stage_stage_sync"]["DIR_3stage_no_bridge_RR"]["by_input"][k]["strict_FROZEN_pct"] for k in in_keys]
m_b0 = [d3["part_3b_3stage_stage_sync"]["DIR_3stage_bridge_delay0"]["by_input"][k]["strict_FROZEN_pct"] for k in in_keys]
unl_map = {"000": "000_full_4x4", "111": "111_unlocked_A_B_O1", "001": "001_full_4x4x4", "011": "011_unlocked_O1_C_O2", "101": "101_unlocked_O1_C_O2"}
m_un = [d3["part_3b_3stage_unlocked_audit"][unl_map[k]]["strict_FROZEN_pct"] if k in unl_map else np.nan for k in in_keys]

x4 = np.arange(len(in_keys)); w4 = 0.26
ax.bar(x4 - w4, m_nb, w4, color="#bdbdbd", edgecolor="#424242", hatch="///", label="No np.roll (STUCK-AT-1: 0% on e=0)")
ax.bar(x4,      m_b0, w4, color="#2ca02c", label="Stage-sync d=0 (n=16/row; 117/128=91.41%)")
ax.bar(x4 + w4, [0 if np.isnan(v) else v for v in m_un], w4, color="#1f77b4", label="Unlocked all-phase audit (n=64; 001=70.31%)")
for i in range(len(in_keys)):
    if not np.isnan(m_un[i]) and m_b0[i] == 100.0 and m_un[i] == 100.0:
        ax.text(x4[i] + w4/2, 102.0, "100% / 100%", ha="center", va="bottom", fontsize=6.1, color="#0d47a1", fontweight="bold")
    else:
        ax.text(x4[i], m_b0[i] + 1.5, f"{m_b0[i]:.0f}%", ha="center", va="bottom", fontsize=6.4, color="#1b5e20", fontweight="bold")
        if not np.isnan(m_un[i]):
            ax.text(x4[i] + w4, m_un[i] + 1.5, f"{m_un[i]:.1f}%", ha="center", va="bottom", fontsize=6.0, color="#0d47a1", fontweight="bold")
ax.set_xticks(x4); ax.set_xticklabels(in_lbls, fontsize=7.4)
ax.set_ylim(0, 146); ax.set_ylabel("Strict S / FROZEN Pass Rate (%)")
ax.set_title("(b) 3-Stage Clock-Gated NAND->NAND (+3x External np.roll)")
ax.legend(loc="upper center", ncol=1, fontsize=6.7, framealpha=0.95)
ax.grid(axis="y", alpha=0.3)

fig.suptitle("Phase 7 Exp 3: Clock-Gated Directional Diodes + External np.roll Rotations on 72-Junction 6x6 Torus (W=32)", fontweight="bold")
p3 = IMG / "fig3_exp3_diode_cascade_and_sr.png"
fig.savefig(p3, dpi=150, bbox_inches="tight")
plt.close(fig)

for p in (p1, p2, p3):
    print(f"Saved {p.name}: {p.stat().st_size} bytes ({p.stat().st_size / 1024:.1f} KB)")
