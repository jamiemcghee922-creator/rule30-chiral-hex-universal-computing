#!/usr/bin/env python3
"""Verify every flagship metric claimed in Paper 5 against bundled audited JSON data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
checks = 0

def load(rel):
    with open(ROOT / rel, "r", encoding="utf-8") as f:
        return json.load(f)

def assert_eq(label, got, exp):
    global checks
    assert got == exp, f"FAIL {label}: got {got!r}, expected {exp!r}"
    checks += 1
    print(f"  [PASS] {label}: {got}")

print("=== Paper 5 (Phases 6-13) Automated Metric Verification ===")

# Phase 9 Exp 2: Zero-diode 60-deg one-way corner
p9_e2 = load("data/phase9/exp2_chiral_corner_filter.json")
assert_eq("P9 Exp2 live junctions", p9_e2["lattice"]["live_junctions"], 128)
sym = p9_e2["part_2b_symmetric_oneway_corner"]
fwd = sym["30x6_FWD"] if "30x6_FWD" in sym else sym[next(k for k in sym if "30" in k and "FWD" in k)]
rev = sym["30x6_REV"] if "30x6_REV" in sym else sym[next(k for k in sym if "30" in k and "REV" in k)]
assert_eq("P9 Exp2 zero-diode 30^6 FWD arrived", fwd.get("arrived", fwd.get("arrived_count")), 16)
assert_eq("P9 Exp2 zero-diode 30^6 REV arrived", rev.get("arrived", rev.get("arrived_count")), 0)

# Phase 9 Exp 3: Minimum safe routing pitch d_wall = 2
p9_e3 = load("data/phase9/exp3_parallel_wire_crosstalk.json")
assert_eq("P9 Exp3 live junctions", p9_e3["lattice"]["live_junctions"], 200)
for geom in ["CoProp_Straight", "CounterProp_Straight", "Parallel_120_Zbend"]:
    r_d2 = p9_e3["results"][f"{geom}_d2"]
    a_only = r_d2.get("A_ONLY_B_QUIET", r_d2)
    leak = a_only.get("wB_leak", a_only.get("quiet_wire_leak_count", 0))
    assert_eq(f"P9 Exp3 {geom} d_wall=2 quiet leak", leak, 0)

# Phase 12 Exp 1: 0/6 selective unequal-length delay-XOR
p12_e1 = load("data/phase12/exp1_unequal_delay_xor.json")
assert_eq("P12 Exp1 selective detectors (obstruction)", p12_e1["selective_count"], 0)
assert_eq("P12 Exp1 total detectors tested", p12_e1["total_detectors_tested"], 6)

# Phase 12 Exp 2: 4/4 exact 0-cell full 4-hop extinction
p12_e2 = load("data/phase12/exp2_exact_extinction_and_clock.json")
assert_eq("P12 Exp2 live junctions", p12_e2["lattice"]["live_junctions"], 128)
p2a = p12_e2["part_2a_exact_4of4_wire_extinction"]
winner = p2a["Mix_4_2_s24_FullSinks19_dInA5"] if isinstance(p2a, dict) and "Mix_4_2_s24_FullSinks19_dInA5" in p2a else next(
    v for k, v in p2a.items() if "dInA5" in k
)
diag = winner["diagnostic_source_reset_t160"]
assert_eq("P12 Exp2a exact 0-cell extinction", diag["res_cells_900_of_1152"], [0, 0, 0, 0])

# Phase 12 Exp 3: 320/320 all-in-lattice depth-2 NOR -> NOR
p12_e3 = load("data/phase12/exp3_cascade_phase12.json")
assert_eq("P12 Exp3 live junctions (12x12)", p12_e3["lattice"]["live_junctions"], 288)
p12_rows = p12_e3["results"]["Phase12_BreatherClocked_MAJ_12x12"]
tot_pass = sum(v["pass"] for v in p12_rows.values())
tot_runs = sum(v["n_trials"] for v in p12_rows.values())
assert_eq("P12 Exp3 depth-2 NOR->NOR total pass", tot_pass, 320)
assert_eq("P12 Exp3 depth-2 NOR->NOR total runs", tot_runs, 320)

# Phase 13 Exp 1: Depth-3 NOR1 -> NOR2 -> NOR3 (96/96)
p13_e1 = load("data/phase13/exp1_depth3_cascade.json")
assert_eq("P13 Exp1 live junctions (16x16)", p13_e1["lattice"]["live_junctions"], 512)
assert_eq("P13 Exp1 depth-3 pass", p13_e1["total_pass"], 96)
assert_eq("P13 Exp1 depth-3 runs", p13_e1["total_runs"], 96)
assert_eq("P13 Exp1 max_bp all rows", max(float(r["max_bp"]) for r in p13_e1["summary"]), 0.0)
assert_eq("P13 Exp1 min_bulk_d3 all rows", min(float(r["min_bulk_d3"]) for r in p13_e1["summary"]), 1.0)

# Phase 13 Exp 2: Fan-Out = 2 Splitter (128/128, 0.000000 crosstalk)
p13_e2 = load("data/phase13/exp2_fanout2_splitter.json")
assert_eq("P13 Exp2 live junctions (12x12)", p13_e2["lattice"]["live_junctions"], 288)
assert_eq("P13 Exp2 fan-out=2 pass", p13_e2["total_pass"], 128)
assert_eq("P13 Exp2 fan-out=2 runs", p13_e2["total_runs"], 128)
assert_eq("P13 Exp2 max_crosstalk", max(float(r["max_crosstalk"]) for r in p13_e2["summary"]), 0.0)
assert_eq("P13 Exp2 max_bp", max(float(r["max_bp"]) for r in p13_e2["summary"]), 0.0)

# Phase 13 Exp 3: Composite 3-NOR AND(A,B) (64/64) + footprint bound
p13_e3 = load("data/phase13/exp3_composite_xor.json")
assert_eq("P13 Exp3 live junctions (16x16)", p13_e3["lattice"]["live_junctions"], 512)
assert_eq("P13 Exp3 composite AND pass", p13_e3["total_pass"], 64)
assert_eq("P13 Exp3 composite AND runs", p13_e3["total_runs"], 64)
assert_eq("P13 Exp3 occupied_d2_hexes (footprint)", p13_e3["lattice"]["occupied_d2_hexes"], 197)
assert_eq("P13 Exp3 max_bp", max(float(r["max_bp"]) for r in p13_e3["summary"]), 0.0)

print(f"\nALL {checks}/{checks} AUTOMATED METRIC CHECKS PASSED.")
