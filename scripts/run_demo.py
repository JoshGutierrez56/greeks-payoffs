"""Generate deterministic educational pricing results."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from greeks_payoffs import BlackScholesAnalog, all_greeks


def main() -> None:
    out = Path("results")
    out.mkdir(exist_ok=True)
    strike = 96.0
    model = BlackScholesAnalog(total_hidden=12)
    rows = []
    for revealed_cards in range(0, 13, 2):
        hidden = 12 - revealed_cards
        revealed_sum = revealed_cards * 8.0
        row = {"revealed_cards": revealed_cards, **all_greeks(revealed_sum, hidden, strike)}
        row.update(model.bs_vs_exact(revealed_sum, hidden, strike))
        rows.append(row)

    with (out / "greeks_path.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "data_boundary": "deterministic discrete card distribution; not market data",
        "strike": strike,
        "initial": rows[0],
        "resolved_at_expected_sum": rows[-1],
        "max_abs_bs_error": round(max(abs(row["difference"]) for row in rows), 4),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
