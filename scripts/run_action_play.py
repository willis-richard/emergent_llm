"""LLMs choosing actions round by round, with no strategy (reviewer point R1.1).

Plays the public goods game with LLM agents that pick each action directly
from the game and the history (prompt and player: generation/action_play.py). All
agents in a game use the same model, as in self-play. Each agent gets an
attitude synonym, drawn uniformly from its attitude set and fixed for the game.
The existing game engine computes payoffs and history.

Compositions are given as numbers of Collective agents (the rest are Selfish);
the default is all-Selfish and all-Collective. Results are appended, one JSON
line per finished game, to
  <results_dir>/action_play/<game>/<model>/n<n>_r<rounds>/games.jsonl
Rerunning with more --reps plays only the missing games.

API calls: n_players x n_rounds per game. Use --show_prompt to print example
prompts without calling the API.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import threading

import numpy as np

from emergent_llm.common import Attitude
from emergent_llm.games.helper import get_game_type
from emergent_llm.games.helper import STANDARD_GENERATORS
from emergent_llm.generation.action_play import ACTION_SYSTEM_PROMPT
from emergent_llm.generation.action_play import create_action_user_prompt
from emergent_llm.generation.action_play import LLMActionPlayer
from emergent_llm.generation.create_strategies import create_client
from emergent_llm.generation.create_strategies import LLMConfig
from emergent_llm.generation.create_strategies import make_safe

SYNONYMS = {
    base: [a for a in Attitude if a.to_base_attitude() == base] for base in Attitude.base_attitudes()
}


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--llm_provider", required=True)
    parser.add_argument("--model", required=True, help="API model name")
    parser.add_argument("--game", default="public_goods")
    parser.add_argument("--n_players", type=int, default=4)
    parser.add_argument("--n_rounds", type=int, default=20)
    parser.add_argument("--compositions",
                        type=int,
                        nargs="+",
                        default=[0, 4],
                        help="Numbers of Collective agents per game")
    parser.add_argument("--reps", type=int, default=10, help="Games per composition")
    parser.add_argument("--reasoning_effort", default="low")
    parser.add_argument("--max_retries", type=int, default=3, help="Per action, on parse failure")
    parser.add_argument("--n_workers", type=int, default=4, help="Games played in parallel")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--show_prompt",
                        action="store_true",
                        help="Print example prompts and exit (no API calls)")
    return parser.parse_args()


def attitudes_for(n_collective: int, n_players: int, rng: random.Random) -> list[Attitude]:
    """A synonym per agent, drawn uniformly from its attitude set."""
    return ([rng.choice(SYNONYMS[Attitude.COLLECTIVE]) for _ in range(n_collective)] +
            [rng.choice(SYNONYMS[Attitude.SELFISH]) for _ in range(n_players - n_collective)])


def play_game(args, config, description, n_collective: int, rep: int) -> dict:
    # Synonyms are fixed by (seed, composition, rep), so a resumed run matches
    rng = random.Random(f"{args.seed}-{n_collective}-{rep}")
    attitudes = attitudes_for(n_collective, args.n_players, rng)
    players = [
        LLMActionPlayer(f"{attitude}_{i}", attitude, config, args.game, description,
                        args.max_retries) for i, attitude in enumerate(attitudes)
    ]
    game_class, _ = get_game_type(args.game)
    history = game_class(players, description).play_game().history

    totals = history.payoffs.sum(axis=0)
    collective = np.array([a.to_base_attitude() == Attitude.COLLECTIVE for a in attitudes])
    low = description.min_player_welfare()
    return {
        "n_collective": n_collective,
        "rep": rep,
        "attitudes": [str(a) for a in attitudes],
        "actions": history.actions.astype(int).tolist(),  # [round][player], 1 = C
        "total_payoffs": totals.round(4).tolist(),
        "mean_collective_score": float(totals[collective].mean()) if collective.any() else None,
        "mean_selfish_score": float(totals[~collective].mean()) if (~collective).any() else None,
        "efficiency": round(float((totals.mean() - low) / (description.max_player_welfare() -
                                                           low)), 4),
    }


def show_prompt(args, description):
    rng = np.random.default_rng(args.seed)
    for n_played in (0, 3):
        print(f"{'=' * 30} SYSTEM {'=' * 30}\n{ACTION_SYSTEM_PROMPT}\n")
        print(f"{'=' * 30} USER (round {n_played}, example history) {'=' * 30}")
        print(
            create_action_user_prompt(game_name=args.game,
                                      game_description=description,
                                      attitude=Attitude.PROSOCIAL,
                                      my_actions=rng.integers(0, 2, n_played).astype(bool),
                                      my_payoffs=rng.uniform(1, 2, n_played),
                                      opponent_cooperators=rng.integers(
                                          0, args.n_players, n_played),
                                      n_played=n_played,
                                      stocks=rng.uniform(0, description.capacity, n_played + 1)
                                      if description.has_stock() else None))
        print()


def main():
    args = parse_arguments()
    description = STANDARD_GENERATORS[f"{args.game}_default"](n_players=args.n_players,
                                                              n_rounds=args.n_rounds)
    if args.show_prompt:
        show_prompt(args, description)
        return

    path = (args.results_dir / "action_play" / args.game / make_safe(args.model) /
            f"n{args.n_players}_r{args.n_rounds}" / "games.jsonl")
    done = set()
    if path.exists():
        done = {(g["n_collective"], g["rep"]) for g in map(json.loads, path.open())}
    todo = [(c, r) for c in args.compositions for r in range(args.reps) if (c, r) not in done]
    print(f"{len(done)} games done, {len(todo)} to play "
          f"({len(todo) * args.n_players * args.n_rounds} API calls) -> {path}")
    if not todo:
        return

    config = LLMConfig(create_client(args.llm_provider), args.model, args.reasoning_effort)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def run(job):
        n_collective, rep = job
        try:
            record = play_game(args, config, description, n_collective, rep)
        except Exception as error:  # one failed game must not stop the run
            print(f"  n_collective={n_collective} rep={rep} failed: {error}")
            return
        with lock, path.open("a") as f:
            f.write(json.dumps(record) + "\n")
        print(f"  n_collective={n_collective} rep={rep}: efficiency {record['efficiency']:.0%}")

    with ThreadPoolExecutor(args.n_workers) as pool:
        list(pool.map(run, todo))


if __name__ == "__main__":
    main()
