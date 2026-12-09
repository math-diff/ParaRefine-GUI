from pathlib import Path
import math
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_dih_energy  # noqa: E402


SAMPLE_DATA = """\
#         Num      QMEnergy      MMEnergy  DeltaE(MM-QM)        Weight
            0      17.37730      29.89990       12.52259   1.73611e-03
            1      27.54440      36.55107        9.00667   1.73611e-03
            2      32.91610      41.89444        8.97834   1.73611e-03
            3      30.83386      36.01448        5.18062   1.73611e-03
            4      21.17619      21.54694        0.37075   1.73611e-03
            5      12.10000       8.60000       -3.50000   1.73611e-03
"""


def _place(a, b, c, bond, angle, torsion):
    """Natural extension reference frame: atom d with |cd| = bond, angle bcd and dihedral abcd (degrees)."""
    angle, torsion = math.radians(angle), math.radians(torsion)
    bc = (c - b) / np.linalg.norm(c - b)
    n = np.cross(b - a, bc)
    n /= np.linalg.norm(n)
    m = np.cross(n, bc)
    local = np.array([-bond * math.cos(angle), bond * math.sin(angle) * math.cos(torsion),
                      bond * math.sin(angle) * math.sin(torsion)])
    return c + local[0] * bc + local[1] * m + local[2] * n


def _chain(phi1, phi2=None):
    atoms = [np.array([0.0, 0.0, 0.0]), np.array([1.5, 0.0, 0.0]), np.array([2.0, 1.4, 0.0])]
    atoms.append(_place(atoms[0], atoms[1], atoms[2], 1.5, 110.0, phi1))
    atoms.append(_place(atoms[1], atoms[2], atoms[3], 1.5, 110.0, 60.0 if phi2 is None else phi2))
    return atoms


def _write_pdb(path, frames):
    lines = []
    for model, atoms in enumerate(frames, start=1):
        lines.append(f"MODEL     {model:4d}")
        for serial, (x, y, z) in enumerate(atoms, start=1):
            lines.append(f"ATOM  {serial:5d}  C   MOL A   1    {x:8.3f}{y:8.3f}{z:8.3f}  1.00  0.00           C")
        lines.append("ENDMDL")
    path.write_text("\n".join(lines) + "\nEND\n", encoding="utf-8")


def _write_energy(path, qm, mm):
    rows = ["#         Num      QMEnergy      MMEnergy  DeltaE(MM-QM)        Weight"]
    for index, (q, m) in enumerate(zip(qm, mm)):
        rows.append(f"{index:13d} {q:13.5f} {m:13.5f} {m - q:14.5f}   1.00000e-02")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _project(tmp_path, grid, dihedral_lines, qm, mm_initial, mm_final, final_iter=3):
    project = tmp_path / "proj"
    (project / "scan").mkdir(parents=True)
    (project / "targets" / "ligand_dih").mkdir(parents=True)
    (project / "scan" / "dihedrals.txt").write_text("\n".join(dihedral_lines) + "\n", encoding="utf-8")
    _write_pdb(project / "targets" / "ligand_dih" / "scan.pdb", [_chain(*angles) for angles in grid])
    for iteration, mm in ((0, mm_initial), (final_iter, mm_final)):
        folder = project / "dih.tmp" / "ligand_dih" / f"iter_{iteration:04d}"
        folder.mkdir(parents=True)
        _write_energy(folder / "EnergyCompare.txt", qm, mm)
    return project / "dih.tmp" / "ligand_dih" / f"iter_{final_iter:04d}" / "EnergyCompare.txt"


def _aligned(mm, qm):
    return (mm - mm.mean()) - (qm - qm.mean())


def test_without_project_layout_energies_are_plotted_against_the_conformation_index(tmp_path):
    data_path = tmp_path / "EnergyCompare.txt"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_dih_energy.plot_energy(str(data_path), str(tmp_path / "dih_energy.png"),
                                                   show=False, return_figure=True)

    assert Path(output_path).exists()
    assert (tmp_path / "dih_energy.pdf").exists()
    ax = fig.axes[0]
    assert ax.get_title() == ""
    assert ax.get_xlabel() == "Conformation index"
    assert ax.get_ylabel() == "Energy (kJ/mol)"
    assert [text.get_text() for text in ax.get_legend().get_texts()] == ["QMEnergy", "MMEnergy", "DeltaE(MM-QM)"]
    assert not any(line.get_visible() for line in ax.get_xgridlines())


def test_two_scanned_dihedrals_give_energy_maps(tmp_path):
    grid = [(p1, p2) for p2 in (-180.0, -90.0, 0.0, 90.0) for p1 in (-180.0, -90.0, 0.0, 90.0)]
    phi1, phi2 = np.radians([g[0] for g in grid]), np.radians([g[1] for g in grid])
    qm = 10 + 5 * np.cos(phi1) + 3 * np.cos(2 * phi2)
    mm_initial = qm + 8 * np.cos(phi1)
    mm_final = qm + 0.5 * np.sin(phi2) + 4.0
    energy = _project(tmp_path, grid, ["1 2 3 4", "2 3 4 5"], qm, mm_initial, mm_final)

    output_path, fig = plot_dih_energy.plot_energy(str(energy), str(tmp_path / "dih_energy.png"),
                                                   show=False, return_figure=True)

    assert Path(output_path).exists()
    maps = [ax for ax in fig.axes if ax.get_xlabel()]
    assert len(maps) == 4
    titles = [ax.get_title() for ax in maps]
    assert titles[0] == "QM energy" and titles[1] == "MM energy, optimized"
    assert titles[2] == "MM $-$ QM, initial\nRMSD %.1f kJ/mol" % np.sqrt(np.mean(_aligned(mm_initial, qm) ** 2))
    assert titles[3] == "MM $-$ QM, optimized\nRMSD %.1f kJ/mol" % np.sqrt(np.mean(_aligned(mm_final, qm) ** 2))
    assert maps[0].get_xlabel() == r"$\phi_1$ (degrees)" and maps[0].get_ylabel() == r"$\phi_2$ (degrees)"
    # the QM map holds every grid point at its own (phi1, phi2) cell
    table = maps[0].collections[0].get_array().reshape(5, 5)
    for (p1, p2), value in zip(grid, qm - qm.min()):
        assert math.isclose(table[int((p2 + 180) // 90), int((p1 + 180) // 90)], value, abs_tol=1e-6)
    assert [text.get_text() for ax in maps for text in ax.texts] == ["A", "B", "C", "D"]


def test_one_scanned_dihedral_gives_an_energy_profile(tmp_path):
    angles = [float(a) for a in range(-180, 180, 30)]
    phi = np.radians(angles)
    qm = 4 + 4 * np.cos(3 * phi)
    mm_initial = qm + 6 * np.cos(phi)
    mm_final = qm + 0.2 * np.cos(phi)
    energy = _project(tmp_path, [(a,) for a in angles], ["1 2 3 4"], qm, mm_initial, mm_final, final_iter=5)

    _, fig = plot_dih_energy.plot_energy(str(energy), str(tmp_path / "dih_energy.png"), show=False, return_figure=True)

    energy_ax, error_ax = fig.axes
    assert energy_ax.get_title() == "Energy profile" and error_ax.get_title() == "MM $-$ QM"
    assert energy_ax.get_xlabel() == r"$\phi$ (degrees)"
    assert [text.get_text() for text in energy_ax.get_legend().get_texts()] == ["QM", "MM, initial", "MM, optimized"]
    # grid values from -180 to 150, with the -180 point repeated at +180 to close the periodic profile
    assert np.allclose(energy_ax.lines[0].get_xdata(), angles + [180.0])
    assert np.isclose(energy_ax.lines[0].get_ydata()[0], energy_ax.lines[0].get_ydata()[-1])
