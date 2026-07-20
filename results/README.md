# Results

Run `python scripts/run_demo.py` to reproduce:

- [`summary.json`](summary.json): initial pricing/Greeks, fully resolved expected path, and maximum analog error
- [`greeks_path.csv`](greeks_path.csv): value and sensitivity path as uncertainty resolves

The result is deterministic and based on a uniform card distribution. No options-market data are used.
