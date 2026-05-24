from pathlib import Path
import sys

import matplotlib
from matplotlib.ticker import MaxNLocator

matplotlib.use("Agg")


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_score  # noqa: E402


SAMPLE_DATA = """\
Iter   ligand_optgeo      ligand_vib         Regularization     Total              |grad|
---------------------------------------------------------------------------------------------------------
0      3.78822e+01        1.13270e+01        0.00000e+00        4.92092e+01        7.096e+02
1      1.41342e+01        6.07445e+00        1.00000e-02        2.02187e+01        5.425e+03
2      1.00937e+01        4.13444e+00        3.43344e-02        1.42625e+01        2.030e+02
3      8.41235e+00        4.01658e+00        5.47444e-02        1.24837e+01        2.726e+02
4      7.85224e+00        3.32117e+00        7.16228e-02        1.12450e+01        1.384e+02
5      7.10103e+00        3.80763e+00        9.41449e-02        1.10028e+01        1.261e+02
6      5.97734e+00        3.98852e+00        1.08704e-01        1.00746e+01        3.311e+03
7      5.99162e+00        3.49675e+00        1.20365e-01        9.60874e+00        1.132e+02
8      5.72561e+00        2.98549e+00        1.34677e-01        8.84578e+00        1.282e+02
9      5.89990e+00        3.03979e+00        1.41779e-01        9.08147e+00        1.389e+02
10     6.08831e+00        2.84929e+00        1.52486e-01        9.09009e+00        2.185e+02
11     5.92766e+00        2.97339e+00        1.47225e-01        9.04827e+00        1.374e+02
12     5.44958e+00        2.86636e+00        1.54822e-01        8.47077e+00        1.761e+02
13     5.31470e+00        2.93828e+00        1.66114e-01        8.41910e+00        4.507e+02
14     5.29030e+00        3.09544e+00        1.66673e-01        8.55241e+00        1.563e+02
15     5.22792e+00        2.79064e+00        1.69489e-01        8.18805e+00        1.036e+03
16     5.09026e+00        3.01705e+00        1.71587e-01        8.27890e+00        1.341e+02
"""


def test_plot_and_save_uses_larger_fonts_without_background_grid(tmp_path):
    data_path = tmp_path / "score-0016.data"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_score.plot_and_save(
        str(data_path),
        show=False,
        return_figure=True,
    )

    assert Path(output_path).exists()
    assert fig.get_size_inches()[0] == fig.get_size_inches()[1]
    assert fig.get_size_inches()[0] >= 13.5

    suptitle = fig._suptitle
    assert suptitle is not None
    assert suptitle.get_text() == "Optimization Progress: score-0016.data"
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

    for ax in fig.axes:
        assert isinstance(ax.yaxis.get_major_locator(), MaxNLocator)
        assert ax.title.get_fontsize() >= 20
        assert ax.xaxis.label.get_fontsize() >= 20
        assert ax.yaxis.label.get_fontsize() >= 20
        assert ax.get_xticklabels()[0].get_fontsize() >= 18
        assert ax.get_yticklabels()[0].get_fontsize() >= 18
        assert len(ax.get_xticks()) < 17
        assert list(ax.get_xticks()) == [0, 2, 4, 6, 8, 10, 12, 14, 16]
        assert not any(line.get_visible() for line in ax.get_xgridlines())
        assert not any(line.get_visible() for line in ax.get_ygridlines())
        assert not title_box.overlaps(ax.get_tightbbox(renderer))
