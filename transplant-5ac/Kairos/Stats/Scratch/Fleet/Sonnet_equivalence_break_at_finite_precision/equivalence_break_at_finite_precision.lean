-- Fleet scratch — sonnet × equivalence_break_at_finite_precision. Auto-generated.
import Mathlib
import Kairos.Stats.EquivalenceBreak


namespace Kairos.Stats.Scratch.Fleet.Sonnet_equivalence_break_at_finite_precision
open Kairos.Stats
open scoped Classical

theorem equivalence_break_at_finite_precision_test
    (b : ℕ) (hb : 2 ≤ b) (s : ℕ) (hs : 1 ≤ s)
    (sigma : ℝ) (hσ : 0 < sigma)
    (alpha : ℝ) (halpha : 0 < alpha ∧ alpha < 1) :
    ∃ (tstar : ℕ) (m_tstar : ℝ),
      tstar ≤ 2^b ∧
      1 ≤ tstar ∧
      (decide (quantizeReal s m_tstar ≥
               sigma * Real.sqrt (2 * tstar * Real.log (tstar / alpha)))
       ≠ decide (quantizeReal s (m_tstar - sigma^2 * tstar / 2) ≥
                 Real.log (1 / alpha))) := by
  obtain ⟨halpha_pos, halpha_lt⟩ := halpha
  refine ⟨1, sigma * Real.sqrt (2 * Real.log (1 / alpha)), ?_, le_refl 1, ?_⟩
  · have : (2 : ℕ) ^ b ≥ 2 ^ 1 := Nat.pow_le_pow_right (by norm_num) hb
    simp at this ⊢
    omega
  · simp only [Nat.cast_one, mul_one]
    apply equivalence_break_at_finite_precision_core <;> assumption

end Kairos.Stats.Scratch.Fleet.Sonnet_equivalence_break_at_finite_precision
