"""Schelling diagrams from the saved self-play summaries (reviewer point R2.3).

Laid out like the self-play welfare figure (plot_combined_social_welfare.py):
one 1 x n_models figure per game, with every group size in each panel (colour =
group size, as in the self-play figure; solid = Collective, dashed = Selfish)
and one y-axis range for all games and group sizes. --style royal (default, the paper) makes
every figure complete; --style beamer sizes them to stack, with the header on
the first game and the x-axis label on the last.

As in a classic Schelling diagram, x is the proportion of an agent's co-players
who are Collective, and y is the mean payoff of a Collective agent (solid) or a
Selfish agent (dashed) facing that mix. The y-axis, "normalised payoff", puts
payoffs on the welfare-efficiency scale of the self-play figure, so games are
comparable: 0% and 100% are the lowest and highest possible welfare per player
(min/max_player_welfare). These are not always all-defect and all-cooperate:
in the Collective Risk game 0% is the threshold missed by one cooperator and
100% the threshold met exactly. Exploiters can exceed 100% and the exploited
fall below 0%.

Reads <results_dir>/<game>/<model>/rep*/group_<n>/mixture_tournament.json; no
games are rerun.
"""
import argparse
import math
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import PercentFormatter

from emergent_llm.common import fit_axes_height
from emergent_llm.common import row_of_panels
from emergent_llm.common import setup
from emergent_llm.tournament.results import MixtureTournamentResults
from emergent_llm.tournament.results import pretty_model

GAMES = ["public_goods", "collective_risk", "common_pool"]


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results_dir",
                        type=Path,
                        default=Path("results/self_play"),
                        help="Directory containing <game>/<model> self-play results")
    parser.add_argument("--models", nargs="+", required=True, help="Models, in column order")
    parser.add_argument("--games", nargs="+", default=GAMES, help="Games, in stacking order")
    parser.add_argument("--group_sizes", type=int, nargs="+", default=[4, 64])
    parser.add_argument("--output_dir", type=Path, default=Path("results/diagrams"))
    parser.add_argument("--style",
                        choices=["royal", "beamer"],
                        default="royal",
                        help="royal: a complete figure per game, for the paper's (a), (b), (c). "
                        "beamer: figures sized to stack, header on the first game only")
    return parser.parse_args()


def load(results_dir: Path, game: str, model: str, group_size: int) -> MixtureTournamentResults:
    dirs = sorted((results_dir / game / model).glob(f"rep*/group_{group_size}"))
    if len(dirs) != 1:
        raise FileNotFoundError(f"Expected one rep*/group_{group_size} under "
                                f"{results_dir / game / model}, found {dirs}")
    return MixtureTournamentResults.load(dirs[0])


def schelling_curves(results: MixtureTournamentResults) -> dict[str, tuple]:
    """Type -> (x, y): x = % Collective co-players, y = normalised payoff."""
    gd = results.config.game_description
    df = results.summary.results_df.sort_values("n_collective")
    # Scores are per-game totals, as are the welfare bounds.
    low = gd.min_player_welfare()
    scale = gd.max_player_welfare() - low

    # In a group with c Collective agents, a Collective agent has c - 1
    # Collective co-players and a Selfish agent has c. Matching on composition
    # (not array position) stays correct when compositions are skipped (n=256).
    collective = df.dropna(subset=["mean_collective_score"])
    selfish = df.dropna(subset=["mean_selfish_score"])
    return {
        "Collective": ((collective["n_collective"] - 1) / (gd.n_players - 1) * 100,
                       (collective["mean_collective_score"] - low) / scale),
        "Selfish": (selfish["n_collective"] / (gd.n_players - 1) * 100,
                    (selfish["mean_selfish_score"] - low) / scale),
    }


# Same colours as the group sizes in the self-play figure (n=4, 16, 64, 256)
GROUP_COLOURS = {4: "C0", 16: "C1", 64: "C2", 256: "C3"}
ATTITUDE_STYLES = {"Collective": "-", "Selfish": "--"}


def plot_game(curves: dict[int, list[dict]], models: list[str], output_file: Path,
              ylim: tuple[float, float], style: str, show_header: bool, show_xlabel: bool):
    """curves: group size -> one schelling_curves() dict per model."""
    configuration = f"{style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(models))
    if not stacked:  # royal: every figure complete
        show_header = show_xlabel = True

    for col, (ax, model) in enumerate(zip(axes, models)):
        for group_size, model_curves in curves.items():
            for attitude, (x, y) in model_curves[col].items():
                ax.plot(x,
                        y,
                        color=GROUP_COLOURS.get(group_size),
                        ls=ATTITUDE_STYLES[attitude],
                        lw=0.75)
        for level in (0, 1):
            ax.axhline(level, color="grey", alpha=0.3, lw=0.5)
        ax.set_xlim(0, 100)
        ax.set_ylim(*ylim)
        ax.xaxis.set_major_locator(MultipleLocator(25))
        if show_header:
            ax.set_title(pretty_model(model))

    axes[0].set_ylabel("Normalised\npayoff (%)" if stacked else "Normalised payoff (%)")
    axes[0].yaxis.set_major_locator(MultipleLocator(0.5))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    if show_xlabel:
        axes[len(axes) // 2].set_xlabel("Collective co-players (%)")
    if show_header:
        # Colour = group size, line style = attitude
        handles = ([Line2D([], [], color=GROUP_COLOURS.get(n), lw=0.75) for n in curves] +
                   [Line2D([], [], color="black", ls=ls, lw=0.75)
                    for ls in ATTITUDE_STYLES.values()])
        labels = [f"n={n}" for n in curves] + list(ATTITUDE_STYLES)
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

    output_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_file.with_suffix(f".{fmt}"), format=fmt)
    print(f"Saved {output_file.with_suffix(f'.{fmt}')}")
    plt.close(fig)


def main():
    args = parse_arguments()
    curves = {
        game: {
            n: [schelling_curves(load(args.results_dir, game, model, n)) for model in args.models]
            for n in args.group_sizes
        } for game in args.games
    }
    # One y-range for every game and group size, so all panels are comparable
    values = [
        y for by_size in curves.values() for per_model in by_size.values() for c in per_model
        for _, y in c.values()
    ]
    ylim = (math.floor(min(v.min() for v in values) * 4) / 4,
            math.ceil(max(v.max() for v in values) * 4) / 4)
    for i, game in enumerate(args.games):
        plot_game(curves[game],
                  args.models,
                  args.output_dir / f"schelling_{game}",
                  ylim,
                  args.style,
                  show_header=i == 0,
                  show_xlabel=i == len(args.games) - 1)


if __name__ == "__main__":
    main()
