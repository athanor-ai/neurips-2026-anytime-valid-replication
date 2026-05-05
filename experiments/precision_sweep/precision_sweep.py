"""NeurIPS 2026 empirical validation: CPU precision sweep.

For each of the 4 admissible CS families, runs Monte Carlo with
N sub-Gaussian walks at horizon T, at each of 4 floating-point
precisions under software emulation on CPU:

  fp32    (s = 23 fractional bits)
  bfloat16 (s =  7 fractional bits)
  fp16    (s = 10 fractional bits)
  int8    (quantize + dequantize with scale-factor; s = 4)

Outputs CSV with per-cell results + comparison to Theorem slack.

Additionally `--s-sweep` varies fractional bits from 2..20 at fixed
fp32 format, measuring the HR-vs-betting gap to directly show the
2^{-s} scaling that Theorem 2 predicts.

Reviewer-friendly: prints one line per cell as it completes so
progress is visible. Runs in ~5-15 min at N=250k on a 4-core CPU.
"""
from __future__ import annotations

import csv
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import torch

from cs_families import (
    CSConfig,
    FAMILIES,
    realized_alpha,
)


@dataclass(frozen=True)
class PrecisionSpec:
    name: str
    dtype: torch.dtype
    fractional_bits: int


PRECISIONS = [
    PrecisionSpec("fp32", torch.float32, 23),
    PrecisionSpec("bf16", torch.bfloat16, 7),
    PrecisionSpec("fp16", torch.float16, 10),
    PrecisionSpec("int8_s4", torch.float32, 4),
]


def eta_for_family(name: str, b: int) -> float:
    log2 = math.log(2)
    if name == "howard_ramdas":
        return math.sqrt(b * log2)
    if name == "betting":
        return 1.0 / math.sqrt(b * log2 + 1)
    if name == "vector":
        return math.sqrt(2 * b * log2)
    if name == "asymptotic":
        return math.sqrt(log2)
    raise ValueError(f"unknown family {name}")


def _progress(msg: str) -> None:
    print(msg, flush=True)


def generate_walks(
    n_walks: int,
    horizon: int,
    sigma: float,
    prec: PrecisionSpec,
    device: str,
    seed: int = 0,
) -> torch.Tensor:
    g = torch.Generator(device=device).manual_seed(seed)
    walks = sigma * torch.randn(
        (n_walks, horizon), generator=g, device=device, dtype=torch.float32
    )
    if prec.name.startswith("int8"):
        scale = 2 ** prec.fractional_bits
        walks = torch.round(walks * scale) / scale
        return walks.to(torch.float32)
    return walks.to(prec.dtype)


def _quantize_to_s(walks_fp32: torch.Tensor, s: int) -> torch.Tensor:
    scale = 2 ** s
    return torch.round(walks_fp32 * scale) / scale


def run_sweep(
    n_walks: int = 250_000,
    horizon: int = 1024,
    sigma: float = 1.0,
    alpha: float = 0.05,
    device: str | None = None,
    out_csv: Path | None = None,
) -> list[dict]:
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    cfg = CSConfig(sigma=sigma, horizon=horizon, alpha=alpha)
    b = cfg.num_bits

    _progress(f"[sweep] generating fp32 reference walks (N={n_walks}, T={horizon})...")
    t0 = time.time()
    reference_walks = generate_walks(
        n_walks, horizon, sigma, PRECISIONS[0], device
    )
    reference_realized = {}
    for family_name, family_fn in FAMILIES.items():
        decisions = family_fn(reference_walks, cfg)
        reference_realized[family_name] = realized_alpha(decisions)
    _progress(f"[sweep] reference done in {time.time()-t0:.1f}s")

    cells = [
        (family_name, prec)
        for family_name in FAMILIES
        for prec in PRECISIONS
    ]
    total = len(cells)

    rows: list[dict] = []
    for idx, (family_name, prec) in enumerate(cells, 1):
        t_cell = time.time()
        eta = eta_for_family(family_name, b)
        r_ref = reference_realized[family_name]
        walks = generate_walks(n_walks, horizon, sigma, prec, device)
        family_fn = FAMILIES[family_name]
        if prec.name.startswith("int8"):
            decisions = family_fn(walks, cfg)
        else:
            decisions = family_fn(walks.to(prec.dtype), cfg)
        r_alpha = realized_alpha(decisions)
        delta = abs(r_alpha - r_ref)
        slack = eta * (2 ** (-prec.fractional_bits)) * sigma
        ratio = delta / slack if slack > 0 else float("inf")
        row = {
            "family": family_name,
            "dtype": prec.name,
            "bits": b,
            "fractional_scale": prec.fractional_bits,
            "sigma": sigma,
            "alpha": alpha,
            "realized_alpha": r_alpha,
            "reference_realized": r_ref,
            "delta_from_ref": delta,
            "theoretical_slack": slack,
            "slack_ratio": ratio,
            "within_bound": delta <= slack,
        }
        rows.append(row)
        _progress(
            f"[{idx:2d}/{total}] {family_name:18s} {prec.name:8s} | "
            f"α={r_alpha:.5f} Δ={delta:.5f} bound={slack:.5f} "
            f"{'✓' if delta <= slack else '✗'}  ({time.time()-t_cell:.1f}s)"
        )

    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        _progress(f"\n[sweep] wrote {len(rows)} rows to {out_csv}")

    return rows


def run_s_sweep(
    n_walks: int = 250_000,
    horizon: int = 1024,
    sigma: float = 1.0,
    alpha: float = 0.05,
    s_range: range = range(2, 21),
    device: str | None = None,
    out_csv: Path | None = None,
) -> list[dict]:
    """Vary fractional bits s from 2..20, measuring the HR-vs-betting
    gap at each s to directly show the 2^{-s} scaling."""
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    cfg = CSConfig(sigma=sigma, horizon=horizon, alpha=alpha)
    b = cfg.num_bits

    _progress(f"\n[s-sweep] generating shared fp32 walks (N={n_walks})...")
    t0 = time.time()
    g = torch.Generator(device=device).manual_seed(42)
    walks_fp32 = sigma * torch.randn(
        (n_walks, horizon), generator=g, device=device, dtype=torch.float32
    )
    hr_fn = FAMILIES["howard_ramdas"]
    bet_fn = FAMILIES["betting"]
    _progress(f"[s-sweep] walks generated in {time.time()-t0:.1f}s")

    # Baseline at s=23 (effectively unquantized)
    alpha_hr_base = realized_alpha(hr_fn(walks_fp32, cfg))
    alpha_bet_base = realized_alpha(bet_fn(walks_fp32, cfg))
    baseline_gap = alpha_bet_base - alpha_hr_base
    _progress(f"[s-sweep] baseline gap (s=23): {baseline_gap:.6f}")

    eta_hr = eta_for_family("howard_ramdas", b)
    eta_bet = eta_for_family("betting", b)
    total = len(s_range)

    rows: list[dict] = []
    for idx, s in enumerate(s_range, 1):
        t_cell = time.time()
        walks_q = _quantize_to_s(walks_fp32, s)
        alpha_hr = realized_alpha(hr_fn(walks_q, cfg))
        alpha_bet = realized_alpha(bet_fn(walks_q, cfg))
        gap = alpha_bet - alpha_hr
        predicted = (eta_hr - eta_bet) * (2 ** (-s)) * sigma
        row = {
            "s": s,
            "alpha_hr": alpha_hr,
            "alpha_betting": alpha_bet,
            "gap": gap,
            "gap_minus_baseline": gap - baseline_gap,
            "predicted_lower_bound": predicted,
        }
        rows.append(row)
        _progress(
            f"[s-sweep {idx:2d}/{total}] s={s:2d} | "
            f"gap={gap:.6f} gap−base={gap - baseline_gap:+.6f} "
            f"predicted={predicted:.6f}  ({time.time()-t_cell:.1f}s)"
        )

    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        _progress(f"\n[s-sweep] wrote {len(rows)} rows to {out_csv}")

    return rows


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="NeurIPS 2026 precision sweep + s-sweep experiments"
    )
    parser.add_argument("--n-walks", type=int, default=250_000,
                        help="Number of Monte Carlo walks (default 250k)")
    parser.add_argument("--horizon", type=int, default=1024)
    parser.add_argument("--sigma", type=float, default=1.0)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--s-sweep", action="store_true",
                        help="Also run s-sweep (vary s from 2..20)")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).parent / "results" / "precision_sweep.csv",
    )
    args = parser.parse_args()

    wall_start = time.time()
    _progress(f"=== Precision sweep: N={args.n_walks}, T={args.horizon}, "
              f"σ={args.sigma}, α={args.alpha} ===\n")

    run_sweep(
        n_walks=args.n_walks,
        horizon=args.horizon,
        sigma=args.sigma,
        alpha=args.alpha,
        out_csv=args.out,
    )

    if args.s_sweep:
        s_out = args.out.parent / "s_sweep.csv"
        run_s_sweep(
            n_walks=args.n_walks,
            horizon=args.horizon,
            sigma=args.sigma,
            alpha=args.alpha,
            out_csv=s_out,
        )

    _progress(f"\n=== Total wall time: {time.time()-wall_start:.1f}s ===")
