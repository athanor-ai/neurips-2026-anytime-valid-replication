#!/usr/bin/env bash
# Reproduce all figures and numbers from the paper.
# Runtime: ~30 min on 4 CPUs (Lean build dominates).
# Requirements: Python 3.10+, torch, numpy, matplotlib, scipy
#               Lean 4 via elan (https://github.com/leanprover/elan)
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "[1/5] Lean: verify QuantSlack library (axiom-clean)"
cd lean/
lake exe cache get 2>&1 | tail -1
lake build 2>&1 | tail -1
echo "  Lean: OK"
cd "$DIR"

echo "[2/5] Precision sweep (Table 2, Fig 2, Fig 3)"
python3 experiments/precision_sweep/precision_sweep.py \
    --n-walks 250000 --s-sweep \
    --out experiments/precision_sweep/results/precision_sweep.csv
echo "  Precision sweep: OK"

echo "[3/5] Trial replays (Fig 4: STAMPEDE, I-SPY2, REMAP-CAP)"
python3 experiments/trial_stampede.py
python3 experiments/trial_ispy2.py
python3 experiments/trial_remap_cap.py
echo "  Trial replays: OK"

echo "[4/5] Sensitivity sweep (Fig 6)"
python3 experiments/sensitivity_sweep.py
echo "  Sensitivity sweep: OK"

echo "[5/5] All done. Figures written to experiments/figures/"
echo "      Numbers in experiments/precision_sweep/results/"
