"""Option payoff functions for the card game.

The underlying is the sum of all cards (hidden + community).
Strike K is set at the start of the game (typically near the expected sum).
"""
from __future__ import annotations
import numpy as np
from typing import List


def call_payoff(card_sum: float, strike: float) -> float:
 """Call option payoff: max(S - K, 0)."""
 return max(card_sum - strike, 0.0)


def put_payoff(card_sum: float, strike: float) -> float:
 """Put option payoff: max(K - S, 0)."""
 return max(strike - card_sum, 0.0)


def payoff_surface(
 sums: np.ndarray,
 strikes: np.ndarray,
 option_type: str = "call",
) -> np.ndarray:
 """Compute payoff surface across a grid of sums and strikes.

 Args:
 sums: Array of possible final card sums.
 strikes: Array of strike values.
 option_type: "call" or "put".

 Returns:
 2D array of shape (len(sums), len(strikes)).
 """
 fn = call_payoff if option_type == "call" else put_payoff
 return np.array([[fn(s, k) for k in strikes] for s in sums])


def expected_payoff(
 sum_distribution: np.ndarray,
 probabilities: np.ndarray,
 strike: float,
 option_type: str = "call",
) -> float:
 """Expected payoff given a probability distribution over final sums.

 Args:
 sum_distribution: Possible values of the final sum.
 probabilities: Probability of each sum value.
 strike: Option strike.
 option_type: "call" or "put".

 Returns:
 Risk-neutral fair value of the option.
 """
 fn = call_payoff if option_type == "call" else put_payoff
 payoffs = np.array([fn(s, strike) for s in sum_distribution])
 return float(np.dot(payoffs, probabilities))


def intrinsic_value(current_sum: float, strike: float, option_type: str = "call") -> float:
 """Intrinsic value based on current known sum (no uncertainty)."""
 return call_payoff(current_sum, strike) if option_type == "call" else put_payoff(current_sum, strike)


def time_value(
 fair_value: float,
 current_sum: float,
 strike: float,
 option_type: str = "call",
) -> float:
 """Time value = fair value - intrinsic value."""
 return fair_value - intrinsic_value(current_sum, strike, option_type)
