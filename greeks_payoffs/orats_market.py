"""ORATS market-snapshot adapter kept separate from the card-game Greeks."""
from __future__ import annotations

from dataclasses import dataclass
import os
import re

import pandas as pd
import requests


BASE_URL = "https://api.orats.io/datav2"
TOKEN_ENV = "ORATS_API_TOKEN"
_TICKER = re.compile(r"^[A-Z][A-Z0-9.-]{0,11}$")


@dataclass(frozen=True)
class ORATSChainRequest:
    ticker: str
    trade_date: str
    dte_min: int = 20
    dte_max: int = 45

    @classmethod
    def create(
        cls,
        ticker: str,
        trade_date: str,
        dte_min: int = 20,
        dte_max: int = 45,
    ) -> "ORATSChainRequest":
        ticker = str(ticker).strip().upper()
        if not _TICKER.fullmatch(ticker):
            raise ValueError("ticker contains unsupported characters")
        if not (1 <= dte_min <= dte_max <= 730):
            raise ValueError("DTE bounds must satisfy 1 <= min <= max <= 730")
        return cls(ticker, pd.Timestamp(trade_date).date().isoformat(), dte_min, dte_max)


def normalize_chain(rows: pd.DataFrame, request: ORATSChainRequest) -> pd.DataFrame:
    required = {
        "ticker", "tradeDate", "expirDate", "dte", "strike", "stockPrice",
        "callBidPrice", "callAskPrice", "putBidPrice", "putAskPrice",
        "delta", "gamma", "theta", "vega", "callMidIv", "putMidIv",
    }
    missing = required.difference(rows.columns)
    if missing:
        raise ValueError(f"ORATS chain missing columns: {sorted(missing)}")
    frame = rows.loc[:, sorted(required)].copy()
    frame["ticker"] = frame["ticker"].astype(str).str.upper()
    frame = frame[frame["ticker"] == request.ticker]
    for column in required.difference({"ticker", "tradeDate", "expirDate"}):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame[frame["dte"].between(request.dte_min, request.dte_max)]
    frame = frame.dropna(subset=["strike", "stockPrice", "dte"])
    if frame.duplicated(["ticker", "tradeDate", "expirDate", "strike"]).any():
        raise ValueError("duplicate ORATS option contracts")
    return frame.sort_values(["dte", "strike"]).reset_index(drop=True)


def nearest_atm_snapshot(chain: pd.DataFrame, target_dte: int = 30) -> dict:
    if chain.empty:
        raise ValueError("ORATS chain is empty")
    frame = chain.copy()
    expiries = frame.groupby("expirDate")["dte"].median()
    expiry = (expiries - target_dte).abs().idxmin()
    expiry_rows = frame[frame["expirDate"] == expiry].copy()
    expiry_rows["moneyness_distance"] = (expiry_rows["strike"] - expiry_rows["stockPrice"]).abs()
    row = expiry_rows.sort_values(["moneyness_distance", "strike"]).iloc[0]
    call_mid = (row["callBidPrice"] + row["callAskPrice"]) / 2.0
    put_mid = (row["putBidPrice"] + row["putAskPrice"]) / 2.0
    return {
        "data_boundary": "single ORATS historical quote snapshot; not a backtest",
        "ticker": str(row["ticker"]),
        "trade_date": str(row["tradeDate"]),
        "expiration": str(row["expirDate"]),
        "dte": int(row["dte"]),
        "stock_price": float(row["stockPrice"]),
        "strike": float(row["strike"]),
        "call_mid": float(call_mid),
        "put_mid": float(put_mid),
        "provider_call_delta": float(row["delta"]),
        "derived_put_delta": float(row["delta"] - 1.0),
        "provider_gamma": float(row["gamma"]),
        "provider_theta": float(row["theta"]),
        "provider_vega": float(row["vega"]),
        "call_mid_iv": float(row["callMidIv"]),
        "put_mid_iv": float(row["putMidIv"]),
    }


def fetch_chain(request: ORATSChainRequest, token: str | None = None, session=None) -> pd.DataFrame:
    token = token or os.environ.get(TOKEN_ENV) or os.environ.get("ORATS_TOKEN")
    if not token:
        raise RuntimeError(f"set {TOKEN_ENV} locally before a live ORATS request")
    client = session or requests.Session()
    try:
        response = client.get(
            f"{BASE_URL}/hist/strikes",
            params={
                "ticker": request.ticker,
                "tradeDate": request.trade_date,
                "dte": f"{request.dte_min},{request.dte_max}",
                "token": token,
            },
            timeout=30,
        )
    except requests.RequestException:
        raise RuntimeError("ORATS request failed before a response was received") from None
    if response.status_code == 401:
        raise RuntimeError("ORATS authentication failed")
    if not response.ok:
        raise RuntimeError(f"ORATS request failed with HTTP {response.status_code}")
    data = response.json().get("data", [])
    if not isinstance(data, list):
        raise ValueError("ORATS response data is not a list")
    return normalize_chain(pd.DataFrame(data), request)
