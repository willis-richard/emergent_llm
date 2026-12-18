"""Combine social welfare diagrams from multiple BatchMixtureTournamentResults
into a 1xN figure with a shared y-axis. Loops over all games found under
<results_dir>/<game>/<model>, producing one figure per game.

--style royal (default, the paper): every figure is complete, with titles,
legend and axis labels, so each can be a separate (a), (b), (c).
--style beamer (slides): every figure's axes are sized to the same height, so
the figures stack; the first game gets titles and legend, the last game the
x-axis label."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import PercentFormatter

from emergent_llm.common import fit_axes_height
from emergent_llm.common import row_of_panels
from emergent_llm.common import setup
from emergent_llm.tournament.results import BatchMixtureTournamentResults
from emergent_llm.tournament.results import plot_welfare_curves
from emergent_llm.tournament.results import pretty_model


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Combine social welfare diagrams across models, per game")
    parser.add_argument("--results_dir",
                        type=Path,
                        help="Top-level dir containing <game>/<model> subdirs")
    parser.add_argument("--games",
                        nargs="+",
                        default=None,
                        help="Games to include, in row order; defaults to all subdirs")
    parser.add_argument("--models",
                        nargs="+",
                        default=None,
                        help="Model order; defaults to alphabetical discovery")
    parser.add_argument("--output_dir", type=Path, default=Path("figures"))
    parser.add_argument("--style",
                        choices=["royal", "beamer"],
                        default="royal",
                        help="royal: a complete figure per game, for the paper's (a), (b), (c). "
                        "beamer: figures sized to stack, header on the first game only")
    parser.add_argument("--panels",
                        choices=["models", "games"],
                        default="models",
                        help="models: one figure per game, a panel per model (self-play). "
                        "games: one figure, a panel per game, for a results dir holding a "
                        "single (e.g. pooled cross-play) model")
    parser.add_argument("--n_se",
                        type=float,
                        default=1.96,
                        help="Error bar half-width in SEs of the mean")
    return parser.parse_args()


def find_results_dir(model_dir: Path) -> Path | None:
    """Return the dir containing batch_mixture results, searching recursively.
    Picks the alphabetically first match if multiple (e.g. rep100 vs rep200)."""
    fname = BatchMixtureTournamentResults.FILENAME
    for ext in (".json", ".json.gz"):
        matches = sorted(model_dir.rglob(f"{fname}{ext}"))
        if matches:
            return matches[0].parent
    return None


def discover_models(game_dir: Path) -> list[str]:
    """Return model subdirs that contain a batch_mixture results file
    anywhere underneath them."""
    return sorted(
        d.name for d in game_dir.iterdir() if d.is_dir() and find_results_dir(d) is not None)


def plot_combined(results_list: list[BatchMixtureTournamentResults],
                  game_name: str,
                  output_path: Path,
                  style: str = "royal",
                  n_se: float = 1.96,
                  show_header: bool = True,
                  show_xlabel: bool = True,
                  titles: list[str] | None = None) -> Path:
    configuration = f"{style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(results_list))
    if not stacked:  # royal: every figure complete
        show_header = show_xlabel = True

    handles, labels = None, None
    for i, (ax, results) in enumerate(zip(axes, results_list)):
        plot_welfare_curves(ax, results, n_se=n_se)

        ax.set_xlim(0, 100)
        ax.set_ylim(0, 1)
        if show_header:
            ax.set_title(titles[i] if titles else pretty_model(results.config.model_name))

        if handles is None:
            handles, labels = ax.get_legend_handles_labels()
            # Plain lines (large n) are listed before error-bar series; order by n
            order = sorted(range(len(labels)), key=lambda i: int(labels[i].split('=')[1]))
            handles, labels = [handles[i] for i in order], [labels[i] for i in order]

    for ax in axes:
        ax.xaxis.set_major_locator(MultipleLocator(25))
    axes[0].set_ylabel('Welfare\nefficiency (%)' if stacked else 'Welfare efficiency (%)')
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    if show_xlabel:
        # Middle panel; axes[1] IndexErrors when only one model is discovered.
        axes[len(axes) // 2].set_xlabel('Proportion of Collective prompts (%)')

    if show_header:
        fig.legend(handles,
                   labels,
                   loc='outside upper center',
                   ncol=len(handles),
                   frameon=False,
                   handletextpad=0.4,
                   columnspacing=0.6,
                   borderpad=0,
                   borderaxespad=0.3)

    if stacked:
        fit_axes_height(fig, axes, setup(configuration)[0][1])

    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    output_file = (output_path / game_name).with_suffix(f".{fmt}")
    fig.savefig(output_file, format=fmt)
    plt.close(fig)
    return output_file


GAME_TITLES = {
    "public_goods": "Public Goods Game",
    "collective_risk": "Collective Risk Dilemma",
    "common_pool": "Common Pool Resource",
}


def plot_by_game(args, games: list[str]):
    """One figure with a panel per game, for a single model (e.g. pooled cross-play)."""
    results_list, titles = [], []
    for game in games:
        models = args.models or discover_models(args.results_dir / game)
        if len(models) != 1:
            raise ValueError(f"--panels games needs one model per game, found {models} "
                             f"under {args.results_dir / game}")
        results_list.append(
            BatchMixtureTournamentResults.load(find_results_dir(args.results_dir / game /
                                                                models[0])))
        titles.append(GAME_TITLES.get(game, game))
    output_file = plot_combined(results_list,
                                "by_game",
                                args.output_dir,
                                style=args.style,
                                n_se=args.n_se,
                                titles=titles)
    print(f"Saved {output_file}")


def main():
    args = parse_arguments()

    if args.games is not None:
        games = args.games
    else:
        games = sorted(d.name for d in args.results_dir.iterdir() if d.is_dir())

    if args.panels == "games":
        plot_by_game(args, games)
        return

    if args.panels == "games":
        plot_by_game(args, games)
        return

    for i, game in enumerate(games):
        game_dir = args.results_dir / game
        if not game_dir.is_dir():
            print(f"Skipping {game}: not a directory")
            continue

        models = args.models or discover_models(game_dir)
        if not models:
            print(f"Skipping {game}: no model results found")
            continue

        results_list = []
        for m in models:
            rdir = find_results_dir(game_dir / m)
            if rdir is None:
                print(f"  No results found for {m}, skipping")
                continue
            results_list.append(BatchMixtureTournamentResults.load(rdir))
        if not results_list:
            continue

        output_file = plot_combined(results_list,
                                    game,
                                    args.output_dir,
                                    style=args.style,
                                    n_se=args.n_se,
                                    show_header=i == 0,
                                    show_xlabel=i == len(games) - 1)
        worst = max(r.max_welfare_se() for r in results_list)
        print(f"Saved {game}: {output_file}  (max SE = {worst:.4f})")


if __name__ == "__main__":
    main()
