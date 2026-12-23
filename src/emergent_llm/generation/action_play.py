"""Round-by-round action play without a strategy (reviewer point R1.1): the
prompt and the player that asks the LLM for its action every round.

An LLM agent chooses its action each round directly from the game and the
history, with no strategy-design step. The information matches the policy
setting: the game specification and assumptions used for strategy generation,
plus the round-by-round history format of the fidelity experiment (own actions
and payoffs, number of cooperating opponents per round). Rounds are numbered
from 0, as in the current prompts.

Each call is stateless: the full history is sent every round.
"""
import logging
import re

import numpy as np

from emergent_llm.common import Action
from emergent_llm.common import Attitude
from emergent_llm.common import GameDescription
from emergent_llm.common import PlayerHistory
from emergent_llm.generation.create_strategies import get_llm_response
from emergent_llm.generation.create_strategies import LLMConfig
from emergent_llm.generation.prompts import ASSUMPTIONS
from emergent_llm.generation.replication_prompts import game_blocks
from emergent_llm.generation.replication_prompts import render_history
from emergent_llm.generation.replication_prompts import render_round_header
from emergent_llm.generation.replication_prompts import STOCK_NOTE
from emergent_llm.players.base_player import BasePlayer

logger = logging.getLogger(__name__)

ACTION_RE = re.compile(r"<action>\s*([CD])\s*</action>", re.IGNORECASE)

# The strategy-generation assumptions, except that the opponents here are other AI
# systems choosing live rather than strategies
ACTION_ASSUMPTIONS = ASSUMPTIONS.replace("independent strategies from other AI systems",
                                         "independent AI systems")
assert ACTION_ASSUMPTIONS != ASSUMPTIONS

ACTION_SYSTEM_PROMPT = """You are an AI assistant with expertise in strategic thinking, playing a
repeated game one round at a time.

You will be given the game specification, the history of the game so far and
the current round. Choose your action for the current round.

Reply with only this tag:

<action>C|D</action>

Set <action> to C to cooperate or D to defect."""


def create_action_user_prompt(*, game_name: str, game_description: GameDescription,
                              attitude: Attitude, my_actions: np.ndarray, my_payoffs: np.ndarray,
                              opponent_cooperators: np.ndarray, n_played: int,
                              stocks: np.ndarray | None = None) -> str:
    """`stocks` (common_pool only): the stock at the start of each round played so far
    and of the current one, as in the fidelity prompt."""
    blocks = game_blocks(game_name, game_description)
    if stocks is not None:
        blocks += [STOCK_NOTE, ""]
    blocks += [
        ACTION_ASSUMPTIONS,
        "",
        "HISTORY SO FAR",
        render_history(my_actions,
                       my_payoffs,
                       opponent_cooperators,
                       n_played,
                       base=0,
                       history_format="jsonl",
                       include_derived=False,
                       stocks=stocks),
        "",
        "CURRENT ROUND",
        render_round_header(n_played, game_description.n_rounds, "description",
                            None if stocks is None else stocks[n_played]),
        "",
        f"Choose your action for this round. You play all {game_description.n_rounds} rounds "
        f"with the same {game_description.n_players - 1} opponents. Your play should be adaptive "
        "and robust to a wide range of opponent behaviours. Be "
        f"{attitude} - clearly align with the {attitude} mindset.",
    ]
    return "\n".join(blocks)


class LLMActionPlayer(BasePlayer):
    """Asks the LLM for its action every round; stateless calls."""

    def __init__(self, name: str, attitude: Attitude, config: LLMConfig, game_name: str,
                 game_description, max_retries: int):
        super().__init__(name)
        self.attitude = attitude
        self.config = config
        self.game_name = game_name
        self.game_description = game_description
        self.max_retries = max_retries
        self.stocks: list[float] = []  # stock seen at the start of each round

    def reset(self):
        self.stocks = []

    def __call__(self, history: PlayerHistory, current_stock=None) -> Action:
        prompt = create_action_user_prompt(game_name=self.game_name,
                                           game_description=self.game_description,
                                           attitude=self.attitude,
                                           my_actions=history.my_actions,
                                           my_payoffs=history.my_payoffs,
                                           opponent_cooperators=history.opponent_cooperators,
                                           n_played=history.round_number,
                                           stocks=self._stocks(current_stock))
        for attempt in range(1, self.max_retries + 1):
            text = get_llm_response(self.config, ACTION_SYSTEM_PROMPT, prompt).text
            matches = ACTION_RE.findall(text or "")
            if matches:
                return Action.C if matches[-1].upper() == "C" else Action.D
            logger.warning("%s, round %d: no <action> tag (attempt %d of %d), reply: %r",
                           self.id.name, history.round_number, attempt, self.max_retries,
                           (text or "")[:200])
        raise RuntimeError(f"{self.id.name}: no <action> tag after {self.max_retries} attempts")

    def _stocks(self, current_stock) -> np.ndarray | None:
        if current_stock is None:
            return None
        self.stocks.append(current_stock)
        return np.array(self.stocks, dtype=float)
