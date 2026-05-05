import Kairos.Stats.ElegantUnification
import Mathlib

open Kairos.Stats

theorem etaHR_is_sqrt_shannon_entropy_test (b : ℕ) : etaHR b = Real.sqrt (shannon_entropy_of_bits b) := lean4theoremetaHR_is_sqrt_shannon_entropy_test(b:):etaHRb=Real.sqrt(shannon_entropy_of_bitsb)Ġ:=ĠbyunfoldetaHRshannon_entropy_of_bits;rfl
