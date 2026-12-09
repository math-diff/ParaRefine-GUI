"""Shared look of the ParaRefine-GUI analysis figures.

The figures follow the figures of the ParaRefine-GUI paper: a short bold title above each panel, bold panel
letters (A, B, ...) at the top left, axis titles with units, no figure title and no gridlines. Every figure is
written as PNG and as PDF (vector) next to the data, unless another path is given.
"""
import io
import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator

FONTS = {"title": 22, "label": 20, "ticks": 18, "legend": 16, "panel": 30, "note": 16}
PANEL_FAMILY = ["Arial", "Liberation Sans", "DejaVu Sans"]
LINE = {"linewidth": 2.2, "markersize": 9, "markeredgecolor": "white", "markeredgewidth": 0.8}
PANEL_COLORS = ["blue", "green", "red", "purple"]
RUN_STYLES = [("blue", "s"), ("red", "^"), ("green", "o"), ("purple", "D"), ("darkorange", "v"), ("teal", "P")]
EXPERIMENT_STYLE = {"color": "black", "linestyle": "--", "marker": "o", "markersize": 5, "linewidth": 2.0}
GRID_ADJUST = {"left": 0.09, "right": 0.98, "bottom": 0.08, "top": 0.93, "hspace": 0.42, "wspace": 0.30}
PANEL_LETTER_XY = (-0.19, 1.04)
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DPI = 300
FORMATS = ("png", "pdf")


def split_paths(value):
    """One or more file paths, given as a list or as one string separated by ';'."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = str(value).split(";")
    return [str(item).strip() for item in items if str(item).strip()]


def read_table(path):
    """Whitespace-separated table with a header line; separator lines of dashes are skipped."""
    with open(path, encoding="utf-8") as handle:
        lines = [line for line in handle if line.strip() and not set(line.strip()) <= set("-=")]
    if not lines:
        raise ValueError("%s is empty" % path)
    return pd.read_csv(io.StringIO("".join(lines)), sep=r"\s+")


def new_grid(nrows=2, ncols=2, figsize=None, adjust=None):
    """Panels laid out like the 2 x 2 figures of the paper (14 x 12 in)."""
    if figsize is None:
        figsize = (7.0 * ncols, 6.0 * nrows)
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, squeeze=False)
    fig.subplots_adjust(**(GRID_ADJUST if adjust is None else adjust))
    return fig, axes


def style_axis(ax, title=None, xlabel=None, ylabel=None):
    ax.set_facecolor("white")
    if title is not None:
        ax.set_title(title, fontsize=FONTS["title"], fontweight="bold", pad=10)
    if xlabel is not None:
        ax.set_xlabel(xlabel, fontsize=FONTS["label"])
    if ylabel is not None:
        ax.set_ylabel(ylabel, fontsize=FONTS["label"])
    ax.tick_params(axis="both", which="major", labelsize=FONTS["ticks"], pad=6)
    ax.grid(False)


def integer_ticks(start, end, max_ticks=10):
    start, end = int(start), int(end)
    if start == end:
        return [start]
    steps = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 100]
    raw = max(1, (end - start + max_ticks - 2) // (max_ticks - 1))
    step = next((item for item in steps if item >= raw), raw)
    return list(range(start, end + 1, step))


def iteration_axis(ax, iterations, pad=0.0):
    """Integer iteration ticks. pad=0 lets the axis end at the first and last iteration, as in the score and RMSD
    figures; a small pad (0.02) keeps the end markers whole, as in the liquid-property figure."""
    values = [int(value) for value in iterations]
    start, end = min(values), max(values)
    ax.set_xticks(integer_ticks(start, end))
    if end == start:
        ax.set_xlim(start - 0.5, end + 0.5)
    elif pad:
        span = end - start
        ax.set_xlim(start - pad * span, end + pad * span)
    else:
        ax.set_xlim(start, end)
    ax.margins(y=0.12)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=4, steps=[1, 2, 2.5, 5, 10]))


def panel_letters(axes, xy=PANEL_LETTER_XY, fontsize=None):
    for letter, ax in zip(LETTERS, axes):
        ax.text(xy[0], xy[1], letter, transform=ax.transAxes, fontsize=fontsize or FONTS["panel"],
                fontweight="bold", fontfamily=PANEL_FAMILY, va="bottom", ha="left")


def save(fig, path, formats=FORMATS, dpi=DPI):
    """Write the figure in every format; the PNG path (first format) is returned first."""
    base, _ = os.path.splitext(path)
    paths = []
    for fmt in formats:
        target = base + "." + fmt
        fig.savefig(target, dpi=dpi, bbox_inches="tight")
        paths.append(target)
    return paths


def finish(fig, path, show=True, return_figure=False, formats=FORMATS, dpi=DPI):
    paths = save(fig, path, formats, dpi)
    print("Figure saved: " + ", ".join(paths))
    if show:
        plt.show()
    elif not return_figure:
        plt.close(fig)
    if return_figure:
        return paths[0], fig
    return paths[0]
