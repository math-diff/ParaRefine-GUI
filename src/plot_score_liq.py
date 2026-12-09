"""Liquid objective terms against iteration, from a score-NNNN.data file written during LJ / charge fits.

The total objective and the density, enthalpy of vaporization and (if present) dielectric-constant terms share one
panel. For the paper-style figure of a liquid fit, see plot_den_hvap.py.
"""
import os

import pandas as pd

import plot_style as ps

TERMS = [("Total", "Total"), ("Dens_Obj", "Density"), ("Hvap_Obj", "Hvap"), ("Eps_Obj", "Dielectric constant")]


def plot_and_save_data(file_path, output_filename=None, show=True, return_figure=False):
    abs_file_path = os.path.abspath(file_path)
    df = ps.read_table(abs_file_path).apply(pd.to_numeric, errors="coerce").dropna(subset=["Iter"])
    present = [(column, label) for column, label in TERMS if column in df.columns and df[column].notna().any()]
    if not present:
        raise ValueError(f"No objective columns in {file_path}")

    fig, axes = ps.new_grid(1, 1, figsize=(10.0, 6.5),
                            adjust={"left": 0.12, "right": 0.97, "bottom": 0.14, "top": 0.88})
    ax = axes[0, 0]
    for (column, label), (color, marker) in zip(present, ps.RUN_STYLES):
        ax.plot(df["Iter"], df[column], color=color, marker=marker, label=label, **ps.LINE)
    ps.style_axis(ax, title="Liquid objective", xlabel="Iteration", ylabel="Value")
    ps.iteration_axis(ax, df["Iter"], pad=0.02)
    ax.legend(fontsize=ps.FONTS["legend"], frameon=False)
    output_image_path = output_filename or os.path.splitext(abs_file_path)[0] + "_plot.png"
    return ps.finish(fig, output_image_path, show, return_figure)


if __name__ == "__main__":
    target_file = "score-0004.data"
    if os.path.exists(target_file):
        plot_and_save_data(target_file)
    else:
        print(f"File not found: {target_file}")
