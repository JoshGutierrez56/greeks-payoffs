# greeks-payoffs
> Options Club Session 3 — Options Payoff Game | October 14, 2026

## The Game
Players quote bid-ask spreads on **max(card_sum − K, 0)** — a call option on the
sum of all cards. A standard deck runs 2-14 per card; with 6 cards total (2 hidden
per player, 4 community), the sum ranges roughly from 12 to 84.

Each round, one community card is revealed (time-to-reveal = time-to-expiration).
Players must:
- Estimate the distribution of the final sum given revealed cards
- Quote a fair value for the option payoff
- Manage their delta exposure as the true sum resolves
- Avoid adverse selection from players with more hidden cards

The player with the best-calibrated quotes — closest to realized payoff, fewest
blown-up positions — wins.

## Connection to Real Markets
This game builds intuition for:
- **Delta**: how much does your quote change when one more card is revealed?
- **Gamma**: why does ATM uncertainty explode near expiration?
- **Theta**: why do OTM options decay as cards are revealed?
- **Vega**: how does spread of possible sums affect your quote?
- **Skew**: should you quote puts and calls symmetrically?

This is exactly what Citadel Securities, Jane Street, SIG, and Optiver test in
options market-making interview rounds.

## Installation
pip install -e .

## Quick Start
```python
from greeks_payoffs import OptionGame, BlackScholesAnalog
game = OptionGame(n_players=4, strike=48, n_community=4)
state = game.reset()
print(f"Fair value: {game.fair_value(state):.2f}")
print(f"Delta: {game.delta(state):.3f}")
```

## The Greeks in the Card Game
| Greek | Definition | Card Game Analog |
|-------|-----------|-----------------|
| Delta | dV/dS | Change in fair value per unit increase in expected sum |
| Gamma | d²V/dS² | Rate of delta change as cards are revealed |
| Theta | dV/dt | Value decay as time-to-reveal decreases |
| Vega | dV/dσ | Sensitivity to uncertainty about hidden cards |

## The Three Sessions
| Session | Date | Game | Repo |
|---------|------|------|------|
| 1 — Vanilla Market Making | Sept 16 | Quote sum of cards | mm-simulator |
| 2 — Variance Trading | Sept 30 | Quote variance of cards | variance-dispersion |
| 3 — Options Payoff | Oct 14 | Quote max(sum − K, 0) | greeks-payoffs (this repo) |

## Repository Structure
```
greeks-payoffs/
├── greeks_payoffs/
│   ├── payoff.py     # Payoff functions and strike logic
│   ├── greeks.py     # Delta, gamma, theta, vega calculators
│   ├── bs_analog.py  # Black-Scholes analog for card game
│   ├── game.py       # Game engine: deal, reveal, quote, settle
│   └── __init__.py
├── notebooks/
│   └── 01_options_intro.ipynb
├── README.md
├── requirements.txt
└── setup.py
```
