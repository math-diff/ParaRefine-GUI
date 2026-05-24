import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator


READABLE_FONTS = {
    "title": 22,
    "label": 20,
    "ticks": 18,
    "legend": 16,
}


def _load_density_hvap_frame(file_path):
    df = pd.read_csv(file_path, sep=r"\s+", skiprows=[1])
    required_cols = ["Iter", "Dens_Ref", "Dens_Calc", "Hvap_Ref", "Hvap_Calc"]
    missing_cols = [column for column in required_cols if column not in df.columns]
    if missing_cols:
        raise ValueError(f"输入文件中缺少必要的列: {', '.join(missing_cols)}")

    frame = df[required_cols].copy()
    for column in required_cols:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame.dropna(inplace=True)
    frame["Iter"] = frame["Iter"].astype(int)
    return frame


def _adaptive_integer_ticks(iterations, max_ticks=8):
    start = int(iterations.min())
    end = int(iterations.max())
    if start == end:
        return [start]

    candidate_steps = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50]
    raw_step = max(1, (end - start + max_ticks - 2) // (max_ticks - 1))
    step = next((item for item in candidate_steps if item >= raw_step), raw_step)
    return list(range(start, end + 1, step))


def _configure_axis(ax, iterations):
    ax.set_xlabel("Iteration", fontsize=READABLE_FONTS["label"])
    ax.tick_params(axis="both", which="major", labelsize=READABLE_FONTS["ticks"], pad=6)
    ax.grid(False)
    ax.margins(x=0.02, y=0.18)
    ax.set_xticks(_adaptive_integer_ticks(iterations))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=4, steps=[1, 2, 2.5, 5, 10]))


def _build_density_hvap_figure(df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.5))
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.16, top=0.82, wspace=0.32)

    ax1.plot(df["Iter"], df["Dens_Ref"], color="black", linestyle="--", label="Dens_Ref", marker="o", linewidth=2.0)
    ax1.plot(df["Iter"], df["Dens_Calc"], color="red", linestyle="-", label="Dens_Calc", marker="s", linewidth=2.0)
    ax1.set_ylabel("Density (kg/m$^3$)", fontsize=READABLE_FONTS["label"])
    ax1.set_title("Density: Ref vs Calc", fontsize=READABLE_FONTS["title"], fontweight="bold", pad=16)
    _configure_axis(ax1, df["Iter"])
    ax1.legend(fontsize=READABLE_FONTS["legend"], loc="best", frameon=False)

    ax2.plot(df["Iter"], df["Hvap_Ref"], color="black", linestyle="--", label="Hvap_Ref", marker="o", linewidth=2.0)
    ax2.plot(df["Iter"], df["Hvap_Calc"], color="blue", linestyle="-", label="Hvap_Calc", marker="^", linewidth=2.0)
    ax2.set_ylabel("Hvap (kJ/mol)", fontsize=READABLE_FONTS["label"])
    ax2.set_title("Hvap: Ref vs Calc", fontsize=READABLE_FONTS["title"], fontweight="bold", pad=16)
    _configure_axis(ax2, df["Iter"])
    ax2.legend(fontsize=READABLE_FONTS["legend"], loc="best", frameon=False)

    return fig


def plot_data(file_path, output_filename=None, show=True, return_figure=False):
    try:
        df = _load_density_hvap_frame(file_path)
        fig = _build_density_hvap_figure(df)

        save_path = output_filename if output_filename else "density_hvap.png"
        fig.savefig(save_path, dpi=300, bbox_inches="tight")
        print(f"\n图表已保存为: {save_path}")

        if show:
            plt.show()
        elif not return_figure:
            plt.close(fig)

        if return_figure:
            return save_path, fig

        return save_path
    except FileNotFoundError:
        print(f"错误：找不到文件 '{file_path}'")
        return None
    except Exception as exc:
        print(f"处理数据时出错: {exc}")
        return None


if __name__ == "__main__":
    target_file = "density-hvap-0004.data"
    if os.path.exists(target_file):
        plot_data(target_file)
    else:
        print(f"当前目录下未找到 {target_file}")
