-- Fleet scratch — sonnet × c_sharp_ranking. Auto-generated.
import Mathlib
import Kairos.Stats.MatchingConstants


namespace Kairos.Stats.Scratch.Fleet.Sonnet_c_sharp_ranking
open Kairos.Stats
open scoped Classical

theorem c_sharp_ranking_test : c_aCS_sharp ≤ c_vector_sharp := by
  unfold c_aCS_sharp c_vector_sharp
  apply div_le_div_of_nonneg_left _ _ _
  · norm_num
  · positivity
  · apply Real.sqrt_le_sqrt
    have hpi : (0 : ℝ) < Real.pi := Real.pi_pos
    linarith

end Kairos.Stats.Scratch.Fleet.Sonnet_c_sharp_ranking
