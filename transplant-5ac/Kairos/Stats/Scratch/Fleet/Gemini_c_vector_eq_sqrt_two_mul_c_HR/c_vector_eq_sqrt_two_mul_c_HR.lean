-- Fleet scratch — gemini × c_vector_eq_sqrt_two_mul_c_HR. Auto-generated.
import Mathlib
import Kairos.Stats.MatchingConstants


namespace Kairos.Stats.Scratch.Fleet.Gemini_c_vector_eq_sqrt_two_mul_c_HR
open Kairos.Stats
open scoped Classical

theorem c_vector_eq_sqrt_two_mul_c_HR_test :
    c_vector_sharp = Real.sqrt 2 * (1 / (2 * Real.sqrt (2 * Real.pi))) := by
  2 * sqrt pi) = 1 / (2 * sqrt pi)`
  This requires cancelling `sqrt 2`, which means doing `(sqrt 2 * 1) / (sqrt 2 * (2 * sqrt pi))`.
  And then using `mul_div_mul_left`.
  If the author's proof required `Real.mul_self_sqrt`, it might be because they multiplied numerator and denominator by `sqrt 2`:
  `LHS = 1 / (2 * sqrt pi) = sqrt 2 / (sqrt 2 * 2 * sqrt pi) = sqrt 2 / (2 * sqrt 2 * sqrt pi) = sqrt 2 / (2 * sqrt (2 * pi))`.
  Let's trace how

end Kairos.Stats.Scratch.Fleet.Gemini_c_vector_eq_sqrt_two_mul_c_HR
