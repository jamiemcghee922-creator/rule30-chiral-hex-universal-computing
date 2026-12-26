#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "[1/3] Running clean-room leak & hygiene scan..."
python3 verify/leak_scan.py

echo "[2/3] Verifying all Paper 5 flagship metrics against audited JSON datasets..."
python3 verify/verify_all.py

echo "[3/3] Verifying SHA256SUMS.txt..."
sha256sum -c SHA256SUMS.txt --quiet
echo "SHA256SUMS.txt VERIFIED (100% match)."

if [[ "${1:-}" == "--reproduce-phase13" ]]; then
  echo "[EXTRA] Reproducing Phase 13 experiments from scratch into temporary sandbox..."
  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT
  mkdir -p "$TMP_DIR/data" "$TMP_DIR/images" "$TMP_DIR/scripts"
  cp scripts/phase13/*.py "$TMP_DIR/scripts/"
  (cd "$TMP_DIR" && python3 scripts/exp1_depth3_cascade.py && python3 scripts/exp2_fanout2_splitter.py && python3 scripts/exp3_composite_xor.py)
  diff -q "$TMP_DIR/data/exp1_depth3_cascade.json" data/phase13/exp1_depth3_cascade.json
  diff -q "$TMP_DIR/data/exp2_fanout2_splitter.json" data/phase13/exp2_fanout2_splitter.json
  diff -q "$TMP_DIR/data/exp3_composite_xor.json" data/phase13/exp3_composite_xor.json
  echo "PHASE 13 SCRATCH REPRODUCTION BIT-FOR-BIT IDENTICAL."
fi

echo "ALL PAPER 5 CHECKS PASSED."
