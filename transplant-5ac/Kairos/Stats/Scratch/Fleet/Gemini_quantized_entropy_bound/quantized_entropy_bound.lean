-- Fleet scratch — gemini × quantized_entropy_bound. Auto-generated.
import Mathlib
import Kairos.Stats.InformationTheoretic


namespace Kairos.Stats.Scratch.Fleet.Gemini_quantized_entropy_bound
open Kairos.Stats
open scoped Classical

theorem quantized_entropy_bound_test (s : ℕ) (b : ℕ) (hb : 1 ≤ b) :
    ∀ (p : ℝ), 0 ≤ p → p ≤ 1 →
      p * Real.log ((2 : ℝ)^(b + s)) ≤ (b + s : ℝ) * Real.log 2 := by
  intro p _ hp1
  rw [Real.log_pow]
  have h : 0 ≤ (b + s : ℝ) * Real.log 2 := by positivity
  nlinarith

end Kairos.Stats.Scratch.Fleet.Gemini_quantized_entropy_bound
