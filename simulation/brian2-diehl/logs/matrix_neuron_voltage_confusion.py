import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

OUT_DIR = Path("./261110-threshold-variance-0-5mV")
OUTPUT_FILE = "./261110-threshold-variance-0-5mV/confusion_matrix_grid.png"

# Horizontal axis: voltage, left to right
VOLTAGES = [0, 1, 2, 3, 4, 5]  # mV

# Vertical axis: neuron count, top to bottom
NEURON_COUNTS = [400, 800, 1200, 1600]

DPI = 300

# Landscape canvas: wider than tall
FIGSIZE = (18, 12)

MATRIX_PATTERN = re.compile(
    r"Accuracy:\s*[\d.]+\s*\n\s*\[\s*\[.*?\]\s*\]",
    re.DOTALL,
)


def parse_confusion_matrix(path):
    text = path.read_text()

    match = re.search(
        r"Accuracy:\s*[\d.]+\s*\n(.*?)(?:\n\s*Saving|\Z)",
        text,
        re.DOTALL,
    )

    if not match:
        raise ValueError(f"Could not find confusion matrix in {path}")

    block = match.group(1)

    rows = re.findall(r"\[([^\[\]]+)\]", block)

    if len(rows) != 10:
        raise ValueError(
            f"Expected 10 matrix rows in {path}, found {len(rows)}"
        )

    matrix = np.array(
        [[float(value) for value in row.split()] for row in rows]
    )

    if matrix.shape != (10, 10):
        raise ValueError(
            f"Expected a 10 x 10 matrix in {path}, got {matrix.shape}"
        )

    return matrix


def find_output_file(voltage, neurons):
    pattern = f"diehl-sigma-{voltage}mV-{neurons}neuron-*.out"
    matches = sorted(OUT_DIR.glob(pattern))

    if not matches:
        raise FileNotFoundError(
            f"No output file found for {voltage} mV and {neurons} neurons: {pattern}"
        )

    if len(matches) > 1:
        print(f"Warning: multiple matches for {pattern}; using {matches[0]}")

    return matches[0]


def main():
    matrices = np.empty(
        (len(NEURON_COUNTS), len(VOLTAGES), 10, 10)
    )

    for row, neurons in enumerate(NEURON_COUNTS):
        for column, voltage in enumerate(VOLTAGES):
            path = find_output_file(voltage, neurons)
            matrices[row, column] = parse_confusion_matrix(path)
            print(f"Loaded {path.name}")

    vmin = 0.0
    vmax = matrices.max()

    sns.set_theme(style="white")

    fig, axes = plt.subplots(
        nrows=len(NEURON_COUNTS),
        ncols=len(VOLTAGES),
        figsize=FIGSIZE,
        constrained_layout=True,
    )

    for row, neurons in enumerate(NEURON_COUNTS):
        for column, voltage in enumerate(VOLTAGES):
            ax = axes[row, column]

            sns.heatmap(
                matrices[row, column],
                ax=ax,
                annot=True,
                fmt=".2f",
                cmap="Blues",
                vmin=vmin,
                vmax=vmax,
                cbar=False,
                xticklabels=[str(i) for i in range(10)],
                yticklabels=[str(i) for i in range(10)],
                linewidths=0.5,
                linecolor="lightgrey",
                square=True,
                annot_kws={"fontsize": 5},
            )

            ax.set_title(
                f"{voltage} mV",
                fontsize=9,
                fontweight="bold",
                pad=4,
            )

            ax.tick_params(axis="both", labelsize=6)

            if column == 0:
                ax.set_ylabel(
                    f"{neurons} neurons\nTrue label",
                    fontsize=8,
                    labelpad=4,
                )
            else:
                ax.set_ylabel("")

            if row == len(NEURON_COUNTS) - 1:
                ax.set_xlabel("Predicted label", fontsize=8, labelpad=4)
            else:
                ax.set_xlabel("")

    fig.suptitle(
        "Normalised confusion matrices",
        fontsize=18,
        fontweight="bold",
        y=0.995,
    )

    cbar_ax = fig.add_axes([0.975, 0.08, 0.012, 0.84])
    norm = plt.Normalize(vmin=vmin, vmax=vmax)
    sm = plt.cm.ScalarMappable(cmap="Blues", norm=norm)
    sm.set_array([])
    fig.colorbar(sm, cax=cbar_ax, label="Normalised proportion")

    fig.savefig(
        OUTPUT_FILE,
        dpi=DPI,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    print(f"Confusion-matrix grid generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
