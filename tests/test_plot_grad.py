from pathlib import Path
import sys

import matplotlib
import pytest

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_grad  # noqa: E402


@pytest.mark.parametrize("header", ["Value                Parameter Label", "Gradient Value       Parameter Label"])
def test_gradients_are_drawn_in_file_order_without_title(tmp_path, header):
    data = tmp_path / "grad-0016.data"
    data.write_text(header + "\n" + "-" * 60 + "\n"
                    "-1.55e+01             BONDSB:UNL-1.2\n"
                    "9.51e+00             BONDSK:UNL-2.3\n"
                    "-7.71e+01             ANGLESB:UNL-19.10.20\n", encoding="utf-8")

    output_path, fig = plot_grad.plot_gradient(str(data), show=False, return_figure=True)

    assert Path(output_path) == tmp_path / "grad-0016.png"
    assert (tmp_path / "grad-0016.pdf").exists()
    ax = fig.axes[0]
    assert ax.get_title() == ""
    assert ax.get_xlabel() == "Gradient value" and ax.get_ylabel() == "Parameter"
    assert [label.get_text() for label in ax.get_yticklabels()] == ["BONDSB:UNL-1.2", "BONDSK:UNL-2.3",
                                                                     "ANGLESB:UNL-19.10.20"]
    assert ax.yaxis_inverted()
    assert [patch.get_width() for patch in ax.patches] == [-15.5, 9.51, -77.1]
    assert len(ax.texts) == 0
    assert not any(line.get_visible() for line in ax.get_xgridlines())


def test_values_can_be_written_on_the_bars(tmp_path):
    data = tmp_path / "grad-0001.data"
    data.write_text("Value  Parameter Label\n----\n2.0 A\n-1.0 B\n", encoding="utf-8")

    _, fig = plot_grad.plot_gradient(str(data), show=False, return_figure=True, annotate=True)

    assert [text.get_text() for text in fig.axes[0].texts] == ["2.00e+00", "-1.00e+00"]
