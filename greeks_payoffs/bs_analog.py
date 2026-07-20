"""Black-Scholes-style continuous approximation to the discrete card option."""
from __future__ import annotations

import numpy as np
from scipy import stats

from .greeks import _sum_distribution
from .payoff import expected_payoff


class BlackScholesAnalog:
    def __init__(self, total_hidden: int = 8, card_min: int = 2, card_max: int = 14):
        self.total_hidden = total_hidden
        self.card_min = card_min
        self.card_max = card_max
        self._card_mean = (card_min + card_max) / 2
        self._card_std = float(np.std(np.arange(card_min, card_max + 1)))

    def _params(self, revealed_sum: float, n_hidden: int, strike: float) -> dict:
        expected_sum = revealed_sum + n_hidden * self._card_mean
        sigma_hidden = self._card_std * np.sqrt(n_hidden)
        sigma = sigma_hidden / expected_sum if expected_sum > 0 else 0.01
        time = n_hidden / self.total_hidden if self.total_hidden > 0 else 0.0
        return {"S": expected_sum, "K": strike, "sigma": sigma, "T": time}

    def fair_value(self, revealed_sum: float, n_hidden: int, strike: float, option_type: str = "call") -> float:
        params = self._params(revealed_sum, n_hidden, strike)
        spot, sigma, time = params["S"], params["sigma"], params["T"]
        if time <= 0 or sigma <= 0:
            return max(spot - strike, 0.0) if option_type == "call" else max(strike - spot, 0.0)
        sqrt_time = np.sqrt(time)
        d1 = (np.log(spot / strike) + 0.5 * sigma**2 * time) / (sigma * sqrt_time)
        d2 = d1 - sigma * sqrt_time
        if option_type == "call":
            return float(spot * stats.norm.cdf(d1) - strike * stats.norm.cdf(d2))
        if option_type == "put":
            return float(strike * stats.norm.cdf(-d2) - spot * stats.norm.cdf(-d1))
        raise ValueError("option_type must be 'call' or 'put'")

    def exact_fair_value(self, revealed_sum: float, n_hidden: int, strike: float, option_type: str = "call") -> float:
        sums, probabilities = _sum_distribution(revealed_sum, n_hidden, self.card_min, self.card_max)
        return expected_payoff(sums, probabilities, strike, option_type)

    def bs_vs_exact(self, revealed_sum: float, n_hidden: int, strike: float, option_type: str = "call") -> dict:
        approximate = self.fair_value(revealed_sum, n_hidden, strike, option_type)
        exact = self.exact_fair_value(revealed_sum, n_hidden, strike, option_type)
        return {
            "bs_analog": round(approximate, 4),
            "exact_discrete": round(exact, 4),
            "difference": round(approximate - exact, 4),
            "pct_error": round((approximate - exact) / exact * 100, 2) if exact else 0.0,
        }
