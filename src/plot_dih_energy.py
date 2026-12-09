"""QM and MM torsion energies from a dihedral fit (paper Figure 7).

Input: an EnergyCompare.txt written by the ForceBalance torsion target (columns Num, QMEnergy, MMEnergy,
DeltaE(MM-QM), in kJ/mol). When the file sits in a ParaRefine-GUI dihedral project
(<project>/dih.tmp/<target>/iter_NNNN/EnergyCompare.txt, with <project>/targets/<target>/scan.pdb and
<project>/scan/dihedrals.txt), the scanned dihedral angles are measured on the scan geometries:

* two scanned dihedrals: maps of the QM energy, the MM energy and MM - QM at the first and the selected iteration;
* one scanned dihedral: energy profiles and MM - QM against the dihedral angle;
* otherwise: energies against the conformation index.

MM energies are aligned to QM by their means (MM - QM = (MM - <MM>) - (QM - <QM>)), so the maps compare shapes.
"""
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

import plot_style as ps

MAP_ADJUST = {"left": 0.08, "right": 0.95, "bottom": 0.07, "top": 0.94, "hspace": 0.36, "wspace": 0.34}
ROW_ADJUST = {"left": 0.05, "right": 0.97, "bottom": 0.13, "top": 0.86, "wspace": 0.34}
MAP_LETTER_XY = (-0.24, 1.05)


def _load_energy_frame(input_path):
    try:
        df = pd.read_csv(input_path, sep=r"\s+")
    except Exception as exc:
        raise RuntimeError(f"Could not read {input_path}: {exc}") from exc

    if df.empty:
        raise ValueError(f"{input_path} is empty")

    if df.columns[0] == "#":
        column_names = df.columns[1:].tolist()
        df = df.iloc[:, :-1].copy()
        df.columns = column_names

    required_cols = ["Num", "QMEnergy", "MMEnergy", "DeltaE(MM-QM)"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Columns missing in {input_path}: {', '.join(missing_cols)}")

    frame = df[required_cols].apply(pd.to_numeric, errors="coerce").dropna()
    frame["Num"] = frame["Num"].astype(int)
    return frame.sort_values("Num").reset_index(drop=True)


def _iteration(path):
    match = re.search(r"iter_(\d+)", os.path.abspath(path).replace("\\", "/"))
    return int(match.group(1)) if match else None


def _scan_context(energy_path):
    """Files of the dihedral project around an EnergyCompare.txt, or None if the layout is not found."""
    iter_dir = os.path.dirname(os.path.abspath(energy_path))
    target_dir = os.path.dirname(iter_dir)
    tmp_dir = os.path.dirname(target_dir)
    project = os.path.dirname(tmp_dir)
    if not os.path.basename(iter_dir).startswith("iter_") or not tmp_dir.endswith(".tmp"):
        return None
    target = os.path.basename(target_dir)
    geometry = next((path for path in (os.path.join(project, "targets", target, "scan.pdb"),
                                       os.path.join(project, "targets", target, "scan.xyz")) if os.path.exists(path)), None)
    dihedrals = next((path for path in (os.path.join(project, "scan", "dihedrals.txt"),
                                        os.path.join(project, "targets", target, "dihedrals.txt")) if os.path.exists(path)), None)
    if geometry is None or dihedrals is None:
        return None
    initial = os.path.join(target_dir, "iter_0000", "EnergyCompare.txt")
    return {"geometry": geometry, "dihedrals": dihedrals, "initial": initial if os.path.exists(initial) else None}


def _read_frames(path):
    frames = []
    if path.lower().endswith(".pdb"):
        current = []
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith(("ATOM", "HETATM")):
                    current.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
                elif line.startswith("END") and current:
                    frames.append(np.array(current))
                    current = []
        if current:
            frames.append(np.array(current))
        return frames
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    index = 0
    while index < len(lines) and lines[index].strip():
        count = int(lines[index].split()[0])
        block = lines[index + 2:index + 2 + count]
        frames.append(np.array([[float(value) for value in line.split()[1:4]] for line in block]))
        index += count + 2
    return frames


def _read_dihedrals(path):
    """Four atom indices per line; 1-based (TorsionDrive default) unless the file says zero_based_numbering."""
    zero_based, dihedrals = False, []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            if text.startswith("#"):
                zero_based = zero_based or "zero_based" in text.lower()
                continue
            dihedrals.append([int(value) for value in text.split()[:4]])
    return [[index if zero_based else index - 1 for index in dihedral] for dihedral in dihedrals]


def _dihedral(xyz, indices):
    p0, p1, p2, p3 = (np.asarray(xyz[index], dtype=float) for index in indices)
    b0, b1, b2 = p0 - p1, p2 - p1, p3 - p2
    b1 = b1 / np.linalg.norm(b1)
    v = b0 - np.dot(b0, b1) * b1
    w = b2 - np.dot(b2, b1) * b1
    return float(np.degrees(np.arctan2(np.dot(np.cross(b1, v), w), np.dot(v, w))))


def _scan_angles(context, count):
    frames = _read_frames(context["geometry"])
    dihedrals = _read_dihedrals(context["dihedrals"])
    if len(frames) != count or not 1 <= len(dihedrals) <= 2:
        return None
    return np.array([[_dihedral(frame, dihedral) for dihedral in dihedrals] for frame in frames])


def _aligned_error(mm, qm):
    return (mm - mm.mean()) - (qm - qm.mean())


def _rmsd(values):
    return float(np.sqrt(np.mean(np.asarray(values) ** 2)))


def _grid_step(angles, tolerance=2.0):
    """Spacing of the scan grid: angles within `tolerance` degrees are one grid value (geometries are stored with
    limited precision); the median spacing is snapped to the nearest divisor of 360."""
    values = np.sort(np.mod(np.asarray(angles, dtype=float).ravel() + 180.0, 360.0))
    centers, group = [], [values[0]]
    for value in values[1:]:
        if value - group[-1] <= tolerance:
            group.append(value)
        else:
            centers.append(float(np.mean(group)))
            group = [value]
    centers.append(float(np.mean(group)))
    if len(centers) > 1 and centers[0] + 360.0 - centers[-1] <= tolerance:
        centers.pop()  # -180 and +180 are the same grid value
    if len(centers) < 2:
        return 360.0
    step = float(np.median(np.diff(centers)))
    return float(min((d for d in range(1, 361) if 360 % d == 0), key=lambda d: abs(d - step)))


def _snap(angles, step):
    """Angles moved to the nearest grid value, in [-180, 180)."""
    snapped = np.round((np.asarray(angles, dtype=float) + 180.0) / step) * step - 180.0
    return np.mod(snapped + 180.0, 360.0) - 180.0


def _grid(phi1, phi2, values, step):
    count = int(round(360.0 / step))
    table = np.full((count, count), np.nan)
    i = np.round((np.asarray(phi1) + 180.0) / step).astype(int) % count
    j = np.round((np.asarray(phi2) + 180.0) / step).astype(int) % count
    table[j, i] = values
    return np.pad(table, ((0, 1), (0, 1)), mode="wrap"), -180.0 + step * np.arange(count + 1)


def _map_axis(fig, ax, phi1, phi2, values, step, title, cmap, limits):
    table, edges = _grid(phi1, phi2, values, step)
    mesh = ax.pcolormesh(edges, edges, np.ma.masked_invalid(table), cmap=cmap, shading="nearest", **limits)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-180, 180)
    bar = fig.colorbar(mesh, ax=ax, fraction=0.046, pad=0.04)
    bar.set_label("Energy (kJ/mol)", fontsize=18)
    bar.ax.tick_params(labelsize=16)
    ax.set_title(title, fontsize=21, fontweight="bold", pad=10)
    ax.set_xlabel(r"$\phi_1$ (degrees)", fontsize=ps.FONTS["label"])
    ax.set_ylabel(r"$\phi_2$ (degrees)", fontsize=ps.FONTS["label"])
    ax.set_xticks(range(-180, 181, 90))
    ax.set_yticks(range(-180, 181, 90))
    ax.tick_params(labelsize=ps.FONTS["ticks"], pad=6)
    ax.set_aspect("equal")


def _build_map_figure(angles, qm, mm_final, mm_initial=None, final_label="optimized"):
    phi1, phi2 = angles[:, 0], angles[:, 1]
    step = _grid_step(angles)
    qm_rel = qm - qm.min()
    final_error = _aligned_error(mm_final, qm)
    panels = [("QM energy", qm_rel, "viridis", None),
              (f"MM energy, {final_label}", qm_rel + final_error, "viridis", None)]
    if mm_initial is not None:
        initial_error = _aligned_error(mm_initial, qm)
        panels.append(("MM $-$ QM, initial\nRMSD %.1f kJ/mol" % _rmsd(initial_error), initial_error, "RdBu_r", "diff"))
    panels.append((f"MM $-$ QM, {final_label}\nRMSD %.1f kJ/mol" % _rmsd(final_error), final_error, "RdBu_r", "diff"))

    low = min(panels[0][1].min(), panels[1][1].min())
    high = max(panels[0][1].max(), panels[1][1].max())
    if len(panels) == 4:
        fig, axes = plt.subplots(2, 2, figsize=(15.0, 12.6))
        fig.subplots_adjust(**MAP_ADJUST)
    else:
        fig, axes = plt.subplots(1, 3, figsize=(22.5, 6.9))
        fig.subplots_adjust(**ROW_ADJUST)
    axes = np.ravel(axes)
    for ax, (title, values, cmap, kind) in zip(axes, panels):
        if kind is None:
            limits = {"vmin": low, "vmax": high}
        else:
            bound = max(float(np.abs(values).max()), 1e-6)
            limits = {"vmin": -bound, "vmax": bound}
        _map_axis(fig, ax, phi1, phi2, values, step, title, cmap, limits)
    ps.panel_letters(axes, xy=MAP_LETTER_XY)
    return fig


def _build_profile_figure(angles, qm, mm_final, mm_initial=None, final_label="optimized"):
    step = _grid_step(angles[:, 0])
    phi = _snap(angles[:, 0], step)
    order = np.argsort(phi)
    if len(np.unique(phi)) == int(round(360.0 / step)):
        order = np.append(order, order[0])  # full circle: repeat -180 at +180
    phi = phi[order]
    if len(phi) > 1 and phi[-1] == phi[0]:
        phi[-1] = phi[0] + 360.0
    qm_rel = (qm - qm.min())[order]
    final_error = _aligned_error(mm_final, qm)[order]
    fig, axes = ps.new_grid(1, 2, figsize=(14.0, 6.4),
                            adjust={"left": 0.09, "right": 0.98, "bottom": 0.15, "top": 0.86, "wspace": 0.30})
    energy_ax, error_ax = axes[0]
    energy_ax.plot(phi, qm_rel, color="black", marker="o", label="QM", **ps.LINE)
    if mm_initial is not None:
        initial_error = _aligned_error(mm_initial, qm)[order]
        energy_ax.plot(phi, qm_rel + initial_error, color="gray", linestyle="--", marker="s", label="MM, initial", **ps.LINE)
        error_ax.plot(phi, initial_error, color="gray", linestyle="--", marker="s", label="Initial", **ps.LINE)
    energy_ax.plot(phi, qm_rel + final_error, color="red", marker="^", label=f"MM, {final_label}", **ps.LINE)
    error_ax.plot(phi, final_error, color="red", marker="^", label=final_label.capitalize(), **ps.LINE)
    error_ax.axhline(0, color="black", linewidth=1.0)
    ps.style_axis(energy_ax, "Energy profile", r"$\phi$ (degrees)", "Energy (kJ/mol)")
    ps.style_axis(error_ax, "MM $-$ QM", r"$\phi$ (degrees)", "Energy (kJ/mol)")
    for ax in (energy_ax, error_ax):
        ax.set_xticks(range(-180, 181, 90))
        ax.set_xlim(-185, 185)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=4, steps=[1, 2, 2.5, 5, 10]))
        ax.legend(fontsize=ps.FONTS["legend"], frameon=False, loc="best")
    ps.panel_letters(axes[0])
    return fig


def _build_energy_figure(df):
    """Energies against the conformation index (no scan geometry available)."""
    fig, axes = ps.new_grid(1, 1, figsize=(12.0, 7.2),
                            adjust={"left": 0.12, "right": 0.98, "bottom": 0.14, "top": 0.95})
    ax = axes[0, 0]
    for column, color in (("QMEnergy", "red"), ("MMEnergy", "blue"), ("DeltaE(MM-QM)", "green")):
        ax.plot(df["Num"], df[column], label=column, color=color, linewidth=2.0)
    ps.style_axis(ax, xlabel="Conformation index", ylabel="Energy (kJ/mol)")
    ax.margins(x=0.02, y=0.18)
    ax.set_xticks(ps.integer_ticks(df["Num"].min(), df["Num"].max(), max_ticks=8))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, min_n_ticks=5, steps=[1, 2, 2.5, 5, 10]))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.98), ncol=3, frameon=False, borderaxespad=0.0,
              fontsize=ps.FONTS["legend"], handlelength=2.0)
    return fig


def build_energy_figure(input_path):
    """Pick the figure type from the project layout; returns (figure, kind)."""
    final = _load_energy_frame(input_path)
    context = _scan_context(input_path)
    angles = _scan_angles(context, len(final)) if context else None
    if angles is None:
        return _build_energy_figure(final), "index"

    qm = final["QMEnergy"].to_numpy()
    mm_final = final["MMEnergy"].to_numpy()
    mm_initial = None
    same = context["initial"] and os.path.abspath(context["initial"]) == os.path.abspath(input_path)
    if context["initial"] and not same:
        initial = _load_energy_frame(context["initial"])
        if initial["Num"].tolist() == final["Num"].tolist():
            mm_initial = initial["MMEnergy"].to_numpy()
    final_label = "initial" if same else "optimized"
    if mm_initial is not None:
        print("MM - QM RMSD: initial %.2f kJ/mol, optimized %.2f kJ/mol"
              % (_rmsd(_aligned_error(mm_initial, qm)), _rmsd(_aligned_error(mm_final, qm))))
    if angles.shape[1] == 2:
        return _build_map_figure(angles, qm, mm_final, mm_initial, final_label), "map"
    return _build_profile_figure(angles, qm, mm_final, mm_initial, final_label), "profile"


def plot_energy(input_path, save_path="dih_energy.png", show=True, return_figure=False):
    fig, _ = build_energy_figure(input_path)
    return ps.finish(fig, save_path, show, return_figure)


if __name__ == "__main__":
    target_file = "EnergyCompare.txt"
    if os.path.exists(target_file):
        plot_energy(target_file, "dih_energy.png")
    else:
        print("EnergyCompare.txt not found in the current directory")
