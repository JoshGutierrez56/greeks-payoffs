# Greeks and Option Payoffs

An educational discrete-option pricer built around a card-sum game. It computes exact expected payoffs, finite-difference Greeks, a Black-Scholes-style continuous approximation, and deterministic game settlement.

The invalid source indentation and broken convolution have been repaired. The package now installs, has tests and CI, and ships explicit results.

## Verified result

For 12 independent uniform cards valued 2 through 14 and an at-the-money strike of 96:

- exact discrete call value: 5.1905
- delta: 0.5000
- gamma: 0.0304
- resolution sensitivity (“theta”): -0.2192
- support-widening sensitivity (“vega”): 0.8036
- Black-Scholes analog value: 5.1670
- analog pricing error: -0.45%

Across the committed reveal-at-expected-value path, the maximum absolute analog error is 1.2970. These are exact/simulated card-game results, **not market option results**. See [`results/README.md`](results/README.md).

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
pytest -q
python scripts/run_demo.py
```

```python
from greeks_payoffs import GameConfig, OptionGame

game = OptionGame(GameConfig(seed=42))
state = game.reset()
print(game.greeks(state))
```

## Interpretation

The underlying is the sum of all hidden and community cards. The package enumerates the exact probability distribution by repeated convolution. “Theta” measures the value change when one unknown card is replaced by its expected value; “vega” measures sensitivity to widening the card support. They are educational analogs, not calendar-time or implied-volatility Greeks.

## Real-data upgrade assessment

**Status: the card game remains educational; a separate ORATS market-validation module is now available.**

`greeks_payoffs/orats_market.py` uses the existing `ORATS_API_TOKEN` convention to fetch a bounded historical strike chain and select a transparent nearest-ATM snapshot with bid/ask, IV, and provider Greeks. It is intentionally separate from the card-sum engine.

WRDS equity data and licensed news are not material to the current game. Options access makes a related market-pricing study possible, but feeding option rows into this engine would not turn the committed card results into a historical backtest.

```bash
pip install -r requirements-live.txt
python scripts/check_orats_access.py
python scripts/check_orats_access.py --live --ticker SPY --trade-date 2024-01-31
python scripts/run_orats_snapshot.py --ticker SPY --trade-date 2024-01-31
```

The live snapshot is written under ignored `data/private/`; no provider rows or token values belong in Git.

## Limitations

- Cards are independent and uniformly distributed.
- The Black-Scholes analog is a teaching comparison, not a calibrated model.
- Private player cards remain uncertain to the public pricer even after community cards are revealed.
