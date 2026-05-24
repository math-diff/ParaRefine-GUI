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


def _load_score_frame(filename):
    try:
        df = pd.read_csv(filename, sep=r"\s+", skiprows=[1])
    except Exception as exc:
        print(f"读取文件出错: {exc}")
        return None

    mapping = {
        "Iter": "Iteration",
        "|grad|": "Gradient",
        "|gradient|": "Gradient",
        "Grad": "Gradient",
        "Reg": "Regularization",
        "LiqLiq": "Target",
    }
    df.rename(columns=mapping, inplace=True)

    if "Target" not in df.columns:
        if "ligand_optgeo" in df.columns and "ligand_vib" in df.columns:
            df["Target"] = df["ligand_optgeo"] + df["ligand_vib"]
        elif "ligand_optgeo" in df.columns:
            df["Target"] = df["ligand_optgeo"]

    if "Iteration" not in df.columns:
        print(f"错误：在文件 {filename} 中未找到迭代列 (Iter 或 Iteration)。")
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


def _build_score_figure(df, source_name):
    plot_cols = ["Target", "Regularization", "Total", "Gradient"]
    styles = {
        "Target": {"color": "blue", "marker": "o"},
        "Regularization": {"color": "green", "marker": "o"},
        "Total": {"color": "red", "marker": "o"},
        "Gradient": {"color": "purple", "marker": "o"},
    }

    fig, axes = plt.subplots(2, 2, figsize=(14.0, 14.0))
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.08, top=0.86, hspace=0.44, wspace=0.30)
    axes_flat = axes.flatten()

    for i, col_name in enumerate(plot_cols):
        ax = axes_flat[i]
        ax.set_facecolor("white")

        if col_name in df.columns:
            style = styles.get(col_name, {"color": "black", "marker": "o"})
            ax.plot(
                df["Iteration"],
                df[col_name],
                marker=style["marker"],
                markersize=8,
                markerfacecolor=style["color"],
                markeredgecolor="white",
                markeredgewidth=0.8,
                color=style["color"],
                linewidth=2.2,
            )
            ax.set_xlabel("Iteration", fontsize=READABLE_FONTS["label"])
            ax.set_ylabel("Value", fontsize=READABLE_FONTS["label"])
            ax.tick_params(axis="both", which="major", labelsize=READABLE_FONTS["ticks"], pad=6)
            ax.grid(False)
            ax.margins(x=0.0, y=0.12)
        else:
            ax.text(
                0.5,
                0.5,
                f"{col_name} Not Found",
                ha="center",
                va="center",
                color="gray",
                fontsize=READABLE_FONTS["missing"],
                transform=ax.transAxes,
            )
            ax.tick_params(axis="both", which="major", labelsize=READABLE_FONTS["ticks"], pad=6)
            ax.grid(False)

        ax.set_title(col_name, fontsize=READABLE_FONTS["title"], fontweight="bold", pad=10)
        _configure_axis_ticks(ax, df["Iteration"])

    fig.suptitle(
        f"Optimization Progress: {source_name}",
        fontsize=READABLE_FONTS["suptitle"],
        fontweight="bold",
        y=0.975,
    )
    _apply_readable_layout(fig)
    return fig


def plot_and_save(filename, show=True, return_figure=False):
    df = _load_score_frame(filename)
    if df is None:
        return None

    source_name = os.path.basename(filename)
    fig = _build_score_figure(df, source_name)

    base_name = os.path.splitext(filename)[0]
    output_name = f"{base_name}.png"
    fig.savefig(output_name, dpi=300, bbox_inches="tight")
    print(f"成功处理文件 {filename}，图表已保存为: {output_name}")

    if show:
        plt.show()
    elif not return_figure:
        plt.close(fig)

    if return_figure:
        return output_name, fig

    return output_name


if __name__ == "__main__":
    target_file = "score-0004.data"
    if os.path.exists(target_file):
        plot_and_save(target_file)
    else:
        print(f"未找到文件: {target_file}，请检查文件名。")
