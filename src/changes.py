"""Compare last week's table with today's and print what changed.

Run: python src/changes.py old_trials.csv data/trials.csv
"""
import sys

import pandas as pd

STOPPED = ["TERMINATED", "WITHDRAWN", "SUSPENDED"]


def show(title, rows, extra=()):
    print(f"\n{title}: {len(rows)}")
    rows = rows.sort_values("enrollment", ascending=False)
    for _, r in rows.iterrows():
        details = " | ".join(str(r[c]) for c in ["diseases", "phase", "sponsor", *extra])
        print(f"- {r['title']} | {details} | {r['url']}")


def load(path):
    table = pd.read_csv(path)
    diseases = table.groupby("nct_id")["disease"].agg(", ".join).rename("diseases")
    return table.drop_duplicates("nct_id").set_index("nct_id").join(diseases)


def main():
    old, new = load(sys.argv[1]), load(sys.argv[2])
    if len(new) < 0.9 * len(old):
        sys.exit(f"Only {len(new)} trials, down from {len(old)}. The download looks incomplete.")
    print(f"Trials before: {len(old)}, now: {len(new)}")
    both = new.join(old[["status", "has_results"]], rsuffix="_old", how="inner")
    moved = both[both["status"] != both["status_old"]]

    show("New trials", new[~new.index.isin(old.index)], ["status"])
    show("Stopped early", moved[moved["status"].isin(STOPPED)], ["status", "why_stopped"])
    show("Completed", moved[moved["status"] == "COMPLETED"])
    show("Results newly posted", both[both["has_results"] & ~both["has_results_old"]])
    others = moved[~moved["status"].isin([*STOPPED, "COMPLETED"])]
    show("Other status changes", others, ["status_old", "status"])
    show("No longer listed", old[~old.index.isin(new.index)])


if __name__ == "__main__":
    main()
