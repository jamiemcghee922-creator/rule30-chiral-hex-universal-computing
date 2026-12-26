#!/usr/bin/env python3
"""Clean-room hygiene & path-leak scanner for Paper 5 package."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_EXTS = {".md", ".html", ".py", ".sh", ".json", ".csv", ".cff", ".txt"}

workspace_hits = []
pycache_hits = []
control_hits = []
np_roll_hits = []

for dirpath, dirnames, filenames in os.walk(ROOT):
    for d in dirnames:
        if d == "__pycache__":
            pycache_hits.append(os.path.join(dirpath, d))
    for fn in filenames:
        full = Path(dirpath) / fn
        rel = full.relative_to(ROOT).as_posix()
        if fn.endswith(".pyc"):
            pycache_hits.append(rel)
            continue
        if full.suffix.lower() not in TEXT_EXTS and fn != "LICENSE":
            continue
        txt = full.read_text(encoding="utf-8", errors="replace")
        # Ignore self-reference inside leak_scan.py
        if rel != "verify/leak_scan.py":
            if "/workspace/" in txt:
                workspace_hits.append(rel)
        if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", txt):
            control_hits.append(rel)
        if rel.startswith(("scripts/phase9/", "scripts/phase10/",
                           "scripts/phase11/", "scripts/phase12/", "scripts/phase13/")):
            if "np.roll(" in txt:
                np_roll_hits.append(rel)

print("=== Paper 5 Clean-Room Hygiene & Leak Scan ===")
print(f"  /workspace/ path leaks : {len(workspace_hits)} {workspace_hits}")
print(f"  __pycache__ / .pyc     : {len(pycache_hits)} {pycache_hits}")
print(f"  Control characters     : {len(control_hits)} {control_hits}")
print(f"  np.roll( in Phases 9-13 : {len(np_roll_hits)} {np_roll_hits}")

assert not workspace_hits, f"Found /workspace/ leaks: {workspace_hits}"
assert not pycache_hits, f"Found pycache artifacts: {pycache_hits}"
assert not control_hits, f"Found control chars: {control_hits}"
assert not np_roll_hits, f"Found np.roll in Phase 8-13 scripts: {np_roll_hits}"
print("CLEAN-ROOM HYGIENE SCAN PASSED (0 ISSUES).")
