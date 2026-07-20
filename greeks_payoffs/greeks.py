"""Finite-difference Greeks for the discrete card-sum option."""
from __future__ import annotations

import numpy as np

from .payoff import expected_payoff


def _sum_distribution(
    revealed_sum: float,
    n_hidden: int,
    card_min: int = 2,
    card_max: int = 14,
) -> tuple[np.ndarray, np.ndarray]:
    """Return the exact final-sum support and probabilities."""
    if n_hidden < 0:
        raise ValueError("n_hidden must be non-negative")
    if card_min > card_max:
        raise ValueError("card_min must be no greater than card_max")
    if n_hidden == 0:
        return np.array([float(revealed_sum)]), np.array([1.0])

    n_values = card_max - card_min + 1
    one_card = np.full(n_values, 1.0 / n_values)
    probabilities = one_card.copy()
    for _ in range(n_hidden - 1):
        probabilities = np.convolve(probabilities, one_card)

    hidden_sums = np.arange(n_hidden * card_min, n_hidden * card_max + 1)
    return hidden_sums.astype(float) + revealed_sum, probabilities


def _value(revealed_sum: float, n_hidden: int, strike: float, option_type: str) -> float:
    sums, probabilities = _sum_distribution(revealed_sum, n_hidden)
    return expected_payoff(sums, probabilities, strike, option_type)


def delta(
    revealed_sum: float,
    n_hidden: int,
    strike: float,
    option_type: str = "call",
    bump: float = 1.0,
) -> float:
    """Central-difference sensitivity to one unit of known card sum."""
    if bump <= 0:
        raise ValueError("bump must be positive")
    return (
        _value(revealed_sum + bump, n_hidden, strike, option_type)
        - _value(revealed_sum - bump, n_hidden, strike, option_type)
    ) / (2.0 * bump)


def gamma(
    revealed_sum: float,
    n_hidden: int,
    strike: float,
    option_type: str = "call",
    bump: float = 1.0,
) -> float:
    """Central second difference of option value with respect to known sum."""
    if bump <= 0:
        raise ValueError("bump must be positive")
    center = _value(revealed_sum, n_hidden, strike, option_type)
    up = _value(revealed_sum + bump, n_hidden, strike, option_type)
    down = _value(revealed_sum - bump, n_hidden, strike, option_type)
    return (up - 2.0 * center + down) / (bump**2)


def theta(
    revealed_sum: float,
    n_hidden: int,
    strike: float,
    option_type: str = "call",
) -> float:
    """Resolution sensitivity after replacing one unknown card by its mean."""
    if n_hidden == 0:
        return 0.0
    card_mean = 8.0
    now = _value(revealed_sum, n_hidden, strike, option_type)
    one_step = _value(revealed_sum + card_mean, n_hidden - 1, strike, option_type)
    return one_step - now


def vega(
    revealed_sum: float,
    n_hidden: int,
    strike: float,
    option_type: str = "call",
    sigma_bump: float = 1.0,
) -> float:
    """Sensitivity to widening the uniform card support at both ends."""
    width = int(sigma_bump)
    if width < 1:
        raise ValueError("sigma_bump must widen the integer support by at least one")
    base_sums, base_probs = _sum_distribution(revealed_sum, n_hidden, 2, 14)
    wide_sums, wide_probs = _sum_distribution(revealed_sum, n_hidden, max(1, 2 - width), 14 + width)
    return expected_payoff(wide_sums, wide_probs, strike, option_type) - expected_payoff(
        base_sums, base_probs, strike, option_type
    )


def all_greeks(
    revealed_sum: float,
    n_hidden: int,
    strike: float,
    option_type: str = "call",
) -> dict:
    """Compute the exact discrete value and four educational sensitivities."""
    return {
        "fair_value": round(_value(revealed_sum, n_hidden, strike, option_type), 4),
        "delta": round(delta(revealed_sum, n_hidden, strike, option_type), 4),
        "gamma": round(gamma(revealed_sum, n_hidden, strike, option_type), 4),
        "theta": round(theta(revealed_sum, n_hidden, strike, option_type), 4),
        "vega": round(vega(revealed_sum, n_hidden, strike, option_type), 4),
        "n_hidden": n_hidden,
        "revealed_sum": revealed_sum,
        "strike": strike,
    }
