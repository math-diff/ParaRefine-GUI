"""Internal-coordinate RMSDs during QM structure fitting (paper Figure 4).

Reads rmsd-history.data, written by the GUI from the ForceBalance optimized-geometry target. The bundled
ForceBalance (opt_geo_target.py, OptGeoTarget_GMX) takes coordinates in angstrom and converts angles to degrees,
so bond-length RMSDs are in angstrom and angle, dihedral and improper RMSDs in degrees.
"""
import os

import pandas as pd

import plot_style as ps

PANELS = [("Bonds", "blue"), ("Angles", "green"), ("Dihedrals", "red"), ("Impropers", "purple")]
UNITS = {"Bonds": "RMSD (Å)", "Angles": "RMSD (°)", "Dihedrals": "RMSD (°)", "Impropers": "RMSD (°)"}


def _load_rmsd_frame(input_filename):
    try:
        df = ps.read_table(input_filename)
    except Exception as exc:
        print(f"Could not read {input_filename}: {exc}")
        return None

    if "Iter" in df.columns and "Iteration" not in df.columns:
        df = df.rename(columns={"Iter": "Iteration"})

    required = ["Iteration"] + [name for name, _ in PANELS]
    missing = [column for column in required if column not in df.columns]
    if missing:
        print(f"Columns missing in {input_filename}: {', '.join(missing)}")
        return None

    df = df[required].apply(pd.to_numeric, errors="coerce").dropna()
    df["Iteration"] = df["Iteration"].astype(int)
    return df


def _build_rmsd_figure(df, source_name=None):
    fig, axes = ps.new_grid(2, 2)
    for ax, (name, color) in zip(axes.flat, PANELS):
        ax.plot(df["Iteration"], df[name], color=color, marker="o", markerfacecolor=color, **ps.LINE)
        ps.style_axis(ax, title=name, xlabel="Iteration", ylabel=UNITS[name])
        ps.iteration_axis(ax, df["Iteration"])
    ps.panel_letters(axes.flat)
    return fig


def plot_molecular_data(input_filename, output_filename="bond_angle_rmsd.png", show=True, return_figure=False):
    if not os.path.exists(input_filename):
        print(f"File not found: {input_filename}")
        return None

    df = _load_rmsd_frame(input_filename)
    if df is None:
        return None

    fig = _build_rmsd_figure(df, os.path.basename(input_filename))
    return ps.finish(fig, output_filename, show, return_figure)


if __name__ == "__main__":
    input_file = "rmsd-history.data"
    if os.path.exists(input_file):
        plot_molecular_data(input_file)
    else:
        print(f"File not found: {input_file}")
