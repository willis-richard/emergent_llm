import matplotlib
import matplotlib.pyplot as plt


def setup(configuration: str) -> tuple[tuple[float, float], str, float]:
    matplotlib.use('Agg')

    # find by compiling with \the\textwidth
    royal_width = 384.1122 / 72.27
    beamer_width = (344.19536 / 72.27) * 0.975
    royal_format = 'png'
    beamer_format = 'svg'
    royal_font = 9.
    beamer_font = 8.

    if configuration == 'aamas_self_play_single':
        FIGSIZE, SIZE, FORMAT = (2.7, 1.5), 7., 'svg'
    elif configuration == 'aamas_self_play':
        FIGSIZE, SIZE, FORMAT = (8.2, 1.5), 7., 'svg'
    elif configuration == 'royal_self_play':
        FIGSIZE, SIZE, FORMAT = (royal_width, 1.5), royal_font, royal_format
    elif configuration == 'beamer_self_play':
        FIGSIZE, SIZE, FORMAT = (beamer_width, 0.51), beamer_font, beamer_format
    elif configuration == 'aamas_pca':
        FIGSIZE, SIZE, FORMAT = (8.2, 4), 7., 'svg'
    elif configuration == 'royal_pca':
        FIGSIZE, SIZE, FORMAT = (royal_width, 4), royal_font, royal_format
    elif configuration == 'beamer_pca':
        FIGSIZE, SIZE, FORMAT = (beamer_width, 3.2), beamer_font, 'svg'
    elif configuration == 'poster_pca':
        FIGSIZE, SIZE, FORMAT = (13.5, 7.5), 27., 'svg'
    elif configuration == 'aamas_cooperation':
        FIGSIZE, SIZE, FORMAT = (7, 1.5), 7., 'svg'
    elif configuration == 'royal_cooperation':
        FIGSIZE, SIZE, FORMAT = (royal_width, 1.7), royal_font, royal_format
    elif configuration == 'beamer_cooperation':
        FIGSIZE, SIZE, FORMAT = (beamer_width, 1.5), beamer_font, beamer_format
    elif configuration == 'viewing':
        FIGSIZE, SIZE, FORMAT = (7, 4), 8., 'svg'
    else:
        assert False, f"Unknown configuration: {configuration}"

    plt.rcParams.update({
        'font.size': SIZE,
        'axes.titlesize': 'medium',
        'axes.labelsize': 'medium',
        'figure.titlesize': 'medium',
        'figure.labelsize': 'medium',
        'xtick.labelsize': 'small',
        'ytick.labelsize': 'small',
        'legend.fontsize': 'medium',
        'legend.columnspacing': 0.3,
        'legend.handletextpad': 0.1,
        'lines.markersize': SIZE / 4,
        'axes.linewidth': 0.5,
        'savefig.bbox': 'tight',
        'figure.constrained_layout.use': True,
        'savefig.pad_inches': 0.02,
    })

    if 'royal' in configuration:
        plt.rcParams.update({
            'ps.fonttype': 42,  # no Type 3 fonts
            'pdf.fonttype': 42,
            'font.family': 'serif',
            'font.serif': ['Times New Roman', 'Times', 'STIXGeneral'],
            'mathtext.fontset': 'stix',  # Times-like maths
            "savefig.dpi": 600,
        })
    elif 'beamer' in configuration:
        plt.rcParams.update({
            'font.family': 'CMU Sans Serif',
            'mathtext.fontset': 'custom',
            'mathtext.rm': 'CMU Sans Serif',
            'mathtext.it': 'CMU Sans Serif:italic',
            'mathtext.bf': 'CMU Sans Serif:bold',
        })

    return FIGSIZE, FORMAT, SIZE


def row_of_panels(configuration: str, n_panels: int):
    """1 x n_panels figure sharing the y-axis, in one of two layouts.

    royal_*: setup()'s size is the whole figure, and each figure is complete
    (titles, legend, axis labels), as the paper needs separate (a), (b), (c).
    beamer_*: setup()'s height is the axes height, so figures for different
    games stack with aligned axes; call fit_axes_height() once plotted, and
    only show the header on the first figure and the x label on the last.

    Returns (fig, axes, format, stacked).
    """
    figsize, fmt, _ = setup(configuration)
    stacked = configuration.startswith('beamer')
    # Stacked: start tall enough that constrained layout doesn't collapse;
    # fit_axes_height() shrinks it.
    size = (figsize[0], figsize[1] + 1.5) if stacked else figsize
    fig, axes = plt.subplots(1, n_panels, figsize=size, facecolor='white', sharey=True,
                             squeeze=False)
    # Gap between panels (fraction of figure width); gridspec wspace is
    # ignored under constrained layout.
    fig.get_layout_engine().set(wspace=0.02)
    return fig, axes[0], fmt, stacked


def fit_axes_height(fig, axes, axes_height: float) -> None:
    """Resize the figure so the axes are axes_height inches tall.

    Constrained-layout margins are fixed in inches, so adjusting the figure
    height by the shortfall converges in one or two steps."""
    for _ in range(10):
        fig.canvas.draw()  # forces constrained layout to run
        diff = axes_height - axes[0].get_position().height * fig.get_figheight()
        if abs(diff) < 1e-3:
            return
        fig.set_figheight(fig.get_figheight() + diff)
    print(f"Warning: axes height did not converge to {axes_height:.3f} in")
