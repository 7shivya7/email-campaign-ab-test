"""Figures shared by the notebook, the README and the memo."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

from emailtest.data import ROOT

INK, SOFT, RULE = "#1f1430", "#75697f", "#e5dfe8"
COLOR = {"none": "#b9aebf", "womens": "#ff8a3d", "mens": "#6d28d9", "rule": INK}
NAME = {"none": "No email", "womens": "Women's email", "mens": "Men's email"}
FIGURES = ROOT / "figures"
TITLE_FONT = font_manager.FontProperties(fname=ROOT / "assets" / "Fraunces.ttf", size=20)

plt.rcParams.update(
    {
        "font.family": ["Inter", "DejaVu Sans"],
        "font.size": 11.5,
        "text.color": INK,
        "xtick.color": SOFT,
        "ytick.color": INK,
        "axes.edgecolor": RULE,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "savefig.dpi": 180,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.2,
    }
)


def _finish(fig: plt.Figure, title: str, name: str) -> plt.Figure:
    fig.suptitle(title, x=0.02, ha="left", fontproperties=TITLE_FONT)
    fig.tight_layout()
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png")
    return fig


def _dollars(value: float, signed: bool = False) -> str:
    sign = "-" if value < 0 else "+" if signed and value > 0 else ""
    return f"{sign}${abs(value):.2f}"


def buyers(df: pd.DataFrame) -> plt.Figure:
    """One dot per buyer, out of every 10,000 customers."""
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6))
    for ax, arm in zip(axes, NAME, strict=True):
        count = round(df.loc[df["arm"] == arm, "conversion"].mean() * 10_000)
        spot = np.arange(count)
        ax.scatter(spot % 10, spot // 10, s=105, color=COLOR[arm], linewidths=0)
        ax.set(xlim=(-0.7, 9.7), ylim=(-0.7, 15.5), aspect="equal")
        ax.axis("off")
        ax.text(-0.4, count // 10 + 2.1, str(count), size=30, weight="bold", va="center")
        ax.text(3.9 if count > 99 else 2.9, count // 10 + 2.1, NAME[arm], color=SOFT, va="center")
    return _finish(fig, "Buyers out of every 10,000 customers", "buyers")


def intervals(table: pd.DataFrame, title: str, name: str) -> plt.Figure:
    """Effects with 95% ranges. Needs columns label, arm, effect, low and high."""
    fig, ax = plt.subplots(figsize=(10, 0.62 * len(table) + 1.5))
    y = np.arange(len(table))
    colors = [COLOR[a] for a in table["arm"]]
    ax.axvline(0, color=INK, lw=1)
    ax.hlines(y, table["low"], table["high"], color=colors, lw=7, alpha=0.28, capstyle="round")
    ax.scatter(table["effect"], y, s=110, color=colors, zorder=3)
    edge = max(table["high"].max(), 0)
    for row, effect in zip(y, table["effect"], strict=True):
        ax.text(edge + 0.12, row, _dollars(effect, signed=True), va="center", weight="bold")
    ax.set_yticks(y, table["label"])
    ax.set_xlim(None, edge + 0.4)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(lambda v, _: _dollars(v))
    return _finish(fig, title, name)
