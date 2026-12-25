"""Two charts for the README, drawn from the tables in results/."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import RESULTS

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
SERIES = {"tone_change": ("Tone change", "#257de0"), "tone": ("Tone level", "#f47230"),
          "eps_surprise": ("EPS surprise (for comparison)", "#00b894")}
WINDOWS = {"ret_gap": "Overnight gap\n(last close to open)", "ret_open_close": "Reaction day,\nopen to close",
           "ret_after5": "Next 5 days", "ret_after20": "Next 20 days", "ret_after60": "Next 60 days"}


def _frame(title: str, subtitle: str, height: float):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})
    fig, ax = plt.subplots(figsize=(8.4, height), dpi=200)
    fig.text(0.02, 0.965, title, fontsize=13, fontweight="bold", va="top")
    fig.text(0.02, 0.965 - 0.29 / height, subtitle, fontsize=9.5, color=MUTED, va="top")
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.axvline(0, color=MUTED, linewidth=1)
    return fig, ax


def where_priced() -> Path:
    table = pd.read_csv(RESULTS / "us_information_coefficients.csv")
    fig, ax = _frame("Tone is in the price by the opening bell",
                     "Average monthly rank correlation between the signal and the return, with 95% intervals", 4.9)
    for k, (signal, (label, color)) in enumerate(SERIES.items()):
        rows = table[table["signal"] == signal].set_index("window").loc[list(WINDOWS)]
        y = [i + (k - 1) * 0.22 for i in range(len(WINDOWS))]
        half = 1.96 * (rows["mean_ic"] / rows["t"]).abs()
        ax.hlines(y, rows["mean_ic"] - half, rows["mean_ic"] + half, color=color, linewidth=2)
        ax.scatter(rows["mean_ic"], y, s=52, color=color, edgecolor="white", linewidth=1.5, zorder=3, label=label)
        first = rows.iloc[0]
        ax.text(first["mean_ic"] + half.iloc[0] + 0.004, y[0], f"{first['mean_ic']:.3f}", va="center", fontsize=9, color=MUTED)
    ax.set_yticks(range(len(WINDOWS)), WINDOWS.values())
    ax.set_ylim(len(WINDOWS) - 0.5, -0.5)
    ax.set_xlim(-0.05, 0.15)
    ax.set_xticks([-0.05, 0, 0.05, 0.10, 0.15])
    ax.legend(loc="lower right", frameon=False, fontsize=9, borderaxespad=0.2)
    fig.subplots_adjust(left=0.2, right=0.97, top=0.84, bottom=0.07)
    path = RESULTS / "where_tone_is_priced.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def false_lead() -> Path:
    seen = pd.read_csv(RESULTS / "from_original_run" / "after_hours_minute_bars_by_period.csv")
    seen = seen[seen["signal"] == "tone"].set_index("period")
    new = pd.read_csv(RESULTS / "after_hours_holdout.csv")
    new = new[(new["signal"] == "tone") & (new["target"] == "ret_entry_to_close") & new["sample"].str.contains("holdout")].iloc[0]
    rows = [("2018 to 2023\nalready seen", seen.loc["2018 to 2023"]), ("2024 to Mar 2026\nalready seen", seen.loc["2024 to 2026-03"]),
            ("Apr to Dec 2026\nholdout, rule fixed first", new)]
    fig, ax = _frame("A promising pattern that new data did not confirm",
                     "After-hours long-short on tone: basis points per trading day before costs, with 95% intervals", 3.3)
    for y, (_, row) in enumerate(rows):
        color = "#257de0" if y == 2 else "#84b9f3"
        ax.hlines(y, row["ci_low_bp"], row["ci_high_bp"], color=color, linewidth=2)
        ax.scatter(row["gross_bp_per_day"], y, s=64, color=color, edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(row["ci_high_bp"] + 3, y, f"{row['gross_bp_per_day']:.1f}".replace("-", "\u2212"), va="center", fontsize=9.5, color=MUTED)
    ax.set_yticks(range(3), [name for name, _ in rows])
    ax.set_ylim(2.5, -0.6)
    ax.set_xlim(-90, 100)
    fig.subplots_adjust(left=0.235, right=0.97, top=0.77, bottom=0.1)
    path = RESULTS / "after_hours_false_lead.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def draw() -> list[Path]:
    return [where_priced(), false_lead()]
