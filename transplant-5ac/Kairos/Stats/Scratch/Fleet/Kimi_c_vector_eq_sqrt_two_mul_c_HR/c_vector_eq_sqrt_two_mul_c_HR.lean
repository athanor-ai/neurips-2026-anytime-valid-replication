-- Fleet scratch — kimi × c_vector_eq_sqrt_two_mul_c_HR. Auto-generated.
import Mathlib
import Kairos.Stats.MatchingConstants


namespace Kairos.Stats.Scratch.Fleet.Kimi_c_vector_eq_sqrt_two_mul_c_HR
open Kairos.Stats
open scoped Classical

theorem c_vector_eq_sqrt_two_mul_c_HR_test :
    c_vector_sharp = Real.sqrt 2 * (1 / (2 * Real.sqrt (2 * Real.pi))) := by
  unfold c_vector_sharp
  rw [Real.sqrt_mul (by norm_num)]
  field_simp
  all_goals positivity

end Kairos.Stats.Scratch.Fleet.Kimi_c_vector_eq_sqrt_two_mul_c_HR
