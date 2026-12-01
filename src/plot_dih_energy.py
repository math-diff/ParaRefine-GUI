import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager
from matplotlib.ticker import MaxNLocator


READABLE_FONTS = {
    "title": 22,
    "label": 20,
    "ticks": 18,
    "legend": 14,
}


def _pick_cjk_font():
    available_families = {item.name for item in font_manager.fontManager.ttflist}
    candidates = [
        "AR PL UMing CN",
        "Noto Serif CJK SC",
        "Noto Sans Mono CJK SC",
        "Droid Sans Fallback",
    ]
    return next((item for item in candidates if item in available_families), "sans-serif")


CJK_FONT = _pick_cjk_font()


def _load_energy_frame(input_path):
    try:
        df = pd.read_csv(input_path, sep=r"\s+")
    except Exception as exc:
        raise RuntimeError(f"读取文件失败: {exc}") from exc

    if df.empty:
        raise ValueError("输入文件为空")

    if df.columns[0] == "#":
        column_names = df.columns[1:].tolist()
        df = df.iloc[:, :-1].copy()
        df.columns = column_names

    required_cols = ["Num", "QMEnergy", "MMEnergy", "DeltaE(MM-QM)"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"输入文件中缺少必要的列: {', '.join(missing_cols)}")

    frame = df[required_cols].copy()
    for column in required_cols:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame.dropna(inplace=True)
    frame["Num"] = frame["Num"].astype(int)
    return frame


def _adaptive_integer_ticks(values, max_ticks=8):
    start = int(values.min())
    end = int(values.max())
    if start == end:
        return [start]

    candidate_steps = [1, 2, 5, 10, 20, 25, 50, 100, 120, 150, 200]
    raw_step = max(1, (end - start + max_ticks - 2) // (max_ticks - 1))
    step = next((item for item in candidate_steps if item >= raw_step), raw_step)
    return list(range(start, end + 1, step))


def _build_energy_figure(df):
    fig, ax = plt.subplots(figsize=(12.0, 7.2))
    fig.subplots_adjust(left=0.12, right=0.98, bottom=0.18, top=0.88)

    x_values = df["Num"]
    lines = [
        ("QMEnergy", "red"),
        ("MMEnergy", "blue"),
        ("DeltaE(MM-QM)", "green"),
    ]

    for column, color in lines:
        ax.plot(
            x_values,
            df[column],
            label=column,
            color=color,
            linewidth=2.0,
        )

    ax.set_facecolor("white")
    ax.set_title("Energy Analysis", fontsize=READABLE_FONTS["title"], fontweight="bold", pad=16)
    ax.set_xlabel("Conformation index", fontsize=READABLE_FONTS["label"])
    ax.set_ylabel("Energy (kJ/mol)", fontsize=READABLE_FONTS["label"])
    ax.tick_params(axis="both", which="major", labelsize=READABLE_FONTS["ticks"], pad=6)
    ax.grid(False)
    ax.margins(x=0.02, y=0.18)
    ax.set_xticks(_adaptive_integer_ticks(x_values))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, min_n_ticks=5, steps=[1, 2, 2.5, 5, 10]))

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 0.98),
        ncol=3,
        frameon=False,
        borderaxespad=0.0,
        fontsize=READABLE_FONTS["legend"],
        handlelength=2.0,
    )
    return fig


def plot_energy(input_path, save_path="dih_energy.png", show=True, return_figure=False):
    df = _load_energy_frame(input_path)
    fig = _build_energy_figure(df)

    fig.savefig(save_path, dpi=300, bbox_inches="tight")
    print(f"图片已保存为: {save_path}")

    if show:
        plt.show()
    elif not return_figure:
        plt.close(fig)

    if return_figure:
        return save_path, fig

    return save_path


if __name__ == "__main__":
    target_file = "EnergyCompare.txt"
    if os.path.exists(target_file):
        plot_energy(target_file, "dih_energy.png")
    else:
        print("当前目录下未找到 EnergyCompare.txt")
