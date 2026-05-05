"""Sensitivity sweep: realized coverage deviation vs theoretical bound
across (sigma, alpha, horizon T) for each of the four admissible
families at fp16 precision (s = 10).

Outputs experiments/sensitivity.csv and a small summary to stdout.
Each cell reports the absolute coverage deviation Delta_F against
the theoretical bound eta_F(b) * 2^{-s} * sigma under N = 10^4
iid sub-Gaussian trajectories, seed = 42.
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np


def eta_HR(b: int) -> float:
    return math.sqrt(b * math.log(2))


def eta_vector(b: int) -> float:
    return math.sqrt(2 * b * math.log(2))


def eta_aCS(b: int) -> float:
    return math.sqrt(math.log(2))


def eta_betting(b: int) -> float:
    return 1.0 / math.sqrt(b * math.log(2) + 1.0)


ETA = {
    "HR": eta_HR,
    "Vector": eta_vector,
    "aCS": eta_aCS,
    "Betting": eta_betting,
}


def c_HR(t: np.ndarray, sigma: float, alpha: float) -> np.ndarray:
    return sigma * np.sqrt(2 * t * np.log(np.maximum(t, 1) / alpha))


def c_vector(t: np.ndarray, sigma: float, alpha: float) -> np.ndarray:
    return sigma * np.sqrt(4 * t * np.log(np.maximum(t, 1) / alpha))


def c_aCS(t: np.ndarray, sigma: float, alpha: float) -> np.ndarray:
    return sigma * np.sqrt(2 * t * np.log(1 / alpha))


def c_betting(t: np.ndarray, sigma: float, alpha: float) -> np.ndarray:
    # log-wealth threshold: stop when log-wealth exceeds log(1/alpha)
    return sigma * np.sqrt(t * np.log(1 / alpha))


BOUNDARY = {
    "HR": c_HR,
    "Vector": c_vector,
    "aCS": c_aCS,
    "Betting": c_betting,
}


def quantize(x: np.ndarray, s: int) -> np.ndarray:
    step = 2.0 ** (-s)
    return np.floor(x / step) * step


def simulate(family: str, sigma: float, alpha: float, T: int,
             N: int, s: int | None, rng: np.random.Generator) -> float:
    incs = rng.standard_normal(size=(N, T)) * sigma
    M = np.cumsum(incs, axis=1)
    if s is not None:
        M = quantize(M, s)
    t = np.arange(1, T + 1, dtype=float)
    bound = BOUNDARY[family](t, sigma, alpha)
    stopped = (M >= bound[None, :]).any(axis=1)
    return float(stopped.mean())


def main() -> None:
    sigmas = [0.5, 1.0, 2.0]
    alphas = [0.01, 0.05, 0.1]
    horizons = [256, 1024, 4096]
    N = 10_000
    b = 16  # fp16 bit-width proxy
    s = 10  # fp16 fractional scale proxy

    families = list(ETA.keys())

    rows: list[dict] = []
    rng_seed = 42
    for sigma in sigmas:
        for alpha in alphas:
            for T in horizons:
                rng_ref = np.random.default_rng(rng_seed)
                rng_q = np.random.default_rng(rng_seed)
                for family in families:
                    alpha_ref = simulate(family, sigma, alpha, T, N,
                                         s=None, rng=rng_ref)
                    alpha_q = simulate(family, sigma, alpha, T, N,
                                       s=s, rng=rng_q)
                    delta = abs(alpha_q - alpha_ref)
                    bound = ETA[family](b) * (2 ** -s) * sigma
                    row = dict(
                        sigma=sigma, alpha=alpha, T=T, family=family,
                        alpha_ref=alpha_ref, alpha_q=alpha_q,
                        delta=delta, bound=bound,
                        ratio=(delta / bound) if bound > 0 else 0.0,
                    )
                    rows.append(row)
                    print(
                        f"{family:10s} sigma={sigma:.1f} alpha={alpha:.2f} "
                        f"T={T:5d}  Delta={delta:.2e}  bound={bound:.2e}  "
                        f"ratio={row['ratio']:.3f}"
                    )

    out = Path(__file__).parent / "sensitivity.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    violations = sum(1 for r in rows if r["ratio"] > 1.0)
    print(f"\nwrote {out}", file=sys.stderr)
    print(f"cells: {len(rows)}   violations: {violations}", file=sys.stderr)


if __name__ == "__main__":
    main()
