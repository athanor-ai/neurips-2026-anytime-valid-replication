-- Fleet scratch — sonnet × quantized_entropy_bound. Auto-generated.
import Mathlib
import Kairos.Stats.InformationTheoretic


namespace Kairos.Stats.Scratch.Fleet.Sonnet_quantized_entropy_bound
open Kairos.Stats
open scoped Classical

theorem quantized_entropy_bound_test (s : ℕ) (b : ℕ) (hb : 1 ≤ b) :
    ∀ (p : ℝ), 0 ≤ p → p ≤ 1 →
      p * Real.log ((2 : ℝ)^(b + s)) ≤ (b + s : ℝ) * Real.log 2 := by
  intro p hp0 hp1
  have hlog2 : Real.log 2 > 0 := Real.log_two_pos
  have hbs : (0 : ℝ) ≤ (b + s : ℕ) := Nat.cast_nonneg _
  rw [Nat.cast_pow, Real.log_pow]
  push_cast
  nlinarith [Real.log_two_pos]

end Kairos.Stats.Scratch.Fleet.Sonnet_quantized_entropy_bound
