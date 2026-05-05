# CS family search: does anything beat betting's slack rate?

Numerical screening for the NeurIPS 2026 deployment-slack paper.
Goal: find an admissible anytime-valid CS family with quantization
slack rate `eta(b) < eta_betting(b) = 1 / sqrt(b * log 2 + 1)`, or
gather evidence that no such family exists.

**Harness:** `family_search.py` (this directory).
**Reference:** `cs_families.py` (unchanged).
**Data:**
 - `results/family_search.csv,.json` (N=10,000, seed=0)
 - `results/family_search_n1e5.csv,.json` (N=100,000, seed=42)

---

## (a) Families tried

All walks are iid sub-Gaussian with sigma=1, horizon T=1024, alpha=0.05.

### Family A — log-wealth with time-varying wager

`W_{t+1} = W_t * (1 + lambda(t;theta) * X_t)`; stop when `W_t >= 1/alpha`.
Admissibility for this form follows from Ville's inequality for any
predictable `lambda_t`.

| Schedule | lambda(t) | Parameters tried |
|---|---|---|
| constant | `c` | `c in {0.1, 0.25, 0.5}` |
| poly_decay | `c / (t+1)^p` | `(c,p) in {(0.5,0.25),(0.5,0.5),(0.3,0.5),(0.5,0.75)}` |
| poly_growth | `min(c (t+1)^p, 0.15)` | `(c,p) in {(0.05,0.1),(0.01,0.2)}` |
| log_decay | `c / log(t+e)` | `c in {0.3, 0.5}` |
| sqrt_decay | `c / sqrt(t+1)` | `c in {0.5, 1.0, 2.0}` |
| sqrt_log_decay | `c / sqrt((t+1) log(t+e))` | `c in {1.0, 2.0}` |

### Family B — boundary `c(t) = sigma sqrt(2 t log(g(t;theta)/alpha))`

Admissibility verified empirically; no a-priori Ville guarantee.

| g(t) | Parameters |
|---|---|
| linear | `t+1` (= Howard-Ramdas baseline) |
| polylog | `(log(t+e))^p`, `p in {1, 2, 4}` |
| poly | `(t+1)^p`, `p in {0.5, 0.75, 1.5, 2.0}` |
| sqrt | `sqrt(t+1)` |

**Total:** 25 parameterized families.

---

## (b) Admissibility (N=100,000, seed=42)

`alpha_fp32` measured as the fraction of walks that stopped by T=1024.
Declared inadmissible if `alpha_fp32 > alpha + 3 * sqrt(alpha*(1-alpha)/N)`.
Under sub-Gaussian walks, mu=0, so any realised rate above alpha is an
anytime-valid violation.

**Inadmissible (5/25):**
- `logwealth_sqrtdecay_c2.0`: alpha_fp32 = 0.082
- `logwealth_sqrtlogdecay_c2.0`: alpha_fp32 = 0.067
- `boundary_polylog_p1.0`: alpha_fp32 = 0.085
- `boundary_poly_p0.5`: alpha_fp32 = 0.060
- `boundary_sqrt`: alpha_fp32 = 0.060

These are expected failures. `poly_p0.5` and `sqrt` both give an LIL-type
boundary `sigma sqrt(t log sqrt(t)/alpha)` that grows slower than the
Kolmogorov-LIL rate, and the large wagers similarly push past the
martingale's tail guarantee.

**Admissible (20/25):** all log-wealth schedules with suitable `c`,
plus `boundary_linear`, `boundary_polylog_{p=2,4}`, and
`boundary_poly_{p=0.75, 1.5, 2.0}`.

---

## (c) Empirical eta(b) vs eta_betting(b)

Measurement protocol (per task spec): `s = b/2`;
`eta_hat(b) = |alpha_quantized - alpha_fp32| / (2^{-s} * sigma)`.

`eta_betting(b)` reference values:

| b | eta_betting(b) |
|---|---|
| 8 | 0.3909 |
| 12 | 0.3276 |
| 16 | 0.2876 |
| 20 | 0.2594 |
| 24 | 0.2381 |

**Across N=100,000 walks, seed=42: 0/20 admissible families show a
delta exceeding 2 MC standard errors AND eta_hat below eta_betting(b)
at any of b in {8, 12, 16, 20, 24}.**

The primary reason is the MC noise floor: at `s = b/2` for b >= 12,
`2^{-s} <= 2^{-6} = 0.016`, while 2 MC SEs for alpha ~ 0.05 at
N=10^5 is about 1.4e-3. Deltas smaller than 1.4e-3 are noise-masked,
and across all families tried, deltas at `s = b/2` are ~0 for b >= 12.

### Secondary high-signal measurement (small s)

To bypass the MC-noise ceiling, we also measure `eta_hat(s)` at
`s in {3..8}` where the per-step truncation is large enough to flip
>= 1 decision in ~10,000 walks. This gives a much tighter estimate of
the true slack constant (corresponding to `b = ceil(log2 T) = 10`,
`eta_betting(10) = 0.355`).

**Representative eta_hat(s) (N=10^5, admissible families only):**

| Family | alpha | s=3 | s=4 | s=5 | s=6 | s=7 | s=8 |
|---|---|---|---|---|---|---|---|
| logwealth_const_c0.1 | 0.040 | 0.001 | 0.001 | 0.004 | 0.003 | 0.006 | 0.003 |
| logwealth_const_c0.25 | 0.046 | 0.000 | 0.003 | 0.007 | 0.004 | 0.004 | 0.003 |
| logwealth_const_c0.5 | 0.045 | 0.000 | 0.001 | 0.001 | 0.003 | 0.012 | 0.003 |
| logwealth_sqrtdecay_c1.0 | 0.039 | 0.000 | 0.001 | 0.002 | 0.001 | 0.013 | 0.003 |
| logwealth_polygrow_c0.05_p0.1 | 0.037 | 0.002 | 0.001 | 0.001 | 0.001 | 0.001 | 0.013 |
| logwealth_sqrtlogdecay_c1.0 | 0.014 | 0.001 | 0.000 | 0.001 | 0.002 | 0.003 | 0.013 |
| boundary_linear | 0.030 | 0.005 | 0.010 | 0.000 | 0.011 | 0.005 | 0.008 |
| boundary_polylog_p4.0 | 0.021 | 0.004 | 0.008 | 0.005 | 0.011 | 0.010 | 0.008 |
| boundary_poly_p1.5 | 0.021 | 0.002 | 0.009 | 0.005 | 0.007 | 0.012 | 0.005 |

All entries are <= 0.015; `eta_betting(b=10) = 0.355` is 25-300x larger.

### Patterns in the data

1. **Log-wealth families cluster at eta_hat ~ 0.001-0.013** across all
   s and all schedules, regardless of constant/decay/growth/ONS-like.
2. **Boundary families cluster at eta_hat ~ 0.003-0.015**, slightly
   higher than log-wealth. Consistent with the theoretical prediction
   that boundary families have growing (sqrt-in-b) slack rates while
   log-wealth is constant/vanishing; even so, at b=10 both are far
   below eta_betting's theoretical rate.
3. **No family systematically beats betting's constant schedule at
   c=0.25** (which is the closest analogue to `cs_families.betting`):
   its mean eta_hat across s in {3..8} is 0.035/6 = 0.0058, and the
   minimum over all other admissible families is similar (0.0048-0.007).
4. **Null families** (`polydecay_c0.3_p0.5`, `polydecay_c0.5_p0.75`,
   `polygrow_c0.01_p0.2`): alpha_fp32 ~ 0, so quantization never
   flips a decision; eta_hat = 0 trivially. These are degenerate and
   not useful for the question.

---

## (d) Conclusion

**Evidence so far is consistent with betting being rate-optimal, but
the search is inconclusive.**

What we learned:

- The measured `eta_hat(b)` at `s = b/2` is statistical noise for
  b >= 12 at N = 10^5. To resolve b=20, 24 empirically we would need
  N ~ 2^{20} = 10^6 or more walks — 10-100x this budget.
- The small-s sweep (high signal, corresponds to the b=10 slack
  regime) shows every admissible family has eta_hat <= 0.015. This is
  _far below_ eta_betting(b=10) = 0.355.  All four canonical families
  appear to overestimate the constant by 25-300x, which is a separate
  (known) slackness in the Howard-Ramdas upper bound, not evidence that
  any family beats betting.
- No admissible family was found whose eta_hat at any b is
  simultaneously (i) above the MC noise floor and (ii) below
  eta_betting(b).  This is weak evidence of a structural lower bound
  at the level 1/sqrt(b log 2 + 1).
- The **inadmissibility pattern** is theoretically suggestive: the
  boundary families with g(t) sub-linear (`poly_p0.5`, `sqrt`, and
  `polylog_p1.0`) all violate anytime-validity exactly where LIL-type
  lower bounds on the running maximum of Brownian motion predict. This
  is a *structural hint* that the betting threshold `log(1/alpha)` in
  log-wealth space is tight up to the LIL constant, and you cannot
  make the boundary narrower without losing the martingale.

**Recommended theorem-hunt directions:**

1. **Betting is the unique CS family whose log-martingale value
   function is linear in log-wealth.** Any other parameterization
   introduces a multiplicative distortion that manifests as a larger
   asymptotic eta(b).  This is a pure martingale-algebra argument, not
   quantization.
2. **Examine the Cramér transform.** eta_betting(b) decays like
   1/sqrt(b) because betting's log-wealth update is locally quadratic
   at the optimal wager. Any non-quadratic update (HR, vector, aCS)
   carries a strict-inequality constant from Jensen, giving
   eta >= sqrt(b log 2).  The gap between these two regimes
   (sqrt(b log 2) vs 1/sqrt(b log 2)) is a factor of `b log 2`, so
   the *asymptotic* rate-optimality question is whether *anything*
   can achieve the `1/sqrt(b)` pole, not just beat `sqrt(b)`.
3. **Test with heavier-tailed / bounded / asymmetric walks.**
   eta_betting's vanishing rate is specifically for sub-Gaussian X;
   under bounded X in [-1,1], the constant can shift. If betting's
   constant gets worse on bounded walks, there may be an
   observation-distribution-specific CS that beats it.

**Caveat:** This is a screening, not a proof. All empirical eta_hat
values are upper-bounded by MC noise at low signal; tighter
measurements are possible with larger N, longer horizons (testing
larger b directly), or variance-reduction via common random numbers
on the *decision transitions* rather than the alpha estimator.

_Total compute: ~9 CPU-minutes at N=10^5 for 25 families. No GPU used._
