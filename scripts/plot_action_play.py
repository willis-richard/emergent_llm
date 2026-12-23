"""Compare round-by-round LLM play with the code strategies (reviewer point R1.1).

One panel per model: welfare efficiency against the proportion of Collective
agents. The line is self-play with the code strategies (the saved self-play
summaries, n players, 95% error bars); the black line is run_action_play.py
games (mean over games, 95% error bars), drawn the same way. One figure per game. Also writes
action_play_table.txt: welfare efficiency and cooperation per composition, and the
mean absolute gap between round-by-round and code welfare efficiency (percentage
points, averaged over compositions) per model and game, and per model overall.
"""
import argparse
import json
from pathlib import Path

from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import PercentFormatter
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from emergent_llm.common import fit_axes_height
from emergent_llm.common import row_of_panels
from emergent_llm.common import setup
from emergent_llm.tournament.results import MixtureTournamentResults
from emergent_llm.tournament.results import pretty_model


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--models",
                        nargs="+",
                        required=True,
                        help="Self-play (strategy file) model names, in column order")
    parser.add_argument("--action_models",
                        nargs="+",
                        default=None,
                        help="Matching API model names used for action play "
                        "(default: same as --models)")
    parser.add_argument("--games",
                        nargs="+",
                        default=["public_goods", "collective_risk", "common_pool"])
    parser.add_argument("--n_players", type=int, default=4)
    parser.add_argument("--n_rounds", type=int, default=20)
    parser.add_argument("--output_dir", type=Path, default=Path("results/diagrams"))
    parser.add_argument("--style", choices=["royal", "beamer"], default="royal")
    return parser.parse_args()


def self_play(results_dir: Path, game: str, model: str, n: int) -> pd.DataFrame:
    """Welfare efficiency per composition from the saved self-play summary."""
    dirs = sorted((results_dir / "self_play" / game / model).glob(f"rep*/group_{n}"))
    results = MixtureTournamentResults.load(dirs[0])
    gd = results.config.game_description
    low, scale = gd.min_player_welfare(), gd.max_player_welfare() - gd.min_player_welfare()
    df = results.summary.results_df.sort_values("n_collective")
    return pd.DataFrame({
        "collective_pct": df.collective_ratio * 100,
        "efficiency": (df.mean_player_welfare - low) / scale,
        "half": 1.96 * df.sem_player_welfare / scale,
    })


def action_play(results_dir: Path, game: str, model: str, n: int, rounds: int) -> pd.DataFrame:
    """One row per action-play game."""
    path = results_dir / "action_play" / game / model / f"n{n}_r{rounds}" / "games.jsonl"
    if not path.exists():
        return pd.DataFrame()
    games = pd.DataFrame([json.loads(line) for line in path.open()])
    games["cooperation"] = [np.mean(a) for a in games.actions]
    games["collective_pct"] = games.n_collective / n * 100
    return games


def plot_game(args, game: str, action_models: list[str]) -> list[dict]:
    """One figure for `game`; returns one table row per model and composition."""
    configuration = f"{args.style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(args.models))

    rows = []
    for ax, model, action_model in zip(axes, args.models, action_models):
        code = self_play(args.results_dir, game, model, args.n_players)
        ax.errorbar(code.collective_pct,
                    code.efficiency,
                    yerr=code.half,
                    lw=0.75,
                    capsize=1,
                    elinewidth=0.8,
                    capthick=0.7,
                    label="Code strategies")
        games = action_play(args.results_dir, game, action_model, args.n_players,
                            args.n_rounds)
        if not games.empty:
            per = games.groupby("collective_pct").efficiency.agg(["mean", "std", "size"])
            ax.errorbar(per.index,
                        per["mean"],
                        yerr=1.96 * per["std"] / np.sqrt(per["size"]),
                        color="black",
                        lw=0.75,
                        capsize=1,
                        elinewidth=0.8,
                        capthick=0.7,
                        clip_on=False,
                        zorder=3,
                        label="Round-by-round LLM")
            for pct, group in games.groupby("collective_pct"):
                match = code[np.isclose(code.collective_pct, pct)]
                rows.append({
                    "game": game,
                    "model": model,
                    "collective_%": pct,
                    "games": len(group),
                    "llm_efficiency": group.efficiency.mean(),
                    "llm_cooperation": group.cooperation.mean(),
                    "code_efficiency": match.efficiency.iloc[0] if len(match) else np.nan,
                })
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 1)
        ax.xaxis.set_major_locator(MultipleLocator(25))
        ax.set_title(pretty_model(model))

    axes[0].set_ylabel("Welfare efficiency (%)")
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[len(axes) // 2].set_xlabel("Proportion of Collective agents (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles,
               labels,
               loc="outside upper center",
               ncol=len(handles),
               frameon=False,
               handletextpad=0.4,
               columnspacing=0.6,
               borderpad=0,
               borderaxespad=0.3)
    if stacked:
        fit_axes_height(fig, axes, setup(configuration)[0][1])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / f"action_play_{game}_n{args.n_players}.{fmt}"
    fig.savefig(output, format=fmt)
    plt.close(fig)
    print(f"Saved {output}")
    return rows


def main():
    args = parse_arguments()
    action_models = args.action_models or args.models
    rows = [row for game in args.games for row in plot_game(args, game, action_models)]
    if not rows:
        return
    table = pd.DataFrame(rows)
    table["gap"] = (table.llm_efficiency - table.code_efficiency).abs() * 100
    gaps = table.pivot_table("gap", "model", "game", sort=False)
    gaps["all games"] = table.groupby("model", sort=False).gap.mean()
    text = "\n".join([
        table.drop(columns="gap").set_index(["game", "model", "collective_%"]).to_string(
            float_format="{:.1%}".format),
        "",
        "Mean absolute gap, round-by-round vs code welfare efficiency (percentage points)",
        gaps.to_string(float_format="{:.1f}".format),
    ])
    print(text)
    (args.output_dir / "action_play_table.txt").write_text(text + "\n")


if __name__ == "__main__":
    main()
