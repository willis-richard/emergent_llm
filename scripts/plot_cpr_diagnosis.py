"""Figures and tables from run_cpr_diagnosis.py output (reviewer point R1.4).

Figures (one 1 x n_models figure each, colour = group size as in the self-play
figure, shaded 95% confidence band):
  cpr_stock         mean stock (fraction of capacity) after each round, from
                    capacity at round 0
  cpr_cooperation   mean fraction of the group cooperating each round
  cpr_reaction      how defection spreads after the first defection: games with
                    an early defection, aligned so that x = 0 is the first round
                    in which anyone defected; y = share of the group defecting

"Early" means before the last round: end-game defection is expected and is
excluded from the defection measures (not from stock, cooperation or welfare).

Tables (printed, and saved as cpr_tables.txt):
  - per model and group size: share of games with an early defection, share of
    the group defecting at the first defection and three rounds later, final
    stock and mean welfare efficiency
  - the strategies most often among the first defectors at --rate_group_size
  - mean welfare efficiency per variant (all / no_top / no_random), if run
  - if no_top was run: mean welfare efficiency of the `all` games by how many of
    the excluded (most frequent first defector) strategies each group contained
The variant table is also written in LaTeX, cpr_variants.tex.
"""
import argparse
import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

from emergent_llm.common import fit_axes_height
from emergent_llm.common import row_of_panels
from emergent_llm.common import setup
from emergent_llm.tournament.results import pretty_model

GROUP_COLOURS = {4: "C0", 16: "C1", 64: "C2", 256: "C3"}


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--group_sizes", type=int, nargs="+", default=[4, 16, 64, 256])
    parser.add_argument("--rate_group_size", type=int, default=64)
    parser.add_argument("--top", type=int, default=10, help="First defectors to list per model")
    parser.add_argument("--output_dir", type=Path, default=Path("results/diagrams"))
    parser.add_argument("--style", choices=["royal", "beamer"], default="royal")
    return parser.parse_args()


def load(results_dir: Path) -> tuple[pd.DataFrame, dict]:
    """One row per game, for every variant, model and group size found, and the
    strategies excluded in each (variant, model)."""
    rows, excluded = [], {}
    for path in sorted((results_dir / "cpr_diagnosis").glob("*/*_n*.json.gz")):
        model, n = path.name.removesuffix(".json.gz").rsplit("_n", 1)
        with gzip.open(path, "rt") as f:
            data = json.load(f)
        excluded[path.parent.name, model] = set(data["excluded"])
        for game in data["games"]:
            rows.append({"variant": path.parent.name, "model": model, "n": int(n), **game})
    return pd.DataFrame(rows), excluded


def mean_ci(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean over games (axis 0) and 95% confidence half-width."""
    return values.mean(axis=0), 1.96 * values.std(axis=0, ddof=1) / np.sqrt(len(values))


def plot_rounds(df: pd.DataFrame, models, group_sizes, column: str, ylabel: str, output: Path,
                style: str):
    configuration = f"{style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(models))
    for ax, model in zip(axes, models):
        for n in group_sizes:
            games = df[(df.model == model) & (df.n == n)]
            if games.empty:
                continue
            values = np.array(games[column].tolist(), dtype=float)
            if column == "cooperators":
                values = values / n
            mean, half = mean_ci(values)
            rounds = np.arange(1, values.shape[1] + 1)
            if column == "stock":  # every game starts at capacity
                mean, half = np.r_[1.0, mean], np.r_[0.0, half]
                rounds = np.r_[0, rounds]
            ax.plot(rounds, mean, color=GROUP_COLOURS.get(n), lw=0.75, label=f"n={n}")
            ax.fill_between(rounds, mean - half, mean + half, color=GROUP_COLOURS.get(n),
                            alpha=0.3, lw=0)
        ax.set_xlim(0, values.shape[1])
        ax.set_ylim(0, 1)
        ax.xaxis.set_major_locator(MultipleLocator(5))
        ax.set_title(pretty_model(model))
    axes[0].set_ylabel(ylabel)
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[len(axes) // 2].set_xlabel("Round")
    finish(fig, axes, configuration, stacked, output, fmt)


def reaction(games: pd.DataFrame, n: int, horizon: int) -> np.ndarray:
    """Share of the group defecting in the `horizon` + 1 rounds from the first
    early defection, one row per game with an early defection. Rounds after the
    second-to-last are NaN (the last round is excluded)."""
    rows = []
    for cooperators, first in zip(games.cooperators, games.first_defection_round):
        if pd.isna(first):
            continue
        defecting = 1 - np.array(cooperators[:-1], dtype=float) / n
        row = np.full(horizon + 1, np.nan)
        window = defecting[int(first):int(first) + horizon + 1]
        row[:len(window)] = window
        rows.append(row)
    return np.array(rows).reshape(-1, horizon + 1)


def plot_reaction(df: pd.DataFrame, models, group_sizes, output: Path, style: str,
                  horizon: int = 10, min_games: int = 10):
    configuration = f"{style}_self_play"
    fig, axes, fmt, stacked = row_of_panels(configuration, len(models))
    for ax, model in zip(axes, models):
        for n in group_sizes:
            rows = reaction(df[(df.model == model) & (df.n == n)], n, horizon)
            if len(rows) < min_games:  # too few games with an early defection
                continue
            count = (~np.isnan(rows)).sum(axis=0)
            mean = np.nanmean(rows, axis=0)
            half = 1.96 * np.nanstd(rows, axis=0, ddof=1) / np.sqrt(count)
            x = np.arange(horizon + 1)
            ax.plot(x, mean, color=GROUP_COLOURS.get(n), lw=0.75, label=f"n={n}")
            ax.fill_between(x, mean - half, mean + half, color=GROUP_COLOURS.get(n), alpha=0.3,
                            lw=0)
        ax.set_xlim(0, horizon)
        ax.set_ylim(0, 0.5)
        ax.xaxis.set_major_locator(MultipleLocator(2))
        ax.set_title(pretty_model(model))
    axes[0].set_ylabel("Defecting (%)")
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[len(axes) // 2].set_xlabel("Rounds since the first defection")
    finish(fig, axes, configuration, stacked, output, fmt)


def finish(fig, axes, configuration, stacked, output: Path, fmt: str):
    handles, labels = axes[0].get_legend_handles_labels()
    if handles:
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
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output.with_suffix(f".{fmt}"), format=fmt)
    print(f"Saved {output.with_suffix(f'.{fmt}')}")
    plt.close(fig)


def tables(df: pd.DataFrame, excluded: dict, models, rate_group_size: int, top: int) -> str:
    base = df[df.variant == "all"]
    out = ["Early defection and its spread, all Collective strategies (last round excluded)\n"]
    rows = []
    for (model, n), games in base.groupby(["model", "n"]):
        spread = reaction(games, n, horizon=3)
        rows.append({
            "model": model,
            "n": n,
            "early_defection": games.first_defection_round.notna().mean(),
            "defecting_at_first": spread[:, 0].mean() if len(spread) else np.nan,
            "3_rounds_later": np.nanmean(spread[:, 3]) if len(spread) else np.nan,
            "final_stock": np.mean([s[-1] for s in games.stock]),
            "efficiency": games.efficiency.mean(),
        })
    summary = pd.DataFrame(rows).set_index(["model", "n"])
    out.append(summary.to_string(float_format="{:.1%}".format))

    out.append(f"\nMost frequent first defectors (n = {rate_group_size})")
    for model in models:
        games = base[(base.model == model) & (base.n == rate_group_size)]
        if games.empty:
            continue
        played = pd.Series([s for g in games.strategies for s in g]).value_counts()
        first = pd.Series([s for g in games.first_defectors for s in g]).value_counts()
        rates = (first / played).dropna().sort_values(ascending=False)
        table = pd.DataFrame({"rate": rates, "first": first, "played": played}).loc[rates.index]
        out.append(f"\n{pretty_model(model)}: games with an early defection "
                   f"{games.first_defection_round.notna().mean():.0%}\n")
        out.append(table.head(top).to_string(float_format="{:.2f}".format))

    if df.variant.nunique() > 1:
        out.append("\nMean welfare efficiency by variant\n")
        variants = df.groupby(["model", "n", "variant"]).efficiency.mean().unstack("variant")
        out.append(variants.to_string(float_format="{:.1%}".format))

    # How welfare falls with the number of trigger strategies a group contains
    top_variants = sorted({v for v, _ in excluded if v.startswith("no_top")})
    if top_variants:
        out.append(f"\nMean welfare efficiency by number of {top_variants[0]} excluded "
                   "strategies in the group (`all` games; share of games in brackets)\n")
        rows = []
        for model in models:
            triggers = excluded.get((top_variants[0], model), set())
            games = base[base.model == model]
            count = games.strategies.apply(lambda s: min(len(triggers & set(s)), 2))
            for n, group in games.groupby("n"):
                k = count[group.index]
                rows.append({"model": model, "n": n, **{
                    label: f"{group.efficiency[k == c].mean():.0%} ({(k == c).mean():.0%})"
                    for c, label in ((0, "none"), (1, "one"), (2, "two+")) if (k == c).any()
                }})
        out.append(pd.DataFrame(rows).set_index(["model", "n"]).fillna("").to_string())
    return "\n".join(out) + "\n"


VARIANT_LABELS = {"all": "All strategies", "no_top": "Top 5\\% removed",
                  "no_random": "Random 5\\% removed"}


def latex_variants(df: pd.DataFrame, models) -> str:
    """Mean welfare efficiency (standard error) per model, variant and group size,
    in the style of the other generated tables."""
    variants = sorted(df.variant.unique(), key=lambda v: list(VARIANT_LABELS).index(
        next((k for k in VARIANT_LABELS if v.startswith(k)), "all")))
    sizes = sorted(df.n.unique())
    lines = [
        r"\begin{table}[t]",
        r"\caption{Mean welfare efficiency of all-Collective Common Pool Resource groups, "
        r"with all strategies, without the 5\% most frequent first defectors, and without "
        r"5\% chosen at random.}",
        r"\centering",
        r"\begin{tabular}{ll|" + "c" * len(sizes) + "}",
        r"\toprule",
        r"Model & Strategies & \multicolumn{" + str(len(sizes)) + r"}{c}{Group size} \\",
        r" & & " + " & ".join(str(n) for n in sizes) + r" \\",
    ]
    for model in models:
        lines.append(r"\midrule")
        for i, variant in enumerate(variants):
            cells = []
            for n in sizes:
                e = df[(df.model == model) & (df.variant == variant) & (df.n == n)].efficiency
                cells.append(f"{100 * e.mean():.0f}({100 * e.sem():.0f})\\%" if len(e) else "")
            label = next(v for k, v in VARIANT_LABELS.items() if variant.startswith(k))
            first = (r"\multirow{" + str(len(variants)) + "}{*}{" + pretty_model(model) + "}"
                     if i == 0 else "")
            lines.append(f"{first} & {label} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\label{table:cpr_variants}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def main():
    args = parse_arguments()
    df, excluded = load(args.results_dir)
    base = df[df.variant == "all"]
    plot_rounds(base, args.models, args.group_sizes, "stock", "Stock (% of capacity)",
                args.output_dir / "cpr_stock", args.style)
    plot_rounds(base, args.models, args.group_sizes, "cooperators", "Cooperating (%)",
                args.output_dir / "cpr_cooperation", args.style)
    plot_reaction(base, args.models, args.group_sizes, args.output_dir / "cpr_reaction",
                  args.style)

    text = tables(df, excluded, args.models, args.rate_group_size, args.top)
    print(text)
    (args.output_dir / "cpr_tables.txt").write_text(text)
    if df.variant.nunique() > 1:
        (args.output_dir / "cpr_variants.tex").write_text(latex_variants(df, args.models))


if __name__ == "__main__":
    main()
