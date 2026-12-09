"""MM - QM vibrational frequency differences per mode (paper Figure 5).

Reads vib-NNNN.data files written by the GUI (columns Mode, Reference, Calculated, Difference = Calculated -
Reference). One file gives one panel; several files, for example the first and the last iteration, are stacked
with a shared y-axis so that the remaining deviations can be compared directly.
"""
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from matplotlib.ticker import MaxNLocator

import plot_style as ps

FIRST_COLOR, LAST_COLOR = "#6B8799", "#267A77"
YLABEL = r"$\tilde{\nu}_\mathrm{MM}-\tilde{\nu}_\mathrm{QM}$ (cm$^{-1}$)"
FONTS = {"title": 11.5, "label": 10, "ticks": 9}
DPI = 600


def _load_vib_frame(file_path):
    try:
        df = ps.read_table(file_path)
    except Exception as exc:
        print(f"Could not read {file_path}: {exc}")
        return None

    df.columns = [column.strip() for column in df.columns]
    missing = [column for column in ("Mode", "Difference") if column not in df.columns]
    if missing:
        print(f"Columns missing in {file_path}: {', '.join(missing)}")
        return None

    df = df[["Mode", "Difference"]].apply(pd.to_numeric, errors="coerce").dropna()
    df["Mode"] = df["Mode"].astype(int)
    return df


def _iteration_label(path):
    match = re.search(r"(\d+)", os.path.basename(path))
    return f"Iteration {int(match.group(1))}" if match else os.path.splitext(os.path.basename(path))[0]


def _iteration_number(path):
    match = re.search(r"(\d+)", os.path.basename(path))
    return int(match.group(1)) if match else None


def _colors(count):
    if count == 1:
        return [LAST_COLOR]
    first, last = np.array(to_rgb(FIRST_COLOR)), np.array(to_rgb(LAST_COLOR))
    return [to_hex(first + (last - first) * k / (count - 1)) for k in range(count)]


def _mode_ticks(first, last):
    ticks = list(range(first, last + 1, 5))
    if ticks[-1] != last:
        if last - ticks[-1] < 3:
            ticks[-1] = last
        else:
            ticks.append(last)
    return ticks


def _build_vib_figure(frames, labels):
    count = len(frames)
    height = 3.2 if count == 1 else 0.8 + 2.3 * count
    fig, axes = plt.subplots(count, 1, figsize=(7.3, height), sharex=True, sharey=True, squeeze=False)
    axes = axes[:, 0]
    for index, (ax, df, label, color) in enumerate(zip(axes, frames, labels, _colors(count))):
        ax.bar(df["Mode"], df["Difference"], width=0.78, color=color)
        ax.axhline(0, linewidth=0.7, color="#253036")
        title = label if count == 1 else f"{ps.LETTERS[index]}    {label}"
        ax.set_title(title, loc="left", fontsize=FONTS["title"], fontweight="bold", pad=6)
        ax.set_ylabel(YLABEL, fontsize=FONTS["label"])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(labelsize=FONTS["ticks"])
        ax.grid(False)

    modes = pd.concat([df["Mode"] for df in frames])
    first, last = int(modes.min()), int(modes.max())
    values = pd.concat([df["Difference"] for df in frames])
    pad = 0.05 * max(float(values.max() - values.min()), 1.0)
    axes[0].set_ylim(min(float(values.min()) - pad, 0.0), max(float(values.max()) + pad, 0.0))
    axes[0].yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    axes[-1].set_xlim(first - 0.8, last + 0.8)
    axes[-1].set_xticks(_mode_ticks(first, last))
    axes[-1].set_xlabel("Vibrational mode index", fontsize=FONTS["label"])
    fig.align_ylabels(axes)
    fig.tight_layout(h_pad=1.6)
    return fig


def plot_difference_bar(file_path, output_image_path, show=True, return_figure=False):
    """file_path: one vib-NNNN.data file, a list of them, or several joined with ';'."""
    paths = ps.split_paths(file_path)
    if not paths:
        print("No vibration file given.")
        return None
    if all(_iteration_number(path) is not None for path in paths):
        paths = sorted(paths, key=_iteration_number)

    frames = []
    for path in paths:
        df = _load_vib_frame(path)
        if df is None:
            return None
        frames.append(df)

    fig = _build_vib_figure(frames, [_iteration_label(path) for path in paths])
    return ps.finish(fig, output_image_path, show, return_figure, dpi=DPI)


if __name__ == "__main__":
    target_file = "vib-0000.data"
    if os.path.exists(target_file):
        output_file = f"vib-difference-{os.path.splitext(os.path.basename(target_file))[0].split('-')[-1]}.png"
        plot_difference_bar(target_file, output_file)
    else:
        print(f"File not found: {target_file}")
