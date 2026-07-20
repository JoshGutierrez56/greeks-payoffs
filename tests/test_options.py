import numpy as np
import pytest

from greeks_payoffs import BlackScholesAnalog, GameConfig, OptionGame, call_payoff, put_payoff
from greeks_payoffs.greeks import _sum_distribution, all_greeks
from greeks_payoffs.payoff import expected_payoff


def test_payoffs():
    assert call_payoff(110, 100) == 10
    assert put_payoff(90, 100) == 10


def test_distribution_is_normalized_and_has_correct_mean():
    sums, probabilities = _sum_distribution(10, 3)
    assert probabilities.sum() == pytest.approx(1.0)
    assert np.dot(sums, probabilities) == pytest.approx(34.0)


def test_zero_hidden_is_degenerate():
    sums, probabilities = _sum_distribution(77, 0)
    np.testing.assert_array_equal(sums, [77.0])
    np.testing.assert_array_equal(probabilities, [1.0])


def test_discrete_put_call_parity():
    sums, probabilities = _sum_distribution(12, 5)
    call = expected_payoff(sums, probabilities, 50, "call")
    put = expected_payoff(sums, probabilities, 50, "put")
    assert call - put == pytest.approx(np.dot(sums, probabilities) - 50)


def test_greeks_are_finite():
    result = all_greeks(24, 9, 96)
    assert all(np.isfinite(result[key]) for key in ("fair_value", "delta", "gamma", "theta", "vega"))
    assert 0 <= result["delta"] <= 1


def test_true_sum_does_not_change_when_community_card_is_revealed():
    game = OptionGame(GameConfig(seed=42))
    state = game.reset()
    total = state.true_sum
    game.reveal_card(state)
    assert state.true_sum == total


def test_game_is_deterministic():
    first = OptionGame(GameConfig(seed=7)).reset()
    second = OptionGame(GameConfig(seed=7)).reset()
    assert first.hidden_cards == second.hidden_cards
    assert first.community_remaining == second.community_remaining


def test_black_scholes_analog_reports_exact_comparison():
    comparison = BlackScholesAnalog(total_hidden=12).bs_vs_exact(0, 12, 96)
    assert comparison["exact_discrete"] > 0
    assert np.isfinite(comparison["pct_error"])
