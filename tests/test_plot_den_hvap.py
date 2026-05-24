from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_den_hvap  # noqa: E402


SAMPLE_DATA = """\
Iter   Dens_Ref     Dens_Calc    Dens_Delta Hvap_Ref     Hvap_Calc    Hvap_Delta
-------------------------------------------------------------------------------------
0      786.000      781.211      -4.789     33.200       37.371       4.171
1      786.000      770.480      -15.520    33.200       32.878       -0.322
2      786.000      786.731      0.731      33.200       33.657       0.457
3      786.000      778.220      -7.780     33.200       34.881       1.681
4      786.000      773.678      -12.322    33.200       34.261       1.061
"""


def test_plot_density_hvap_uses_score_readable_fonts(tmp_path):
    data_path = tmp_path / "density-hvap-0004.data"
    output_path = tmp_path / "density_hvap.png"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    result_path, fig = plot_den_hvap.plot_data(
        str(data_path),
        output_filename=str(output_path),
        show=False,
        return_figure=True,
    )

    assert Path(result_path).exists()
    assert len(fig.axes) == 2
    assert fig.axes[0].get_ylabel() == "Density (kg/m$^3$)"
    assert fig.axes[1].get_ylabel() == "Hvap (kJ/mol)"

    for ax in fig.axes:
        assert ax.title.get_fontsize() == 22
        assert ax.xaxis.label.get_fontsize() == 20
        assert ax.yaxis.label.get_fontsize() == 20
        assert ax.get_xticklabels()[0].get_fontsize() == 18
        assert ax.get_yticklabels()[0].get_fontsize() == 18
        assert not any(line.get_visible() for line in ax.get_xgridlines())
        assert not any(line.get_visible() for line in ax.get_ygridlines())

        legend = ax.get_legend()
        assert legend is not None
        assert legend.get_texts()[0].get_fontsize() >= 16

        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        title_box = ax.title.get_window_extent(renderer=renderer)
        axes_box = ax.get_window_extent(renderer=renderer)
        legend_box = legend.get_window_extent(renderer=renderer)

        assert not title_box.overlaps(axes_box)
        assert axes_box.contains(*legend_box.get_points()[0])
        assert axes_box.contains(*legend_box.get_points()[1])
