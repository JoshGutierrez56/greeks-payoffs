"""Option payoff functions for the card-sum game."""
from __future__ import annotations

import numpy as np


def _payoff_fn(option_type: str):
    if option_type == "call":
        return call_payoff
    if option_type == "put":
        return put_payoff
    raise ValueError("option_type must be 'call' or 'put'")


def call_payoff(card_sum: float, strike: float) -> float:
    return max(float(card_sum) - float(strike), 0.0)


def put_payoff(card_sum: float, strike: float) -> float:
    return max(float(strike) - float(card_sum), 0.0)


def payoff_surface(sums: np.ndarray, strikes: np.ndarray, option_type: str = "call") -> np.ndarray:
    fn = _payoff_fn(option_type)
    return np.array([[fn(s, k) for k in strikes] for s in sums], dtype=float)


def expected_payoff(
    sum_distribution: np.ndarray,
    probabilities: np.ndarray,
    strike: float,
    option_type: str = "call",
) -> float:
    fn = _payoff_fn(option_type)
    sums = np.asarray(sum_distribution, dtype=float)
    probs = np.asarray(probabilities, dtype=float)
    if sums.shape != probs.shape:
        raise ValueError("sum_distribution and probabilities must have the same shape")
    if not np.isclose(probs.sum(), 1.0):
        raise ValueError("probabilities must sum to one")
    return float(np.dot([fn(value, strike) for value in sums], probs))


def intrinsic_value(current_sum: float, strike: float, option_type: str = "call") -> float:
    return _payoff_fn(option_type)(current_sum, strike)


def time_value(fair_value: float, current_sum: float, strike: float, option_type: str = "call") -> float:
    return float(fair_value) - intrinsic_value(current_sum, strike, option_type)
