# Replication package — Sharp quantization slack rates for anytime-valid confidence sequences

NeurIPS 2026 submission.

## One command

```bash
bash reproduce.sh
```

Reproduces all figures and numerical results in the paper (~30 min, 4 CPUs).

## Requirements

- Python 3.10+ with `torch`, `numpy`, `matplotlib`, `scipy`
- Lean 4 via [elan](https://github.com/leanprover/elan)

## What gets reproduced

| Step | Output | Paper location |
|------|--------|----------------|
| Lean axiom audit | `lean/` builds clean | §3, Appendix B |
| Precision sweep | `experiments/precision_sweep/results/` | Table 2, Fig 2, Fig 3 |
| Trial replays | `experiments/figures/` | Fig 4 (STAMPEDE, I-SPY2, REMAP-CAP) |
| Sensitivity sweep | `experiments/figures/` | Fig 6 |

## Rebuttal experiments

Focused post-review experiments used in the OpenReview rebuttal are under
`experiments/rebuttal/`. These are clearly marked as rebuttal-period additions,
not as part of the originally submitted experiment suite. They include:

- direct fixed-point HR rows with an explicit `Q_{b,s}` quantizer;
- safe-slack power and stopping-time cost rows;
- a non-dyadic exact-equivalence deployment check;
- REMAP-CAP int8 sigma-sensitivity as an engineering risk screen.

The generated rebuttal CSV/JSON outputs are checked in under
`experiments/rebuttal/results/`.

## Structure

```
lean/          QuantSlack Lean 4 library (axiom-clean proofs)
experiments/   Python simulation scripts and cached results
  precision_sweep/   Monte Carlo precision sweep
  trial_stampede.py  STAMPEDE adaptive trial replay
  trial_ispy2.py     I-SPY2 adaptive trial replay
  trial_remap_cap.py REMAP-CAP adaptive trial replay
  sensitivity_sweep.py  s-sweep for equivalence-breaking figure
  rebuttal/          post-review rebuttal experiments and checked-in outputs
```
