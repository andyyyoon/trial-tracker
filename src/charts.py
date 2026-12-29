"""Draw the charts shown in the README from the tables in data/trends."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from figure_style import apply_style
from trends import BEFORE, RECENT

TRENDS = Path("data/trends")
OUT = Path("charts")
BLUE, GREY, INK = "#257de0", "#b9b7ae", "#666666"
DISEASES = {
    "parkinsons": ("Parkinson's", "#257de0"),
    "alzheimers": ("Alzheimer's", "#f47230"),
    "als": ("ALS", "#00b894"),
    "huntingtons": ("Huntington's", "#f2a600"),
    "lewy_body": ("Lewy body", "#ee7fac"),
}
MIN_TRIALS = 20  # leave out approaches too small to compare
MIN_LABEL_GAP = 13  # space between line labels, in trials


def new_chart(title, height):
    fig, ax = plt.subplots(figsize=(7.2, height))
    ax.set_title(title)
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")  # size, dpi and margins come from figure_style
    plt.close(fig)


def trials_per_year():
    today = pd.Timestamp.today()
    last_year = today.year if today.month == 12 else today.year - 1  # skip a half-finished year
    table = pd.read_csv(TRENDS / "started_per_year.csv", index_col="year").loc[2012:last_year]
    fig, ax = new_chart("New trials started each year", 4.5)
    label_y = -MIN_LABEL_GAP
    for column in sorted(DISEASES, key=lambda d: table[d].iloc[-1]):
        name, color = DISEASES[column]
        label_y = max(table[column].iloc[-1], label_y + MIN_LABEL_GAP)  # stop labels overlapping
        ax.plot(table.index, table[column], color=color, linewidth=2, marker="o", markersize=5)
        ax.annotate(name, (table.index[-1], label_y), xytext=(8, -4),
                    textcoords="offset points", color=INK)
    ax.set_ylim(0)
    ax.grid(axis="y", color="#e6e5e0")
    ax.set_axisbelow(True)
    save(fig, "trials_per_year")


def growth_by_approach():
    table = pd.read_csv(TRENDS / "by_approach.csv", index_col=0)
    table = table[table[["started_before", "started_recent"]].max(axis=1) >= MIN_TRIALS].sort_values("change_pct")
    fig, ax = new_chart(
        f"Trials started {BEFORE[0]}-{BEFORE[1]} (grey) and {RECENT[0]}-{RECENT[1]} (blue)", 6)
    ax.hlines(table.index, table["started_before"], table["started_recent"], color=GREY, linewidth=2)
    ax.scatter(table["started_before"], table.index, color=GREY, s=50, zorder=3)
    ax.scatter(table["started_recent"], table.index, color=BLUE, s=60, zorder=3)
    for name, row in table.iterrows():
        ax.annotate(f"{row['change_pct']:+.0f}%", (max(row["started_before"], row["started_recent"]), name),
                    xytext=(9, -4), textcoords="offset points", color=INK)
    ax.set_xlim(0, table["started_recent"].max() * 1.12)
    save(fig, "growth_by_approach")


def stopped_by_approach():
    table = pd.read_csv(TRENDS / "by_approach.csv", index_col=0)
    table = table[table["ended"] >= MIN_TRIALS].sort_values("stopped_pct")
    average = pd.read_csv(TRENDS / "by_disease.csv", index_col=0).loc["all"]
    average = 100 * average["stopped"] / average["ended"]
    fig, ax = new_chart(f"Share of finished trials that stopped early (dashed line: all trials, {average:.0f}%)", 6.5)
    ax.barh(table.index, table["stopped_pct"], color=BLUE, height=0.6)
    ax.axvline(average, color=INK, linestyle="--", linewidth=1)
    for name, row in table.iterrows():
        ax.annotate(f"{row['stopped_pct']:.0f}% ({row['stopped']:.0f} of {row['ended']:.0f})",
                    (max(row["stopped_pct"], average), name), xytext=(6, -4),
                    textcoords="offset points", color=INK)
    ax.set_xlim(0, table["stopped_pct"].max() * 1.2)
    ax.set_xticks([])
    save(fig, "stopped_by_approach")


def stop_reasons():
    """Why phase 2 and 3 trials stopped early, from each trial's own explanation."""
    stopped = pd.read_csv(TRENDS / "stopped_trials.csv")
    late = stopped[stopped["phase"].fillna("").str.contains("PHASE2|PHASE3")]
    counts = late.loc[late["reason"] != "Not stated", "reason"].value_counts().sort_values()
    fig, ax = new_chart(
        f"Reasons given for stopping, phase 2 and 3 trials "
        f"({counts.sum()} of {len(late)} gave one)", 4.5)
    ax.barh(counts.index, counts.values, color=BLUE, height=0.6)
    for name, value in counts.items():
        ax.annotate(f"{value}", (value, name), xytext=(6, -4),
                    textcoords="offset points", color=INK)
    ax.set_xlim(0, counts.max() * 1.1)
    ax.set_xticks([])
    save(fig, "stop_reasons")


def main():
    apply_style()
    OUT.mkdir(exist_ok=True)
    trials_per_year()
    growth_by_approach()
    stopped_by_approach()
    stop_reasons()
    print(f"Saved 4 charts to {OUT}")


if __name__ == "__main__":
    main()
