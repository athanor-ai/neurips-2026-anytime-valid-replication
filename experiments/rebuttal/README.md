# Rebuttal Experiments

These are focused post-review experiments for the NeurIPS/OpenReview rebuttal.
They are not part of the originally submitted experiment suite. They are
included here so the numerical claims in the rebuttal text are reproducible
from the replication package.

## What This Covers

The script `reviewer_response_experiments.py` answers four reviewer requests:

1. Direct fixed-point theorem-facing rows with an explicit `Q_{b,s}` statistic
   quantizer and saturation accounting.
2. Safe-slack utility cost under H1, reported as power and stopping-time delay.
3. Exact-equivalent real-arithmetic deployments that disagree after finite
   fixed-point quantization, including a non-dyadic sigma row.
4. REMAP-CAP int8 sigma-sensitivity as an engineering risk screen, not as a
   Bayesian posterior theorem.

## Reproduce The Checked-In Results

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
.venv/bin/python -m pip install matplotlib scipy
.venv/bin/python experiments/rebuttal/reviewer_response_experiments.py \
  --n-walks 100000 \
  --horizon 1024 \
  --chunk-size 10000 \
  --fractional-bits 2 3 4 8 12
```

The generated files are committed under `experiments/rebuttal/results/`:

- `fixed_point_hr_power.csv`
- `exact_equivalence_breaking.csv`
- `remap_cap_sigma_sensitivity.csv`
- `reviewer_response_summary.json`

## Key Numbers Used In The Rebuttal Draft

Direct fixed-point Howard-Ramdas, H0:

- Real reference stop rate: `0.01472`
- Naive coarse fixed-grid at `s=2`: `0.02033`
- Slack-corrected at `s=2`: `0.00376`
- Naive at `s=8`: `0.01478`
- Slack-corrected at `s=8`: `0.01420`

Safe-slack H1 utility cost with drift `mu=0.10`:

- Real reference: stop rate `0.19378`, median stop `639`
- `s=4` slack-corrected: stop rate `0.18684`, median stop `657`, delay `18`
- `s=8` slack-corrected: stop rate `0.19326`, median stop `640`, delay `1`
- `s=12` slack-corrected: stop rate `0.19373`, median stop `639`, delay `0`

Exact-equivalence deployment check:

- Real-arithmetic disagreement: `0` over `100000` paths
- `sigma=1`, `s=2`: finite-grid disagreement `0.00160`
- `sigma=sqrt(1.3)`, `s=2`: finite-grid disagreement `0.00319`
- Disagreement shrinks to approximately zero by `s=12`

REMAP-CAP int8 sensitivity:

- At `sigma=0.25`, the two-arm betting shift is `0.01609`, larger than the
  hydrocortisone margin `0.0093`.
- The honest rebuttal claim is that int8 is flagged for higher-precision
  confirmation under the current conservative screen.

## Wording Boundary

Use these results as rebuttal-period additions:

> During rebuttal, we ran a focused fixed-seed experiment and will add the table,
> seeds, and script to the revision.

Do not describe these rows as if they were already in the submitted manuscript.
