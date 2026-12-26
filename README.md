# Universal Combinational Boolean Computing in Pure Two-State Chiral Hexagonal Rule 30 / Rule 86 Cellular Automata (Paper 5 — Unified Phases 6–13)

**Author:** Jamie McGhee (`jamiemcghee922-creator`), Darwin, NT, Australia  
**Date:** December 2026  
**Status:** Private Flagship Draft Package (Clean-Room Audited; Local Archive Only)  
**Physical Claims:** None. Discrete deterministic two-state cellular automata on 2D hexagonal torus lattices.

---

## Overview

This repository is the unified flagship **Paper 5** package covering Phases 6–13 of the Rule 30 / Rule 86 chiral hexagonal computing architecture. It demonstrates and verifies every building block required for arbitrary finite-depth universal combinational Boolean computation strictly inside pure two-state `{0, 1}` Rule 30 / Rule 86 dynamics with 100% live native three-arm `XOR`/`MAJ` Y-junctions, zero `np.roll` spoke-rotation hacks, zero external Python clocks, and zero external signal readers:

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
2. **Uses engineered local 3-arm `XOR`/`MAJ` Y-junctions** placed on the honeycomb (100% local, pure 2-state, 100% live native junctions, zero external helpers).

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
