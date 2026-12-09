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

EPS_DATA = """\
Iter   Dens_Ref     Dens_Calc    Dens_Delta Hvap_Ref     Hvap_Calc    Hvap_Delta Eps_Ref    Eps_Calc   Eps_Delta
----------------------------------------------------------------------------------------------------------------------
0      776.690      755.560      -21.130    33.225       35.620       2.395      35.950     27.460     -8.490
1      776.690      770.100      -6.590     33.225       33.400       0.175      35.950     {eps1}     -3.000
2      776.690      775.000      -1.690     33.225       33.300       0.075      35.950     {eps2}     -2.000
"""

SCORE_DATA = """\
Iter   Dens_Obj     Hvap_Obj     LiqLiq       Reg        Total        Grad
-------------------------------------------------------------------------------------
0      7.3388e+00   6.3734e+01   9.3319e+01   0.0000e+00 9.3319e+01   1.0000e+02
1      7.1000e-01   3.4000e-01   {obj1}   1.0000e-02 4.0000e+00   3.0000e+01
2      4.0000e-02   6.0000e-02   {obj2}   2.0000e-02 2.0000e+00   1.0000e+01
"""


def _letters(axes):
    return [text.get_text() for ax in axes for text in ax.texts]


def test_single_run_without_objective_or_dielectric(tmp_path):
    data_path = tmp_path / "density-hvap-0004.data"
    data_path.write_text(SAMPLE_DATA, encoding="utf-8")

    result_path, fig = plot_den_hvap.plot_data(str(data_path), output_filename=str(tmp_path / "density_hvap.png"),
                                               show=False, return_figure=True)

    assert Path(result_path).exists()
    assert (tmp_path / "density_hvap.pdf").exists()
    assert [ax.get_title() for ax in fig.axes] == ["Density", "Heat of vaporization"]
    assert [ax.get_ylabel() for ax in fig.axes] == ["Density (kg/m$^3$)", "Hvap (kJ/mol)"]
    assert _letters(fig.axes) == ["A", "B"]
    legend = fig.axes[0].get_legend()
    assert [text.get_text() for text in legend.get_texts()][-1] == "Experiment"
    experiment = [line for line in fig.axes[0].lines if line.get_label() == "Experiment"][0]
    assert set(experiment.get_ydata()) == {786.0}
    for ax in fig.axes:
        assert ax.title.get_fontsize() == 22
        assert not any(line.get_visible() for line in ax.get_xgridlines())


def _run(tmp_path, name, eps, obj):
    folder = tmp_path / name / "lj.tmp" / "ligand_liquid" / "iter_0002"
    folder.mkdir(parents=True)
    (folder / "density-hvap-0002.data").write_text(EPS_DATA.format(eps1=eps[0], eps2=eps[1]), encoding="utf-8")
    (folder / "score-0002.data").write_text(SCORE_DATA.format(obj1=obj[0], obj2=obj[1]), encoding="utf-8")
    return folder / "density-hvap-0002.data"


def test_two_runs_with_dielectric_and_objective_are_overlaid(tmp_path):
    lj_only = _run(tmp_path, "acn-lj", ("25.100", "25.900"), ("3.0000e+01", "3.4000e+01"))
    joint = _run(tmp_path, "acn-joint", ("30.800", "31.600"), ("1.0000e+01", "8.0000e+00"))

    _, fig = plot_den_hvap.plot_data([str(lj_only), str(joint)], output_filename=str(tmp_path / "liquid.png"),
                                     show=False, return_figure=True)

    assert [ax.get_title() for ax in fig.axes] == ["Liquid target", "Density", "Heat of vaporization",
                                                    "Dielectric constant"]
    assert fig.axes[3].get_ylabel() == r"$\varepsilon_r$"
    assert _letters(fig.axes) == ["A", "B", "C", "D"]
    legend = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert legend == ["acn-lj", "acn-joint", "Experiment"]
    joint_eps = [line for line in fig.axes[3].lines if line.get_label() == "acn-joint"][0]
    assert list(joint_eps.get_ydata()) == [27.46, 30.8, 31.6]
    joint_obj = [line for line in fig.axes[0].lines if line.get_label() == "acn-joint"][0]
    assert list(joint_obj.get_ydata()) == [93.319, 10.0, 8.0]
