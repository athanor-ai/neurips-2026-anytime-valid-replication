"""Focused rebuttal experiments for anytime-valid quantization slack.

These are intentionally smaller than the full reproduction sweep.  They
target reviewer requests that can be answered with fresh, low-compute
evidence:

1. Direct fixed-point HR rows with an explicit Q_{b,s} statistic quantizer.
2. Safe-slack utility cost under H1: power and stopping-time delay.
3. Exact-equivalent real-arithmetic deployments that disagree after finite
   fixed-point quantization, with non-dyadic sigma.
4. REMAP-CAP int8 sigma-sensitivity as an engineering risk screen.

The script writes CSV files plus a JSON summary under
experiments/rebuttal/results/.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Iterable

import torch


def _fixed_floor_quantize(
    values: torch.Tensor,
    *,
    total_bits: int,
    fractional_bits: int,
) -> tuple[torch.Tensor, int]:
    """Floor quantize to a signed fixed-point grid and count saturations."""
    scale = float(1 << fractional_bits)
    raw = torch.floor(values * scale)
    lo = -(1 << (total_bits - 1))
    hi = (1 << (total_bits - 1)) - 1
    saturated = (raw < lo) | (raw > hi)
    clipped = torch.clamp(raw, lo, hi)
    return clipped / scale, int(saturated.sum().item())


def _first_stop(mask: torch.Tensor, horizon: int) -> tuple[int, list[int]]:
    stopped = mask.any(dim=1)
    first = mask.to(torch.int16).argmax(dim=1).to(torch.int64) + 1
    first = torch.where(stopped, first, torch.full_like(first, horizon + 1))
    stop_count = int(stopped.sum().item())
    stop_times = first[stopped].cpu().tolist()
    return stop_count, stop_times


def _median(values: list[int]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return float(ordered[mid])
    return 0.5 * float(ordered[mid - 1] + ordered[mid])


def _summarize_stop_times(
    *,
    label: str,
    n_walks: int,
    stop_count: int,
    stop_times: list[int],
    horizon: int,
) -> dict[str, float | int | str | None]:
    return {
        "rule": label,
        "n_walks": n_walks,
        "stop_count": stop_count,
        "stop_rate": stop_count / n_walks,
        "median_stop_if_stopped": _median(stop_times),
        "mean_stop_if_stopped": (
            sum(stop_times) / len(stop_times) if stop_times else None
        ),
        "not_stopped_rate": 1.0 - (stop_count / n_walks),
        "horizon": horizon,
    }


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"no rows for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _hr_boundary(
    horizon: int,
    *,
    sigma: float,
    alpha: float,
    dtype: torch.dtype,
) -> torch.Tensor:
    t = torch.arange(1, horizon + 1, dtype=dtype)
    return sigma * torch.sqrt(2.0 * t * torch.log(t / alpha))


def run_fixed_point_hr(
    *,
    n_walks: int,
    horizon: int,
    sigma: float,
    alpha: float,
    drift: float,
    total_bits: int,
    fractional_bits: Iterable[int],
    seed: int,
    chunk_size: int,
) -> list[dict]:
    """Run direct one-sided HR fixed-point rows under H0 and H1."""
    b_horizon = max(1, math.ceil(math.log2(horizon)))
    eta_hr = math.sqrt(b_horizon * math.log(2.0))
    boundary = _hr_boundary(horizon, sigma=sigma, alpha=alpha, dtype=torch.float32)

    rows: list[dict] = []
    for hypothesis, mu in (("H0", 0.0), ("H1", drift)):
        generator = torch.Generator().manual_seed(seed + (0 if hypothesis == "H0" else 100_000))
        accumulators: dict[str, tuple[int, list[int]]] = {}
        overflow_counts = {s: 0 for s in fractional_bits}
        processed = 0

        while processed < n_walks:
            this_chunk = min(chunk_size, n_walks - processed)
            increments = sigma * torch.randn(
                (this_chunk, horizon), generator=generator, dtype=torch.float32
            )
            if mu:
                increments = increments + mu
            partial_sum = increments.cumsum(dim=1)

            real_count, real_times = _first_stop(partial_sum >= boundary, horizon)
            count, times = accumulators.get("real", (0, []))
            accumulators["real"] = (count + real_count, times + real_times)

            for s in fractional_bits:
                q_sum, overflow = _fixed_floor_quantize(
                    partial_sum, total_bits=total_bits, fractional_bits=s
                )
                overflow_counts[s] += overflow
                step = 2.0 ** (-s)
                # This is a deliberately liberal finite-grid stress rule:
                # both statistic and boundary are floored to the grid.
                q_boundary = torch.floor(boundary / step) * step
                naive_count, naive_times = _first_stop(q_sum >= q_boundary, horizon)
                safe_slack = eta_hr * step * sigma
                corrected_count, corrected_times = _first_stop(
                    q_sum >= boundary + safe_slack, horizon
                )
                for label, stop_count, stop_times in (
                    (f"fixed_s{s}_naive_floor_boundary", naive_count, naive_times),
                    (f"fixed_s{s}_safe_slack", corrected_count, corrected_times),
                ):
                    count, times = accumulators.get(label, (0, []))
                    accumulators[label] = (count + stop_count, times + stop_times)
            processed += this_chunk

        real_summary = _summarize_stop_times(
            label="real_reference",
            n_walks=n_walks,
            stop_count=accumulators["real"][0],
            stop_times=accumulators["real"][1],
            horizon=horizon,
        )
        real_rate = float(real_summary["stop_rate"])
        real_median = real_summary["median_stop_if_stopped"]
        rows.append(
            {
                "experiment": "fixed_point_hr",
                "hypothesis": hypothesis,
                "fractional_bits": "",
                "grid_step": "",
                "total_bits": total_bits,
                "safe_slack": 0.0,
                "overflow_count": 0,
                "delta_vs_real_stop_rate": 0.0,
                "median_delay_vs_real": 0.0,
                **real_summary,
            }
        )

        for s in fractional_bits:
            step = 2.0 ** (-s)
            safe_slack = eta_hr * step * sigma
            for suffix in ("naive_floor_boundary", "safe_slack"):
                label = f"fixed_s{s}_{suffix}"
                summary = _summarize_stop_times(
                    label=label,
                    n_walks=n_walks,
                    stop_count=accumulators[label][0],
                    stop_times=accumulators[label][1],
                    horizon=horizon,
                )
                median = summary["median_stop_if_stopped"]
                delay = (
                    None
                    if median is None or real_median is None
                    else float(median) - float(real_median)
                )
                rows.append(
                    {
                        "experiment": "fixed_point_hr",
                        "hypothesis": hypothesis,
                        "fractional_bits": s,
                        "grid_step": step,
                        "total_bits": total_bits,
                        "safe_slack": safe_slack if suffix == "safe_slack" else 0.0,
                        "overflow_count": overflow_counts[s],
                        "delta_vs_real_stop_rate": float(summary["stop_rate"]) - real_rate,
                        "median_delay_vs_real": delay,
                        **summary,
                    }
                )

    return rows


def run_equivalence_breaking(
    *,
    n_walks: int,
    horizon: int,
    sigmas: Iterable[float],
    alpha: float,
    total_bits: int,
    fractional_bits: Iterable[int],
    seed: int,
    chunk_size: int,
) -> list[dict]:
    """Compare two real-equivalent HR deployments after quantization.

    The two real arithmetic predicates are identical pathwise:

      S_t >= c_t

    and

      lambda_t S_t - (lambda_t^2 sigma^2 t)/2 >= c_t^2/(2 sigma^2 t),

    with lambda_t = c_t/(sigma^2 t).  After separately quantizing the two
    computed statistics, the decisions can disagree.
    """
    rows: list[dict] = []
    for sigma in sigmas:
        boundary = _hr_boundary(horizon, sigma=sigma, alpha=alpha, dtype=torch.float32)
        t = torch.arange(1, horizon + 1, dtype=torch.float32)
        lam = boundary / (sigma * sigma * t)
        log_threshold = boundary.square() / (2.0 * sigma * sigma * t)
        generator = torch.Generator().manual_seed(seed + int(round(10_000 * sigma)))
        totals = {
            s: {
                "finite_disagree_paths": 0,
                "finite_additive_stop": 0,
                "finite_log_stop": 0,
                "real_disagree_paths": 0,
                "real_stop": 0,
                "additive_overflow": 0,
                "log_overflow": 0,
            }
            for s in fractional_bits
        }
        processed = 0

        while processed < n_walks:
            this_chunk = min(chunk_size, n_walks - processed)
            increments = sigma * torch.randn(
                (this_chunk, horizon), generator=generator, dtype=torch.float32
            )
            partial_sum = increments.cumsum(dim=1)
            log_stat = lam * partial_sum - 0.5 * lam.square() * sigma * sigma * t
            real_additive = partial_sum >= boundary
            real_log = log_stat >= log_threshold
            real_additive_stop = real_additive.any(dim=1)
            real_log_stop = real_log.any(dim=1)
            real_disagree = real_additive_stop != real_log_stop

            for s in fractional_bits:
                q_sum, sum_overflow = _fixed_floor_quantize(
                    partial_sum, total_bits=total_bits, fractional_bits=s
                )
                q_log, log_overflow = _fixed_floor_quantize(
                    log_stat, total_bits=total_bits, fractional_bits=s
                )
                finite_additive = (q_sum >= boundary).any(dim=1)
                finite_log = (q_log >= log_threshold).any(dim=1)
                rec = totals[s]
                rec["real_disagree_paths"] += int(real_disagree.sum().item())
                rec["real_stop"] += int(real_additive_stop.sum().item())
                rec["finite_disagree_paths"] += int((finite_additive != finite_log).sum().item())
                rec["finite_additive_stop"] += int(finite_additive.sum().item())
                rec["finite_log_stop"] += int(finite_log.sum().item())
                rec["additive_overflow"] += sum_overflow
                rec["log_overflow"] += log_overflow
            processed += this_chunk

        for s, rec in totals.items():
            rows.append(
                {
                    "experiment": "exact_equivalence_breaking",
                    "sigma": sigma,
                    "fractional_bits": s,
                    "grid_step": 2.0 ** (-s),
                    "n_walks": n_walks,
                    "horizon": horizon,
                    "real_disagreement_rate": rec["real_disagree_paths"] / n_walks,
                    "finite_disagreement_rate": rec["finite_disagree_paths"] / n_walks,
                    "real_stop_rate": rec["real_stop"] / n_walks,
                    "finite_additive_stop_rate": rec["finite_additive_stop"] / n_walks,
                    "finite_log_stop_rate": rec["finite_log_stop"] / n_walks,
                    "additive_overflow_count": rec["additive_overflow"],
                    "log_overflow_count": rec["log_overflow"],
                    "total_bits": total_bits,
                    "alpha": alpha,
                }
            )
    return rows


def run_remap_sigma_sensitivity(
    *,
    fractional_bits: int,
    sigmas: Iterable[float],
    b_proxy: int,
) -> list[dict]:
    """Tabulate REMAP-CAP int8 slack against posterior decision margins."""
    eta_betting = 1.0 / math.sqrt(b_proxy * math.log(2.0) + 1.0)
    eta_acs = math.sqrt(math.log(2.0))
    hydrocortisone_margin = 0.9993 - 0.99
    tocilizumab_margin = 0.9999 - 0.99
    rows: list[dict] = []
    for sigma in sigmas:
        step = 2.0 ** (-fractional_bits)
        slack_betting = eta_betting * step * sigma
        slack_acs = eta_acs * step * sigma
        rows.append(
            {
                "experiment": "remap_cap_sigma_sensitivity",
                "sigma": sigma,
                "fractional_bits": fractional_bits,
                "b_proxy": b_proxy,
                "single_arm_slack_betting": slack_betting,
                "two_arm_shift_betting": 2.0 * slack_betting,
                "single_arm_slack_acs": slack_acs,
                "two_arm_shift_acs": 2.0 * slack_acs,
                "hydrocortisone_margin_above_0_99": hydrocortisone_margin,
                "tocilizumab_margin_above_0_99": tocilizumab_margin,
                "hydrocortisone_betting_screen": (
                    "safe" if hydrocortisone_margin > 2.0 * slack_betting else "at_risk"
                ),
                "tocilizumab_betting_screen": (
                    "safe" if tocilizumab_margin > 2.0 * slack_betting else "at_risk"
                ),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-walks", type=int, default=100_000)
    parser.add_argument("--horizon", type=int, default=1024)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--sigma", type=float, default=1.0)
    parser.add_argument("--drift", type=float, default=0.10)
    parser.add_argument("--total-bits", type=int, default=24)
    parser.add_argument("--fractional-bits", type=int, nargs="+", default=[4, 8, 12])
    parser.add_argument("--chunk-size", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "results",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    fixed_rows = run_fixed_point_hr(
        n_walks=args.n_walks,
        horizon=args.horizon,
        sigma=args.sigma,
        alpha=args.alpha,
        drift=args.drift,
        total_bits=args.total_bits,
        fractional_bits=args.fractional_bits,
        seed=args.seed,
        chunk_size=args.chunk_size,
    )
    equivalence_rows = run_equivalence_breaking(
        n_walks=args.n_walks,
        horizon=args.horizon,
        sigmas=[1.0, math.sqrt(1.3)],
        alpha=args.alpha,
        total_bits=args.total_bits,
        fractional_bits=args.fractional_bits,
        seed=args.seed + 7,
        chunk_size=args.chunk_size,
    )
    remap_rows = run_remap_sigma_sensitivity(
        fractional_bits=4,
        sigmas=[0.25, 0.5, 1.0, 1.5],
        b_proxy=4,
    )

    fixed_csv = args.out_dir / "fixed_point_hr_power.csv"
    equivalence_csv = args.out_dir / "exact_equivalence_breaking.csv"
    remap_csv = args.out_dir / "remap_cap_sigma_sensitivity.csv"
    _write_csv(fixed_csv, fixed_rows)
    _write_csv(equivalence_csv, equivalence_rows)
    _write_csv(remap_csv, remap_rows)

    summary = {
        "command_parameters": {
            "n_walks": args.n_walks,
            "horizon": args.horizon,
            "alpha": args.alpha,
            "sigma": args.sigma,
            "drift": args.drift,
            "total_bits": args.total_bits,
            "fractional_bits": args.fractional_bits,
            "seed": args.seed,
        },
        "outputs": {
            "fixed_point_hr_power_csv": str(fixed_csv),
            "exact_equivalence_breaking_csv": str(equivalence_csv),
            "remap_cap_sigma_sensitivity_csv": str(remap_csv),
        },
        "selected_results": {
            "fixed_point_hr_h0": [
                row for row in fixed_rows if row["hypothesis"] == "H0"
            ],
            "fixed_point_hr_h1": [
                row for row in fixed_rows if row["hypothesis"] == "H1"
            ],
            "exact_equivalence_breaking": equivalence_rows,
            "remap_cap_sigma_sensitivity": remap_rows,
        },
    }
    summary_path = args.out_dir / "reviewer_response_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    print(f"wrote {fixed_csv}")
    print(f"wrote {equivalence_csv}")
    print(f"wrote {remap_csv}")
    print(f"wrote {summary_path}")
    print()
    print("Selected fixed-point H1 rows:")
    for row in fixed_rows:
        if row["hypothesis"] == "H1":
            print(
                f"  {row['rule']}: stop_rate={float(row['stop_rate']):.5f}, "
                f"median={row['median_stop_if_stopped']}, "
                f"delta={float(row['delta_vs_real_stop_rate']):+.5f}, "
                f"delay={row['median_delay_vs_real']}"
            )
    print()
    print("Selected equivalence rows:")
    for row in equivalence_rows:
        print(
            f"  sigma={float(row['sigma']):.6f}, s={row['fractional_bits']}: "
            f"real_disagree={float(row['real_disagreement_rate']):.6f}, "
            f"finite_disagree={float(row['finite_disagreement_rate']):.6f}"
        )


if __name__ == "__main__":
    main()
