"""Run all-Collective Common Pool groups and record each game (reviewer point R1.4).

Why do all-Collective Gemini groups reach only ~50% welfare efficiency at n = 64?
The self-play results keep only per-composition summaries, so this reruns the
all-Collective composition (the same random draw of n Collective strategies per
game as the self-play sampler) and saves a small record per game:

- stock after each round (after regrowth; it starts at capacity, and the last
  value is what is left at the end), and the number of cooperators each round
- welfare efficiency of the game
- the first round in which anyone defected, and which strategies did, ignoring
  the last round (end-game defection is expected and not what we look for)

No API calls. Output: <results_dir>/cpr_diagnosis/<variant>/<model>_n<n>.json.gz,
one file per model and group size. Existing files are kept, so an interrupted
run resumes.

Variants (step 3, testing whether a few strategies trigger the collapse):
  all                  every Collective strategy (the default)
  --exclude_top F      drop the fraction F of strategies with the highest
                       first-defector rate in the `all` runs at --rate_group_size
  --exclude_random F   control: drop the same number of strategies at random
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import random
import sys

import numpy as np

from emergent_llm.games import CommonPoolGame
from emergent_llm.games.helper import STANDARD_GENERATORS
from emergent_llm.generation import StrategyRegistry

sys.setrecursionlimit(10000)


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strategies_dir", type=Path, default=Path("strategies"))
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--group_sizes", type=int, nargs="+", default=[4, 16, 64, 256])
    parser.add_argument("--n_games", type=int, default=200, help="Games per model and size")
    parser.add_argument("--seed", type=int, default=0)
    excluded = parser.add_mutually_exclusive_group()
    excluded.add_argument("--exclude_top", type=float, metavar="F")
    excluded.add_argument("--exclude_random", type=float, metavar="F")
    parser.add_argument("--rate_group_size",
                        type=int,
                        default=64,
                        help="Group size whose `all` runs rank the first defectors")
    return parser.parse_args()


def variant_name(args) -> str:
    if args.exclude_top is not None:
        return f"no_top{args.exclude_top:g}"
    if args.exclude_random is not None:
        return f"no_random{args.exclude_random:g}"
    return "all"


def output_path(results_dir: Path, variant: str, model: str, n: int) -> Path:
    return results_dir / "cpr_diagnosis" / variant / f"{model}_n{n}.json.gz"


def load_games(path: Path) -> list[dict]:
    with gzip.open(path, "rt") as f:
        return json.load(f)["games"]


def first_defector_rates(games: list[dict]) -> dict[str, float]:
    """Strategy -> fraction of its games in which it was among the first defectors."""
    played = Counter(name for g in games for name in g["strategies"])
    first = Counter(name for g in games for name in g["first_defectors"])
    return {name: first[name] / played[name] for name in played}


def play(specs, description, rng: random.Random) -> dict:
    """One all-Collective game with a random draw of strategies."""
    n = description.n_players
    chosen = rng.sample(specs, n)
    players = [spec.create_player(f"collective_{i}", description) for i, spec in enumerate(chosen)]
    game = CommonPoolGame(players, description)
    history = game.play_game().history

    actions = history.actions  # [round, player], True = cooperate
    stock = np.array(game.stock_history)  # after each round, incl. regrowth
    defected = ~actions[:-1].all(axis=1)  # ignore the last round
    first_round = int(np.argmax(defected)) if defected.any() else None

    low = description.min_player_welfare()
    efficiency = (history.payoffs.sum(axis=0).mean() - low) / (description.max_player_welfare() -
                                                               low)
    return {
        "strategies": [spec.strategy_class.__name__ for spec in chosen],
        "stock": (stock / description.capacity).round(4).tolist(),
        "cooperators": actions.sum(axis=1).tolist(),
        "efficiency": round(float(efficiency), 4),
        "first_defection_round": first_round,
        "first_defectors": ([] if first_round is None else
                            [chosen[i].strategy_class.__name__
                             for i in np.flatnonzero(~actions[first_round])]),
    }


def main():
    args = parse_arguments()
    variant = variant_name(args)

    for model in args.models:
        collective, _ = StrategyRegistry.load_file(args.strategies_dir / "common_pool" /
                                                   f"{model}.py")
        excluded: set[str] = set()
        if variant != "all":
            fraction = args.exclude_top if args.exclude_top is not None else args.exclude_random
            n_excluded = round(fraction * len(collective))
            if args.exclude_top is not None:
                source = output_path(args.results_dir, "all", model, args.rate_group_size)
                rates = first_defector_rates(load_games(source))
                excluded = set(sorted(rates, key=rates.get, reverse=True)[:n_excluded])
            else:
                names = sorted(spec.strategy_class.__name__ for spec in collective)
                excluded = set(random.Random(args.seed).sample(names, n_excluded))
        specs = [s for s in collective if s.strategy_class.__name__ not in excluded]
        print(f"{model}: {len(specs)} Collective strategies ({len(excluded)} excluded)")

        for n in args.group_sizes:
            path = output_path(args.results_dir, variant, model, n)
            if path.exists():
                print(f"  n={n}: exists, skipping {path}")
                continue
            description = STANDARD_GENERATORS["common_pool_default"](n_players=n)
            rng = random.Random(f"{args.seed}-{model}-{n}")
            games = [play(specs, description, rng) for _ in range(args.n_games)]

            path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(path, "wt") as f:
                json.dump({"excluded": sorted(excluded), "games": games}, f)
            print(f"  n={n}: mean efficiency "
                  f"{np.mean([g['efficiency'] for g in games]):.1%}, saved {path}")


if __name__ == "__main__":
    main()
