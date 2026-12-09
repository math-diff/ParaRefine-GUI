from pathlib import Path
import math
import sys

import matplotlib

matplotlib.use("Agg")
from matplotlib.ticker import MaxNLocator  # noqa: E402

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

LIQUID_DATA = """\
Iter   Dens_Obj     Hvap_Obj     LiqLiq       Reg        Total        Grad
-------------------------------------------------------------------------------------
0      1.7601e+00   1.2899e+00   1.1011e+01   0.0000e+00 2.2009e+01   1.0080e+02
1      9.1000e-01   4.0000e-01   5.0000e+00   1.0000e-01 9.0000e+00   4.0000e+01
2      2.0000e-01   1.0000e-01   2.1000e+00   2.0000e-01 4.0000e+00   1.0000e+01
"""


def _letters(fig):
    return [text.get_text() for ax in fig.axes for text in ax.texts if text.get_text() in ("A", "B", "C", "D")]


def test_score_figure_follows_the_paper_figures(tmp_path):
    data_path = tmp_path / "score-0016.data"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_score.plot_and_save(str(data_path), show=False, return_figure=True)

    assert Path(output_path) == tmp_path / "score-0016.png"
    assert Path(output_path).exists()
    assert (tmp_path / "score-0016.pdf").exists()
    assert fig._suptitle is None
    assert [ax.get_title() for ax in fig.axes] == ["Target", "Regularization", "Total", "Gradient"]
    assert _letters(fig) == ["A", "B", "C", "D"]
    for ax in fig.axes:
        assert ax.get_xlabel() == "Iteration"
        assert ax.get_ylabel() == "Value"
        assert ax.title.get_fontsize() == 22
        assert ax.xaxis.label.get_fontsize() == 20
        assert ax.get_xticklabels()[0].get_fontsize() == 18
        assert list(ax.get_xticks()) == [0, 2, 4, 6, 8, 10, 12, 14, 16]
        assert ax.get_xlim() == (0.0, 16.0)
        assert isinstance(ax.yaxis.get_major_locator(), MaxNLocator)
        assert not any(line.get_visible() for line in ax.get_xgridlines())
        assert not any(line.get_visible() for line in ax.get_ygridlines())
    target = fig.axes[0].lines[0].get_ydata()
    assert math.isclose(target[0], 37.8822 + 11.3270, rel_tol=1e-9)


def test_missing_gradient_is_a_gap(tmp_path):
    data_path = tmp_path / "score-0002.data"
    lines = SAMPLE_DATA.replace("2.030e+02", "N/A").splitlines(True)[:5]  # header, separator, iterations 0-2
    data_path.write_text("".join(lines), encoding="utf-8")

    _, fig = plot_score.plot_and_save(str(data_path), show=False, return_figure=True)

    gradient = fig.axes[3].lines[0].get_ydata()
    assert math.isnan(gradient[2])


def test_liquid_score_uses_the_liquid_objective_as_target(tmp_path):
    data_path = tmp_path / "score-0002.data"
    data_path.write_text(LIQUID_DATA, encoding="utf-8")

    _, fig = plot_score.plot_and_save(str(data_path), show=False, return_figure=True)

    assert list(fig.axes[0].lines[0].get_ydata()) == [11.011, 5.0, 2.1]
    assert list(fig.axes[3].lines[0].get_ydata()) == [100.8, 40.0, 10.0]
