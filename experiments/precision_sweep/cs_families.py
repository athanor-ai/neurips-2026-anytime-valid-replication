"""Confidence-sequence families for NeurIPS 2026 paper empirical section.

Four admissible anytime-valid CS families corresponding to the master
theorem in HowardBridge/MasterTheorem.lean:

  * Howard-Ramdas self-normalized  (eta_HR      = sqrt(b log 2))
  * Ramdas-Ruf / Waudby-Smith betting (eta_betting = 1 / sqrt(b log 2 + 1))
  * Whitehouse-Ramdas-Wu-Sutton vector (eta_vector  = sqrt(2 b log 2))
  * Waudby-Smith-Stark-Ramdas asymptotic (eta_aCS = sqrt(log 2))

Each family exposes `stopping_decisions(walks, alpha)` returning a
boolean tensor (walks, steps) with True if the CS has rejected by step t.

All computations are parametric in `torch.dtype` to allow the precision
sweep. The only precision-sensitive operations are:

  * boundary evaluation (HR, vector): `sigma * sqrt(2 * log((t+1) / alpha))`
  * wealth update (betting): `W[t+1] = W[t] * (1 + lam * (x - mu))`
  * standardization (asymptotic CS): running mean + variance estimator

At lower precision, each of these introduces a bounded quantization
error; the master theorem predicts the rate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class CSConfig:
    """Shared CS configuration."""
    sigma: float
    horizon: int
    alpha: float = 0.05

    @property
    def num_bits(self) -> int:
        """Bit-width `b` of the horizon (log2 of T, rounded up)."""
        return max(1, int(math.ceil(math.log2(self.horizon))))


def howard_ramdas_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
) -> torch.Tensor:
    """Howard-Ramdas self-normalized CS at bit-precision `walks.dtype`.

    Stops at step `t` if `|S_t| >= sigma * sqrt(2 * (t+1) * log((t+1) / alpha))`
    where `S_t = sum_{i<=t} walks[:, i]`. This is the Howard 2021 Eq. 3.3
    instantiation for sub-Gaussian increments at stated coverage `alpha`.
    """
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype

    partial_sum = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)

    for t in range(T):
        partial_sum = partial_sum + walks[:, t]
        # Compute boundary at native precision
        t_plus_1 = torch.tensor(
            float(t + 1), dtype=dtype, device=device
        )
        log_ratio = torch.log(t_plus_1 / cfg.alpha)
        boundary = cfg.sigma * torch.sqrt(
            torch.tensor(2.0, dtype=dtype, device=device)
            * t_plus_1
            * log_ratio
        )
        new_stops = torch.abs(partial_sum) >= boundary
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


def betting_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
    lam: float = 0.25,
) -> torch.Tensor:
    """Ramdas-Ruf / Waudby-Smith betting CS at bit-precision `walks.dtype`.

    Wealth process `W[0] = 1`; `W[t+1] = W[t] * (1 + lam * walks[:, t])`.
    Stops at step `t` if `W[t] > 1/alpha`. The wager `lam` is fixed here;
    a full betting CS adapts `lam` to the empirical variance, but a
    fixed wager is sufficient to demonstrate the bit-precision rate.
    """
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype

    log_wealth = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)

    log_threshold = torch.tensor(
        -math.log(cfg.alpha), dtype=dtype, device=device
    )

    for t in range(T):
        # Use log-wealth update to keep dynamic range under control
        increment = torch.log1p(
            torch.tensor(lam, dtype=dtype, device=device) * walks[:, t]
        )
        log_wealth = log_wealth + increment
        new_stops = log_wealth > log_threshold
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


def vector_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
) -> torch.Tensor:
    """Whitehouse-Ramdas-Wu-Sutton vector-valued self-normalized CS
    reduced to the 1-d marginal at bit-precision `walks.dtype`.

    In 1-d this reduces to Howard-Ramdas with a `sqrt(2)` larger
    boundary constant, reflecting the WRWS25 vector-norm penalty.
    """
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype

    partial_sum = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)

    for t in range(T):
        partial_sum = partial_sum + walks[:, t]
        t_plus_1 = torch.tensor(
            float(t + 1), dtype=dtype, device=device
        )
        log_ratio = torch.log(t_plus_1 / cfg.alpha)
        boundary = cfg.sigma * torch.sqrt(
            torch.tensor(4.0, dtype=dtype, device=device)
            * t_plus_1
            * log_ratio
        )
        new_stops = torch.abs(partial_sum) >= boundary
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


def asymptotic_decisions(
    walks: torch.Tensor,
    cfg: CSConfig,
) -> torch.Tensor:
    """Waudby-Smith-Stark-Ramdas 2024 asymptotic CS at bit-precision
    `walks.dtype`.

    Uses the self-normalised anytime-valid boundary
    `|sum X_i| > sqrt(2 * sum(X_i^2) * log(sqrt(t+1) / alpha))`,
    equivalent to comparing the self-normalised statistic
    `Z_t = sum / sqrt(sum_sq)` against
    `c(t) = sqrt(2 * log(sqrt(t+1) / alpha))`.
    """
    n_walks, T = walks.shape
    device = walks.device
    dtype = walks.dtype

    running_sum = torch.zeros(n_walks, dtype=dtype, device=device)
    running_sq = torch.zeros(n_walks, dtype=dtype, device=device)
    stopped = torch.zeros(n_walks, dtype=torch.bool, device=device)
    decisions = torch.zeros((n_walks, T), dtype=torch.bool, device=device)

    for t in range(T):
        x = walks[:, t]
        running_sum = running_sum + x
        running_sq = running_sq + x * x + torch.tensor(
            1e-8, dtype=dtype, device=device
        )
        z = running_sum / torch.sqrt(running_sq)
        c_t = math.sqrt(2.0 * math.log(math.sqrt(float(t) + 1.0) / cfg.alpha))
        z_threshold = torch.tensor(c_t, dtype=dtype, device=device)
        new_stops = torch.abs(z) > z_threshold
        stopped = stopped | new_stops
        decisions[:, t] = stopped

    return decisions


FAMILIES = {
    "howard_ramdas": howard_ramdas_decisions,
    "betting": betting_decisions,
    "vector": vector_decisions,
    "asymptotic": asymptotic_decisions,
}


def realized_alpha(decisions: torch.Tensor) -> float:
    """Fraction of walks that the CS rejected by the horizon (Type-I
    error rate under H0: mu = 0). Compare to stated `alpha` — the gap
    is the deployment slack."""
    return float(decisions[:, -1].float().mean())
