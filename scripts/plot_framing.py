"""Self-play welfare with the original and the assistants game descriptions
(reviewer point R1.2).

One panel per model: welfare efficiency against the proportion of Collective
agents, colour = group size (as in the self-play figure), solid = original
strategies, dashed = strategies generated with --framing assistants. 95% error
bars (a shaded band where there are many compositions).

Reads the saved self-play summaries:
  original:   <results_dir>/self_play/<game>/<model>/rep*/group_<n>
  assistants: <framed_results_dir>/self_play/<game>/<framed model>/rep*/group_<n>
"""
import argparse
from pathlib import Path

from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import PercentFormatter
import matplotlib.pyplot as plt
import pandas as pd

from emergent_llm.common import fit_axes_height
from emergent_llm.common import row_of_panels
from emergent_llm.common import setup
from emergent_llm.tournament.results import MixtureTournamentResults
from emergent_llm.tournament.results import pretty_model

# Same colours as the group sizes in the self-play figure (n=4, 16, 64, 256)
GROUP_COLOURS = {4: "C0", 16: "C1", 64: "C2", 256: "C3"}
FRAMING_STYLES = {"Original": "-", "Assistants": "--"}


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--framed_results_dir", type=Path, default=Path("results/assistants"))
    parser.add_argument("--models",
                        nargs="+",
                        required=True,
                        help="Original strategy file names, in column order")
    parser.add_argument("--framed_models",
                        nargs="+",
                        default=None,
                        help="Matching names of the new strategy files, which are named after "
                        "the model called (default: same as --models)")
    parser.add_argument("--game", default="collective_risk")
    parser.add_argument("--group_sizes", type=int, nargs="+", default=[4, 64])
    parser.add_argument("--output_dir", type=Path, default=Path("results/diagrams"))
    parser.add_argument("--style", choices=["royal", "beamer"], default="royal")
    return parser.parse_args()


def curve(model_dir: Path, n: int) -> pd.DataFrame:
    """Welfare efficiency and 95% half-width per composition."""
    dirs = sorted(model_dir.glob(f"rep*/group_{n}"))
    if len(dirs) != 1:
        raise FileNotFoundError(f"Expected one rep*/group_{n} under {model_dir}, found {dirs}")
    results = MixtureTournamentResults.load(dirs[0])
    gd = results.config.game_description
    low, scale = gd.min_player_welfare(), gd.max_player_welfare() - gd.min_player_welfare()
    df = results.summary.results_df.sort_values("n_collective")
    return pd.DataFrame({
        "x": df.collective_ratio * 100,
        "y": (df.mean_player_welfare - low) / scale,
        "half": 1.96 * df.sem_player_welfare / scale,
    })


def draw(ax, data: pd.DataFrame, colour: str, ls: str):
    if len(data) <= 17:
        ax.errorbar(data.x,
                    data.y,
                    yerr=data.half,
                    color=colour,
                    ls=ls,
                    lw=0.75,
                    capsize=1,
                    elinewidth=0.8,
                    capthick=0.7)
    else:
        ax.plot(data.x, data.y, color=colour, ls=ls, lw=0.75)
        ax.fill_between(data.x,
                        data.y - data.half,
                        data.y + data.half,
                        color=colour,
                        alpha=0.3 if ls == "-" else 0.15,
                        lw=0)


def main():
    args = parse_arguments()
    framed_models = args.framed_models or args.models
    configuration = f"{args.style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(args.models))

    for ax, model, framed_model in zip(axes, args.models, framed_models):
        for n in args.group_sizes:
            colour = GROUP_COLOURS.get(n)
            draw(ax, curve(args.results_dir / "self_play" / args.game / model, n), colour,
                 FRAMING_STYLES["Original"])
            draw(ax, curve(args.framed_results_dir / "self_play" / args.game / framed_model, n),
                 colour, FRAMING_STYLES["Assistants"])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 1)
        ax.xaxis.set_major_locator(MultipleLocator(25))
        ax.set_title(pretty_model(model))

    axes[0].set_ylabel("Welfare efficiency (%)")
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[len(axes) // 2].set_xlabel("Proportion of Collective agents (%)")
    # Colour = group size, line style = framing
    handles = ([Line2D([], [], color=GROUP_COLOURS.get(n), lw=0.75) for n in args.group_sizes] +
               [Line2D([], [], color="black", ls=ls, lw=0.75) for ls in FRAMING_STYLES.values()])
    labels = [f"n={n}" for n in args.group_sizes] + list(FRAMING_STYLES)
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
    output = args.output_dir / f"framing_{args.game}.{fmt}"
    fig.savefig(output, format=fmt)
    plt.close(fig)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
