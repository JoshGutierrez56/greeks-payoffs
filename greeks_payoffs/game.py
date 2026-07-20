"""Deterministic game engine for a card-sum option."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional

from .bs_analog import BlackScholesAnalog
from .greeks import all_greeks, delta as greek_delta


@dataclass
class GameConfig:
    n_players: int = 4
    n_hidden_per_player: int = 2
    n_community: int = 4
    card_min: int = 2
    card_max: int = 14
    strike: Optional[float] = None
    option_type: str = "call"
    seed: Optional[int] = 42

    @property
    def total_hidden(self) -> int:
        return self.n_players * self.n_hidden_per_player

    @property
    def total_cards(self) -> int:
        return self.total_hidden + self.n_community


@dataclass
class GameState:
    community_revealed: List[int] = field(default_factory=list)
    hidden_cards: List[List[int]] = field(default_factory=list)
    community_remaining: List[int] = field(default_factory=list)
    strike: float = 0.0
    option_type: str = "call"
    round_num: int = 0
    quote_log: List[dict] = field(default_factory=list)

    @property
    def revealed_sum(self) -> float:
        return float(sum(self.community_revealed))

    @property
    def true_sum(self) -> float:
        hidden = sum(card for hand in self.hidden_cards for card in hand)
        return float(hidden + sum(self.community_revealed) + sum(self.community_remaining))

    @property
    def true_payoff(self) -> float:
        if self.option_type == "call":
            return max(self.true_sum - self.strike, 0.0)
        return max(self.strike - self.true_sum, 0.0)

    @property
    def n_hidden_remaining(self) -> int:
        return sum(len(hand) for hand in self.hidden_cards) + len(self.community_remaining)


class OptionGame:
    def __init__(self, config: GameConfig):
        self.config = config
        self.bs = BlackScholesAnalog(config.total_cards, config.card_min, config.card_max)
        self._rng = random.Random(config.seed)

    def _draw_cards(self, n: int) -> List[int]:
        return [self._rng.randint(self.config.card_min, self.config.card_max) for _ in range(n)]

    def reset(self) -> GameState:
        hidden = [self._draw_cards(self.config.n_hidden_per_player) for _ in range(self.config.n_players)]
        community = self._draw_cards(self.config.n_community)
        expected_sum = self.config.total_cards * (self.config.card_min + self.config.card_max) / 2
        strike = float(self.config.strike if self.config.strike is not None else round(expected_sum))
        return GameState(hidden_cards=hidden, community_remaining=community, strike=strike, option_type=self.config.option_type)

    def reveal_card(self, state: GameState) -> Optional[int]:
        if not state.community_remaining:
            return None
        card = state.community_remaining.pop(0)
        state.community_revealed.append(card)
        state.round_num += 1
        return card

    def fair_value(self, state: GameState) -> float:
        return self.bs.exact_fair_value(state.revealed_sum, state.n_hidden_remaining, state.strike, state.option_type)

    def delta(self, state: GameState) -> float:
        return greek_delta(state.revealed_sum, state.n_hidden_remaining, state.strike, state.option_type)

    def greeks(self, state: GameState) -> dict:
        return all_greeks(state.revealed_sum, state.n_hidden_remaining, state.strike, state.option_type)

    def record_quote(self, state: GameState, player_id: int, bid: float, ask: float) -> dict:
        if bid > ask:
            raise ValueError("bid must not exceed ask")
        fair_value = self.fair_value(state)
        mid = (bid + ask) / 2.0
        entry = {
            "round": state.round_num,
            "player": player_id,
            "bid": round(bid, 2),
            "ask": round(ask, 2),
            "mid": round(mid, 2),
            "spread": round(ask - bid, 2),
            "fair_value": round(fair_value, 2),
            "error": round(abs(mid - fair_value), 2),
        }
        state.quote_log.append(entry)
        return entry

    def settle(self, state: GameState) -> dict:
        results = {}
        for player_id in range(self.config.n_players):
            quotes = [quote for quote in state.quote_log if quote["player"] == player_id]
            if not quotes:
                results[player_id] = {"pnl": 0.0, "avg_error": 0.0, "n_quotes": 0}
                continue
            avg_error = sum(quote["error"] for quote in quotes) / len(quotes)
            results[player_id] = {
                "pnl": round(-(quotes[-1]["mid"] - state.true_payoff) ** 2, 4),
                "avg_error": round(avg_error, 4),
                "n_quotes": len(quotes),
                "true_payoff": round(state.true_payoff, 2),
            }
        return results
