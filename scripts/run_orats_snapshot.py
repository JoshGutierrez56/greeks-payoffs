"""Write one ignored local ORATS ATM snapshot for market-Greeks validation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greeks_payoffs.orats_market import ORATSChainRequest, fetch_chain, nearest_atm_snapshot


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="SPY")
    parser.add_argument("--trade-date", required=True)
    parser.add_argument("--output", type=Path, default=Path("data/private/orats_atm_snapshot.json"))
    args = parser.parse_args()
    request = ORATSChainRequest.create(args.ticker, args.trade_date)
    snapshot = nearest_atm_snapshot(fetch_chain(request))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(json.dumps(snapshot, indent=2))


if __name__ == "__main__":
    main()
