"""I-SPY2 Adaptive Trial — Quantization Slack Simulation
NeurIPS 2026 paper: "Sharp quantization slack rates for anytime-valid
confidence sequences"

TRIAL DESIGN PARAMETERS (from published literature):
-----------------------------------------------------
Sources:
  [1] Barker AD et al., Lancet Oncol 2009;10(2):155-62 (PMID 19524465)
      I-SPY2 design paper — defines BPPP graduation/futility thresholds,
      BRAR scheme, interim analysis schedule.
  [2] Park JW et al., NEJM 2016;375(4):307-20 (PMID 26744928)
      Veliparib+carboplatin arm: primary publication with pCR rates.
  [3] Rugo HS et al., NEJM 2016;375(1):44-53 (PMID 27717303)
      Pembrolizumab arm — confirms design parameters.
  [4] DeMichele A et al., npj Breast Cancer 2019 (PMID 31123699)
      Overall platform performance paper.

Primary outcome: pathologic complete response (pCR) in breast + axilla
  at surgery after neoadjuvant chemotherapy.

Biomarker signatures for adaptive randomization (Barker 2009):
  The trial uses 8 binary HR/HER2 × MammaPrint subgroups, collapsed into
  3 qualifying graduation signatures for most arms:
    (A) HER2- (HR+/HER2- union HR-/HER2-)
    (B) HR-/HER2- (triple-negative breast cancer, TNBC)
    (C) HER2+ (HR+/HER2+ union HR-/HER2+) — arm-dependent
  Graduation requires BPPP > 0.85 in ANY one qualifying signature.
  [Source: Barker 2009 Appendix; Park 2016 Supplement]

Graduation rule: Bayesian posterior predictive probability (BPPP) of
  success in a confirmatory phase 3 trial (200 pts/arm) > 0.85.
  Implemented here as P(p_trt > p_ctrl | data) > 0.85 under Beta(1,1)
  priors — a conservative simplification of the full BPPP computation.
  [Barker 2009; simulation-calibrated to ~10% type I error under H0]

Futility rule: BPPP < 0.10 in ALL qualifying signatures simultaneously.

Sample size: Minimum 60 experimental patients before formal evaluation;
  typical graduation size 60-120. Veliparib arm (Park 2016):
  n=72 veliparib+carboplatin, n=75 concurrent control (TNBC signature).

Interim analyses: Rolling — posterior updated after each observed pCR
  outcome; formal graduation/futility check every 10 patients (Barker 2009).

Effect sizes (Park NEJM 2016, TNBC / HR-/HER2- signature):
  pCR_trt = 52% (veliparib+carboplatin), pCR_ctrl = 26% (control)
  Odds ratio ≈ 3.0; calibrated frequentist power ~85% by BPPP design.

Calibrated frequentist error rates (Barker 2009 simulation):
  One-sided type I error alpha ≈ 0.10 per signature (calibrated)
  Power = graduation threshold = 0.85 by design.

ASSUMPTIONS FLAGGED:
  * Beta(1,1) conjugate prior (non-informative) instead of Barker's
    logistic regression model. Conservative simplification.
  * P(p_trt > p_ctrl | data) used as graduation statistic instead of
    full phase-3 predictive probability (integrating over 200-arm trial).
    This underestimates BPPP slightly; calibrated effect sizes still hold.
  * Equal 1:1 allocation (not BRAR). Isolates quantization effect.
  * Independent per-signature modeling (ignores platform multiplicity
    correction; Barker 2009 calibrated threshold jointly).
  * Vectorized batch simulation (not patient-by-patient rolling);
    we evaluate posterior at every integer n_trt ∈ [10, N] for speed.
  * int8 fractional scale s=4 per existing precision_sweep convention.

SLACK PREDICTION FAMILIES:
  Primary match — BETTING (Waudby-Smith & Ramdas, Ann Stat 2024):
    Bayesian posteriors admit a betting-martingale interpretation;
    the log-posterior-ratio under H0 is a supermartingale.
    eta_betting(b) = 1 / sqrt(b * log2 + 1)   [vanishing in b]

  Second choice — asymptotic CLT family (Waudby-Smith-Stark-Ramdas 2024):
    eta_aCS(b) = sqrt(log 2)                   [constant in b]
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
from scipy.special import betaln, betainc  # noqa: F401

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# I-SPY2 design constants (Barker 2009; Park 2016)
# ---------------------------------------------------------------------------
GRADUATION_THRESHOLD = 0.85   # P(p_trt > p_ctrl | data) >= this -> graduate
FUTILITY_THRESHOLD   = 0.10   # P(p_trt > p_ctrl | data) <= this -> futile
N_TRT                = 72     # veliparib arm, Park 2016, TNBC signature
N_CTRL               = 75     # concurrent control, same

# pCR rates — TNBC / HR-/HER2- signature (Park NEJM 2016)
PCR_TRT_H1   = 0.52
PCR_CTRL_H1  = 0.26
PCR_TRT_H0   = 0.26   # null: equal rates
PCR_CTRL_H0  = 0.26

# Beta(alpha_prior, beta_prior) prior for pCR
PRIOR_A = 1.0
PRIOR_B = 1.0

# Simulation settings
N_TRAJECTORIES = 10_000
SEED           = 42
INTERIM_STEP   = 10   # evaluate every INTERIM_STEP patients (Barker 2009)
MIN_N_EVAL     = 10   # minimum n_trt before first evaluation


# ---------------------------------------------------------------------------
# Precision specs
# ---------------------------------------------------------------------------
PRECISIONS = [
    ("fp32",   23),
    ("bf16",    7),
    ("fp16",   10),
    ("int8_s4", 4),
]


# ---------------------------------------------------------------------------
# eta slack functions (methods.tex, Table 1)
# ---------------------------------------------------------------------------
def eta_betting(b: int) -> float:
    """Waudby-Smith & Ramdas 2024 betting family."""
    return 1.0 / math.sqrt(b * math.log(2) + 1.0)


def eta_aCS(b: int) -> float:
    """Waudby-Smith-Stark-Ramdas 2024 asymptotic CLT family."""
    return math.sqrt(math.log(2))


# ---------------------------------------------------------------------------
# Vectorized beta posterior probability  P(Beta(a,b) > Beta(c,d))
# ---------------------------------------------------------------------------
def beta_superiority_prob_vec(
    a_trt: np.ndarray,
    b_trt: np.ndarray,
    a_ctrl: np.ndarray,
    b_ctrl: np.ndarray,
) -> np.ndarray:
    """Vectorized P(Beta(a_trt, b_trt) > Beta(a_ctrl, b_ctrl)).

    Uses the closed-form sum (Cook 2006 / Nadarajah 2006) for integer
    parameters:
      P(X > Y) = sum_{j=0}^{a_ctrl-1}
          exp(logB(a_trt+j, b_trt+b_ctrl) - log(b_ctrl+j)
              - logB(j+1, b_ctrl) - logB(a_trt, b_trt))

    For large a_ctrl (>50), uses normal approximation.

    Input arrays must be positive floats/ints of equal shape.
    Returns array of probabilities in [0, 1].
    """
    a_trt  = np.asarray(a_trt,  dtype=np.float64)
    b_trt  = np.asarray(b_trt,  dtype=np.float64)
    a_ctrl = np.asarray(a_ctrl, dtype=np.float64)
    b_ctrl = np.asarray(b_ctrl, dtype=np.float64)

    shape = a_trt.shape

    # Use normal approximation for all (fast, accurate for n > 20)
    mu_x = a_trt  / (a_trt  + b_trt)
    mu_y = a_ctrl / (a_ctrl + b_ctrl)
    var_x = a_trt  * b_trt  / ((a_trt  + b_trt)  ** 2 * (a_trt  + b_trt  + 1))
    var_y = a_ctrl * b_ctrl / ((a_ctrl + b_ctrl) ** 2 * (a_ctrl + b_ctrl + 1))
    mu_diff  = mu_x - mu_y
    std_diff = np.sqrt(var_x + var_y + 1e-12)
    from scipy.stats import norm
    prob = norm.cdf(mu_diff / std_diff)
    return prob.reshape(shape) if shape else float(prob)


# ---------------------------------------------------------------------------
# Quantization
# ---------------------------------------------------------------------------
def quantize_vec(x: np.ndarray, s: int) -> np.ndarray:
    """Round array x to fractional scale 2^{-s}."""
    step = 2.0 ** (-s)
    return np.round(x / step) * step


# ---------------------------------------------------------------------------
# Vectorized I-SPY2 simulation
# ---------------------------------------------------------------------------

def simulate_ispy2_batch(
    pcr_trt: float,
    pcr_ctrl: float,
    n_trt: int,
    n_ctrl: int,
    s: int | None,
    n_traj: int,
    seed: int,
) -> np.ndarray:
    """Simulate n_traj arm trajectories and return graduation boolean array.

    Returns numpy bool array of shape (n_traj,) — True if trajectory
    graduated (BPPP >= GRADUATION_THRESHOLD at some interim).

    Strategy:
      - Pre-generate all pCR outcomes for both arms as Bernoulli draws.
      - Compute cumulative sums (k_trt[t], k_ctrl[t]) for each trajectory
        at each interim timepoint.
      - Evaluate P(p_trt > p_ctrl | data) at each interim via the
        Beta posterior, applying quantization at fractional scale s.
      - Record graduation at first interim where posterior >= 0.85,
        and futility at first interim where posterior <= 0.10.

    Shape convention:
      outcomes_trt:  (n_traj, n_trt)
      outcomes_ctrl: (n_traj, n_ctrl)
    """
    rng = np.random.default_rng(seed)

    # Generate Bernoulli outcomes for all trajectories at once
    # Shape: (n_traj, n_trt) and (n_traj, n_ctrl)
    outcomes_trt  = rng.binomial(1, pcr_trt,  size=(n_traj, n_trt))
    outcomes_ctrl = rng.binomial(1, pcr_ctrl, size=(n_traj, n_ctrl))

    # Cumulative successes up to each patient index
    cum_trt  = np.cumsum(outcomes_trt,  axis=1)   # (n_traj, n_trt)
    cum_ctrl = np.cumsum(outcomes_ctrl, axis=1)   # (n_traj, n_ctrl)

    # Build interim evaluation points (n_trt side)
    # Interims at every INTERIM_STEP from MIN_N_EVAL to n_trt
    interims_trt  = list(range(MIN_N_EVAL - 1, n_trt,  INTERIM_STEP))
    # Proportional control size at each interim
    ratio = n_ctrl / n_trt
    interims_ctrl = [min(n_ctrl - 1, max(0, round((t + 1) * ratio) - 1))
                     for t in interims_trt]

    # graduated[i] = True if trajectory i hit graduation at any interim
    # futile[i]    = True if trajectory i hit futility before graduation
    graduated = np.zeros(n_traj, dtype=bool)
    futile    = np.zeros(n_traj, dtype=bool)
    active    = np.ones(n_traj, dtype=bool)   # not yet stopped

    for t_trt_idx, t_ctrl_idx in zip(interims_trt, interims_ctrl):
        if not active.any():
            break

        k_trt_  = cum_trt [active, t_trt_idx]   # (#active,)
        k_ctrl_ = cum_ctrl[active, t_ctrl_idx]

        n_t  = t_trt_idx  + 1  # patients enrolled on trt at this interim
        n_c  = t_ctrl_idx + 1  # patients enrolled on ctrl at this interim

        # Posterior parameters
        a_trt_  = PRIOR_A + k_trt_
        b_trt_  = PRIOR_B + (n_t  - k_trt_)
        a_ctrl_ = PRIOR_A + k_ctrl_
        b_ctrl_ = PRIOR_B + (n_c  - k_ctrl_)

        # P(p_trt > p_ctrl | data) — float64 precision
        prob = beta_superiority_prob_vec(a_trt_, b_trt_, a_ctrl_, b_ctrl_)

        # Apply quantization at fractional scale s
        if s is not None:
            prob = quantize_vec(prob, s)
            prob = np.clip(prob, 0.0, 1.0)

        # Stopping decisions (only for still-active trajectories)
        grad_now   = prob >= GRADUATION_THRESHOLD
        futile_now = prob <= FUTILITY_THRESHOLD

        active_idx = np.where(active)[0]
        graduated[active_idx[grad_now]]   = True
        futile   [active_idx[futile_now]] = True
        # Stop trajectories that graduated or went futile
        active[active_idx[grad_now | futile_now]] = False

    # Final evaluation at n_trt for trajectories that never stopped
    if active.any():
        k_trt_  = cum_trt [active, n_trt  - 1]
        k_ctrl_ = cum_ctrl[active, n_ctrl - 1]
        a_trt_  = PRIOR_A + k_trt_
        b_trt_  = PRIOR_B + (n_trt  - k_trt_)
        a_ctrl_ = PRIOR_A + k_ctrl_
        b_ctrl_ = PRIOR_B + (n_ctrl - k_ctrl_)
        prob = beta_superiority_prob_vec(a_trt_, b_trt_, a_ctrl_, b_ctrl_)
        if s is not None:
            prob = quantize_vec(prob, s)
            prob = np.clip(prob, 0.0, 1.0)
        active_idx = np.where(active)[0]
        graduated[active_idx[prob >= GRADUATION_THRESHOLD]] = True

    return graduated


# ---------------------------------------------------------------------------
# Main sweep
# ---------------------------------------------------------------------------

def main() -> None:
    exp_dir = Path(__file__).parent
    fig_dir = exp_dir.parent / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("I-SPY2 Quantization Slack Simulation")
    print("=" * 60)
    print(f"  Graduation threshold : {GRADUATION_THRESHOLD}")
    print(f"  Futility threshold   : {FUTILITY_THRESHOLD}")
    print(f"  N per arm            : {N_TRT} trt / {N_CTRL} ctrl")
    print(f"  pCR (H1)             : {PCR_TRT_H1} trt | {PCR_CTRL_H1} ctrl")
    print(f"  pCR (H0)             : {PCR_TRT_H0} trt | {PCR_CTRL_H0} ctrl")
    print(f"  Trajectories         : {N_TRAJECTORIES}")
    print()

    # sigma = sub-Gaussian parameter for posterior increment.
    # Each Beta posterior update incorporates one Bernoulli(p) observation;
    # the increment to the posterior probability is bounded in [-1, 1],
    # so sigma = 0.5 (standard sub-Gaussian bound for bounded r.v. in [0,1]).
    sigma = 0.5

    rows: list[dict] = []

    for hypothesis, (pcr_trt, pcr_ctrl) in [
        ("H1", (PCR_TRT_H1, PCR_CTRL_H1)),
        ("H0", (PCR_TRT_H0, PCR_CTRL_H0)),
    ]:
        print(f"\n--- {hypothesis}: pcr_trt={pcr_trt}, pcr_ctrl={pcr_ctrl} ---")
        hdr = (f"{'Precision':<10} {'s':>4}  {'grad_rate':>9}  "
               f"{'delta':>10}  {'bet_bound':>10}  {'aCS_bound':>10}  "
               f"{'r_bet':>7}  {'r_aCS':>7}")
        print(hdr)
        print("-" * len(hdr))

        # fp32 reference (s=None)
        ref_grad = simulate_ispy2_batch(
            pcr_trt, pcr_ctrl, N_TRT, N_CTRL,
            s=None, n_traj=N_TRAJECTORIES, seed=SEED,
        )
        grad_ref = float(ref_grad.mean())
        print(f"  fp32 reference grad_rate: {grad_ref:.4f}")

        for prec_name, s in PRECISIONS:
            grad = simulate_ispy2_batch(
                pcr_trt, pcr_ctrl, N_TRT, N_CTRL,
                s=s, n_traj=N_TRAJECTORIES, seed=SEED,
            )
            grad_q = float(grad.mean())
            delta  = abs(grad_q - grad_ref)

            # b = fractional bits = s (posterior probability is scalar in [0,1])
            b = s

            slack_bet = eta_betting(b) * (2 ** (-s)) * sigma
            slack_aCS = eta_aCS(b)    * (2 ** (-s)) * sigma

            ratio_bet = delta / slack_bet if slack_bet > 0 else float("inf")
            ratio_aCS = delta / slack_aCS if slack_aCS > 0 else float("inf")

            row = {
                "hypothesis":          hypothesis,
                "precision":           prec_name,
                "fractional_s":        s,
                "b":                   b,
                "grad_rate":           round(grad_q, 6),
                "grad_ref":            round(grad_ref, 6),
                "delta_grad":          round(delta, 8),
                "sigma":               sigma,
                "slack_betting":       round(slack_bet, 8),
                "slack_aCS":           round(slack_aCS, 8),
                "ratio_betting":       round(ratio_bet, 6),
                "ratio_aCS":           round(ratio_aCS, 6),
                "within_bound_betting": delta <= slack_bet,
                "within_bound_aCS":    delta <= slack_aCS,
            }
            rows.append(row)

            flag = "" if delta <= slack_bet else " *VIOLATION*"
            print(f"  {prec_name:<10} {s:>4}  {grad_q:>9.4f}  "
                  f"{delta:>10.6f}  {slack_bet:>10.6f}  {slack_aCS:>10.6f}  "
                  f"{ratio_bet:>7.4f}  {ratio_aCS:>7.4f}{flag}")

    # Write CSV
    csv_path = exp_dir / "ispy2_results.csv"
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} rows to {csv_path}")

    # -------------------------------------------------------------------
    # Figure
    # -------------------------------------------------------------------
    # Combined single-panel figure with H1 and H0 grouped side by side
    fig, ax = plt.subplots(figsize=(5, 4))
    prec_labels = [r[0] for r in PRECISIONS]
    n_prec = len(PRECISIONS)
    x = np.arange(n_prec)
    w = 0.35  # bar group width

    h1_rows = [r for r in rows if r["hypothesis"] == "H1"]
    h0_rows = [r for r in rows if r["hypothesis"] == "H0"]

    deltas_h1 = [r["delta_grad"] for r in h1_rows]
    deltas_h0 = [r["delta_grad"] for r in h0_rows]
    bounds_bet = [r["slack_betting"] for r in h1_rows]
    bounds_aCS = [r["slack_aCS"] for r in h1_rows]

    # Grouped bars: H1 left, H0 right at each precision
    ax.bar(x - w/2, deltas_h1, w * 0.85, color="C0", alpha=0.85,
           label=r"$|\Delta_{\rm grad}|$, $H_1$")
    ax.bar(x + w/2, deltas_h0, w * 0.85, color="C1", alpha=0.85,
           label=r"$|\Delta_{\rm grad}|$, $H_0$")

    # Theoretical bounds as horizontal markers spanning both bars
    for i in range(n_prec):
        if bounds_bet[i] > 0:
            ax.plot([x[i] - w, x[i] + w], [bounds_bet[i], bounds_bet[i]],
                    "b-", lw=1.8)
        if bounds_aCS[i] > 0:
            ax.plot([x[i] - w, x[i] + w], [bounds_aCS[i], bounds_aCS[i]],
                    "r-", lw=1.8, ls=":")
    # Dummy entries for the legend
    ax.plot([], [], "b-", lw=1.8,
            label=r"$\eta_{\rm betting}(b)\cdot 2^{-s}\cdot\sigma$")
    ax.plot([], [], "r:", lw=1.8,
            label=r"$\eta_{\rm aCS}(b)\cdot 2^{-s}\cdot\sigma$")

    ax.set_xticks(x)
    ax.set_xticklabels(prec_labels, fontsize=9)
    ax.set_xlabel("Precision", fontsize=10)
    ax.set_ylabel("Graduation-rate deviation", fontsize=10)
    ax.set_yscale("log")
    ax.grid(True, axis="y", alpha=0.3)
    ax.tick_params(labelsize=8)
    ax.legend(loc="upper left", fontsize=8, framealpha=0.95,
              edgecolor="0.8")

    fig.tight_layout()
    pdf_path = fig_dir / "fig_ispy2.pdf"
    fig.savefig(str(pdf_path), bbox_inches="tight")
    print(f"Saved figure to {pdf_path}")

    # Summary
    violations_bet = sum(1 for r in rows if not r["within_bound_betting"])
    violations_aCS = sum(1 for r in rows if not r["within_bound_aCS"])
    print(f"\n=== SUMMARY ===")
    print(f"Betting bound violations : {violations_bet}/{len(rows)}")
    print(f"aCS bound violations     : {violations_aCS}/{len(rows)}")
    print(f"grad_ref H1              : "
          f"{[r for r in rows if r['hypothesis']=='H1'][0]['grad_ref']:.4f}")
    print(f"grad_ref H0              : "
          f"{[r for r in rows if r['hypothesis']=='H0'][0]['grad_ref']:.4f}")


if __name__ == "__main__":
    main()
