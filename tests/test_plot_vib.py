from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_vib  # noqa: E402


SAMPLE_DATA = """\
Mode     Reference       Calculated      Difference      Ref(dot)Calc
---------------------------------------------------------------------
0        665.1672        590.5970        -74.5702        0.9091
1        743.4010        646.9380        -96.4630        0.8037
2        764.4655        708.2190        -56.2465        0.7601
3        793.7008        683.8180       -109.8828        0.6661
4        830.7141        762.4060        -68.3081        0.5316
5        891.2300        820.1500        -71.0800        0.6000
6        950.1250        910.2500        -39.8750        0.7000
7       1012.5600       1001.3400        -11.2200        0.8100
8       1075.3400       1118.1200         42.7800        0.8800
"""


def test_plot_difference_bar_uses_mode_step_two_and_labeled_units(tmp_path):
    data_path = tmp_path / "vib-0016.data"
    out_path = tmp_path / "vib-difference-0016.png"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_vib.plot_difference_bar(
        str(data_path),
        str(out_path),
        show=False,
        return_figure=True,
    )

    assert Path(output_path).exists()
    assert fig.get_size_inches()[0] == 12
    assert fig.get_size_inches()[1] == 6

    ax = fig.axes[0]
    assert ax.get_xlabel() == "Vibrational Mode"
    assert ax.get_ylabel() == "Difference (cm$^{-1}$)"
    assert ax.xaxis.label.get_fontsize() >= 20
    assert ax.yaxis.label.get_fontsize() >= 20

    xticks = list(ax.get_xticks())
    assert xticks == [0, 2, 4, 6, 8]
    xticklabels = ax.get_xticklabels()
    yticklabels = ax.get_yticklabels()
    assert [tick.get_text() for tick in xticklabels] == ["0", "2", "4", "6", "8"]
    assert xticklabels[0].get_fontsize() >= 18
    assert yticklabels[0].get_fontsize() >= 18

    yticks = list(ax.get_yticks())
    ytick_steps = [round(next_tick - tick, 8) for tick, next_tick in zip(yticks, yticks[1:])]
    assert ytick_steps
    assert set(ytick_steps) == {100.0}

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    axes_box = ax.get_window_extent(renderer=renderer)
    for label in xticklabels:
        assert label.get_window_extent(renderer=renderer).y1 <= axes_box.y0
