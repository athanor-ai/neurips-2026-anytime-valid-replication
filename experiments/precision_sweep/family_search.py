"""Parameterized CS family search for NeurIPS 2026 theorem hunt.

Goal: empirically test whether any anytime-valid CS family can achieve
deployment-slack rate `eta(b) < eta_betting(b) = 1/sqrt(b*log2 + 1)`
asymptotically under sub-Gaussian walks.

Two families are parameterized:

  A. Log-wealth families with time-varying wager lambda(t; theta):
        W_{t+1} = W_t * (1 + lam_t * X_t),  stop if W_t >= 1/alpha.
     Schedules tried:
        - constant       lam_t = c           (reproduces vanilla betting)
        - poly-decay     lam_t = c * (t+1)^{-p}
        - log-decay      lam_t = c / log(t + e)
        - poly-growth    lam_t = c * (t+1)^{+p}   (small p)
     Admissibility: log-wealth is a non-negative martingale for any
     predictable lam_t with |lam_t * X| < 1 (Ville). We simulate at fp32
     and check the empirical Type-I error is <= alpha + 2*sqrt(alpha/N).

  B. Boundary families c(t) = sigma * sqrt(2*t*log(g(t;theta)/alpha))
     with g(t; theta) chosen to be mildly sub-linear / super-linear in t.
     Admissibility is NOT automatic; we verify empirically.

For each admissible family, we measure eta(b) empirically by
quantizing the walks to `s = b/2` fractional bits, comparing the
realized rejection rate to the fp32 reference on the SAME underlying
Gaussian seeds, and extracting

    eta_hat(b) := |alpha_quantized - alpha_fp32| / (2^{-s} * sigma).

We compare eta_hat(b) to eta_betting(b) = 1/sqrt(b*log2 + 1) at
b in {8, 12, 16, 20, 24}.

NOTE: eta_hat(b) measured here is an *upper bound estimator* on the
true asymptotic rate: it conflates coverage drift and horizon dependence.
The purpose is to *screen* candidates -- a family that consistently
shows eta_hat(b) BELOW eta_betting(b) across multiple b is a strong
signal worth chasing analytically. If no family beats betting under this
measurement, that is evidence (not proof) of betting's rate-optimality.

Runs on CPU in ~30 minutes at N=10_000, T=1024.
"""
from __future__ import annotations

import csv
import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import torch

# Import shared CSConfig + fp32 reference
from cs_families import CSConfig, realized_alpha


# ============================================================
# Parameterized families (A): log-wealth with time-varying wager
# ============================================================
def make_schedule(kind: str, c: float, p: float = 0.0) -> Callable[[int, int], float]:
    """Return lam_t schedule for log-wealth update.
    Clamped to keep |lam * X| < 1 on 6-sigma walks: lam < 1/(6*sigma).
    """
    if kind == "constant":
        return lambda t, T: c
    if kind == "poly_decay":
        return lambda t, T: c / ((t + 1) ** p)
    if kind == "poly_growth":
        # Must stay below 1/6 at horizon to keep log1p valid
        return lambda t, T: min(c * ((t + 1) ** p), 0.15)
    if kind == "log_decay":
        return lambda t, T: c / math.log(t + math.e)
    if kind == "sqrt_decay":
        return lambda t, T: c / math.sqrt(t + 1)
    if kind == "sqrt_log_decay":
        # Theoretical ONS-like optimal schedule: lam_t ~ 1/sqrt(t log t)
        return lambda t, T: c / math.sqrt((t + 1) * math.log(t + math.e))
    raise ValueError(f"unknown schedule {kind}")


def logwealth_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
    schedule: Callable[[int, int], float],
) -> torch.Tensor:
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype
    log_wealth = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)
    log_threshold = torch.tensor(-math.log(cfg.alpha), dtype=dtype, device=device)

    for t in range(T):
        lam_t = schedule(t, T)
        lam_tensor = torch.tensor(lam_t, dtype=dtype, device=device)
        # log1p(lam * X); clamp argument > -1 to avoid NaN on tail events
        arg = lam_tensor * walks[:, t]
        arg = torch.clamp(arg, min=-0.99)
        increment = torch.log1p(arg)
        log_wealth = log_wealth + increment
        new_stops = log_wealth > log_threshold
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


# ============================================================
# Parameterized families (B): boundary families
# ============================================================
def make_g(kind: str, p: float = 1.0) -> Callable[[int], float]:
    """Returns g(t) for boundary family c(t) = sigma sqrt(2t log(g(t)/alpha)).
    Admissibility requires integral condition; we test empirically.
    """
    if kind == "linear":
        # HR baseline: g(t) = t
        return lambda t: float(t + 1)
    if kind == "polylog":
        # g(t) = (log(t+e))^p -- aggressive super-slow boundary
        return lambda t: math.log(t + math.e) ** p
    if kind == "poly":
        # g(t) = (t+1)^p, p in (0, 1] -- sub-linear
        return lambda t: (t + 1) ** p
    if kind == "sqrt":
        return lambda t: math.sqrt(t + 1)
    if kind == "const":
        # g(t) = 1 -- likely inadmissible; just gives fixed-horizon bound
        return lambda t: 1.0
    raise ValueError(f"unknown g-kind {kind}")


def boundary_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
    g_fn: Callable[[int], float],
) -> torch.Tensor:
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype
    partial_sum = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)

    for t in range(T):
        partial_sum = partial_sum + walks[:, t]
        gt = g_fn(t)
        # ensure positive argument to log
        arg = max(gt, 1e-9) / cfg.alpha
        log_ratio = math.log(arg)
        if log_ratio <= 0:
            # Boundary would be zero or imaginary -- fallback to Inf
            decisions[:, t] = stopped
            continue
        boundary_val = cfg.sigma * math.sqrt(2.0 * (t + 1) * log_ratio)
        boundary = torch.tensor(boundary_val, dtype=dtype, device=device)
        new_stops = torch.abs(partial_sum) >= boundary
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


# ============================================================
# Quantization & eta(b) estimation
# ============================================================
def quantize(walks: torch.Tensor, s: int) -> torch.Tensor:
    """Round to nearest 2^(-s) in fp32 (models fixed-point with s fractional bits)."""
    scale = 2 ** s
    return torch.round(walks * scale) / scale


def generate_walks(n: int, T: int, sigma: float, seed: int = 0) -> torch.Tensor:
    g = torch.Generator().manual_seed(seed)
    return sigma * torch.randn((n, T), generator=g, dtype=torch.float32)


def eta_betting(b: int) -> float:
    return 1.0 / math.sqrt(b * math.log(2) + 1)


# ============================================================
# Main search
# ============================================================
@dataclass
class FamilyResult:
    name: str
    kind: str  # "logwealth" or "boundary"
    params: Dict
    alpha_fp32: float
    admissible: bool
    eta_empirical: Dict[int, float] = field(default_factory=dict)
    eta_betting_ref: Dict[int, float] = field(default_factory=dict)
    beats_betting: Dict[int, bool] = field(default_factory=dict)
    any_beats: bool = False
    # Secondary: raw delta sweep over small s (where signal is detectable)
    delta_by_s: Dict[int, float] = field(default_factory=dict)
    eta_by_s: Dict[int, float] = field(default_factory=dict)
    notes: str = ""


def run_family(
    name: str,
    kind: str,
    decision_fn: Callable[[torch.Tensor, CSConfig], torch.Tensor],
    params: Dict,
    walks_fp32: torch.Tensor,
    cfg: CSConfig,
    bit_widths: List[int],
    admissibility_margin: float = 3.0,
) -> FamilyResult:
    """Run one family: admissibility + eta(b) sweep."""
    n = walks_fp32.shape[0]
    t0 = time.time()

    # Step 1: admissibility (fp32) Type-I check
    decisions_ref = decision_fn(walks_fp32, cfg)
    alpha_fp32 = realized_alpha(decisions_ref)
    # Clopper-Pearson-ish 1-sided upper bound:
    # If alpha_fp32 > alpha + margin * sqrt(alpha*(1-alpha)/n) -> inadmissible
    se = math.sqrt(cfg.alpha * (1 - cfg.alpha) / n)
    admissible = alpha_fp32 <= cfg.alpha + admissibility_margin * se

    result = FamilyResult(
        name=name,
        kind=kind,
        params=params,
        alpha_fp32=alpha_fp32,
        admissible=admissible,
    )

    if not admissible:
        result.notes = (
            f"inadmissible: alpha_fp32={alpha_fp32:.4f} > alpha+3SE={cfg.alpha+3*se:.4f}"
        )
        print(f"  [{name}] INADMISSIBLE alpha_fp32={alpha_fp32:.4f} ({time.time()-t0:.1f}s)")
        return result

    # Step 2: eta(b) sweep
    # At s = b/2 the quantization step 2^{-s} is often below the MC
    # noise floor 1/sqrt(N) for the realized alpha estimator; deltas
    # then measure as 0 and eta_hat collapses. We only claim "beats
    # betting" when the signal exceeds 2 MC standard errors.
    se_alpha = math.sqrt(alpha_fp32 * (1 - alpha_fp32) / n) if alpha_fp32 > 0 else 1.0 / n
    mc_noise_floor = 2 * se_alpha  # 2-sigma
    result.notes = f"mc_noise_floor(delta)={mc_noise_floor:.5f}"
    for b in bit_widths:
        s = b // 2
        walks_q = quantize(walks_fp32, s)
        decisions_q = decision_fn(walks_q, cfg)
        alpha_q = realized_alpha(decisions_q)
        delta = abs(alpha_q - alpha_fp32)
        eta_hat = delta / ((2 ** (-s)) * cfg.sigma)
        result.eta_empirical[b] = eta_hat
        result.eta_betting_ref[b] = eta_betting(b)
        # Signal must exceed MC noise AND eta_hat must beat betting
        signal_detected = delta > mc_noise_floor
        result.beats_betting[b] = signal_detected and eta_hat < eta_betting(b)
        if result.beats_betting[b]:
            result.any_beats = True

    # Secondary: small-s sweep with strong signal, to estimate the
    # constant C in delta(s) ~ C * 2^{-s} where C should equal
    # sigma * eta_F(b) with b = ceil(log2 T). This is a much more
    # sensitive estimator than the single s=b/2 probe.
    b_T = cfg.num_bits
    for s_probe in [3, 4, 5, 6, 7, 8]:
        walks_q = quantize(walks_fp32, s_probe)
        decisions_q = decision_fn(walks_q, cfg)
        alpha_q = realized_alpha(decisions_q)
        delta = abs(alpha_q - alpha_fp32)
        result.delta_by_s[s_probe] = delta
        result.eta_by_s[s_probe] = delta / ((2 ** (-s_probe)) * cfg.sigma)

    dt = time.time() - t0
    beats_summary = ",".join(
        f"b={b}:{'Y' if result.beats_betting[b] else 'N'}" for b in bit_widths
    )
    print(
        f"  [{name}] alpha={alpha_fp32:.4f} admissible=Y  "
        f"eta_hat={ {b: f'{result.eta_empirical[b]:.4f}' for b in bit_widths} }  "
        f"beats={beats_summary} ({dt:.1f}s)"
    )
    return result


def build_families() -> List[Tuple[str, str, Callable, Dict]]:
    """Build the catalog of parameterized families to try."""
    catalog = []

    # --- Log-wealth (family A) ---
    # Constant baseline (matches cs_families betting)
    for c in [0.1, 0.25, 0.5]:
        catalog.append((
            f"logwealth_const_c{c}",
            "logwealth",
            lambda w, cfg, c=c: logwealth_decisions(w, cfg, make_schedule("constant", c)),
            {"schedule": "constant", "c": c},
        ))

    # Polynomial decay
    for c, p in [(0.5, 0.25), (0.5, 0.5), (0.3, 0.5), (0.5, 0.75)]:
        catalog.append((
            f"logwealth_polydecay_c{c}_p{p}",
            "logwealth",
            lambda w, cfg, c=c, p=p: logwealth_decisions(
                w, cfg, make_schedule("poly_decay", c, p)
            ),
            {"schedule": "poly_decay", "c": c, "p": p},
        ))

    # Polynomial growth (tests if growing wager *reduces* precision slack)
    for c, p in [(0.05, 0.1), (0.01, 0.2)]:
        catalog.append((
            f"logwealth_polygrow_c{c}_p{p}",
            "logwealth",
            lambda w, cfg, c=c, p=p: logwealth_decisions(
                w, cfg, make_schedule("poly_growth", c, p)
            ),
            {"schedule": "poly_growth", "c": c, "p": p},
        ))

    # Log decay
    for c in [0.3, 0.5]:
        catalog.append((
            f"logwealth_logdecay_c{c}",
            "logwealth",
            lambda w, cfg, c=c: logwealth_decisions(
                w, cfg, make_schedule("log_decay", c)
            ),
            {"schedule": "log_decay", "c": c},
        ))

    # sqrt decay (theoretically optimal for mixture-martingale)
    for c in [0.5, 1.0, 2.0]:
        catalog.append((
            f"logwealth_sqrtdecay_c{c}",
            "logwealth",
            lambda w, cfg, c=c: logwealth_decisions(
                w, cfg, make_schedule("sqrt_decay", c)
            ),
            {"schedule": "sqrt_decay", "c": c},
        ))

    # sqrt * log decay (ONS-like)
    for c in [1.0, 2.0]:
        catalog.append((
            f"logwealth_sqrtlogdecay_c{c}",
            "logwealth",
            lambda w, cfg, c=c: logwealth_decisions(
                w, cfg, make_schedule("sqrt_log_decay", c)
            ),
            {"schedule": "sqrt_log_decay", "c": c},
        ))

    # --- Boundary (family B) ---
    # HR baseline (g(t) = t+1, matches howard_ramdas)
    catalog.append((
        "boundary_linear",
        "boundary",
        lambda w, cfg: boundary_decisions(w, cfg, make_g("linear")),
        {"g_kind": "linear"},
    ))
    # polylog g(t) = log(t)^p -- narrower boundary, may be inadmissible
    for p in [1.0, 2.0, 4.0]:
        catalog.append((
            f"boundary_polylog_p{p}",
            "boundary",
            lambda w, cfg, p=p: boundary_decisions(w, cfg, make_g("polylog", p)),
            {"g_kind": "polylog", "p": p},
        ))
    # poly sub-linear g(t) = t^p
    for p in [0.5, 0.75, 1.5, 2.0]:
        catalog.append((
            f"boundary_poly_p{p}",
            "boundary",
            lambda w, cfg, p=p: boundary_decisions(w, cfg, make_g("poly", p)),
            {"g_kind": "poly", "p": p},
        ))
    # sqrt
    catalog.append((
        "boundary_sqrt",
        "boundary",
        lambda w, cfg: boundary_decisions(w, cfg, make_g("sqrt")),
        {"g_kind": "sqrt"},
    ))

    return catalog


def main(
    n_walks: int = 10_000,
    horizon: int = 1024,
    sigma: float = 1.0,
    alpha: float = 0.05,
    bit_widths: List[int] = None,
    seed: int = 0,
    out_json: Path = None,
    out_csv: Path = None,
):
    if bit_widths is None:
        bit_widths = [8, 12, 16, 20, 24]

    cfg = CSConfig(sigma=sigma, horizon=horizon, alpha=alpha)
    print(f"Generating {n_walks} walks at T={horizon} sigma={sigma} (seed={seed})...")
    walks_fp32 = generate_walks(n_walks, horizon, sigma, seed=seed)

    catalog = build_families()
    print(f"Running {len(catalog)} parameterized families...")

    results: List[FamilyResult] = []
    for name, kind, fn, params in catalog:
        res = run_family(name, kind, fn, params, walks_fp32, cfg, bit_widths)
        results.append(res)

    # Report summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"eta_betting(b):  " + "  ".join(
        f"b={b}:{eta_betting(b):.4f}" for b in bit_widths
    ))
    print("-" * 80)

    beats = [r for r in results if r.admissible and r.any_beats]
    print(f"Admissible families: {sum(1 for r in results if r.admissible)}/{len(results)}")
    print(f"Beats betting at >=1 b: {len(beats)}")

    for r in sorted(beats, key=lambda x: min(x.eta_empirical.values())):
        print(f"\n  {r.name}")
        print(f"    alpha_fp32 = {r.alpha_fp32:.4f}")
        for b in bit_widths:
            marker = "<--" if r.beats_betting[b] else ""
            print(
                f"    b={b}: eta_hat={r.eta_empirical[b]:.4f}  "
                f"eta_betting={r.eta_betting_ref[b]:.4f}  {marker}"
            )

    # High-signal small-s sweep: report for ALL admissible families
    # the eta_by_s sweep at s in {3..8}, which is where signal exceeds
    # MC noise. This is the more informative estimator.
    b_T = cfg.num_bits
    print("\n" + "-" * 80)
    print(
        f"Small-s sweep (T={horizon}, b=ceil(log2 T)={b_T}): "
        f"eta_betting(b={b_T})={eta_betting(b_T):.4f}"
    )
    print("Showing eta_hat(s) = |alpha_q - alpha_fp32| / 2^{-s} at high-signal s")
    print("-" * 80)
    probe_ss = [3, 4, 5, 6, 7, 8]
    header = f"{'family':32s}  alpha  " + "  ".join(f"s={s}" for s in probe_ss)
    print(header)
    for r in results:
        if not r.admissible:
            continue
        row = f"{r.name:32s}  {r.alpha_fp32:.3f}  " + "  ".join(
            f"{r.eta_by_s.get(s, float('nan')):.3f}" for s in probe_ss
        )
        # mark lowest across all admissible
        print(row)

    # Save
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        with out_json.open("w") as f:
            json.dump(
                [
                    {
                        "name": r.name,
                        "kind": r.kind,
                        "params": r.params,
                        "alpha_fp32": r.alpha_fp32,
                        "admissible": r.admissible,
                        "eta_empirical": {str(k): v for k, v in r.eta_empirical.items()},
                        "eta_betting_ref": {str(k): v for k, v in r.eta_betting_ref.items()},
                        "beats_betting": {str(k): v for k, v in r.beats_betting.items()},
                        "any_beats": r.any_beats,
                        "delta_by_s": {str(k): v for k, v in r.delta_by_s.items()},
                        "eta_by_s": {str(k): v for k, v in r.eta_by_s.items()},
                        "notes": r.notes,
                    }
                    for r in results
                ],
                f,
                indent=2,
            )
    if out_csv:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w") as f:
            w = csv.writer(f)
            header = ["name", "kind", "admissible", "alpha_fp32"]
            for b in bit_widths:
                header += [f"eta_hat_b{b}", f"eta_betting_b{b}", f"beats_b{b}"]
            w.writerow(header)
            for r in results:
                row = [r.name, r.kind, r.admissible, f"{r.alpha_fp32:.5f}"]
                for b in bit_widths:
                    row += [
                        f"{r.eta_empirical.get(b, float('nan')):.5f}"
                        if r.admissible else "nan",
                        f"{r.eta_betting_ref.get(b, eta_betting(b)):.5f}",
                        r.beats_betting.get(b, False),
                    ]
                w.writerow(row)

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--n-walks", type=int, default=10_000)
    parser.add_argument("--horizon", type=int, default=1024)
    parser.add_argument("--sigma", type=float, default=1.0)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path(__file__).parent / "results" / "family_search.json",
    )
    parser.add_argument(
        "--out-csv",
        type=Path,
        default=Path(__file__).parent / "results" / "family_search.csv",
    )
    args = parser.parse_args()

    main(
        n_walks=args.n_walks,
        horizon=args.horizon,
        sigma=args.sigma,
        alpha=args.alpha,
        seed=args.seed,
        out_json=args.out_json,
        out_csv=args.out_csv,
    )
