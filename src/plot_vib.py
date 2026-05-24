import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MultipleLocator


READABLE_FONTS = {
    "label": 20,
    "ticks": 18,
}


def _load_vib_frame(file_path):
    try:
        df = pd.read_csv(file_path, sep=r"\s+", skiprows=[1])
    except Exception as exc:
        print(f"读取文件出错: {exc}")
        return None

    df.columns = [column.strip() for column in df.columns]

    required_columns = ["Mode", "Difference"]
    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        print(f"错误：文件中缺少列: {', '.join(missing_columns)}")
        return None

    df = df[required_columns].copy()
    df["Mode"] = pd.to_numeric(df["Mode"], errors="coerce")
    df["Difference"] = pd.to_numeric(df["Difference"], errors="coerce")
    df.dropna(inplace=True)
    df["Mode"] = df["Mode"].astype(int)
    return df


def _mode_ticks(modes, step=2):
    start = int(modes.min())
    end = int(modes.max())
    if start == end:
        return [start]
    return list(range(start, end + 1, step))


def _build_vib_figure(df):
    fig, ax = plt.subplots(figsize=(12, 6))

    ax.bar(
        df["Mode"],
        df["Difference"],
        color="skyblue",
        edgecolor="navy",
        linewidth=0.8,
        alpha=0.85,
        width=0.82,
    )
    ax.set_xlabel("Vibrational Mode", fontsize=READABLE_FONTS["label"])
    ax.set_ylabel(r"Difference (cm$^{-1}$)", fontsize=READABLE_FONTS["label"])
    ax.tick_params(axis="x", labelsize=READABLE_FONTS["ticks"], rotation=0, pad=6)
    ax.tick_params(axis="y", labelsize=READABLE_FONTS["ticks"])
    ax.set_xticks(_mode_ticks(df["Mode"]))
    ax.yaxis.set_major_locator(MultipleLocator(100))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.grid(False)
    ax.margins(x=0.01, y=0.10)
    ax.set_xlim(df["Mode"].min() - 0.6, df["Mode"].max() + 0.6)

    fig.tight_layout()
    return fig


def plot_difference_bar(file_path, output_image_path, show=True, return_figure=False):
    df = _load_vib_frame(file_path)
    if df is None:
        return None

    fig = _build_vib_figure(df)
    fig.savefig(output_image_path, dpi=300, bbox_inches="tight")
    print(f"处理成功！图片已保存为: {output_image_path}")

    if show:
        plt.show()
    elif not return_figure:
        plt.close(fig)

    if return_figure:
        return output_image_path, fig

    return output_image_path


if __name__ == "__main__":
    target_file = "vib-0000.data"
    if os.path.exists(target_file):
        output_file = f"vib-difference-{os.path.splitext(os.path.basename(target_file))[0].split('-')[-1]}.png"
        plot_difference_bar(target_file, output_file)
    else:
        print(f"未找到文件: {target_file}")
