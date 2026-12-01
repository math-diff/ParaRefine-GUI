"""Build a ForceBalance electrostatic-potential target from a qdata.txt file."""
import os
import shutil

import numpy as np

from process_lj_itp import _read_topology


def read_qdata(path):
    """Return atom coordinates (Angstrom), grid points (Angstrom) and potential (a.u.)."""
    found = {"COORDS": [], "ESPXYZ": [], "ESPVAL": []}
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            fields = line.split()
            if fields and fields[0] in found:
                found[fields[0]].append(np.array(fields[1:], dtype=float))
    for key, blocks in found.items():
        if len(blocks) != 1:
            raise ValueError("The ESP file must contain exactly one %s line (found %d)" % (key, len(blocks)))
    coords = found["COORDS"][0].reshape(-1, 3)
    points = found["ESPXYZ"][0].reshape(-1, 3)
    values = found["ESPVAL"][0]
    if len(points) != len(values):
        raise ValueError("ESPXYZ and ESPVAL have different numbers of points")
    return coords, points, values


def esp_weight(values, scale):
    """Target weight that turns the ForceBalance ESP residual into mean((V_MM - V_QM)^2) / scale^2.

    ForceBalance divides the mean squared error by the variance of the reference potential.
    """
    if scale <= 0:
        raise ValueError("The ESP error scale must be positive")
    return float(np.var(values)) / scale ** 2


def write_gro(path, molecule, atom_names, coords_angstrom):
    """Single-molecule .gro with eight decimals so that the fit uses the QM geometry."""
    lines = ["ESP geometry", "%5d" % len(atom_names)]
    for number, (name, position) in enumerate(zip(atom_names, coords_angstrom), 1):
        lines.append("%5d%-5s%5s%5d%13.8f%13.8f%13.8f" % ((1, molecule[:5], name[:5], number) + tuple(position / 10.0)))
    lines.append("%13.8f%13.8f%13.8f" % (5.0, 5.0, 5.0))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def _atom_names(itp_path):
    with open(itp_path, "r", encoding="utf-8") as handle:
        lines = handle.readlines()
    _, atoms, molecules = _read_topology(lines)
    names = []
    for entry in sorted(atoms.values(), key=lambda item: item["line"]):
        names.append(lines[entry["line"]].split(";")[0].split()[4])
    if not molecules or not names:
        raise ValueError("No molecule or atoms found in %s" % itp_path)
    return molecules[0], names


def prepare_esp_target(qdata_path, itp_path, system_top, target_dir):
    """Write qdata.txt, esp.gro and topol.top into target_dir; return the grid potential."""
    molecule, names = _atom_names(itp_path)
    coords, _, values = read_qdata(qdata_path)
    if len(coords) != len(names):
        raise ValueError("The ESP file has %d atoms but the topology has %d" % (len(coords), len(names)))
    if not os.path.exists(system_top):
        raise FileNotFoundError("System topology not found: %s (process the input files first)" % system_top)
    os.makedirs(target_dir, exist_ok=True)
    destination = os.path.join(target_dir, "qdata.txt")
    if os.path.abspath(qdata_path) != os.path.abspath(destination):
        shutil.copy(qdata_path, destination)
    write_gro(os.path.join(target_dir, "esp.gro"), molecule, names, coords)
    shutil.copy(system_top, os.path.join(target_dir, "topol.top"))
    return values
