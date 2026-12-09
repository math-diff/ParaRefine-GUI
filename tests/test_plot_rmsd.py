from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_rmsd  # noqa: E402


SAMPLE_DATA = """\
Iter   Bonds        Angles       Dihedrals    Impropers
------------------------------------------------------------
0      0.016        1.258        8.437        0.734
1      0.009        1.106        7.770        0.725
2      0.008        1.009        7.608        0.727
3      0.007        0.872        7.144        0.736
4      0.007        0.879        7.090        0.737
5      0.006        0.826        6.984        0.724
6      0.006        0.839        6.852        0.742
7      0.006        0.834        6.802        0.736
8      0.006        0.837        6.857        0.740
9      0.006        0.876        6.698        0.746
10     0.006        0.890        6.848        0.735
11     0.006        0.861        6.979        0.736
12     0.005        0.856        6.906        0.739
13     0.005        0.844        6.783        0.739
14     0.005        0.835        6.810        0.741
15     0.005        0.820        6.827        0.738
16     0.005        0.819        6.793        0.736
17     0.005        0.821        6.792        0.736
"""


def test_rmsd_figure_uses_angstrom_and_degrees(tmp_path):
    data_path = tmp_path / "rmsd-history.data"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")
    output = tmp_path / "bond_angle_rmsd.png"

    output_path, fig = plot_rmsd.plot_molecular_data(str(data_path), str(output), show=False, return_figure=True)

    assert Path(output_path).exists()
    assert (tmp_path / "bond_angle_rmsd.pdf").exists()
    assert fig._suptitle is None
    assert [ax.get_title() for ax in fig.axes] == ["Bonds", "Angles", "Dihedrals", "Impropers"]
    assert [ax.get_ylabel() for ax in fig.axes] == ["RMSD (Å)", "RMSD (°)", "RMSD (°)", "RMSD (°)"]
    assert [text.get_text() for ax in fig.axes for text in ax.texts] == ["A", "B", "C", "D"]
    for ax in fig.axes:
        assert ax.get_xlim() == (0.0, 17.0)
        assert list(ax.get_xticks()) == [0, 2, 4, 6, 8, 10, 12, 14, 16]
        assert not any(line.get_visible() for line in ax.get_xgridlines())
    assert list(fig.axes[0].lines[0].get_ydata())[:2] == [0.016, 0.009]
