"""Gas-phase electrostatic potential on a molecular surface grid, written as ForceBalance qdata.txt.

Usage: python generate_esp.py --pdb molecule.pdb --out folder [--method hf] [--basis "6-31g(d)"] [--charge 0]
The geometry is optimized at the same level first (skip with --no-optimize).  Grid points
lie on spheres of 1.4, 1.6, 1.8 and 2.0 times the van der Waals radius of each atom.
Atom order follows the PDB file and must match the topology.
"""
import argparse
import os

import numpy as np

# Bondi radii in Angstrom.
RADII = {"H": 1.20, "B": 1.92, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "SI": 2.10, "P": 1.80,
         "S": 1.80, "CL": 1.75, "SE": 1.90, "BR": 1.85, "I": 1.98}
SHELLS = (1.4, 1.6, 1.8, 2.0)
# Methods for which Psi4 returns their own electron density together with the energy.  For
# MP2 and coupled cluster it returns the Hartree-Fock density.
METHODS = ("hf", "b3lyp", "b3lyp-d3bj", "m06-2x", "wb97x-d")


def read_pdb(path):
    """Element symbols and coordinates (Angstrom) in file order."""
    elements, coords = [], []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if not line.startswith(("ATOM", "HETATM")):
                continue
            element = line[76:78].strip()
            if not element:
                name = "".join(c for c in line[12:16] if c.isalpha())
                element = name[:2] if name[:2].upper() in ("CL", "BR", "SI", "SE") else name[:1]
            elements.append(element.upper())
            coords.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
    if not elements:
        raise ValueError("No atoms found in %s" % path)
    unknown = sorted(set(elements) - set(RADII))
    if unknown:
        raise ValueError("No van der Waals radius for element(s): %s" % ", ".join(unknown))
    return elements, np.array(coords)


def surface_points(elements, coords, shells=SHELLS):
    """Roughly one point per square Angstrom on each sphere, outside all other spheres."""
    radii = np.array([RADII[element] for element in elements])
    points = []
    for shell in shells:
        shell_radii = radii * shell
        for index in range(len(elements)):
            count = int(round(4 * np.pi * shell_radii[index] ** 2))
            for number in range(count):
                height = 1 - 2 * (number + 0.5) / count
                angle = number * np.pi * (3 - np.sqrt(5)) + index * 0.61
                radius = np.sqrt(1 - height ** 2)
                direction = np.array((np.cos(angle) * radius, np.sin(angle) * radius, height))
                position = coords[index] + direction * shell_radii[index]
                if np.all(np.linalg.norm(position - coords, axis=1) >= shell_radii - 1e-8):
                    points.append(position)
    return np.array(points)


def write_qdata(path, coords, points, values):
    def row(array):
        return " ".join("%.12f" % item for item in np.ravel(array))

    with open(path, "w", encoding="utf-8") as handle:
        handle.write("JOB 0\nCOORDS %s\nENERGY 0\nESPXYZ %s\nESPVAL %s\n"
                     % (row(coords), row(points), " ".join("%.12e" % item for item in values)))


def compute(pdb, out_dir, method, basis, charge, multiplicity, optimize=True, threads=1, memory_gb=2):
    method = method.lower()
    if method not in METHODS:
        raise ValueError("The potential can be computed with %s, not with %s" % (", ".join(METHODS), method))

    import psi4

    elements, coords = read_pdb(pdb)
    os.makedirs(out_dir, exist_ok=True)
    psi4.set_num_threads(int(threads))
    psi4.set_memory("%s GB" % memory_gb)
    psi4.core.set_output_file(os.path.join(out_dir, "psi4_esp.log"), False)
    # Psi4's default (redundant internal) coordinates.  Tight criteria for Hartree-Fock only: the
    # integration grid of a density functional leaves noise in the gradient that can stay above them.
    psi4.set_options({"basis": basis, "reference": "rhf" if int(multiplicity) == 1 else "uhf", "scf_type": "pk",
                      "e_convergence": 1e-10, "d_convergence": 1e-10, "geom_maxiter": 100,
                      "g_convergence": "gau_tight" if method == "hf" else "gau"})
    to_bohr = 1.0 / psi4.constants.bohr2angstroms
    lines = ["%d %d" % (int(charge), int(multiplicity)), "units bohr", "symmetry c1", "no_reorient", "no_com"]
    lines += ["%s %.12f %.12f %.12f" % ((element.capitalize(),) + tuple(position * to_bohr))
              for element, position in zip(elements, coords)]
    molecule = psi4.geometry("\n".join(lines))
    if optimize:
        print("Optimizing the geometry (%s/%s)..." % (method, basis), flush=True)
        psi4.optimize(method, molecule=molecule)
    print("Computing the electrostatic potential...", flush=True)
    _, wavefunction = psi4.energy(method, molecule=molecule, return_wfn=True)
    final = np.asarray(wavefunction.molecule().geometry()).copy() / to_bohr
    points = surface_points(elements, final)
    calculator = psi4.core.ESPPropCalc(wavefunction)
    values = np.asarray(calculator.compute_esp_over_grid_in_memory(
        psi4.core.Matrix.from_array(points * to_bohr))).copy()
    destination = os.path.join(out_dir, "qdata.txt")
    write_qdata(destination, final, points, values)
    print("Wrote %s (%d atoms, %d grid points)" % (destination, len(elements), len(points)), flush=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdb", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--method", default="hf", type=str.lower, choices=METHODS)
    parser.add_argument("--basis", default="6-31g(d)")
    parser.add_argument("--charge", type=int, default=0)
    parser.add_argument("--multiplicity", type=int, default=1)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--memory", default="2", help="memory in GB")
    parser.add_argument("--no-optimize", action="store_true")
    args = parser.parse_args()
    compute(args.pdb, args.out, args.method, args.basis, args.charge, args.multiplicity, not args.no_optimize,
            args.threads, args.memory)


if __name__ == "__main__":
    main()
