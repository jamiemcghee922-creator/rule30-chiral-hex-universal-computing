#!/usr/bin/env python3
"""Phase 6 (Round 2 Revised): Publication-quality figures (3 PNGs, total < 1.2 MB).
Fixes applied from Round 1 Audit:
  - B1/B3/M2: Fig 3 updates Bus B Hop 1 to CHAOS_p1, labels Bus C explicitly as external-observer
              7-step OR readout + external 1-bit write on 127 junctions (3-hop propagation from (1,1)),
              and notes C3 sector-0 crystal lock = 1.0000 vs sector-5 artifact.
  - B4: Fig 2 shows both SET_2 and exact scar_free counts plus finite-size W=24/32/48 summary.
  - B6: Portable relative paths via Path(__file__).resolve().parent.parent.
  - M1: Fig 1 hatches and grays out stuck-at-0 bars and annotates STUCK-AT-0 (0% on exp=1).
"""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMG  = ROOT / "images"
IMG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.5, "axes.titlesize": 10.5, "axes.titleweight": "bold",
    "axes.labelsize": 9.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "legend.fontsize": 8.0, "figure.dpi": 150,
})

# =========================================================================
# FIGURE 1: Exp 1 — Local 2D Routing Audit & 3-Stage Native Cascade (M1, B2)
# =========================================================================
d1 = json.load(open(DATA / "exp1_local_routing_and_3stage.json"))
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.7))

ax = axes[0]
labels = ["Isolated Control\n(sim, 1 junc.)", "Isolated Control\n(clocked, 1 junc.)",
          "Fully Coupled\n(sim, 72 junc.)", "Fully Coupled\n(clocked, 72 junc.)"]
keys   = ["ISOLATED_CONTROL_sim", "ISOLATED_CONTROL_clk",
          "FULLY_COUPLED_LOCAL_BRIDGE_sim", "FULLY_COUPLED_LOCAL_BRIDGE_clk"]

exp1_acc = []
exp0_frz = []
exp0_notS = []
for k in keys:
    rec = d1["part_1a_nand_audit"][k]
    p1 = sum(rec[ab]["strict_FROZEN_pass"] for ab in ("00", "01", "10"))
    t1 = sum(rec[ab]["total"] for ab in ("00", "01", "10"))
    exp1_acc.append(100.0 * p1 / t1)
    exp0_frz.append(100.0 * rec["11"]["strict_FROZEN_acc"])
    exp0_notS.append(100.0 * rec["11"]["notS_acc"])

x = np.arange(len(labels)); w = 0.27
b1 = ax.bar(x - w, exp1_acc,  w, color="#1f77b4", label="NAND=1 rows (n=36, S)")
b2 = ax.bar(x,     exp0_frz,  w, color="#2ca02c", label="NAND(1,1)=0 strict FROZEN (n=64)")
b3 = ax.bar(x + w, exp0_notS, w, color="#ff7f0e", label="NAND(1,1)=0 not-S (n=64)")

for idx in range(len(keys)):
    if exp1_acc[idx] == 0.0:
        for bar in (b2[idx], b3[idx]):
            bar.set_facecolor("#bdbdbd")
            bar.set_edgecolor("#424242")
            bar.set_hatch("///")
        ax.text(x[idx] + w/2, max(exp0_frz[idx], exp0_notS[idx]) + 2.5,
                f"FRZ:{exp0_frz[idx]:.2f}%*\nSTUCK-AT-0\n(0% on exp=1)",
                ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#b71c1c")
    else:
        ax.text(x[idx] - w, exp1_acc[idx] + 1.5, f"{exp1_acc[idx]:.0f}%", ha="center", va="bottom", fontsize=7.2)
        ax.text(x[idx],     exp0_frz[idx] + 1.5, f"{exp0_frz[idx]:.2f}%", ha="center", va="bottom", fontsize=6.8)
        ax.text(x[idx] + w, exp0_notS[idx] + 1.5, f"{exp0_notS[idx]:.2f}%", ha="center", va="bottom", fontsize=6.8)

ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.0)
ax.set_ylim(0, 145); ax.set_ylabel("Exact Pass Rate (%)")
ax.set_title("(a) 2-Stage Local NAND: Isolated vs 72-Junction Torus")
ax.legend(loc="upper center", ncol=2, fontsize=7.2, framealpha=0.95)
ax.grid(axis="y", alpha=0.3)

ax = axes[1]
inputs  = ["(0,0,0)", "(0,1,0)", "(1,0,0)", "(0,0,1)", "(0,1,1)", "(1,0,1)", "(1,1,0)", "(1,1,1)"]
in_keys = ["000", "010", "100", "001", "011", "101", "110", "111"]
ts_d0 = d1["part_1c_3stage_and_sr"]["three_stage_NAND"]["delay_0"]
ts_d1 = d1["part_1c_3stage_and_sr"]["three_stage_NAND"]["delay_1"]
d0_p = [100.0 * ts_d0[k]["strict_FROZEN_acc"] for k in in_keys]
d1_p = [100.0 * ts_d1[k]["strict_FROZEN_acc"] for k in in_keys]
exp_v = [ts_d0[k]["expected"] for k in in_keys]
x2 = np.arange(len(inputs)); w2 = 0.36
bars_d0 = ax.bar(x2 - w2/2, d0_p, w2, color="#d62728", label="3-Stage Native (delay=0)")
bars_d1 = ax.bar(x2 + w2/2, d1_p, w2, color="#ff7f0e", label="3-Stage Native (delay=1)")
for i in range(len(inputs)):
    if exp_v[i] == 0:
        bars_d0[i].set_facecolor("#bdbdbd"); bars_d0[i].set_edgecolor("#424242"); bars_d0[i].set_hatch("///")
        bars_d1[i].set_facecolor("#e0e0e0"); bars_d1[i].set_edgecolor("#616161"); bars_d1[i].set_hatch("///")
        ax.text(x2[i], max(d0_p[i], d1_p[i]) + 2.0, "exp=0\nSTUCK-AT-0\n(vacuous)", ha="center", va="bottom", fontsize=6.4, color="#424242", fontweight="bold")
    elif d0_p[i] == 0.0 and d1_p[i] == 0.0:
        ax.text(x2[i], 2.0, "0.00%", ha="center", va="bottom", fontsize=7.0, color="#b71c1c", fontweight="bold")
    else:
        ax.text(x2[i] - w2/2, d0_p[i] + 1.8, f"{d0_p[i]:.2f}%", ha="center", va="bottom", fontsize=6.3)
        ax.text(x2[i] + w2/2, d1_p[i] + 1.8, f"{d1_p[i]:.2f}%", ha="center", va="bottom", fontsize=6.3)
ax.set_xticks(x2); ax.set_xticklabels(inputs, rotation=20, fontsize=8.0)
ax.set_ylim(0, 128); ax.set_ylabel("Strict Pass Rate (%) (n=16 phases/input)")
ax.set_title("(b) 3-Stage Native NAND->NAND (72 junc., B2 fixed)")
ax.legend(loc="upper right", fontsize=7.4); ax.grid(axis="y", alpha=0.3)

fig.suptitle("Phase 6 Exp 1: Local 2D Routing Failure & 3-Stage Native Cascade (6x6 Torus, W=32)", fontweight="bold")
plt.tight_layout()
p1 = IMG / "fig1_exp1_local_routing_audit.png"
fig.savefig(p1, dpi=150, bbox_inches="tight")
plt.close(fig)

# =========================================================================
# FIGURE 2: Exp 2 — Complementary Scar Parity Law (W=32, B4 revised)
# =========================================================================
rows_2b = list(csv.DictReader(open(DATA / "exp2_scar_phase_matrix.csv")))
fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.3), constrained_layout=True)

specs = [("1bit_dx0", "(a) 1-Bit Write (dx=0)\nSET_2=4/16, scar-free=2/16"),
         ("1bit_dx_m1", "(b) 1-Bit Write (dx=-1)\nSET_2=12/16, scar-free=5/16"),
         ("xor_collision_S_p0", "(c) Y-Junc. XOR Collision\nSET_2=11/16, scar-free=5/16")]

for ax, (key, title) in zip(axes, specs):
    mat_scar = np.zeros((4, 4))
    mat_set2 = np.zeros((4, 4), dtype=int)
    mat_sf   = np.zeros((4, 4), dtype=int)
    for row in rows_2b:
        if row["W"] != "32" or row["proto"] != key: continue
        p = int(row["phi0"]); dt = int(row["dt"])
        mat_scar[p, dt] = 100.0 * float(row["hA_dw"])
        mat_set2[p, dt] = 1 if row["set2_xor_4bit"] == "S" else 0
        mat_sf[p, dt]   = 1 if row["scar_free"] == "True" else 0
    im = ax.imshow(mat_scar, cmap="RdYlGn_r", vmin=0, vmax=30, aspect="auto")
    for p in range(4):
        for dt in range(4):
            tag = "SF" if mat_sf[p, dt] else ("S2" if mat_set2[p, dt] else "X")
            col = "black" if mat_scar[p, dt] < 18 else "white"
            ax.text(dt, p, f"{tag}\n{mat_scar[p,dt]:.2f}%", ha="center", va="center", fontsize=7.5, color=col, fontweight="bold")
    ax.set_xticks(range(4)); ax.set_xticklabels([f"dt={i}" for i in range(4)])
    ax.set_yticks(range(4)); ax.set_yticklabels([f"phi0={i}" for i in range(4)])
    ax.set_xlabel("Wait Delay dt (mod 4)")
    if ax is axes[0]: ax.set_ylabel("Initial Phase phi0")
    ax.set_title(title)

cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.88, pad=0.02)
cbar.set_label("Post-Reset Permanent hA Defect (%)")
fig.suptitle("Phase 6 Exp 2b: Complementary Parity Law at W=32 (SF=0% defect, S2=SET_2 w/ 1-3 cell pinned defect; holds W=32,48; breaks W=24)",
             fontweight="bold")
p2 = IMG / "fig2_exp2_scar_phase_law.png"
fig.savefig(p2, dpi=150, bbox_inches="tight")
plt.close(fig)

# =========================================================================
# FIGURE 3: Exp 3 — Clean Signal Buses on 8x8 Torus (B1, B3, M2 revised)
# =========================================================================
d3 = json.load(open(DATA / "exp3_clean_signal_buses.json"))
fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.5))

ax = axes[0]
hops = np.arange(4)
h_labels = ["Hop 0\n(1,1)", "Hop 1\n(2,1)", "Hop 2\n(3,1)", "Hop 3\n(4,1)"]
busA_imp = [100.0 * x for x in d3["bus_A_crystal_pinhole"]["single_1bit_impulse"]["max_ham_by_hop"]]
busA_p4  = [100.0 * x for x in d3["bus_A_crystal_pinhole"]["period4_pulse_train_64"]["max_ham_by_hop"]]
busB_xor = [100.0 * x / 4.0 for x in d3["bus_B_breather_relay"]["xor_d8"]["hop_S_counts_of_4"]]
busB_maj = [100.0 * x / 4.0 for x in d3["bus_B_breather_relay"]["maj_d0"]["hop_S_counts_of_4"]]

ax.plot(hops, busA_imp, "o-", color="#1f77b4", lw=2, label="Bus A: 1-bit impulse (max % diff)")
ax.plot(hops, busA_p4,  "s--", color="#17becf", lw=2, label="Bus A: p=4 train (max % diff)")
ax.plot(hops, busB_xor, "^-", color="#d62728", lw=2, label="Bus B: S-relay XOR d=8 (% S; Hop1=CHAOS_p1)")
ax.plot(hops, busB_maj, "v:", color="#9467bd", lw=2, label="Bus B: S-relay MAJ d=0 (% S; all FROZEN)")
ax.annotate("Hop 1: 4/4 CHAOS_p1\n(B3: seam 4 -> seam 0)", xy=(1, 0), xytext=(1.15, 28),
            arrowprops=dict(arrowstyle="->", color="#d62728"), fontsize=7.5, color="#b71c1c")
ax.set_xticks(hops); ax.set_xticklabels(h_labels)
ax.set_ylim(-5, 114); ax.set_ylabel("Signal Reach / Survival (%)")
ax.set_title("(a) Bus A (Crystal Pinhole) & Bus B (Breather Relay)")
ax.legend(loc="upper right", fontsize=7.4); ax.grid(True, alpha=0.3)

ax = axes[1]
c_keys   = ["C1_ext_unfiltered_1step_AL", "C2_ext_rectified_7stepOR_AL",
            "C3_ext_rectified_7stepOR_S_ON", "C4_ext_rectified_7stepOR_S_OFF"]
c_labels = ["C1: Ext 1-step\n(A_L, ON)", "C2: Ext 7-step OR\n(A_L, ON)",
            "C3: Ext 7-step OR\n(S, ON)", "C4: Ext 7-step OR\n(S, OFF)"]
fire_rates = []
phi2_conv  = []
for ck in c_keys:
    bp = d3["bus_C_external_rectified_chaos_wire"][ck]["by_phase"]
    tot_f = sum(bp[str(p)]["tap_fired"] for p in range(4))
    fire_rates.append(100.0 * tot_f / 64.0)
    if "AL" in ck:
        phi2_conv.append(100.0 * bp["2"]["classes"].get("S", 0) / 16.0)
    elif "S_ON" in ck:
        phi2_conv.append(100.0 * bp["2"]["classes"].get("CHAOS_p1", 0) / 16.0)
    else:
        phi2_conv.append(100.0 * bp["2"]["classes"].get("S", 0) / 16.0)

x3 = np.arange(len(c_keys)); w3 = 0.36
ax.bar(x3 - w3/2, fire_rates, w3, color="#ff7f0e", label="Ext. Tap Fire Rate (all 4 phases, n=64)")
ax.bar(x3 + w3/2, phi2_conv,  w3, color="#2ca02c", label="Target Outcome at phi=2 (n=16)")
for i in range(len(c_keys)):
    ax.text(x3[i] - w3/2, fire_rates[i] + 1.5, f"{fire_rates[i]:.2f}%", ha="center", va="bottom", fontsize=7.0)
    ax.text(x3[i] + w3/2, phi2_conv[i] + 1.5,  f"{phi2_conv[i]:.2f}%",  ha="center", va="bottom", fontsize=7.0)
ax.text(2.0, 50, "C3: seam-0 lock=1.0000\n(CHAOS_p1 = sector-5\nwire-adjacent artifact)",
        ha="center", va="center", fontsize=6.9, bbox=dict(boxstyle="round,pad=0.3", fc="#fff8e1", ec="#ff8f00"))
ax.set_xticks(x3); ax.set_xticklabels(c_labels, fontsize=7.8)
ax.set_ylim(0, 125); ax.set_ylabel("Rate (%)")
ax.set_title("(b) Bus C: Ext-Observer 7-Step OR + Ext 1-Bit Write (127 junc.)")
ax.legend(loc="upper left", fontsize=7.2); ax.grid(axis="y", alpha=0.3)

fig.suptitle("Phase 6 Exp 3: Signal Bus Shootout (8x8 Torus, W=48; Bus C = 3-Hop Prop. from (1,1), Cladding d>=3 Lock = 1.00000)",
             fontweight="bold")
plt.tight_layout()
p3 = IMG / "fig3_exp3_clean_signal_buses.png"
fig.savefig(p3, dpi=150, bbox_inches="tight")
plt.close(fig)

for p in (p1, p2, p3):
    print(f"Saved {p.name}: {p.stat().st_size / 1024:.1f} KB")
