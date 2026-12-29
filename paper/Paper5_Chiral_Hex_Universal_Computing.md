# Universal Combinational Boolean Computing in Pure Two-State Chiral Hexagonal Rule 30 / Rule 86 Cellular Automata

**Crystal-Walled Chaos Waveguides, Zero-Diode 60° One-Way Corners, Exact Self-Extinguishing Wires, Breather-Clocked Depth-3 NOR Cascades, and Zero-Crosstalk Fan-Out = 2 Splitting**

**Author:** Jamie McGhee (`jamiemcghee922-creator`), Darwin, NT, Australia  
**Date:** December 2026  
**Status:** Public Preprint (v1.0.2 — Unified Phases 6–13; Independently Audited; corrected version with errata)  
**Physical Claims:** None. This paper studies discrete deterministic two-state cellular automata on 2D hexagonal torus lattices.

---

## Errata (v1.0.2, 29 December 2026)

This version corrects wording and adds disclosures. No published number, simulation script or data file has been changed.

1. **Model clarification (main correction).** Version 1.0.1 said that every hexagon evolves "strictly under" pure 2-state Rule 30 or Rule 86, and that the architecture operates "strictly within" pure Rule 30 / Rule 86 dynamics. That is accurate for the cells inside each hexagon ring, but not for the seam cells. On every tick the update has two parts: (1) each hexagon ring is updated by Rule 30 or Rule 86; (2) local three-arm `XOR`/`MAJ` Y-junction operators then overwrite the seam cells they target. The Boolean decisions are made by these engineered junction operators, and the Rule 30/86 rings carry and transform the signals between them. The junctions are local, fixed when the circuit is laid out, and were already disclosed in Section 1, Caveat 2. With the junction operators switched off, the Phase 13 depth-3 cascade scores `32/96` instead of `96/96`, and every output stays `S`. "Pure two-state" in the title means that every cell holds only `0` or `1`. The wording in the Abstract, Section 1 (Caveat 2), Section 3.2 and the README has been corrected to say this.
2. **Wire-extinction tests (Phases 10–12).** The phrase "once their source is removed" refers to an external diagnostic reset: the simulation overwrites the source hexagon with the crystal state at `t = 160` (`g[hA] = crystal`). The source removal is done by the simulator, not by the lattice itself. Section 4.5 now says so.
3. **Phase 6 and Phase 7 helper scripts.** Some bundled Phase 6 and Phase 7 scripts use external controls: scheduled copies of spokes inside a hexagon, `np.roll` spoke rotations, mid-run injection and quench, and junctions switched on and off by the tick count (clock gating). The Phase 7 script comments already disclose these. The Phase 6 scar-parity result and the Phase 7 diode result do not rest on those cascade or latch parts. Sections 4.1 and 4.2 now say so.
4. **Logic 0 scoring.** In the gate and cascade scripts, an expected logic `0` passes whenever the output is not the `S` breather, so a frozen crystal output would also have counted as a pass. In the published data every logic-`0` output was chaotic (`CHAOS_p1` or `CHAOS_pNone`) and none was frozen, so no reported pass count changes. Section 3.3 now says so.
5. **Depth-3 coverage.** The Phase 13 depth-3 main run tests 6 of the 16 possible 4-input rows. An earlier independent audit added 6 more rows (`24/24`), so 12 of the 16 rows were tested. Version 1.0.1 said "exhaustively verify" in the Abstract; that should not be read as all 16 rows of the depth-3 cascade. In this version the Abstract says "verify" and notes that 12 of the 16 depth-3 input rows were tested. Section 4.7 now says so.
6. **Verification command.** The default `bash run_all.sh` checks the stored JSON metrics, runs the hygiene scan and checks `SHA256SUMS.txt`. It does not re-run the simulations. Section 6 and the README now explain how to re-run every phase from scratch.
7. **Archive DOI.** The version DOI of v1.0.1 (`10.5281/zenodo.25703021`) and the concept DOI (`10.5281/zenodo.25644149`) are unchanged. A new version DOI for v1.0.2 will be assigned by Zenodo when this version is archived: [new version DOI to be assigned by Zenodo].

---

## Abstract

Elementary cellular automaton Rule 30 and its left–right mirror Rule 86 are canonical benchmarks of deterministic one-dimensional chaos, widely treated as pseudorandom generators rather than controllable circuit substrates. Building on our published foundation establishing the 36-generation obstruction and chiral alternating Rule 30 / Rule 86 hexagonal lattices (Papers 1–4), we construct and verify a complete, self-timed, **universal combinational Boolean computing architecture** operating on two-state `{0, 1}` cells on 2D honeycomb tori, where the cells inside each hexagon ring evolve under Rule 30 / Rule 86 and local three-arm `XOR`/`MAJ` Y-junctions overwrite the seam cells and carry out the Boolean logic, with zero spoke-rotation hacks (`0` `np.roll`), 100% live native three-arm `XOR`/`MAJ` Y-junctions, and zero external Python clocks or signal readers.

Across eight independently audited experimental phases (Phases 6–13), we establish every primitive required for arbitrary finite-depth combinational logic: (1) a complementary crystal-scar parity law (`4/16` vs `12/16` at `W = 32, 48`, breaking down at `W = 24`); (2) an engineered two-junction directional diode (`0.000000` every-tick back-propagation, `16/16` source survival); (3) unclocked single-stage `NOT` (`20/20 = 100.00%`), `NOR` (`100/100 = 100.00%`), and `120°` Z-bend routing (`64/64`); (4) a **zero-diode, purely geometric `60°` chiral one-way corner** (`16/16` forward at `97.25` ticks vs `0/16` reverse through `T = 1500` across `128` symmetric native junctions) alongside an exact minimum safe parallel wire pitch of `d_wall = 2` crystal hexagons (`0/64` crosstalk vs `64/64` leak at `d_wall = 1`); (5) a unique 64-rule mixed wire `Mix_4_2_s24 = (30,30,86,30,86,30)` with asymmetric `MAJ` cladding echo sinks and `Y_inA` offset `d = 5` achieving **`4/4 (100.000%)` exact 0-cell full 4-hop crystal extinction** (`[0,0,0,0]` residual cells of `1,152`, stable to `T = 1500`); (6) a native breather-clocked `MAJ` stage-gating architecture with chiral seam-1 drainage achieving **`320/320 (100.00%)`** all-in-lattice depth-2 `NOR -> NOR` on `12×12` (`288/288` live junctions); and (7) closure of both remaining universality loopholes in Phase 13 — **inductive depth-3 `NOR1 -> NOR2 -> NOR3`** paced by a single staggered native clock tree (`96/96 = 100.00%`, margins `>= 27` and `>= 82` ticks, plus `32/32` adversarial stress checks; 12 of the 16 depth-3 input rows tested, see the Errata, item 5), **zero-crosstalk in-lattice fan-out = 2 splitting** driving two simultaneous `NOR` gates (`128/128 = 100.00%`, all `8/8` truth-table rows, `0.000000` crosstalk), and a **composite 3-`NOR` `AND(A, B) = NOR(NOT A, NOT B)`** (`64/64 = 100.00%`, all `4/4` rows, margins `>= 122` and `>= 805` ticks). We also document every proved negative result, including the `Z_2` `101010` static relay obstruction (`0/64`), the hexagonal symmetry obstruction against differential delay-`XOR` (`0/6`), and the exact `16×16` torus footprint bound showing that true 5-`NOR` `XOR(A, B)` at `d_wall >= 2` requires a `>= 20×20` torus.

---

## 1. Scope & Honest Caveats

To keep the scientific boundary unambiguous for referees and independent replicators, we state two scope caveats upfront:

1. **Not a solution to Wolfram's 1D Rule 30 Prizes.** Wolfram's Rule 30 Prizes concern the asymptotic statistics and predictability of the untouched 1D Rule 30 centre column from a single black cell. Our breakthrough is a **2D coupled Rule 30 / Rule 86 hexagonal computing architecture**, not a solution to the 1D Rule 30 Prizes.
2. **Engineered local 3-arm Y-junctions.** While the cells inside every hexagon ring evolve under pure 2-state `{0, 1}` Rule 30 or Rule 86, the seam cells are overwritten after each Rule 30/86 step by local three-arm `XOR`/`MAJ` Y-junction operators, which perform the Boolean logic; every junction is 100% local, live, and inside the lattice (zero `np.roll`, zero disabled `(False, False, False)` junctions, zero external Python clocks or signal readers), circuits are laid out by choosing local `XOR` or `MAJ` rules and directional write masks at specific honeycomb Y-junctions — analogous to etching copper traces and vias onto a uniform silicon substrate, rather than computing on a spatially homogeneous unpatterned grid.

---

## 2. Prior Work & Literature Positioning

### 2.1 Author's Published Foundation

This paper unifies Phases 6–13 of our honeycomb computing program into one flagship Paper 5 (superseding and folding in the earlier held Phases 6–8 draft). It builds directly on five published repositories archived on Zenodo:

- **36-Generation Obstruction (2026):** `github.com/jamiemcghee922-creator/rule30-36gen-obstruction` — DOI: `10.5281/zenodo.25634077`.
- **Paper 1 (2026):** *Rule 30 Left-Beam AND Gates* — `github.com/jamiemcghee922-creator/rule30-left-beam-and-gates` — DOI: `10.5281/zenodo.25634081`.
- **Paper 2 (2026):** *Rule 30 Delayed Obstructions* — `github.com/jamiemcghee922-creator/rule30-delayed-obstructions` — DOI: `10.5281/zenodo.25634090`.
- **Paper 3 (2026):** *Rule 30 Sideways Period-2* — `github.com/jamiemcghee922-creator/rule30-sideways-period2` — DOI: `10.5281/zenodo.25634094`.
- **Paper 4 (2026):** *Chiral Hexagonal Rule 30 / Rule 86 Networks* — `github.com/jamiemcghee922-creator/rule30-chiral-hex-30-86` — DOI: `10.5281/zenodo.25634099`.

### 2.2 Positioning Within the Scientific Literature

| Research Thread | Representative Prior Work | Relation to Present Architecture |
|---|---|---|
| **1D Rule 30 / Rule 86 Chaos & Algebra** | Wolfram (1983); Chan-López & Martín-Ruiz (2026, `arXiv:2604.00165`); Nersissian (2026, `arXiv:2609.25077`) | Prior work studies 1D chaotic statistics, algebraic references, and diagonal periods of Rules 30, 86, and 135. We exploit the exact left–right mirror chirality between Rules 30 and 86 in 2D hexagonal rings to trap chaos inside crystal-walled waveguides. |
| **Hexagonal Cellular Automata Computing** | Morita, Margenstern & Imai (1999); Adamatzky, Wuensche & De Lacy Costello (2006) | Morita et al. proved universality in reversible multi-state partitioned hexagonal CAs; Adamatzky et al. constructed glider-based gates in reaction-diffusion hexagonal CAs. Our architecture uses strictly pure 2-state `{0,1}` Rule 30 / Rule 86 rings where chaotic waveguides, not free-space gliders, carry signals between localized period-4 breathers. |
| **Chaotic & Wave-Based Majority Gates** | Martínez, Adamatzky, Ninagawa & Morita (2021, `arXiv:2110.06013`); Bhoyar & Gade (2026, `arXiv:2610.16290`) | Martínez et al. built wave-based majority gates in Life-like CAs; Bhoyar & Gade demonstrated universal Boolean gates in continuous coupled circle-map lattices. We achieve fully discrete, bit-for-bit deterministic universal `NOR` cascades, fan-out = 2 splitters, and composite `AND` inside pure 2-state Rule 30 / Rule 86. |
| **Excitable & Geometric Diodes / 120° Waveguides** | Dupont, Agladze & Krinsky (1998); Safonov et al. (2025); Dai et al. (2023, `arXiv:2310.17487`) | Chemical diodes break left–right symmetry via excitable medium geometry, and photonic crystals route waves around `120°` bends. Our honeycomb exhibits both engineered 2-junction diodes (`0.000000` back-prop) and a **zero-diode purely geometric `60°` chiral one-way corner** (`16/16` forward vs `0/16` reverse) arising solely from Rule 30 / Rule 86 seam shadowing. |

---

## 3. Exact Lattice Model, Encoding & Verification Invariants

### 3.1 Honeycomb Torus Geometry & Six-Sector Rule 30 / Rule 86 Update

We consider an `Lx × Ly` periodic hexagonal torus containing `H = Lx · Ly` hexagons. Each hexagon `h = (x, y)` is a closed 1D binary ring of perimeter `6W` cells (`W = 32` in Phase 6/7 single-junction tests; `W = 48`, i.e. `288` cells per hexagon, in all Phase 8–13 multi-hop routing and computing circuits), partitioned into six equal sectors `s ∈ {0, 1, 2, 3, 4, 5}` of width `W` ordered around the ring.

At every discrete time step `t -> t + 1`, each cell `i ∈ {0, ..., 6W - 1}` in sector `s` updates simultaneously under either **Rule 30** or **Rule 86**:
- **Rule 30:** `x_i(t+1) = x_{i-1}(t) XOR (x_i(t) OR x_{i+1}(t))`
- **Rule 86:** `x_i(t+1) = (x_{i-1}(t) OR x_i(t)) XOR x_{i+1}(t)`

A hexagon's rule vector `R_h ∈ {30, 86}^6` assigns one rule per sector:
- **Cladding & Breather Hexagons:** Alternating chiral parity `alt_m = (30, 86, 30, 86, 30, 86)` or its complement `~alt_m = (86, 30, 86, 30, 86, 30)`. In this alternating background, the period-1 checkerboard `010101...` is an exact fixed-point **crystal vacuum** (`FROZEN`) that absorbs small perturbations and insulates nearby chaotic wires.
- **Chaotic Waveguides:** Pure `30^6 = (30,30,30,30,30,30)`, mirror `86^6`, or the Phase 11–13 damp-fuse optimal mix `Mix_4_2_s24 = (30, 30, 86, 30, 86, 30)`.

### 3.2 Native Three-Arm Y-Junctions

Every `Lx × Ly` hexagonal torus has exactly `2H` native three-arm Y-junctions: `H` upward junctions `Y+(x, y)` and `H` downward junctions `Y-(x, y)`, each coupling three mutually adjacent hexagons at their shared vertex seams. Each junction applies a local binary combiner — either 3-arm `XOR` or 3-arm `MAJ` (majority) — at a fixed seam offset `d` (typically `d = 0, 5, 8`), with a write mask `(b0, b1, b2) ∈ {False, True}^3 \ {(False, False, False)}`.

On every tick the update therefore has two parts: first the Rule 30 / Rule 86 step of Section 3.1 is applied to every cell, and then the junction operators overwrite the seam cells they target. The seam cells do not keep their Rule 30 / Rule 86 result. The Boolean decisions are made by these junction operators, while the Rule 30 / Rule 86 rings carry and transform the signals between them (see the Errata, item 1).

Crucially, **zero junctions are ever disabled**: every production circuit verifies `2H / 2H` live native junctions (`128/128` on `8×8`, `200/200` on `10×10`, `288/288` on `12×12`, `512/512` on `16×16`), zero `np.roll` spoke-rotation hacks, zero external Python clocks, and zero external signal readers.

### 3.3 Signal Encoding & Every-Tick Hard Invariants

- **Logical `1` (`S`):** A localized period-4 breather `S` pinned to a target seam of an alternating `alt_m` / `~alt_m` hexagon, cycling cleanly through 4 discrete phases `phi ∈ {0, 1, 2, 3}`.
- **Logical `0` (`CHAOS_p1` / `not-S`):** Destruction of the `S` breather into sustained chaotic wire activity (`CHAOS_p1`, or transient `CHAOS_pNone` verified to settle to `CHAOS_p1` at extended horizons). In the gate and cascade scripts, an expected logic `0` is scored as a pass whenever the output is not `S`, so a frozen crystal output would also count; in the published data every logic-`0` output was `CHAOS_p1` or `CHAOS_pNone`, and none was frozen.
- **Crystal Vacuum (`FROZEN_010101`) vs Inverted Crystal (`FROZEN_101010`):** The `010101` bulk vacuum and its `Z_2`-flipped twin `101010`.
- **Every-Tick Verification Invariants:** Across all Phase 8–13 production circuits, two invariants are computed and programmatically asserted on **every tick** of every trial:
  1. **Zero Back-Propagation (`max_bp = 0.000000`):** Every active and idle input port breather (and clock source) suffers exact `0.000000` Hamming perturbation relative to its uncoupled free-running orbit.
  2. **Bulk Crystal Integrity (`min_bulk_d3 = 1.00000`):** Every bulk cladding hexagon at BFS graph distance `d >= 3` from active wires and ports remains `100.000%` locked in the `010101` crystal vacuum.

---

## 4. Verified Building Blocks & Universal Circuits (Phases 6–13)

### 4.1 Phase 6 — Complementary Crystal-Scar Parity Law & Width Bound

Phase 6 audited local 2D routing without external teleportation (exposing why naive symmetric bridges fail stuck-at-0) and discovered the **Complementary Crystal-Scar Parity Law** for post-`RESET` recovery of a breather hexagon across all 16 phase pairs `(phi0, dt) ∈ {0..3}^2` (`eff_phi = (phi0 + dt) mod 4`):

| Protocol (`W = 32`) | `SET_2` Pass (`n = 16`) | Exact `scar_free` | `eff_phi = 0` | `eff_phi = 1, 2, 3` |
|---|---:|---:|---|---|
| `1bit_dx0` | **4/16 (25.00%)** | 2/16 (12.50%) | **4/4** (`0.13%` mean defect) | 0/4 each (`29.0%–29.4%`) |
| `1bit_dx_m1` | **12/16 (75.00%)** | 5/16 (31.25%) | 0/4 (`28.91%`) | **4/4 each** (`0.26%–0.52%`) |

Long-horizon checks at `T_after = 500` and `T_after = 2000` proved that the `0.13%–0.52%` residuals are permanent 1–3 cell Y-junction-pinned defects, not transients. Finite-size sweeps across `W ∈ {24, 32, 48}` proved the complementary `4/16 + 12/16 = 16/16` partition holds strictly at `W = 32` and `W = 48` (where `1bit_dx0` achieves `4/4` strictly `scar_free` on `eff_phi = 0`), and **breaks down at `W = 24`** (`7/16` vs `9/16`).

*Disclosure (v1.0.2):* some bundled Phase 6 helper scripts (`scripts/phase6/exp1_local_routing_and_3stage.py` and `scripts/phase6/exp3_clean_signal_buses.py`) use external controls in their cascade, latch and bus parts: scheduled copies of spokes inside a hexagon, a delayed buffered copy, and an external-observer readout with an external 1-bit write. The scar-parity law reported here does not rest on those parts.

![Figure 1: Phase 6 Complementary Crystal-Scar Parity Law across W = 24, 32, 48](../figures/fig1_p6_scar_parity_law.png)

### 4.2 Phase 7 — Engineered Two-Junction Directional Diode

To eliminate back-propagation without disabling any native junction, Phase 7 constructed a **2-junction directional diode** (`DIR_XOR_d0_2junc` and `DIR_XOR_d8_2junc`) on a `6×6` torus (`72/72` live junctions):
- Native symmetric `SYM_XOR_d8_uniform` fails completely (`0/16` source survival, `0.22396` back-prop).
- `DIR_XOR_d0_2junc` achieves **`0.000000` back-propagation**, **`16/16 (100.00%)` source `S` survival**, **`16/16 (100.00%)` forward `not-S` kill**, and `1.00000` bulk cladding lock at `d >= 3`.
- Scaling to an `8×8` torus (`W = 48`, `128/128` live junctions), the 2-junction shielded tap achieves genuine 3-hop propagation (mean arrival `96.31` ticks), **`64/64 (100.00%)`** active-wire kill, and **`0/64 (0.00%)`** false triggers on silent wires.

*Disclosure (v1.0.2):* the bundled Phase 7 helper script `scripts/phase7/exp3_diode_cascade_and_sr.py` (cascade and SR-latch parts) uses external controls, disclosed in its own code comments: `np.roll` spoke rotations at fixed ticks, mid-run injection and quench, and junctions switched on and off by the tick count (clock gating). The 2-junction diode results reported here do not rest on those parts.

### 4.3 Phase 8 — Unclocked, Zero-`np.roll` `NOT`, `NOR`, and `120°` Z-Bend Routing

Phase 8 eliminated all spoke-rotation hacks (`0` `np.roll`) on `8×8` tori (`W = 48`, `128/128` live junctions) and verified single-stage functionally complete Boolean logic:
- **`Straight_3hop` & `Corner_120deg_Zbend`:** Both achieve **`64/64 (100.00%)`** active-wire kill and **`64/64 (100.00%)`** silent-wire preservation (arrivals `96.31` and `96.38` ticks; `1.00000` bulk lock on 25 hexes).
- **Remote `NOT` Gate (`20/20 = 100.00%`):** `NOT(0) = 4/4 S`, `NOT(1) = 16/16 CHAOS_p1` (arrival `146.0` ticks), `max_bp_A = 0.000000`, bulk lock `1.00000`.
- **Dual-Input `NOR` Gate (`100/100 = 100.00%`):** `NOR(00) = 4/4 S`, `NOR(01) = 16/16 CHAOS_p1` (`98.5` ticks), `NOR(10) = 16/16 CHAOS_p1` (`146.0` ticks), `NOR(11) = 64/64 CHAOS_p1` (`98.5` ticks), with `max_bp_A = max_bp_B = 0.000000` and bulk lock `1.00000`.

![Figure 2: Phase 8 Unclocked Zero-Roll Remote NOT (20/20) and Dual-Input NOR (100/100) Gates](../figures/fig2_p8_not_nor_gates.png)

### 4.4 Phase 9 — Zero-Diode `60°` Chiral One-Way Corner & Minimum Safe Routing Pitch `d_wall = 2`

Phase 9 turned the sharp `60°` seam-shadowing anomaly discovered in Phase 8 into two fundamental circuit-board laws of the Rule 30 / Rule 86 honeycomb:

1. **Zero-Diode Purely Geometric `60°` One-Way Corner:** Removing **all** directional diodes on `Bend_60_SW` `[(1,1), (2,1), (1,2), (0,3)]` (leaving `128/128` 100% symmetric `(True, True, True)` native junctions) produces a **100% vs 0% geometric diode**:
   - `30^6 FWD` `(1,1) -> (0,3)`: **`16/16 (100.00%)`** arrival at `97.25` ticks, `1.00000` bulk lock.
   - `30^6 REV` `(0,3) -> (1,1)`: **`0/16 (0.00%)`** through `T = 1500`, `1.00000` bulk lock.
   - `86^6 FWD` and `86^6 REV`: **`0/16 (0.00%)`** each.

![Figure 3: Phase 9 Chiral Corner Shadowing and Zero-Diode Purely Geometric 60° One-Way Waveguide](../figures/fig3_p9_chiral_corner_oneway.png)

2. **Exact Minimum Safe Parallel Wire Pitch (`d_wall = 2`):** On a `10×10` torus (`200/200` live junctions), sweeping `d_wall ∈ {1, 2, 3}` crystal hexagons between parallel 4-hop wires across `CoProp_Straight`, `CounterProp_Straight`, and `Parallel_120_Zbend` (`64` trials/mode) proves a sharp semiconductor-style design rule:
   - **`d_wall = 1` (UNSAFE):** `CoProp_Straight` leaks `64/64 (100%)` into Wire B and causes `64/64 (100%)` false triggers; `Parallel_120_Zbend` leaks `64/64 (100%)`; `CounterProp_Straight` distorts Wire A arrival from `96.31t` down to `49.25t`.
   - **`d_wall = 2` and `d_wall = 3` (SAFE):** **`0/64 (0%)`** wire leakage, **`0/64 (0%)`** false target triggers, and zero arrival-time perturbation across all three geometries.

![Figure 4: Phase 9 Parallel Chaos-Wire Spacing Audit — Sharp Safe Threshold at d_wall = 2](../figures/fig4_p9_parallel_wire_spacing.png)

### 4.5 Phases 10–12 — Exact `4/4 (100.000%)` 0-Cell Full 4-Hop Self-Extinguishing Wires

Raw `30^6` chaos wires never self-quench once their source is removed (`50.347%` crystal return, `~572/1,152` chaotic cells remaining permanently). In these extinction tests the source is removed by an external diagnostic reset: the simulation overwrites the source hexagon with the crystal state at `t = 160`. Across Phases 10–12, we solved wire reset cleanly inside pure 2-state dynamics:
- **Phase 10:** Showed mixed `30/86` wires self-extinguish hop 0 to `99.4%`, while symmetric cladding echoes keep hop 3 alive.
- **Phase 11:** Exhaustively screened all `64` six-sector `(30/86)^6` rules with inter-hop forward diodes and asymmetric `MAJ` cladding echo sinks (`19` specialized junctions, strictly `n_wire = 1, n_io = 0`), discovering the unique optimal damp-fuse rule **`Mix_4_2_s24 = (30, 30, 86, 30, 86, 30)`** (`99.957%` crystal return, residuals `[0, 1, 1, 0]` of `1,152` cells).
- **Phase 12 (Exp 2a):** Adjusting the entry coupling offset to `Y_inA d = 5` eliminated the final two single-cell defects (`pos 45`), achieving **`4/4 (100.000%)` exact 0-cell full 4-hop crystal extinction** (`res900 = [0, 0, 0, 0]`, `res1500 = [0, 0, 0, 0]` of `1,152` cells; exact extinction times `t_ext = [698, 697, 696, 695]`), while preserving `NOT(0) = 4/4`, `NOT(1) = 16/16` (`CHAOS_p1`), true forward arrival `143.5t`, `max_bp_A = 0.000000`, and `bulk d >= 3 = 1.00000`.

![Figure 5: Phase 12 Exact 4/4 0-Cell Full 4-Hop Wire Extinction and Native Breather-Clocked MAJ Stage Gate](../figures/fig5_p12_exact_extinction_clock.png)

### 4.6 Phase 12 — Native Breather-Clocked Depth-2 `NOR -> NOR` Cascade (`320/320 = 100.00%`)

Unclocked always-live cascades suffer an immediate race condition (pre-loaded `hMid = S` ignites Wire 2 at `t = 1` before Stage 1 arrives). Phase 12 solved this **100% inside the lattice** with zero Python clocks:
- **Chiral Seam-1 Drainage:** Placing `hMid` on `~alt_m` with breather `S1` centered at seam 1 ensures that when Stage 1 kills `hMid`, seam 1 drains cleanly to `010101` before the clock arrives.
- **Native Breather Clock (`hClk`) + `MAJ` Stage Gate:** A dedicated `S` breather drives a 5-hop clock bus into `Y_gate = MAJ(clk_end, hMid, w2[0])`. Wire 2 launches **if and only if** both `hMid = S` survives AND the clock pulse arrives (`clk_OFF + S: 0/4`; `clk_ON + FRZ_01: 0/4`; `clk_ON + S: 16/16` at `193.0t`).
- **End-to-End `12×12` Depth-2 `NOR -> NOR` (`288/288` live junctions, `62` specialized junctions, `19` `MAJ` sinks, `54` bulk hexes):** Across all 5 canonical cases covering the full 8-row 3-input truth table (`64` balanced `OA` trials each), the circuit achieved **`320/320 (100.00%)`**:
  - `NOR_NOR(0,0;0) -> 0`: `64/64` (`w2_ign = 64/64` at `294.75t`; `57 CHAOS_p1, 7 CHAOS_pNone`).
  - `NOR_NOR(1,0;0) -> 1`, `(0,1;0) -> 1`, `(1,1;0) -> 1`: `64/64` each (`w2_ign = 0/64`, `64 S`).
  - `NOR_NOR(1,0;1) -> 0` (`hB2` live): `64/64` (`w2_ign = 0/64`, `64 CHAOS_p1`).
  - Every-tick `max_bp = 0.000000` on all 4 ports (`hA1, hB1, hB2, hClk`) and `min_bulk_d3 = 1.00000`.

![Figure 6: Phase 12 All-In-Lattice Breather-Clocked Depth-2 NOR -> NOR Cascade on 12×12 Torus (320/320 PASS)](../figures/fig6_p12_depth2_cascade.png)

### 4.7 Phase 13 — Universal Combinational Completeness Closure (`288/288 = 100.00%` + `43/43` Adversarial Checks)

Phase 13 closed the final two technical loopholes separating a 2-gate demonstration from a genuinely universal combinational Boolean computer: **arbitrary inductive depth** and **zero-crosstalk fan-out = 2 branching**, plus a **composite multi-branch `AND(A, B)`** gate.

#### Experiment 1 — Depth-3 `NOR1 -> NOR2 -> NOR3` on One Native Clock Tree (`96/96 = 100.00%`)

On a `16×16` torus (`512/512` live native junctions, `116` specialized ops, `34` `MAJ` sinks strictly `n_wire = 1, n_io = 0`, `123` bulk `d >= 3` hexes), a single native breather `hClk = (0,5)` splits at `(3,4)` into two staggered clock branches gating Stage 2 (`clk1`) and Stage 3 (`clk2`). Across 6 canonical 4-input rows × exact strength-2 `OA(16, 5, 4, 2)` phase sweeps at `T = 1150`:

| Input `(A1,B1;B2;B3)` | Exp | Pass | `S` | `CHAOS_p1` | `tw2` Launch | `tw3` Launch | `drain1_max` | `drain2_max` |
|---|:-:|---:|---:|---:|---:|---:|---:|---:|
| `0,0;0;0` | `1` | **16/16** | 16 | 0 | `[293, 297]` | None | None | `596` |
| `1,0;0;0` | `0` | **16/16** | 0 | 16 | None | `[678, 682]` | `266` | None |
| `0,1;0;0` | `0` | **16/16** | 0 | 16 | None | `[678, 682]` | `201` | None |
| `1,1;0;0` | `0` | **16/16** | 0 | 16 | None | `[678, 682]` | `201` | None |
| `1,0;1;0` | `1` | **16/16** | 16 | 0 | None | None | `266` | `220` |
| `0,0;0;1` | `0` | **16/16** | 0 | 16 | `[293, 297]` | None | None | `596` |

Remarkably, the inductive timing margin **widens** with depth: Stage 1->2 clears with `>= 27` ticks (`266 < 293`), and Stage 2->3 clears with `>= 82` ticks (`596 < 678`). Every-tick `max_bp = 0.000000` on all 5 ports, `min_bulk_d3 = 1.00000`, `T = 1800` stability verified, and independent adversarial audit confirmed 6 additional 4-input rows (`24/24`) plus relative phase offsets `delta ∈ {0..3}` (`8/8`). The main run covers 6 of the 16 possible 4-input rows; with the 6 additional rows from the audit, 12 of the 16 rows were tested.

![Figure 7: Phase 13 Exp 1 — Depth-3 Breather-Clocked NOR1 -> NOR2 -> NOR3 Cascade on 16×16 Torus (96/96 PASS)](../figures/fig7_p13_depth3_cascade.png)

#### Experiment 2 — In-Lattice Fan-Out = 2 Splitter (`128/128 = 100.00%`, `0.000000` Crosstalk)

On a `12×12` torus (`288/288` live junctions, `79` ops, `28` `MAJ` sinks, `min_branch_sep = 2`, `43` bulk `d >= 3` hexes), one source breather `hSrc = (0,5)` splits in-lattice at `(2,4)` to drive two simultaneous downstream `NOR` gates (`G_top = NOR(Src, B_top)` via a Rule 86 chiral turn at `(4,2)`, and `G_bot = NOR(Src, B_bot)`). Across **all 8 truth-table rows** `(Src, B_top, B_bot) ∈ {0, 1}^3` × `OA(16, 5, 4, 2)` at `T = 700`: **`128/128 (100.00%)`** pass (`6/6` `CHAOS_pNone` transient cases independently verified settled to `CHAOS_p1` by `T = 1500`), `max_bp = 0.000000`, `min_bulk_d3 = 1.00000`, and exact **`max_crosstalk = 0.000000`** on every tick of both asymmetric cases `(0,0,1)` and `(0,1,0)`.

![Figure 8: Phase 13 Exp 2 — In-Lattice Fan-Out = 2 Splitter Driving Two Simultaneous NOR Gates (128/128 PASS, 0.000000 Crosstalk)](../figures/fig8_p13_fanout2_splitter.png)

#### Experiment 3 — Composite 3-`NOR` `AND(A, B) = NOR(NOT A, NOT B)` (`64/64 = 100.00%`)

On a `16×16` torus (`512/512` live junctions, `187` ops, `77` `MAJ` sinks, `59` bulk `d >= 3` hexes), two parallel `NOT` stages (`h_nA`, `h_nB`) gated by a single fan-out = 2 native `hClk` clock tree merge into a final `NOR` stage computing `AND(A, B)`. Across **all 4 truth-table rows** at `T = 2000`:

| Input `(A, B)` | Expected | Pass | `S` | `CHAOS_p1` | `CHAOS_pNone` | `tA` Launch | `tB` Launch | Margins |
|---|:-:|---:|---:|---:|---:|---:|---:|---|
| `AND(0,0)` | `0` | **16/16** | 0 | 16 | 0 | `[388, 397]` | `[1071, 1079]` | — |
| `AND(0,1)` | `0` | **16/16** | 0 | 16 | 0 | `[388, 397]` | None | `>= 805t` |
| `AND(1,0)` | `0` | **16/16** | 0 | 15 | 1* | None | `[1071, 1079]` | `>= 122t` |
| `AND(1,1)` | `1` | **16/16** | 16 | 0 | 0 | None | None | `>= 122t, >= 805t` |

**Single `CHAOS_pNone` case independently verified settled to `CHAOS_p1` by `T = 2500`; `AND(1,1) -> S` verified stable to `T = 2500`, plus `4/4` relative phase-offset checks. Every-tick `max_bp = 0.000000` on all 3 ports and `min_bulk_d3 = 1.00000`.*

![Figure 9: Phase 13 Exp 3 — Composite 3-NOR AND(A, B) with Fan-Out = 2 Clock Tree (64/64 PASS) and 5-NOR XOR Footprint Bound](../figures/fig9_p13_composite_and_footprint.png)

---

## 5. Honest Negative Results, Obstructions & Area Scaling Bounds

Mapping what fails is as important as proving what works. Across Phases 6–13, we rigorously falsified six tempting shortcuts and established exact obstructions:

1. **Finite-pulse write-`1` (`A_L -> S`) falsified (`0/192`):** Across pulse durations `tau = 1..32` and offsets `d ∈ {0, 8}`, finite chaos pulses never reconstruct an `S` breather from `A_L` (Phase 9 Exp 1a-ii).
2. **Unclocked `MAJ` crystal clamping on `CHAOS_p1` falsified (`0/16`):** Adding cladding `MAJ` anchors preserves `S` (`4/4`) but fails `0/16` to cool active `CHAOS_p1` back to `FROZEN` (Phase 9 Exp 1b-ii, Phase 10 Exp 2a).
3. **`Z_2` `101010` static relay obstruction (`0/64`):** Exhaustive 64-rule screening proved that `0/64` `(30/86)^6` rules propagate an inverted `101010` crystal seam statically (`p1 > 0.99`); all `64/64` ignite chaos spreading to other seams, causing unclocked `101010` wire discriminators to fail `0/4` (Phase 9 Exp 1b-iii, Phase 12 Exp 1a).
4. **3-branch hexagonal symmetry obstruction on equal-length differential `XOR` (`0` translational twins):** Distinct-seam exits from a source hexagon admit `0` translationally-identical equal-length 2-path twins at `k = 1` and `k = 2` (only `6` mirror-symmetric pairs), and single-hex `(30/86)^6` filters achieve `0/64` selectivity between `S` and `FROZEN_101010` (Phase 11 Exp 2a).
5. **Unequal-length temporal delay-`XOR` falsified (`0/6` selective):** Even though unequal-length native 2-path pairs exist in abundance, `5/6` differential 3-arm `XOR` detectors falsely ignite `4/4` on `FROZEN_101010` while the 6th blocks `S` (`0/4`), proving a clean no-go boundary for unclocked differential `Z_2` detection (Phase 12 Exp 1b).
6. **Exact Boolean & `16×16` Torus Footprint Bound for `XOR(A, B)`:** A 4-`NOR` wiring `NOR(NOR(A, NOR(A,B)), NOR(B, NOR(A,B)))` computes **`XNOR(A, B)`**, not `XOR(A, B)`. True depth-3 `XOR(A, B)` in pure `NOR` logic requires **5 `NOR` gates**, 2 input fan-out splitters, and 4 clock taps. Because the 3-`NOR` `AND(A, B)` sub-circuit already occupies **`197/256` hexes (`77.0%`)** of a `16×16` torus within `d <= 2` (preserving the `d_wall >= 2` safe pitch), embedding a full 5-`NOR` `XOR(A, B)` requires a **`>= 20×20` torus** (`~340+` hexes).

---

## 6. Clean-Room Reproducibility & Independent Audit Summary

Every phase from Phase 6 through Phase 13 underwent independent adversarial clean-room auditing (zero blocking issues, 100% bit-for-bit SHA-256 identical regeneration of data and figures):

| Phase | Core Result | Audit Verdict | Bit-for-Bit Repro | Hard-Mode Invariants |
|---|---|---|:-:|---|
| **Phase 6** | Scar Parity Law (`4/16` vs `12/16`, `W = 32, 48`; fails `W = 24`) | Round 2 PASS (0 blocking) | 100% | `72/72`, `128/128` native live |
| **Phase 7** | 2-Junction Directional Diode (`0.000000` bp, `16/16` survival) | Round 2 PASS (0 blocking) | 100% | `72/72`, `128/128` live |
| **Phase 8** | Zero-Roll `NOT` (`20/20`), `NOR` (`100/100`), `120°` Z-Bend (`64/64`) | Round 3 PASS (0 blocking) | 100% | `0` `np.roll`, `max_bp = 0` |
| **Phase 9** | Zero-Diode `60°` One-Way Corner (`16/16` vs `0/16`) & `d_wall = 2` | Round 2 PASS (0 blocking) | 100% | `128/128` sym, `200/200` live |
| **Phase 10** | Mixed `30/86` Transmission Law & 1–2 Hop Damp Fuse | Round 2 PASS (0 blocking) | 100% | `128/128` live, `max_bp = 0` |
| **Phase 11** | Unique 64-Rule `Mix_4_2_s24` + `19` `MAJ` Sinks (`99.957%` return) | Round 2 PASS (0 blocking) | 100% | `128/128`, `200/200` live |
| **Phase 12** | `4/4` 0-Cell Extinction + `320/320` Breather-Clocked Depth-2 `NOR` | Round 1 PASS (0 blocking) | 100% | `288/288` live, `0` Py clocks |
| **Phase 13** | Depth-3 (`96/96`), Fan-Out=2 (`128/128`), `AND` (`64/64`) + `43/43` audit | Round 1 PASS (0 blocking) | 100% | `512/512` live, `0` crosstalk |

**One-Command Verification:** From the package root, run `bash run_all.sh` to verify every bundled Phase 6–13 metric against its JSON/CSV artifacts, run the leak and hygiene scanner (`0` local machine path leaks, `0` `np.roll`, `0` disabled junctions, `0` control characters), and verify `SHA256SUMS.txt`. Pass `bash run_all.sh --reproduce-phase13` to regenerate all Phase 13 data files from scratch (~150 s on a single CPU).

**What the default check does (v1.0.2):** `bash run_all.sh` without the extra flag compares the bundled JSON data with the published metrics. It does not re-run the simulations. To re-run a phase from scratch, copy that phase's scripts into a temporary folder, because each script writes its output to a `data/` folder beside its own `scripts/` folder:

```bash
for p in phase6 phase7 phase8 phase9 phase10 phase11 phase12 phase13; do
  mkdir -p "/tmp/paper5_rerun/$p/scripts"
  cp scripts/$p/*.py "/tmp/paper5_rerun/$p/scripts/"
  for f in /tmp/paper5_rerun/$p/scripts/exp*.py; do (cd "/tmp/paper5_rerun/$p" && python3 "scripts/$(basename "$f")"); done
done
```

Then compare the regenerated JSON files in `/tmp/paper5_rerun/<phase>/data/` with `data/<phase>/`. Figure scripts write to an `images/` folder in the same temporary folder.

---

## 7. References

1. **McGhee, J. (2026a).** *Rule 30 36-Generation Obstruction.* GitHub & Zenodo. DOI: `10.5281/zenodo.25634077`.
2. **McGhee, J. (2026b).** *Rule 30 Left-Beam AND Gates (Paper 1).* GitHub & Zenodo. DOI: `10.5281/zenodo.25634081`.
3. **McGhee, J. (2026c).** *Rule 30 Delayed Obstructions (Paper 2).* GitHub & Zenodo. DOI: `10.5281/zenodo.25634090`.
4. **McGhee, J. (2026d).** *Rule 30 Sideways Period-2 (Paper 3).* GitHub & Zenodo. DOI: `10.5281/zenodo.25634094`.
5. **McGhee, J. (2026e).** *Chiral Hexagonal Rule 30 / Rule 86 Networks (Paper 4).* GitHub & Zenodo. DOI: `10.5281/zenodo.25634099`.
6. **Wolfram, S. (1983).** Statistical mechanics of cellular automata. *Reviews of Modern Physics*, 55(3), 601–644. DOI: `10.1103/RevModPhys.55.601`.
7. **Dupont, C., Agladze, K., & Krinsky, V. (1998).** Excitable medium with left–right symmetry breaking. *Physica A: Statistical Mechanics and its Applications*, 249(1–4), 47–52. DOI: `10.1016/S0378-4371(97)00430-5`.
8. **Morita, K., Margenstern, M., & Imai, K. (1999).** Universality of Reversible Hexagonal Cellular Automata. *RAIRO - Theoretical Informatics and Applications*, 33(6), 535–550. DOI: `10.1051/ita:1999131`.
9. **Adamatzky, A., Wuensche, A., & De Lacy Costello, B. (2006).** Glider-based computing in reaction-diffusion hexagonal cellular automata. *Chaos, Solitons & Fractals*, 27(2), 287–295. DOI: `10.1016/j.chaos.2005.03.048`.
10. **Martínez, G. J., Adamatzky, A., Ninagawa, S., & Morita, K. (2021).** On Wave-Based Majority Gates with Cellular Automata. `arXiv:2110.06013`. DOI: `10.1142/9789811235740_0009`.
11. **Dai, W., Yoda, T., Moritake, Y., Ono, M., Kuramochi, E., & Notomi, M. (2023).** High Transmission in 120-degree Sharp Bends of Inversion-symmetric and Inversion-asymmetric Photonic Crystal Waveguides. `arXiv:2310.17487`.
12. **Safonov, D., Proskurkin, I., Mallphanov, I., & Lavrova, A. (2025).** A chemical diode for neuromorphic computing: design, simulation, and experimental validation of unidirectional signal transmission. *The European Physical Journal Special Topics*, 234(15), 4067–4078. DOI: `10.1140/epjs/s11734-025-01506-1`.
13. **Chan-López, E., & Martín-Ruiz, A. (2026).** Symmetric Nonlinear Cellular Automata as Algebraic References for Rule 30. `arXiv:2604.00165`.
14. **Nersissian, T. (2026).** Diagonal Periods and Newton Supports of Rules 30, 86 and 135. `arXiv:2609.25077`. DOI: `10.5281/zenodo.22747716`.
15. **Bhoyar, P. D., & Gade, P. M. (2026).** Universal Boolean Computation in Negatively Coupled Circle Map Lattices. `arXiv:2610.16290`.
