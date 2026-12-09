"""Optimization progress (paper Figures 3 and 6).

Objective target term, regularization, total objective and gradient norm against iteration, read from the
score-NNNN.data files that the GUI writes during bonded, dihedral and liquid (LJ / charge) fits.
"""
import os

import pandas as pd

import plot_style as ps

COLUMN_ALIASES = {
    "Iter": "Iteration",
    "|grad|": "Gradient",
    "|gradient|": "Gradient",
    "Grad": "Gradient",
    "Reg": "Regularization",
    "LiqLiq": "Target",
}
PANELS = [("Target", "blue"), ("Regularization", "green"), ("Total", "red"), ("Gradient", "purple")]


def _load_score_frame(filename):
    try:
        df = ps.read_table(filename)
    except Exception as exc:
        print(f"Could not read {filename}: {exc}")
        return None

    df = df.rename(columns=COLUMN_ALIASES)
    if "Target" not in df.columns:
        parts = [column for column in ("ligand_optgeo", "ligand_vib") if column in df.columns]
        if parts:
            df["Target"] = df[parts].apply(pd.to_numeric, errors="coerce").sum(axis=1)

    if "Iteration" not in df.columns:
        print(f"No iteration column (Iter or Iteration) in {filename}.")
        return None

    for column in df.columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")  # "N/A" gradients become gaps
    df = df.dropna(subset=["Iteration"])
    df["Iteration"] = df["Iteration"].astype(int)
    return df


def _build_score_figure(df, source_name=None):
    fig, axes = ps.new_grid(2, 2)
    for ax, (column, color) in zip(axes.flat, PANELS):
        ps.style_axis(ax, title=column, xlabel="Iteration", ylabel="Value")
        if column in df.columns and df[column].notna().any():
            ax.plot(df["Iteration"], df[column], color=color, marker="o", markerfacecolor=color, **ps.LINE)
        else:
            ax.text(0.5, 0.5, f"{column} not found", ha="center", va="center", color="gray",
                    fontsize=ps.FONTS["note"], transform=ax.transAxes)
        ps.iteration_axis(ax, df["Iteration"])
    ps.panel_letters(axes.flat)
    return fig


def plot_and_save(filename, show=True, return_figure=False, output_filename=None):
    df = _load_score_frame(filename)
    if df is None:
        return None

    fig = _build_score_figure(df, os.path.basename(filename))
    output_name = output_filename or os.path.splitext(filename)[0] + ".png"
    return ps.finish(fig, output_name, show, return_figure)


if __name__ == "__main__":
    target_file = "score-0004.data"
    if os.path.exists(target_file):
        plot_and_save(target_file)
    else:
        print(f"File not found: {target_file}")
