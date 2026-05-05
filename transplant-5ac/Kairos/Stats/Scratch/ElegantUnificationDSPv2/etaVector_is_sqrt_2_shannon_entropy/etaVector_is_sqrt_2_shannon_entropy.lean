import Kairos.Stats.ElegantUnification
import Mathlib

open Kairos.Stats

theorem etaVector_is_sqrt_2_shannon_entropy_test (b : ℕ) : etaVector b = Real.sqrt (2 * shannon_entropy_of_bits b) := lean4theoremĠetaVector_is_sqrt_2_shannon_entropy_test(b:):etaVectorb=Real.sqrt(2*shannon_entropy_of_bitsb):=byunfoldĠetaVectorshannon_entropy_of_bits;ring_nf;rfl
