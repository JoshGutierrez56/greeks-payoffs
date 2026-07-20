import pandas as pd
import pytest

from greeks_payoffs.orats_market import (
    ORATSChainRequest,
    fetch_chain,
    nearest_atm_snapshot,
    normalize_chain,
)


def test_request_is_bounded():
    request = ORATSChainRequest.create("SPY", "2024-01-31", 20, 45)
    assert request.dte_min == 20 and request.dte_max == 45
    with pytest.raises(ValueError):
        ORATSChainRequest.create("SPY&token=x", "2024-01-31")


def test_nearest_atm_snapshot_uses_call_delta_contract():
    request = ORATSChainRequest.create("SPY", "2024-01-31")
    rows = pd.DataFrame([{
        "ticker": "SPY", "tradeDate": "2024-01-31", "expirDate": "2024-03-01",
        "dte": 30, "strike": 500.0, "stockPrice": 501.0,
        "callBidPrice": 10.0, "callAskPrice": 12.0, "putBidPrice": 8.0, "putAskPrice": 10.0,
        "delta": 0.52, "gamma": 0.01, "theta": -0.20, "vega": 0.30,
        "callMidIv": 0.20, "putMidIv": 0.21,
    }])
    snapshot = nearest_atm_snapshot(normalize_chain(rows, request))
    assert snapshot["call_mid"] == pytest.approx(11.0)
    assert snapshot["derived_put_delta"] == pytest.approx(-0.48)
    assert snapshot["data_boundary"].endswith("not a backtest")


def test_http_errors_do_not_expose_token():
    class Response:
        status_code = 500
        ok = False

    class Session:
        def get(self, *args, **kwargs):
            return Response()

    with pytest.raises(RuntimeError) as error:
        fetch_chain(
            ORATSChainRequest.create("SPY", "2024-01-31"),
            token="do-not-log-this-token",
            session=Session(),
        )
    assert "do-not-log-this-token" not in str(error.value)
