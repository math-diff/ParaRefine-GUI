from pathlib import Path
import sys

import matplotlib
from matplotlib.ticker import MaxNLocator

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


def test_plot_molecular_data_matches_plot_score_style(tmp_path):
    data_path = tmp_path / "rmsd-history.data"
    out_path = tmp_path / "bond_angle_rmsd.png"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_rmsd.plot_molecular_data(
        str(data_path),
        output_filename=str(out_path),
        show=False,
        return_figure=True,
    )

    assert Path(output_path).exists()
    assert fig.get_size_inches()[0] == fig.get_size_inches()[1]
    assert fig.get_size_inches()[0] >= 13.5

    suptitle = fig._suptitle
    assert suptitle is not None
    assert suptitle.get_text() == "Optimization Progress: rmsd-history.data"
    assert suptitle.get_fontsize() >= 20

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    title_box = suptitle.get_window_extent(renderer=renderer)
    top_left = fig.axes[0].get_position()
    bottom_left = fig.axes[2].get_position()
    top_right = fig.axes[1].get_position()
    vertical_gap = top_left.y0 - (bottom_left.y0 + bottom_left.height)
    horizontal_gap = top_right.x0 - (top_left.x0 + top_left.width)

    assert vertical_gap >= 0.13
    assert horizontal_gap >= 0.11

    expected_titles = ["Bonds", "Angles", "Dihedrals", "Impropers"]
    actual_titles = [ax.get_title() for ax in fig.axes]
    assert actual_titles == expected_titles

    for ax in fig.axes:
        assert isinstance(ax.yaxis.get_major_locator(), MaxNLocator)
        assert ax.title.get_fontsize() >= 20
        assert ax.xaxis.label.get_fontsize() >= 20
        assert ax.yaxis.label.get_fontsize() >= 20
        assert ax.get_xticklabels()[0].get_fontsize() >= 18
        assert ax.get_yticklabels()[0].get_fontsize() >= 18
        assert ax.get_xlabel() == "Iteration"
        assert ax.get_ylabel() == "RMSD (nm)"
        assert len(ax.get_xticks()) < 18
        assert list(ax.get_xticks()) == [0, 2, 4, 6, 8, 10, 12, 14, 16]
        assert not any(line.get_visible() for line in ax.get_xgridlines())
        assert not any(line.get_visible() for line in ax.get_ygridlines())
        assert not title_box.overlaps(ax.get_tightbbox(renderer))
