# Lean 4 Formalisation — Supplementary Material

Machine-checked proofs for all theorems in the paper.

## Quick Start

```bash
curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh
cd lean/
lake exe cache get   # ~20s: download pre-compiled Mathlib
lake build           # ~60s: compile library modules
```

## Docker (no local toolchain needed)

```bash
docker build -t quantslack lean/
docker run --rm quantslack lake build
```

## Paper Claims → Verified Theorems

| Paper claim | Lean theorem | Module | Status |
|---|---|---|---|
| Theorem 1: HR admissibility (upper) | `hrStoppingRule_admissible` | `HowardRamdasCS` | Machine-checked |
| Theorem 1: Betting admissibility (upper) | `bettingStoppingRule_admissible` | `BettingCS` | Machine-checked |
| GRW adversary is SubGaussianMG | `gaussianWalk_isSubGaussianMG` | `GaussianRandomWalk` | Machine-checked |
| Four-way ranking | `ranking_four_way` | `Quantization` | Machine-checked |
| Ville's inequality | `ville_ineq` | `SubGaussianMG` | Machine-checked |
| Quantization transport | `quantizeReal_error` | `Quantization` | Machine-checked |
| Constant identity (vector = √2 · HR) | `c_vector_eq_sqrt_two_mul_c_HR` | `MatchingConstants` | Machine-checked |
| Theorem 2: Equivalence breaking | `equivalence_break_at_finite_precision_generic` | `EquivalenceBreak` | Machine-checked |
| HR sharpness (under η_HR·σ ≤ 1) | `etaHR_sharpness_witness` | `Sharpness` | Machine-checked |
| Betting sharpness (under η_bet·σ ≤ 1) | `etaBetting_sharpness_witness` | `Sharpness` | Machine-checked |
| Vector sharpness (existence) | `etaVector_sharpness_witness_open` | `Sharpness` | Positive-measure existence |
| aCS sharpness (c_aCS value) | — | Appendix B | Informal proof |

## Axiom Audit

All theorems depend only on the Lean 4 kernel axioms:

```bash
cat > /tmp/audit.lean << 'EOF'
import QuantSlack
#print axioms QuantSlack.ranking_four_way
#print axioms QuantSlack.ville_ineq
#print axioms QuantSlack.hrStoppingRule_admissible
#print axioms QuantSlack.bettingStoppingRule_admissible
#print axioms QuantSlack.quantizeReal_error
#print axioms QuantSlack.c_vector_sharp_pos
#print axioms QuantSlack.c_vector_eq_sqrt_two_mul_c_HR
#print axioms QuantSlack.etaHR_sharpness_witness
#print axioms QuantSlack.etaBetting_sharpness_witness
#print axioms QuantSlack.equivalence_break_at_finite_precision_generic
EOF
lake env lean /tmp/audit.lean
# Each line should show: depends on axioms: [propext, Classical.choice, Quot.sound]
```

## Pinned Versions

- **Lean:** `leanprover/lean4:v4.28.0`
- **Mathlib:** commit `8f9d9cff6bd728b17a24e163c9402775d9e6a365`
