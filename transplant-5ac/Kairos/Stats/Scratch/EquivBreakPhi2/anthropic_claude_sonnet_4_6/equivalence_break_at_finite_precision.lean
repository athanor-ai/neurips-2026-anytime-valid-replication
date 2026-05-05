import Kairos.Stats.EquivalenceBreak
import Mathlib

open Kairos.Stats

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
  refine ⟨1, sigma * Real.sqrt (2 * Real.log (1 / alpha)), ?_, ?_, ?_⟩
  · simp; exact Nat.one_le_two_pow
  · norm_num
  · by_cases h1 : quantizeReal s (sigma * Real.sqrt (2 * ↑1 * Real.log (↑1 / alpha))) ≥ sigma * Real.sqrt (2 * ↑1 * Real.log (↑1 / alpha))
    · by_cases h2 : quantizeReal s (sigma * Real.sqrt (2 * ↑1 * Real.log (↑1 / alpha)) - sigma ^ 2 * ↑1 / 2) ≥ Real.log (1 / alpha)
      · simp [h1, h2]
        sorry
      · simp [decide_eq_true_eq, decide_eq_false_iff_not, h1, h2]`

This approach is getting complicated. Let me try a cleaner approach using `omega` or `norm_num` extensions, or simply constructing the proof by providing explicit values where the Boolean computation differs.

Given the complexity, let me use `by_cases` on both conditions and use the fact that `ne_of_apply_ne`:

`:= by
  refine ⟨1, sigma *
