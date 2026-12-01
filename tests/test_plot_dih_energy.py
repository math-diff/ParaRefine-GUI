from pathlib import Path
import sys

import matplotlib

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


def test_plot_energy_uses_conformation_label_and_energy_units(tmp_path):
    data_path = tmp_path / "EnergyCompare.txt"
    out_path = tmp_path / "dih_energy.png"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    output_path, fig = plot_dih_energy.plot_energy(
        str(data_path),
        str(out_path),
        show=False,
        return_figure=True,
    )

    assert Path(output_path).exists()
    aspect_ratio = fig.get_size_inches()[0] / fig.get_size_inches()[1]
    assert abs(aspect_ratio - (10 / 6)) < 0.05

    ax = fig.axes[0]
    assert ax.get_title() == "Energy Analysis"
    assert ax.get_xlabel() == "Conformation index"
    assert ax.get_ylabel() == "Energy (kJ/mol)"
    assert ax.xaxis.label.get_fontsize() >= 20
    assert ax.yaxis.label.get_fontsize() >= 20
    assert ax.get_xticklabels()[0].get_fontsize() >= 18
    assert ax.get_yticklabels()[0].get_fontsize() >= 18
    assert not any(line.get_visible() for line in ax.get_xgridlines())
    assert not any(line.get_visible() for line in ax.get_ygridlines())
    assert len(ax.lines) == 3
    assert {line.get_linewidth() for line in ax.lines} == {2.0}

    assert fig.legends == []
    legend = ax.get_legend()
    assert legend is not None
    assert [text.get_text() for text in legend.get_texts()] == ["QMEnergy", "MMEnergy", "DeltaE(MM-QM)"]

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    title_box = ax.title.get_window_extent(renderer=renderer)
    axes_box = ax.get_window_extent(renderer=renderer)
    legend_box = legend.get_window_extent(renderer=renderer)

    assert not title_box.overlaps(axes_box)
    assert axes_box.contains(*legend_box.get_points()[0])
    assert axes_box.contains(*legend_box.get_points()[1])
