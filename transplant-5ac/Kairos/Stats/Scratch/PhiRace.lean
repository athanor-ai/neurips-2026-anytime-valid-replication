/-
ATH-510 DSPv2-race scratch for `phi_transform_hr_admissible`.
Self-contained: avoids `Kairos.Stats.Quantization` which has an unrelated
compile error at HEAD=bcd22a3 (asabi's live in-flight repo).

Imports only SubGaussianMG (for exp_process_is_supermartingale, ville_supermartingale,
SubGaussianMG structure) + Mathlib. `phiTilt` / `phiProcess` are re-defined locally
so this scratch builds without touching asabi's live files.
-/

import Mathlib
import Kairos.Stats.SubGaussianMG

namespace Kairos.Stats.Scratch

open MeasureTheory ProbabilityTheory
open scoped Classical ENNReal

/-- Local copy of `Kairos.Stats.phiTilt` — optimised tilt. -/
noncomputable def phiTilt (sigma : ℝ) (alpha : ℝ) (T : ℕ) : ℝ :=
  if T = 0 then 0 else
    Real.sqrt (2 * Real.log ((T : ℝ) * (T + 1) / alpha) / (sigma^2 * T))

/-- Local copy of `Kairos.Stats.phiProcess` — exponential wealth process. -/
noncomputable def phiProcess
    (sigma : ℝ) (alpha : ℝ) (T : ℕ)
    {Ω : Type*} (M : ℕ → Ω → ℝ) :
    ℕ → Ω → ℝ :=
  fun t ω =>
    let lam := phiTilt sigma alpha T
    Real.exp (lam * M t ω - lam^2 * sigma^2 * t / 2)

/-- **TEST copy of `phi_transform_hr_admissible`** — DSPv2 target.
Body = DSPV2_PROOF_BODY. -/
theorem phi_transform_hr_admissible_test
    (sigma : ℝ) (hσ : 0 < sigma)
    (alpha : ℝ) (halpha : 0 < alpha ∧ alpha < 1)
    (b : ℕ) (hb : 2 ≤ b)
    {Ω : Type*} {mΩ : MeasurableSpace Ω} [StandardBorelSpace Ω]
    {𝓕 : Filtration ℕ mΩ} {μ : Measure Ω} [IsProbabilityMeasure μ]
    (M : Kairos.Stats.SubGaussianMG sigma 𝓕 μ)
    (hM0 : M.process 0 =ᵐ[μ] 0) :
    μ {ω | ∃ t ≤ 2^b,
            phiProcess sigma alpha (2^b) M.process t ω
              ≥ 1 / alpha}
      ≤ ENNReal.ofReal alpha := DSPV2_PROOF_BODY

end Kairos.Stats.Scratch
