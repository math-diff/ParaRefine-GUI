"""Liquid-property optimization (paper Figure 8).

Liquid objective term, density, enthalpy of vaporization and, when it is a target, the static dielectric constant
against iteration, with the experimental reference as a dashed line. Reads the density-hvap-NNNN.data files the
GUI writes during LJ / charge fits (one file per run holds the whole history) and, for the objective, the
score-NNNN.data file next to each. Several runs, for example LJ-only and joint charge-LJ fits, are overlaid.
"""
import glob
import os
import re

import pandas as pd

import plot_style as ps

PANELS = [("objective", "Liquid target", "Value"),
          ("Dens", "Density", "Density (kg/m$^3$)"),
          ("Hvap", "Heat of vaporization", "Hvap (kJ/mol)"),
          ("Eps", "Dielectric constant", r"$\varepsilon_r$")]


def _load_density_hvap_frame(file_path):
    df = ps.read_table(file_path)
    required = ["Iter", "Dens_Ref", "Dens_Calc"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Columns missing in {file_path}: {', '.join(missing)}")
    df = df.apply(pd.to_numeric, errors="coerce").dropna(subset=["Iter"])
    df["Iter"] = df["Iter"].astype(int)
    return df


def _score_path(file_path):
    folder = os.path.dirname(os.path.abspath(file_path))
    match = re.search(r"(\d+)", os.path.basename(file_path))
    if match:
        candidate = os.path.join(folder, f"score-{match.group(1)}.data")
        if os.path.exists(candidate):
            return candidate
    scores = sorted(glob.glob(os.path.join(folder, "score-*.data")))
    return scores[-1] if scores else None


def _load_objective(file_path):
    path = _score_path(file_path)
    if path is None:
        return None
    df = ps.read_table(path).rename(columns={"Iteration": "Iter", "Target": "LiqLiq"})
    if "Iter" not in df.columns or "LiqLiq" not in df.columns:
        return None
    df = df[["Iter", "LiqLiq"]].apply(pd.to_numeric, errors="coerce").dropna()
    return pd.Series(df["LiqLiq"].to_numpy(), index=df["Iter"].astype(int).to_numpy())


def _run_label(file_path):
    parts = os.path.abspath(file_path).replace("\\", "/").split("/")
    for index, part in enumerate(parts):
        if part.endswith(".tmp") and index > 0:
            return parts[index - 1]  # <project>/lj.tmp/<target>/iter_NNNN/file
    return os.path.basename(os.path.dirname(os.path.abspath(file_path))) or os.path.basename(file_path)


def _series(run, key):
    if key == "objective":
        objective = run["objective"]
        return (list(objective.index), list(objective.values)) if objective is not None else ([], [])
    column = f"{key}_Calc"
    if column not in run["frame"]:
        return [], []
    data = run["frame"][["Iter", column]].dropna()
    return list(data["Iter"]), list(data[column])


def _reference(runs, key):
    for run in runs:
        column = f"{key}_Ref"
        if column in run["frame"] and run["frame"][column].notna().any():
            return float(run["frame"][column].dropna().iloc[0])
    return None


def _build_density_hvap_figure(runs):
    panels = [panel for panel in PANELS if any(_series(run, panel[0])[0] for run in runs)]
    if len(panels) == 4:
        fig, axes = ps.new_grid(2, 2)
    else:
        fig, axes = ps.new_grid(1, len(panels), figsize=(7.0 * len(panels), 6.4),
                                adjust={"left": 0.07, "right": 0.98, "bottom": 0.15, "top": 0.86, "wspace": 0.30})
    axes = list(axes.flat)
    last = max(max(_series(run, key)[0] or [0]) for run in runs for key, _, _ in panels)
    for ax, (key, title, ylabel) in zip(axes, panels):
        reference = None if key == "objective" else _reference(runs, key)
        if reference is not None:
            ax.plot(range(last + 1), [reference] * (last + 1), label="Experiment", **ps.EXPERIMENT_STYLE)
        for (color, marker), run in zip(ps.RUN_STYLES, runs):
            x, y = _series(run, key)
            if x:
                ax.plot(x, y, color=color, marker=marker, label=run["label"], **ps.LINE)
        ps.style_axis(ax, title=title, xlabel="Iteration", ylabel=ylabel)
        ps.iteration_axis(ax, range(last + 1), pad=0.02)

    # Legend in the first panel: the runs, then the experimental reference (as in the paper).
    handles, labels = {}, {}
    for ax in axes:
        for handle, label in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(label, handle)
    order = [run["label"] for run in runs if run["label"] in handles] + (["Experiment"] if "Experiment" in handles else [])
    axes[0].legend([handles[label] for label in order], order, fontsize=ps.FONTS["legend"], loc="upper right",
                   frameon=False)
    ps.panel_letters(axes)
    return fig


def plot_data(file_path, output_filename=None, show=True, return_figure=False, labels=None):
    """file_path: one density-hvap-NNNN.data file, a list of them (one per run), or several joined with ';'."""
    paths = ps.split_paths(file_path)
    if not paths:
        print("No density / Hvap file given.")
        return None
    labels = list(labels) if labels else [_run_label(path) for path in paths]
    if len(set(labels)) < len(labels):
        labels = [f"{label} ({index + 1})" for index, label in enumerate(labels)]
    runs = [{"label": label, "frame": _load_density_hvap_frame(path), "objective": _load_objective(path)}
            for path, label in zip(paths, labels)]
    fig = _build_density_hvap_figure(runs)
    save_path = output_filename if output_filename else "density_hvap.png"
    return ps.finish(fig, save_path, show, return_figure)


if __name__ == "__main__":
    target_file = "density-hvap-0004.data"
    if os.path.exists(target_file):
        plot_data(target_file)
    else:
        print(f"File not found: {target_file}")
