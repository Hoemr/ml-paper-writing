"""A single-column mathematical illustration with local Maple Mono labels."""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties

FONTS = Path(__file__).resolve().parent / "fonts"


def plot(output):
    tick = FontProperties(fname=str(FONTS / "MapleMono-Regular.ttf"), size=8)
    legend = FontProperties(fname=str(FONTS / "MapleMono-SemiBold.ttf"), size=8)
    x = np.linspace(-4, 4, 401)
    with mpl.rc_context({"pdf.fonttype": 42, "text.usetex": False, "mathtext.fontset": "cm"}):
        fig, ax = plt.subplots(figsize=(3.25, 1.78))
        fig.subplots_adjust(left=0.158, right=0.965, bottom=0.21, top=0.934)
        ax.set(xlim=(-4, 4), ylim=(-0.17, 4.18), xticks=[-4, -2, 0, 2, 4], yticks=[0, 1, 2, 3, 4])
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce2e7", linewidth=0.5)
        ax.spines[["top", "right"]].set_visible(False)
        for side in ("bottom", "left"):
            ax.spines[side].set(color="#52616e", linewidth=0.65)
        ax.tick_params(length=2.5, width=0.65, colors="#34434e", pad=2)
        for label in [*ax.get_xticklabels(), *ax.get_yticklabels()]:
            label.set_fontproperties(tick)
        ax.set_xlabel(r"$x$", fontsize=11, labelpad=0)
        ax.set_ylabel(r"$f(x)$", fontsize=11, rotation=0, labelpad=14, va="center")
        ax.plot(x, np.logaddexp(0, x), color="#00766e", lw=1.65, label="Softplus")
        ax.plot(x, np.maximum(0, x), color="#ac4819", lw=1.4, ls=(0, (3, 2)), label="ReLU")
        ax.legend(loc="upper left", frameon=False, prop=legend, handlelength=1.9, handletextpad=0.6)
        fig.savefig(output)
        plt.close(fig)


if __name__ == "__main__":
    plot("curves.pdf")
