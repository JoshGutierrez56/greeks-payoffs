"""Greeks calculators for the card game option.

All Greeks are computed numerically from the expected payoff function,
using small finite differences. This mirrors how real options desks
compute Greeks for non-standard payoffs.
"""
from __future__ import annotations
import numpy as np
from .payoff import expected_payoff


def _sum_distribution(
 revealed_sum: float,
 n_hidden: int,
 card_min: int = 2,
 card_max: int = 14,
) -> tuple[np.ndarray, np.ndarray]:
 """Compute distribution of final sum given revealed cards and hidden count.

 Assumes each hidden card is drawn uniformly from [card_min, card_max].
 Returns (possible_sums, probabilities).
 """
 if n_hidden == 0:
 return np.array([revealed_sum]), np.array([1.0])

 card_values = np.arange(card_min, card_max + 1)
 n_cards = len(card_values)

 # Convolve uniform distribution n_hidden times
 probs = np.ones(n_cards) / n_cards
 combined_probs = probs.copy()
 combined_sums = card_values.astype(float)

 for i in range(n_hidden - 1):
 new_len = len(combined_sums) + n_cards - 1
 new_probs = np.zeros(new_len)
 for j, (s, p) in enumerate(zip(combined_sums, combined_probs)):
 for k, (cv, cp) in enumerate(zip(card_values, probs)):
 new_probs[j + k] += p * cp
 new_combined_sums = np.arange(new_len)
 new_combined_sums[:] = [c for c in range(len(combined_sums)) for _ in range(n_cards)] # just track counts

 combined_probs_new = np.zeros(new_len)
 combined_sums_new = np.zeros(new_len)
 idx = 0
 for j, (s, p) in enumerate(zip(combined_sums, combined_probs)):
 for k in range(n_cards):
 new_s = combined_sums[j] + card_values[k]
 pos = min(j * n_cards + k, new_len - 1)
 combined_probs_new[pos] = p * probs[k]
 combined_sums_new[pos] = new_s
 idx += 1

 combined_probs = combined_probs_new
 combined_sums = combined_sums_new

 combined_sums = combined_sums + revealed_sum
 combined_probs = combined_probs / combined_probs.sum()
 return combined_sums, combined_probs


def delta(
 revealed_sum: float,
 n_hidden: int,
 strike: float,
 option_type: str = "call",
 bump: float = 1.0,
) -> float:
 """Delta: change in fair value per unit increase in revealed sum.

 Computed as finite difference: (V(S+h) - V(S-h)) / (2h)
 """
 sums_up, probs_up = _sum_distribution(revealed_sum + bump, n_hidden)
 sums_dn, probs_dn = _sum_distribution(revealed_sum - bump, n_hidden)

 v_up = expected_payoff(sums_up, probs_up, strike, option_type)
 v_dn = expected_payoff(sums_dn, probs_dn, strike, option_type)

 return (v_up - v_dn) / (2 * bump)


def gamma(
 revealed_sum: float,
 n_hidden: int,
 strike: float,
 option_type: str = "call",
 bump: float = 1.0,
) -> float:
 """Gamma: rate of change of delta. Highest ATM with many hidden cards."""
 sums_c, probs_c = _sum_distribution(revealed_sum, n_hidden)
 sums_up, probs_up = _sum_distribution(revealed_sum + bump, n_hidden)
 sums_dn, probs_dn = _sum_distribution(revealed_sum - bump, n_hidden)

 v_c = expected_payoff(sums_c, probs_c, strike, option_type)
 v_up = expected_payoff(sums_up, probs_up, strike, option_type)
 v_dn = expected_payoff(sums_dn, probs_dn, strike, option_type)

 return (v_up - 2 * v_c + v_dn) / (bump ** 2)


def theta(
 revealed_sum: float,
 n_hidden: int,
 strike: float,
 option_type: str = "call",
) -> float:
 """Theta: value decay as one more card is revealed (n_hidden decreases by 1).

 Negative theta means the option loses value as uncertainty resolves
 and the hidden count drops — analogous to time decay.
 """
 if n_hidden == 0:
 return 0.0

 sums_now, probs_now = _sum_distribution(revealed_sum, n_hidden)
 sums_next, probs_next = _sum_distribution(revealed_sum, max(0, n_hidden - 1))

 v_now = expected_payoff(sums_now, probs_now, strike, option_type)
 v_next = expected_payoff(sums_next, probs_next, strike, option_type)

 return v_next - v_now


def vega(
 revealed_sum: float,
 n_hidden: int,
 strike: float,
 option_type: str = "call",
 sigma_bump: float = 1.0,
) -> float:
 """Vega: sensitivity to spread of card values (analogous to volatility).

 Computed by comparing uniform distribution [2,14] vs [2-bump, 14+bump].
 """
 sums_base, probs_base = _sum_distribution(revealed_sum, n_hidden, 2, 14)
 sums_wide, probs_wide = _sum_distribution(
 revealed_sum, n_hidden,
 max(1, 2 - int(sigma_bump)),
 14 + int(sigma_bump)
 )

 v_base = expected_payoff(sums_base, probs_base, strike, option_type)
 v_wide = expected_payoff(sums_wide, probs_wide, strike, option_type)

 return v_wide - v_base


def all_greeks(
 revealed_sum: float,
 n_hidden: int,
 strike: float,
 option_type: str = "call",
) -> dict:
 """Compute all Greeks in one call."""
 sums, probs = _sum_distribution(revealed_sum, n_hidden)
 fair_val = expected_payoff(sums, probs, strike, option_type)

 return {
 "fair_value": round(fair_val, 4),
 "delta": round(delta(revealed_sum, n_hidden, strike, option_type), 4),
 "gamma": round(gamma(revealed_sum, n_hidden, strike, option_type), 4),
 "theta": round(theta(revealed_sum, n_hidden, strike, option_type), 4),
 "vega": round(vega(revealed_sum, n_hidden, strike, option_type), 4),
 "n_hidden": n_hidden,
 "revealed_sum": revealed_sum,
 "strike": strike,
 }
