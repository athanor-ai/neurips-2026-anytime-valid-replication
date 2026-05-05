-- Fleet scratch — gemini × c_sharp_ranking. Auto-generated.
import Mathlib
import Kairos.Stats.MatchingConstants


namespace Kairos.Stats.Scratch.Fleet.Gemini_c_sharp_ranking
open Kairos.Stats
open scoped Classical

theorem c_sharp_ranking_test : c_aCS_sharp ≤ c_vector_sharp := by
  unfold c_aCS_sharp c_vector_sharp
  gcongr
  linarith [Real.pi_pos]

end Kairos.Stats.Scratch.Fleet.Gemini_c_sharp_ranking
