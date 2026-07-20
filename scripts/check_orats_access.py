"""Dry-run by default; --live performs one bounded ORATS strikes request."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from greeks_payoffs.orats_market import ORATSChainRequest, TOKEN_ENV, fetch_chain


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--ticker", default="SPY")
    parser.add_argument("--trade-date", default="2024-01-31")
    args = parser.parse_args()
    request = ORATSChainRequest.create(args.ticker, args.trade_date)
    result = {
        "connection_attempted": False,
        "provider": "ORATS",
        "token_env": TOKEN_ENV,
        "endpoint": "/hist/strikes",
        "bounded_probe": request.__dict__,
    }
    if args.live:
        chain = fetch_chain(request)
        result.update({
            "connection_attempted": True,
            "connection_succeeded": True,
            "contracts": int(len(chain)),
            "required_fields_valid": not chain.empty,
        })
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
