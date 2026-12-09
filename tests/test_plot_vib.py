from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_vib  # noqa: E402


def _vib_data(differences):
    lines = ["Mode     Reference       Calculated      Difference      Ref(dot)Calc",
             "-" * 75]
    for mode, difference in enumerate(differences):
        reference = 1000.0 + 10 * mode
        lines.append(f"{mode:<8} {reference:<15.4f} {reference + difference:<15.4f} {difference:<15.4f} 0.95")
    return "\n".join(lines) + "\n"


INITIAL = [-75.0, -98.0, 120.0, -440.0, 30.0, 12.0, -5.0]
FINAL = [-60.0, -80.0, 60.0, -210.0, 10.0, 5.0, -1.0]


def test_single_file_gives_one_panel(tmp_path):
    data = tmp_path / "vib-0000.data"
    data.write_text(_vib_data(INITIAL), encoding="utf-8")

    output_path, fig = plot_vib.plot_difference_bar(str(data), str(tmp_path / "vib-difference-0000.png"),
                                                    show=False, return_figure=True)

    assert Path(output_path).exists()
    assert (tmp_path / "vib-difference-0000.pdf").exists()
    assert len(fig.axes) == 1
    ax = fig.axes[0]
    assert ax.get_title(loc="left") == "Iteration 0"
    assert ax.get_xlabel() == "Vibrational mode index"
    assert "nu" in ax.get_ylabel() and "cm$^{-1}$" in ax.get_ylabel()
    assert [patch.get_height() for patch in ax.patches] == INITIAL
    assert not ax.spines["top"].get_visible() and not ax.spines["right"].get_visible()


def test_several_files_are_stacked_in_iteration_order_with_one_scale(tmp_path):
    first, last = tmp_path / "vib-0000.data", tmp_path / "vib-0016.data"
    first.write_text(_vib_data(INITIAL), encoding="utf-8")
    last.write_text(_vib_data(FINAL), encoding="utf-8")

    _, fig = plot_vib.plot_difference_bar(f"{last};{first}", str(tmp_path / "vib-difference-0000-0016.png"),
                                          show=False, return_figure=True)

    top, bottom = fig.axes
    assert top.get_title(loc="left") == "A    Iteration 0"
    assert bottom.get_title(loc="left") == "B    Iteration 16"
    assert top.get_ylim() == bottom.get_ylim()
    assert top.get_ylim()[0] < -440 and top.get_ylim()[1] > 120
    assert bottom.get_xlabel() == "Vibrational mode index"
    assert [patch.get_height() for patch in bottom.patches] == FINAL
