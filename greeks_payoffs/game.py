"""Game engine for Session 3 — Options Payoff.

Players quote bid-ask spreads on max(card_sum - K, 0).
Community cards are revealed one at a time (time-to-reveal = time-to-expiration).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional

from .greeks import all_greeks, _sum_distribution
from .payoff import expected_payoff
from .bs_analog import BlackScholesAnalog


@dataclass
class GameConfig:
 """Configuration for one options payoff game."""
 n_players: int = 4
 n_hidden_per_player: int = 2
 n_community: int = 4
 card_min: int = 2
 card_max: int = 14
 strike: Optional[float] = None # None = ATM (set to expected sum at start)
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
 """Live state of the options game."""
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
 hidden_sum = sum(c for hand in self.hidden_cards for c in hand)
 return self.revealed_sum + hidden_sum

 @property
 def true_payoff(self) -> float:
 if self.option_type == "call":
 return max(self.true_sum - self.strike, 0.0)
 return max(self.strike - self.true_sum, 0.0)

 @property
 def n_hidden_remaining(self) -> int:
 return sum(len(h) for h in self.hidden_cards)


class OptionGame:
 """Manages one full options payoff game."""

 def __init__(self, config: GameConfig):
 self.config = config
 self.bs = BlackScholesAnalog(
 total_hidden=config.total_hidden,
 card_min=config.card_min,
 card_max=config.card_max,
 )
 self._rng = random.Random(config.seed)

 def _draw_cards(self, n: int) -> List[int]:
 return [self._rng.randint(self.config.card_min, self.config.card_max) for _ in range(n)]

 def reset(self) -> GameState:
 """Deal a new game."""
 hidden = [self._draw_cards(self.config.n_hidden_per_player)
 for _ in range(self.config.n_players)]
 community = self._draw_cards(self.config.n_community)

 # Set ATM strike if not specified
 all_cards = [c for hand in hidden for c in hand] + community
 true_sum = sum(all_cards)
 card_mean = (self.config.card_min + self.config.card_max) / 2
 expected_sum = self.config.total_cards * card_mean
 strike = self.config.strike if self.config.strike else round(expected_sum)

 return GameState(
 community_revealed=[],
 hidden_cards=hidden,
 community_remaining=community,
 strike=strike,
 option_type=self.config.option_type,
 round_num=0,
 )

 def reveal_card(self, state: GameState) -> Optional[int]:
 """Reveal the next community card. Returns the card value or None if done."""
 if not state.community_remaining:
 return None
 card = state.community_remaining.pop(0)
 state.community_revealed.append(card)
 state.round_num += 1
 return card

 def fair_value(self, state: GameState) -> float:
 """Current fair value of the option."""
 return self.bs.exact_fair_value(
 state.revealed_sum,
 state.n_hidden_remaining,
 state.strike,
 state.option_type,
 )

 def delta(self, state: GameState) -> float:
 from .greeks import delta as greek_delta
 return greek_delta(
 state.revealed_sum, state.n_hidden_remaining,
 state.strike, state.option_type
 )

 def greeks(self, state: GameState) -> dict:
 return all_greeks(
 state.revealed_sum, state.n_hidden_remaining,
 state.strike, state.option_type
 )

 def record_quote(
 self, state: GameState, player_id: int,
 bid: float, ask: float,
 ) -> dict:
 """Record a player's quote and compute error vs fair value."""
 fv = self.fair_value(state)
 mid = (bid + ask) / 2
 spread = ask - bid
 error = abs(mid - fv)

 entry = {
 "round": state.round_num,
 "player": player_id,
 "bid": round(bid, 2),
 "ask": round(ask, 2),
 "mid": round(mid, 2),
 "spread": round(spread, 2),
 "fair_value": round(fv, 2),
 "error": round(error, 2),
 }
 state.quote_log.append(entry)
 return entry

 def settle(self, state: GameState) -> dict:
 """Settle the game. Returns P&L per player based on quote accuracy."""
 true_payoff = state.true_payoff
 results = {}
 for player_id in range(self.config.n_players):
 player_quotes = [q for q in state.quote_log if q["player"] == player_id]
 if not player_quotes:
 results[player_id] = {"pnl": 0.0, "avg_error": 0.0, "n_quotes": 0}
 continue
 avg_error = sum(q["error"] for q in player_quotes) / len(player_quotes)
 last_mid = player_quotes[-1]["mid"] if player_quotes else 0.0
 pnl = -(last_mid - true_payoff) ** 2 # negative squared error as score
 results[player_id] = {
 "pnl": round(pnl, 4),
 "avg_error": round(avg_error, 4),
 "n_quotes": len(player_quotes),
 "true_payoff": round(true_payoff, 2),
 }
 return results
