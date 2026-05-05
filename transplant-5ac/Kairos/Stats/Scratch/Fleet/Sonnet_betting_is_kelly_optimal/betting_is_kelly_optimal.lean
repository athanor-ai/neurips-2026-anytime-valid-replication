-- Fleet scratch — sonnet × betting_is_kelly_optimal. Auto-generated.
import Mathlib
import Kairos.Stats.InformationTheoretic


namespace Kairos.Stats.Scratch.Fleet.Sonnet_betting_is_kelly_optimal
open Kairos.Stats
open scoped Classical

theorem betting_is_kelly_optimal_test
    (sigma : ℝ) (hσ : 0 < sigma) (b : ℕ) (hb : 1 ≤ b) :
    etaBetting b ≤ 1 / Real.sqrt ((b : ℝ) * Real.log 2) := by
  unfold etaBetting
  apply one_div_le_one_div_of_le
  · positivity
  · apply Real.sqrt_le_sqrt
    linarith

end Kairos.Stats.Scratch.Fleet.Sonnet_betting_is_kelly_optimal
