# Neurodegeneration trial tracker

A Python pipeline that collects every Alzheimer's, Parkinson's, ALS, Huntington's and Lewy body
dementia trial on [ClinicalTrials.gov](https://clinicaltrials.gov) and shows which treatment approaches
are growing and which stop early. GitHub reruns it every Monday, and [`latest_changes.md`](latest_changes.md) lists what is new.

## What it found

Data as of 28 December 2026: 10,102 trials, of which 7,752 test a treatment or other intervention.

- **More trials are starting.** 2,513 started in 2022-2026, against 1,982 in 2017-2021 (up 27%).
- **Gene therapy and digital tools nearly doubled**, up 94% and 90%.
- **Anti-amyloid antibody trials often stop early.** 27 of 60 finished trials did (45%), against 15% of all trials.

The charts below update every week, so they can differ slightly from the numbers above.

![New trials started each year](charts/trials_per_year.png)

![Growth by treatment approach](charts/growth_by_approach.png)

![Share of finished trials that stopped early](charts/stopped_by_approach.png)

![Reasons given for stopping, phase 2 and 3 trials](charts/stop_reasons.png)

![Symptoms against the drug trials open for them](charts/symptom_gap.png)

![Who was enrolled in Alzheimer's trials that posted results](charts/who_is_enrolled.png)

## How it works

| Step | File | What it does |
|---|---|---|
| 1 | `src/fetch.py` | Downloads every matching trial and saves the raw responses |
| 2 | `src/make_table.py` | Builds one table and removes trials that never name the disease |
| 3 | `src/trends.py` | Counts growth, early stops and the reasons given |
| 4 | `src/charts.py` | Draws the charts |
| 5 | `src/openings.py` | Looks for gaps: symptoms with no drug trial, trials that never reported, trials stopped for reasons other than the drug, fast-growing approaches, who was enrolled and where trials run |
| 6 | `src/openings_figures.py` | Draws the two figures for that analysis |
| 7 | `src/figure_style.py` | One look for every figure: fonts, sizes, colours, print resolution |
| 8 | `src/changes.py` | Compares two tables and lists what changed |

Step 2 matters most. The site's search for "Parkinson Disease" also returns cancer trials that mention
PD-1. Across the five diseases, the filter removes 554 search results.

## Run it yourself

You need Python 3.12 or newer. On a Mac, from this folder:

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/fetch.py
python src/make_table.py
python src/trends.py
python src/charts.py
python src/openings.py
python src/openings_figures.py
```

`python -m pytest` runs the tests.

## Limits

- A completed trial is not proof that a treatment worked.
- The registry does not record spending, so trial counts say nothing direct about investment.
- Approaches and stop reasons are sorted by keywords. This misses unusual drug names, and its accuracy has not been measured.
- Percentages for small groups can swing a lot, and some trials are registered late.

## Credits

Data: ClinicalTrials.gov, U.S. National Library of Medicine. The code was written with AI assistance.
