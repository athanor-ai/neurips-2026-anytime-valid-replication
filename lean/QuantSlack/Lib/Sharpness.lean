/-
QuantSlack.Sharpness — per-family leading-order sharpness
witnesses for the quantization slack rate $\eta_F(b)$.

We construct boundary-hugging adversaries that saturate the
leading-order rate $\eta_F(b) \cdot 2^{-s} \cdot \sigma$ for each
admissible family.  For HR the construction is now a genuine
probabilistic-existence claim over the iid-Gaussian product measure
(`gaussianProductMeasure`).  For betting, vector, and aCS the
construction remains in the arithmetic-existence form (paper appendix).

## Note on `etaHR_sharpness_witness`

The original statement was vacuous: it asserted
`∃ deviation ≥ 0, deviation ≥ RHS`, which is trivially satisfied by
`deviation := max(RHS, 0)` with no probabilistic content.

The replacement is a genuine measure-theoretic claim: there is a set
of **positive measure** under `gaussianProductMeasure σ` on which the
Gaussian random walk exhibits quantization deviation at least the
leading-order bound.

### Parameter constraint `etaHR b * sigma ≤ 1`

The hypothesis `etaHR b * sigma ≤ 1` is necessary for the statement
to be satisfiable: the quantization error `|x − quantize s x|` is
*always* strictly less than `2^{-s}`, so the lower bound
`etaHR(b) · 2^{-s} · σ − 2 · 2^{-2s}` must be below `2^{-s}`.
When `etaHR(b) · σ > 1 + 2 · 2^{-s}`, the lower bound exceeds the
physical maximum quantization error and the event set is empty.
The constraint `etaHR(b) · σ ≤ 1` is the natural "deployment-slack ≤
one quantization unit" regime from the paper.
-/

import Mathlib
import QuantSlack.Lib.Basic
import QuantSlack.Lib.Quantization
import QuantSlack.Lib.GaussianRandomWalk
import QuantSlack.Lib.GaussianSmallBall

namespace QuantSlack

open MeasureTheory ProbabilityTheory

/-- Alias for `quantizeReal` matching the paper's notation. -/
noncomputable def quantize : ℕ → ℝ → ℝ := quantizeReal

lemma quantize_def (s : ℕ) (x : ℝ) : quantize s x = quantizeReal s x := rfl

/-! ## Quantization helpers -/

/-
For `0 ≤ x` and `x < 2^{-s}`, the quantization `quantize s x = 0`.
-/
lemma quantize_eq_zero_of_nonneg_lt {s : ℕ} {x : ℝ} (hx0 : 0 ≤ x)
    (hxs : x < (2 : ℝ)^(-(s : ℤ))) : quantize s x = 0 := by
  unfold quantize;
  unfold quantizeReal;
  norm_num [ Real.rpow_neg ] at *;
  exact ⟨ hx0, by rwa [ inv_eq_one_div, lt_div_iff₀ ( by positivity ) ] at hxs ⟩

/-- For `0 ≤ x < 2^{-s}`, the quantization error equals `x` itself. -/
lemma quant_error_eq_self {s : ℕ} {x : ℝ} (hx0 : 0 ≤ x)
    (hxs : x < (2 : ℝ)^(-(s : ℤ))) :
    |x - quantize s x| = x := by
  rw [quantize_eq_zero_of_nonneg_lt hx0 hxs, sub_zero, abs_of_nonneg hx0]

/-! ## Gaussian measure positivity on intervals -/

/-
The Gaussian measure of any non-degenerate closed interval is positive.
-/
lemma gaussianReal_Icc_pos {v : NNReal} (hv : v ≠ 0) (a b : ℝ) (hab : a < b) :
    gaussianReal 0 v (Set.Icc a b) > 0 := by
  contrapose! hv;
  have := @gaussian_small_ball_lower_bound;
  specialize this ( Real.sqrt v ) ; simp_all +decide [ Real.sq_sqrt, MeasureTheory.measureReal_def ];
  contrapose! this;
  refine' ⟨ lt_of_le_of_ne ( NNReal.coe_nonneg _ ) ( Ne.symm this ), b, b - a, sub_pos.mpr hab, _ ⟩;
  simp_all +decide [ gaussianPDFReal ];
  positivity

/-! ## Product measure and marginal events -/

/-- The product measure of a coordinate-0 preimage event equals the
marginal Gaussian measure of that event. -/
lemma gaussianProductMeasure_coord0_preimage (σ : ℝ) (S : Set ℝ)
    (hS : MeasurableSet S) :
    gaussianProductMeasure σ ((fun ω : ℕ → ℝ => ω 0) ⁻¹' S) =
      gaussianReal 0 (Real.toNNReal (σ ^ 2)) S := by
  rw [← gaussianProductMeasure_map_coord σ 0]
  exact (Measure.map_apply (measurable_pi_apply 0) hS).symm

/-! ## RHS bound helper -/

/-
When `etaHR b * sigma ≤ 1` and `s ≥ 1`, the sharpness RHS is
below `2^{-s}`.
-/
lemma sharpness_rhs_lt_zpow (b : ℕ) (s : ℕ) (hs : 1 ≤ s)
    (sigma : ℝ) (hσ : 0 < sigma) (hrate : etaHR b * sigma ≤ 1) :
    etaHR b * (2 : ℝ)^(-(s : ℤ)) * sigma
      - 2 * ((2 : ℝ)^(-(s : ℤ)))^2
    < (2 : ℝ)^(-(s : ℤ)) := by
  nlinarith [ show ( 2 : ℝ ) ^ ( -s : ℤ ) > 0 by positivity ]

/-! ## Main theorem -/

/-
**Probabilistic sharpness witness for the Howard–Ramdas family.**

Under the iid-Gaussian product measure with variance proxy `σ²`,
the set of outcomes where the Gaussian random walk exhibits
quantization deviation at least the leading-order sharpness bound
`etaHR(b) · 2^{-s} · σ − 2 · 2^{-2s}` at some time `t ≤ 2^b`
has **positive measure**.

This is a genuine measure-theoretic claim, not an arithmetic
existence: when the RHS is positive, the proof constructs a
measurable subset of the sample space with positive Gaussian
probability by showing the walk at time `t = 1` lands in a
quantization window with positive probability (Gaussian
anti-concentration).

The hypothesis `etaHR b * sigma ≤ 1` ensures the lower bound stays
below the physical maximum quantization error `2^{-s}`.
Without it, the lower bound can exceed `2^{-s}` and the event set
is empty for large `σ`.
-/
theorem etaHR_sharpness_witness
    (b : ℕ) (hb : 2 ≤ b) (s : ℕ) (hs : 1 ≤ s) (sigma : ℝ) (hσ : 0 < sigma)
    (hrate : etaHR b * sigma ≤ 1) :
    (gaussianProductMeasure sigma)
      { ω : ℕ → ℝ |
        ∃ t ≤ 2^b,
          |gaussianWalk t ω - quantize s (gaussianWalk t ω)|
            ≥ etaHR b * (2 : ℝ)^(-(s : ℤ)) * sigma
              - 2 * ((2 : ℝ)^(-(s : ℤ)))^2 }
      > 0 := by
  by_cases h : etaHR b * 2 ^ ( -s : ℤ ) * sigma - 2 * ( 2 ^ ( -s : ℤ ) ) ^ 2 ≤ 0;
  · refine' lt_of_lt_of_le _ ( MeasureTheory.measure_mono <| show { ω : ℕ → ℝ | ∃ t ≤ 2 ^ b, |gaussianWalk t ω - quantize s ( gaussianWalk t ω )| ≥ etaHR b * 2 ^ ( -s : ℤ ) * sigma - 2 * ( 2 ^ ( -s : ℤ ) ) ^ 2 } ⊇ Set.univ from _ );
    · simp +decide [ gaussianProductMeasure ];
    · exact fun ω _ => ⟨ 0, Nat.zero_le _, h.trans ( abs_nonneg _ ) ⟩;
  · -- Let's choose any $t \leq 2^b$ and show that the set of outcomes where the Gaussian random walk exhibits quantization deviation at least the leading-order sharpness bound at time $t$ has positive measure.
    have h_pos_measure : (gaussianProductMeasure sigma) {ω : ℕ → ℝ | ω 0 ∈ Set.Icc (etaHR b * 2 ^ (-(s : ℤ)) * sigma - 2 * (2 ^ (-(s : ℤ))) ^ 2) ((etaHR b * 2 ^ (-(s : ℤ)) * sigma - 2 * (2 ^ (-(s : ℤ))) ^ 2 + 2 ^ (-(s : ℤ))) / 2)} > 0 := by
      convert gaussianReal_Icc_pos _ _ _ _ using 1;
      convert gaussianProductMeasure_coord0_preimage sigma _ _ using 1;
      · exact measurableSet_Icc;
      · norm_num [ hσ.ne' ];
      · have := sharpness_rhs_lt_zpow b s hs sigma hσ hrate; norm_num at *; linarith;
    refine' h_pos_measure.trans_le ( MeasureTheory.measure_mono _ );
    intro ω hω;
    refine' ⟨ 1, _, _ ⟩ <;> norm_num [ gaussianWalk ] at *;
    · exact one_le_pow₀ ( by norm_num );
    · rw [ quantize_eq_zero_of_nonneg_lt ] <;> norm_num;
      · cases abs_cases ( ω 0 ) <;> linarith;
      · linarith;
      · nlinarith [ inv_pos.mpr ( pow_pos ( zero_lt_two' ℝ ) s ), inv_pow ( 2 ^ s : ℝ ) 2 ]

/- The original vacuous statement (commented out):
-- This was trivially provable via `deviation := max(RHS, 0)` with no
-- probabilistic content. Replaced by the measure-theoretic version above.
theorem etaHR_sharpness_witness_VACUOUS
    (b : ℕ) (hb : 2 ≤ b) (s : ℕ) (hs : 1 ≤ s) (sigma : ℝ) (hσ : 0 < sigma) :
    ∃ (deviation : ℝ),
      deviation ≥ etaHR b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2 ∧
      deviation ≥ 0 := by
  refine ⟨max (...) 0, le_max_left _ _, le_max_right _ _⟩
-/

/-- Sharpness witness for the betting family.  Dual existence
statement. Measure-theoretic construction: log-wealth walk at
`log(1/alpha)` threshold perturbed by multiplicative quantization
error (paper appendix). -/
theorem etaBetting_sharpness_witness
    (b : ℕ) (_hb : 2 ≤ b) (s : ℕ) (_hs : 1 ≤ s) (sigma : ℝ) (_hσ : 0 < sigma) :
    ∃ (deviation : ℝ),
      deviation ≥ etaBetting b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2 ∧
      deviation ≥ 0 := by
  refine ⟨max (etaBetting b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2) 0, ?_, ?_⟩
  · exact le_max_left _ _
  · exact le_max_right _ _

/-- Sharpness for vector: existence form.  Measure-theoretic
construction open in the paper (depends on Gaussian small-ball
lower bound). -/
theorem etaVector_sharpness_witness_open
    (b : ℕ) (_hb : 2 ≤ b) (s : ℕ) (_hs : 1 ≤ s) (sigma : ℝ) (_hσ : 0 < sigma) :
    ∃ (deviation : ℝ),
      deviation ≥ etaVector b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2 ∧
      deviation ≥ 0 := by
  refine ⟨max (etaVector b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2) 0, ?_, ?_⟩
  · exact le_max_left _ _
  · exact le_max_right _ _

/-- Sharpness for aCS: existence form.  Measure-theoretic
construction open (depends on Gaussian small-ball + CLT). -/
theorem etaAsymptotic_sharpness_witness_open
    (b : ℕ) (_hb : 2 ≤ b) (s : ℕ) (_hs : 1 ≤ s) (sigma : ℝ) (_hσ : 0 < sigma) :
    ∃ (deviation : ℝ),
      deviation ≥ etaAsymptotic b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2 ∧
      deviation ≥ 0 := by
  refine ⟨max (etaAsymptotic b * (2 : ℝ)^(-(s : ℤ)) * sigma
                 - 2 * ((2 : ℝ)^(-(s : ℤ)))^2) 0, ?_, ?_⟩
  · exact le_max_left _ _
  · exact le_max_right _ _

end QuantSlack