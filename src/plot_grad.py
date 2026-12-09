# -*- coding: utf-8 -*-
"""Gradient of the objective function with respect to each fitted parameter at one iteration (paper Figure S2).

Reads the grad-NNNN.data files written by the GUI ("Value" or "Gradient Value" column, then the parameter label).
Parameters are listed top to bottom in file order; positive gradients are blue, negative ones red.
"""
import os

import matplotlib.pyplot as plt

import plot_style as ps

FONTS = {"label": 16, "xticks": 14, "yticks": 12, "values": 11}


def _load_gradients(input_path):
    values, labels = [], []
    with open(input_path, encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text or set(text) <= set("-="):
                continue
            parts = text.split(None, 1)
            try:
                value = float(parts[0])
            except ValueError:
                continue  # header line
            values.append(value)
            labels.append(parts[1].strip() if len(parts) > 1 else "")
    if not values:
        raise ValueError(f"No gradient values found in {input_path}")
    return values, labels


def _build_gradient_figure(values, labels, annotate=False):
    count = len(values)
    fig, ax = plt.subplots(figsize=(12, max(6.0, 0.3 * count + 1.5)))
    positions = list(range(count))
    colors = ["skyblue" if value >= 0 else "salmon" for value in values]
    bars = ax.barh(positions, values, color=colors, edgecolor="black", linewidth=0.8)
    ax.set_yticks(positions)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.axvline(0, color="black", linewidth=1)
    ax.set_xlabel("Gradient value", fontsize=FONTS["label"])
    ax.set_ylabel("Parameter", fontsize=FONTS["label"])
    ax.tick_params(axis="x", labelsize=FONTS["xticks"])
    ax.tick_params(axis="y", labelsize=FONTS["yticks"])
    ax.grid(False)
    ax.margins(y=0.01, x=0.08 if annotate else 0.04)
    if annotate:
        span = (max(values) - min(values)) or 1.0
        for bar in bars:
            width = bar.get_width()
            offset = 0.01 * span if width >= 0 else -0.01 * span
            ax.text(width + offset, bar.get_y() + bar.get_height() / 2, f"{width:.2e}", va="center",
                    ha="left" if width >= 0 else "right", fontsize=FONTS["values"])
    fig.tight_layout()
    return fig


def plot_gradient(input_path, show=True, return_figure=False, annotate=False, output_filename=None):
    if not os.path.exists(input_path):
        print(f"File not found: {input_path}")
        return None
    values, labels = _load_gradients(input_path)
    fig = _build_gradient_figure(values, labels, annotate)
    output_image_path = output_filename or os.path.splitext(input_path)[0] + ".png"
    return ps.finish(fig, output_image_path, show, return_figure)


if __name__ == "__main__":
    target_file = "grad-0000.data"
    if os.path.exists(target_file):
        plot_gradient(target_file)
    else:
        print(f"File not found: {target_file}")
