# Universal Combinational Boolean Computing in Pure Two-State Chiral Hexagonal Rule 30 / Rule 86 Cellular Automata (Paper 5 — Unified Phases 6–13)

**Author:** Jamie McGhee (`jamiemcghee922-creator`), Darwin, NT, Australia  
**Date:** December 2026  
**Status:** Public Preprint (v1.0.2 — Unified Phases 6–13; Independently Audited; corrected version with errata)  
**Physical Claims:** None. Discrete deterministic two-state cellular automata on 2D hexagonal torus lattices.

---

## Errata (v1.0.2, 29 December 2026)

This version corrects wording and adds disclosures. No published number, simulation script or data file has been changed.

1. **Model clarification (main correction).** Version 1.0.1 said that every hexagon evolves "strictly under" pure 2-state Rule 30 or Rule 86. That is accurate for the cells inside each hexagon ring, but not for the seam cells. On every tick the update has two parts: (1) each hexagon ring is updated by Rule 30 or Rule 86; (2) local three-arm `XOR`/`MAJ` Y-junction operators then overwrite the seam cells they target. The Boolean decisions are made by these engineered junction operators, and the Rule 30/86 rings carry and transform the signals between them. With the junction operators switched off, the Phase 13 depth-3 cascade scores `32/96` instead of `96/96`, and every output stays `S`. "Pure two-state" in the title means that every cell holds only `0` or `1`.
2. **Wire-extinction tests (Phases 10–12).** The source is removed by an external diagnostic reset: the simulation overwrites the source hexagon with the crystal state at `t = 160`.
3. **Phase 6 and Phase 7 helper scripts.** Some bundled Phase 6 and Phase 7 scripts use external controls (scheduled spoke copies inside a hexagon, `np.roll` spoke rotations, mid-run injection and quench, and clock gating of junctions). The Phase 6 scar-parity result and the Phase 7 diode result do not rest on those parts.
4. **Logic 0 scoring.** An expected logic `0` passes whenever the output is not the `S` breather, so a frozen output would also have counted. In the published data every logic-`0` output was chaotic (`CHAOS_p1` or `CHAOS_pNone`) and none was frozen, so no pass count changes.
5. **Depth-3 coverage.** The Phase 13 depth-3 main run tests 6 of the 16 possible 4-input rows; with 6 more rows from an earlier independent audit (`24/24`), 12 of the 16 rows were tested.
6. **Verification command.** The default `bash run_all.sh` checks stored data only and does not re-run the simulations. See "Quick Verification" below for how to re-run every phase from scratch.
7. **Archive DOI.** The v1.0.1 version DOI (`10.5281/zenodo.25703021`) and the concept DOI (`10.5281/zenodo.25644149`) are unchanged. A new version DOI for v1.0.2 will be assigned by Zenodo when this version is archived: [new version DOI to be assigned by Zenodo].

The paper gives the same errata, with the corrected passages, in its own "Errata (v1.0.2, 29 December 2026)" section.

---

## Overview

This repository is the unified flagship **Paper 5** package covering Phases 6–13 of the Rule 30 / Rule 86 chiral hexagonal computing architecture. It demonstrates and verifies every building block required for arbitrary finite-depth universal combinational Boolean computation on two-state `{0, 1}` cells, where the cells inside each hexagon ring evolve under Rule 30 / Rule 86 and the 100% live native three-arm `XOR`/`MAJ` Y-junctions overwrite the seam cells and carry out the Boolean logic, with zero `np.roll` spoke-rotation hacks, zero external Python clocks, and zero external signal readers:

- **Phase 6:** Complementary Crystal-Scar Parity Law (`4/16` vs `12/16` at `W = 32, 48`; breaks down at `W = 24`).
- **Phase 7:** Engineered 2-junction directional diode (`0.000000` back-propagation, `16/16` source survival).
- **Phase 8:** Unclocked, zero-`np.roll` `NOT` (`20/20`), `NOR` (`100/100`), and `120°` Z-bend routing (`64/64`).
- **Phase 9:** **Zero-diode purely geometric `60°` chiral one-way corner** (`16/16` forward at `97.25t` vs `0/16` reverse across `128` symmetric native junctions) and exact minimum safe parallel wire spacing `d_wall = 2` (`0/64` crosstalk vs `64/64` leak at `d_wall = 1`).
- **Phases 10–12:** Unique 64-rule damp-fuse wire `Mix_4_2_s24 = (30,30,86,30,86,30)` + `19` asymmetric `MAJ` cladding sinks + `Y_inA d = 5` achieving **`4/4 (100.000%)` exact 0-cell full 4-hop crystal extinction** (`[0,0,0,0]` of `1,152` cells).
- **Phase 12:** Native breather-clocked `MAJ` depth-2 `NOR -> NOR` cascade on `12×12` (`288/288` live): **`320/320 (100.00%)`**.
- **Phase 13:** Universal completeness closure on `12×12` & `16×16` (`288/288` & `512/512` live):
  - **Depth-3 `NOR1 -> NOR2 -> NOR3`** on one staggered native `hClk` tree: **`96/96 (100.00%)`** (margins `>= 27t`, `>= 82t`, plus `32/32` adversarial stress checks).
  - **In-lattice Fan-Out = 2 Splitter** driving two simultaneous `NOR` gates: **`128/128 (100.00%)`** (all `8/8` rows, **`0.000000` crosstalk**).
  - **Composite 3-`NOR` `AND(A, B) = NOR(NOT A, NOT B)`**: **`64/64 (100.00%)`** (all `4/4` rows, margins `>= 122t`, `>= 805t`) + exact `16×16` footprint bound (`197/256 = 77.0%` within `d <= 2`; true 5-`NOR` `XOR` requires `>= 20×20`).

## Upfront Scope Caveats

1. **Does not claim to solve Wolfram's 1D Rule 30 Prizes** (which concern untouched 1D Rule 30's centre column); this is a 2D coupled Rule 30 / Rule 86 computing architecture.
2. **Uses engineered local 3-arm `XOR`/`MAJ` Y-junctions** placed on the honeycomb (100% local, pure 2-state, 100% live native junctions, zero external Python clocks or signal readers in the production gate and cascade circuits; the wire-extinction tests use an external diagnostic source reset, and some bundled Phase 6 and Phase 7 helper scripts use external controls, see the Errata, items 2 and 3). These junction operators overwrite the seam cells after each Rule 30/86 step and perform the Boolean logic; the cells inside each hexagon ring evolve under Rule 30/86.

## Package Layout

- `paper/Paper5_Chiral_Hex_Universal_Computing.pdf` — Publication-grade A4 PDF (12 pages, 9 embedded audited figures).
- `paper/Paper5_Chiral_Hex_Universal_Computing.md` & `.html` — Clean Markdown and HTML sources.
- `figures/` — 9 audited PNG figures from Phases 6, 8, 9, 12, and 13.
- `data/phase6/` .. `data/phase13/` — Complete verified JSON & CSV datasets from all 8 audited phases.
- `scripts/phase6/` .. `scripts/phase13/` — Clean-room Python simulation scripts.
- `verify/verify_all.py` & `verify/leak_scan.py` — Automated metric verification and clean-room hygiene scanner.
- `run_all.sh` — One-command verification (and optional `--reproduce-phase13` scratch regeneration).
- `SHA256SUMS.txt` — Cryptographic checksums for all package files.

## Quick Verification

```bash
bash run_all.sh
```

To also regenerate all Phase 13 data files from scratch (~150 s single-CPU):

```bash
bash run_all.sh --reproduce-phase13
```

The default `bash run_all.sh` checks the stored JSON data, the hygiene scan and `SHA256SUMS.txt`. It does not re-run the simulations. To re-run every phase from scratch, copy each phase's scripts into a temporary folder (each script writes its output to a `data/` folder beside its own `scripts/` folder):

```bash
for p in phase6 phase7 phase8 phase9 phase10 phase11 phase12 phase13; do
  mkdir -p "/tmp/paper5_rerun/$p/scripts"
  cp scripts/$p/*.py "/tmp/paper5_rerun/$p/scripts/"
  for f in /tmp/paper5_rerun/$p/scripts/exp*.py; do (cd "/tmp/paper5_rerun/$p" && python3 "scripts/$(basename "$f")"); done
done
```

Then compare the regenerated JSON files in `/tmp/paper5_rerun/<phase>/data/` with `data/<phase>/`.
