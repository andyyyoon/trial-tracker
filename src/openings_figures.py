"""Draw the two figures for the "where the openings are" analysis.

Run after openings.py. Writes PNGs to charts/.

Prevalence figures are from published meta-analyses, not from the registry,
so each is listed here with its DOI:
  Fatigue in Parkinson's, 50%            10.1002/mds.27461
  Apathy in Parkinson's, 40%             10.1002/mds.26208
  Swallowing trouble in Parkinson's, 37% 10.3389/fneur.2022.1000527
  Psychosis in Parkinson's, 21%          10.3233/JPD-212930
Depression's 38% is the figure usually quoted from the same literature.

The population shares in the second figure are US adults aged 65 and over,
from the Administration for Community Living's profile of older Americans.
"""
from pathlib import Path

import pandas as pd

from figure_style import BLUE, GREY, INK, META, ORANGE, PALE, SMALL, TINY, apply_style, save

OPENINGS = Path("data/openings")
OUT = Path("charts")

# symptom -> share of people with Parkinson's who have it, as a percentage
PREVALENCE = {
    "Fatigue": 50,
    "Apathy": 40,
    "Depression": 38,
    "Swallowing or drooling": 37,
    "Psychosis": 21,
}
US_OVER_65 = {"Black": 9.0, "Asian": 5.0}  # share of US adults 65+, percent


def symptom_gap_figure():
    """How common a symptom is, against how many drug trials are open for it."""
    import matplotlib.pyplot as plt

    counts = pd.read_csv(OPENINGS / "symptom_gap_parkinsons.csv", index_col=0)
    rows = [(name, share, counts.loc[name, "active_drug_trials"])
            for name, share in PREVALENCE.items() if name in counts.index]

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    for name, share, trials in rows:
        focal = trials == 0
        ax.scatter(share, trials, s=90 if focal else 70, zorder=3,
                   color=ORANGE if focal else BLUE,
                   edgecolor="white", linewidth=0.8,
                   marker="D" if focal else "o")
        ax.annotate(f"  {name.replace(' or drooling', '')}", (share, trials),
                    va="center", fontsize=SMALL, color=INK)

    ax.set_title("In Parkinson's, the most common symptoms have the fewest drug trials")
    ax.set_xlabel("Share of people with Parkinson's who have the symptom (%)")
    ax.set_ylabel("Drug trials recruiting or running now")
    ax.set_xlim(16, 60)
    ax.set_ylim(-1, 12)
    ax.set_yticks(range(0, 13, 2))
    ax.grid(axis="y", color=PALE, linewidth=0.6, alpha=0.5, zorder=0)
    ax.set_axisbelow(True)
    ax.annotate("Diamonds: no drug trial anywhere in the five diseases",
                xy=(0, -0.22), xycoords="axes fraction", fontsize=TINY, color=META)
    return fig


def enrolment_figure():
    """Who was enrolled in Alzheimer's trials that posted results, by kind of trial."""
    import matplotlib.pyplot as plt
    import numpy as np

    table = pd.read_csv(OPENINGS / "who_is_enrolled.csv", index_col="kind")
    order = [k for k in ("Company drug trials, phase 2 or 3",
                         "University or other drug trials",
                         "Non-drug trials") if k in table.index]
    table = table.loc[order]
    y = np.arange(len(order))

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.barh(y - 0.19, table["black_pct"], height=0.34, color=BLUE, label="Black", zorder=3)
    ax.barh(y + 0.19, table["asian_pct"], height=0.34, color=GREY, label="Asian", zorder=3)

    for i, kind in enumerate(order):
        for offset, column in ((-0.19, "black_pct"), (0.19, "asian_pct")):
            value = table.loc[kind, column]
            ax.annotate(f"{value:.1f}%", (value, i + offset), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=TINY, color=INK)

    for label, share in US_OVER_65.items():
        ax.axvline(share, color=META, linestyle=(0, (4, 3)), linewidth=0.8, zorder=1)
        ax.annotate(f"US adults 65+, {label}: {share:.0f}%", (share, len(order) - 0.45),
                    xytext=(4, 0), textcoords="offset points", fontsize=TINY, color=META)

    ax.set_yticks(y, [k.replace("University or other", "Other") for k in order])
    ax.invert_yaxis()
    ax.set_xlabel("Share of participants (%)")
    ax.set_xlim(0, 21)
    ax.set_title("The trials testing new Alzheimer's drugs enrolled the fewest Black participants")
    ax.legend(loc="lower right", ncols=2)
    ax.grid(axis="x", color=PALE, linewidth=0.6, alpha=0.5, zorder=0)
    ax.set_axisbelow(True)
    trials = int(table["trials"].sum())
    ax.annotate(f"{trials} trials that posted a race table with their results",
                xy=(0, -0.30), xycoords="axes fraction", fontsize=TINY, color=META)
    return fig


def main():
    apply_style()
    save(symptom_gap_figure(), OUT / "symptom_gap.png")
    save(enrolment_figure(), OUT / "who_is_enrolled.png")
    print(f"Saved 2 figures to {OUT}")


if __name__ == "__main__":
    main()
