"""Black-Scholes analog for the card game.

Derives fair value using the same no-arbitrage logic as Black-Scholes,
adapted for discrete card distributions instead of lognormal returns.

Used in Session 3 to show HOW Black-Scholes works without memorizing the formula.
"""
from __future__ import annotations
import numpy as np
from scipy import stats
from .greeks import _sum_distribution
from .payoff import expected_payoff


class BlackScholesAnalog:
 """No-arbitrage pricing for the card game.

 Maps the card game to B-S parameters:
 - S = current expected sum (revealed + mean of hidden)
 - K = strike
 - σ = std dev of remaining hidden sum / S
 - T = n_hidden / total_hidden (fraction of cards yet to be revealed)
 - r = 0 (no discounting in the card game)
 """

 def __init__(self, total_hidden: int = 8, card_min: int = 2, card_max: int = 14):
 self.total_hidden = total_hidden
 self.card_min = card_min
 self.card_max = card_max
 self._card_mean = (card_min + card_max) / 2
 self._card_std = np.std(np.arange(card_min, card_max + 1))

 def _params(self, revealed_sum: float, n_hidden: int, strike: float) -> dict:
 """Compute B-S analog parameters from game state."""
 expected_hidden = n_hidden * self._card_mean
 S = revealed_sum + expected_hidden
 sigma_hidden = self._card_std * np.sqrt(n_hidden)
 sigma = sigma_hidden / S if S > 0 else 0.01
 T = n_hidden / self.total_hidden if self.total_hidden > 0 else 0.0
 return {"S": S, "K": strike, "sigma": sigma, "T": T}

 def fair_value(
 self, revealed_sum: float, n_hidden: int, strike: float,
 option_type: str = "call"
 ) -> float:
 """Compute fair value using B-S analog formula."""
 p = self._params(revealed_sum, n_hidden, strike)
 S, K, sigma, T = p["S"], p["K"], p["sigma"], p["T"]

 if T <= 0 or sigma <= 0:
 return max(S - K, 0) if option_type == "call" else max(K - S, 0)

 sqrtT = np.sqrt(T)
 d1 = (np.log(S / K) + 0.5 * sigma ** 2 * T) / (sigma * sqrtT)
 d2 = d1 - sigma * sqrtT

 if option_type == "call":
 return S * stats.norm.cdf(d1) - K * stats.norm.cdf(d2)
 else:
 return K * stats.norm.cdf(-d2) - S * stats.norm.cdf(-d1)

 def exact_fair_value(
 self, revealed_sum: float, n_hidden: int, strike: float,
 option_type: str = "call"
 ) -> float:
 """Exact fair value via full discrete distribution (no B-S approximation)."""
 sums, probs = _sum_distribution(revealed_sum, n_hidden, self.card_min, self.card_max)
 return expected_payoff(sums, probs, strike, option_type)

 def bs_vs_exact(
 self, revealed_sum: float, n_hidden: int, strike: float,
 option_type: str = "call"
 ) -> dict:
 """Compare B-S analog vs exact discrete pricing."""
 bs = self.fair_value(revealed_sum, n_hidden, strike, option_type)
 exact = self.exact_fair_value(revealed_sum, n_hidden, strike, option_type)
 return {
 "bs_analog": round(bs, 4),
 "exact_discrete": round(exact, 4),
 "difference": round(bs - exact, 4),
 "pct_error": round((bs - exact) / exact * 100, 2) if exact > 0 else 0.0,
 }

 def greeks_surface(
 self, n_hidden: int, strike: float,
 sum_range: tuple[float, float] = (20, 80),
 n_points: int = 50,
 ) -> dict:
 """Compute Greeks surface across a range of revealed sums.

 Useful for plotting how Greeks evolve as sum is revealed.
 """
 sums = np.linspace(sum_range[0], sum_range[1], n_points)
 p = self._params

 deltas, gammas, fair_values = [], [], []
 for s in sums:
 params = p(s, n_hidden, strike)
 S, K, sigma, T = params["S"], params["K"], params["sigma"], params["T"]
 if T <= 0 or sigma <= 0:
 deltas.append(1.0 if s > strike else 0.0)
 gammas.append(0.0)
 fair_values.append(max(s - strike, 0))
 else:
 sqrtT = np.sqrt(T)
 d1 = (np.log(S / K) + 0.5 * sigma ** 2 * T) / (sigma * sqrtT)
 d2 = d1 - sigma * sqrtT
 fair_values.append(S * stats.norm.cdf(d1) - K * stats.norm.cdf(d2))
 deltas.append(stats.norm.cdf(d1))
 gammas.append(stats.norm.pdf(d1) / (S * sigma * sqrtT))

 return {
 "revealed_sums": sums.tolist(),
 "fair_values": fair_values,
 "deltas": deltas,
 "gammas": gammas,
 "strike": strike,
 "n_hidden": n_hidden,
 }
