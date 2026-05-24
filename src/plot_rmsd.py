import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator


READABLE_FONTS = {
    "suptitle": 22,
    "title": 22,
    "label": 20,
    "ticks": 18,
    "missing": 16,
}


def _load_rmsd_frame(input_filename):
    try:
        df = pd.read_csv(input_filename, sep=r"\s+", skiprows=[1])
    except Exception as exc:
        print(f"读取文件出错: {exc}")
        return None

    if "Iter" in df.columns and "Iteration" not in df.columns:
        df.rename(columns={"Iter": "Iteration"}, inplace=True)

    required_cols = ["Iteration", "Bonds", "Angles", "Dihedrals", "Impropers"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        print(f"错误：在文件 {input_filename} 中缺少列: {', '.join(missing_cols)}")
        return None

    return df


def _apply_readable_layout(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    suptitle = fig._suptitle
    top_axes = fig.axes[:2]
    top_value = fig.subplotpars.top

    if suptitle is None:
        return

    while top_value > 0.78:
        title_box = suptitle.get_window_extent(renderer=renderer)
        overlaps = [title_box.overlaps(ax.get_tightbbox(renderer)) for ax in top_axes]
        if not any(overlaps):
            return
        top_value -= 0.03
        fig.subplots_adjust(top=top_value)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()


def _adaptive_integer_ticks(iterations, max_ticks=10):
    start = int(iterations.min())
    end = int(iterations.max())
    if start == end:
        return [start]

    candidate_steps = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50]
    raw_step = max(1, (end - start + max_ticks - 2) // (max_ticks - 1))
    step = next((item for item in candidate_steps if item >= raw_step), raw_step)
    return list(range(start, end + 1, step))


def _configure_axis_ticks(ax, iterations):
    ax.set_xlim(float(iterations.min()), float(iterations.max()))
    ax.set_xticks(_adaptive_integer_ticks(iterations))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=4, steps=[1, 2, 2.5, 5, 10]))


def _build_rmsd_figure(df, source_name):
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 14.0))
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.08, top=0.86, hspace=0.44, wspace=0.30)
    axes_flat = axes.flatten()

    data_map = [
        ("Bonds", "blue"),
        ("Angles", "green"),
        ("Dihedrals", "red"),
        ("Impropers", "purple"),
    ]

    for ax, (col_name, color) in zip(axes_flat, data_map):
        ax.set_facecolor("white")
        ax.plot(
            df["Iteration"],
            df[col_name],
            marker="o",
            markersize=8,
            markerfacecolor=color,
            markeredgecolor="white",
            markeredgewidth=0.8,
            color=color,
            linewidth=2.2,
        )
        ax.set_title(col_name, fontsize=READABLE_FONTS["title"], fontweight="bold", pad=10)
        ax.set_xlabel("Iteration", fontsize=READABLE_FONTS["label"])
        ax.set_ylabel("RMSD (nm)", fontsize=READABLE_FONTS["label"])
        ax.tick_params(axis="both", which="major", labelsize=READABLE_FONTS["ticks"], pad=6)
        ax.grid(False)
        ax.margins(x=0.0, y=0.12)
        _configure_axis_ticks(ax, df["Iteration"])

    fig.suptitle(
        f"Optimization Progress: {source_name}",
        fontsize=READABLE_FONTS["suptitle"],
        fontweight="bold",
        y=0.975,
    )
    _apply_readable_layout(fig)
    return fig


def plot_molecular_data(input_filename, output_filename="bond_angle_rmsd.png", show=True, return_figure=False):
    if not os.path.exists(input_filename):
        print(f"错误: 找不到文件 {input_filename}")
        return None

    df = _load_rmsd_frame(input_filename)
    if df is None:
        return None

    source_name = os.path.basename(input_filename)
    fig = _build_rmsd_figure(df, source_name)
    fig.savefig(output_filename, dpi=300, bbox_inches="tight")
    print(f"图像已保存至: {output_filename}")

    if show:
        plt.show()
    elif not return_figure:
        plt.close(fig)

    if return_figure:
        return output_filename, fig

    return output_filename


if __name__ == "__main__":
    input_file = "rmsd-history.data"
    if os.path.exists(input_file):
        plot_molecular_data(input_file)
    else:
        print(f"未找到文件: {input_file}")
