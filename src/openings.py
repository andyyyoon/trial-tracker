"""Find gaps in the field: symptoms nobody is treating, unreported results,
drugs shelved for business reasons, fast-growing new approaches, and who gets enrolled.

Writes one table per question to data/openings/. Run after make_table.py.
"""
from pathlib import Path

import pandas as pd

from trends import ACTIVE, STOPPED, load, reason

OUT = Path("data/openings")
DRUG_TYPES = ("DRUG", "BIOLOGICAL", "GENETIC")
RECENT, BEFORE = (2022, 2026), (2017, 2021)

# symptom -> words to look for in the title, conditions, keywords or primary outcome
SYMPTOMS = {
    "Fatigue": r"fatigue",
    "Apathy": r"apath",
    "Swallowing or drooling": r"swallow|dysphag|drool|sialorr",
    "Constipation or gut": r"constipat|gastropar",
    "Pain": r"\bpain",
    "Walking, falls or freezing": r"\bgait|\bfall(s|ing)?\b|freezing|postural instab|balance",
    "Speech or voice": r"speech|dysarthri|\bvoice|dysphon",
    "Bladder": r"bladder|urinar|overactive|nocturia",
    "Low blood pressure on standing": r"orthostatic|hypotension",
    "Depression": r"depress",
    "Anxiety": r"anxi",
    "Sleep": r"sleep|insomnia|\brbd\b|circadian",
    "Psychosis": r"psychosis|psychotic|hallucinat|delusion",
    "Dyskinesia": r"dyskinesi",
}

# a new approach -> words in the title, treatment names or keywords
NEW_APPROACHES = {
    "Temporal interference stimulation": r"temporal interference|temporally interfering",
    "Lab-grown dopamine cells": r"dopaminergic (neuron|progenitor|neural)|pluripotent|\bipsc|bemdaneprocel|midbrain",
    "Vagus nerve stimulation": r"vagus|vagal|\btvns|tavns",
    "Neck lymphatic surgery": r"lympha|\blva\b|glymph",
    "GBA1 or glucocerebrosidase": r"ambroxol|\bgba1?\b|glucocerebros",
    "Brain-computer interface": r"brain.computer|\bbci\b|neuralink|synchron|speech neuroprosth",
    "Focused ultrasound": r"focused ultrasound|\blifu\b|low.intensity (focused )?ultrasound|transcranial (pulse|ultrasound)",
    "NLRP3 inflammasome": r"nlrp3|inflammasome",
    "Muscarinic M1 or M4": r"muscarinic|karxt|xanomeline|emraclidine",
    "Brain-shuttle antibody": r"trontinemab|brainshuttle|transferrin receptor",
}

# stop reasons that say nothing about whether the drug worked
NOT_THE_DRUG = ["Money", "Company or business decision", "Could not recruit", "COVID-19"]


def words(rows, *columns):
    """The columns joined into one lower-case string per trial, for keyword matching."""
    return rows[list(columns)].fillna("").agg(" ; ".join, axis=1).str.lower()


def is_drug(rows):
    pattern = "|".join(DRUG_TYPES)
    return rows["intervention_types"].fillna("").str.contains(pattern) & rows["study_type"].eq("INTERVENTIONAL")


def symptom_gap(trials, disease=None):
    """How many active drug trials target each symptom, against all active trials.

    Pass a disease to count only its trials, which is what a comparison with
    that disease's published symptom rates needs.
    """
    if disease:
        # A trial can name two diseases, so pick the disease's rows before
        # dropping duplicates: on the whole table only one of its rows survives.
        trials = trials[trials["disease"].eq(disease)].drop_duplicates("nct_id")
    active = trials[trials["status"].isin(ACTIVE) & ~trials["purpose"].eq("DIAGNOSTIC")]
    drugs = active[is_drug(active)]
    rows = {}
    for name, pattern in SYMPTOMS.items():
        hit = words(drugs, "title", "conditions", "keywords", "primary_outcomes").str.contains(pattern)
        every = words(active, "title", "conditions", "keywords", "primary_outcomes").str.contains(pattern)
        rows[name] = {
            "active_drug_trials": hit.sum(),
            "of_those_company_led": (hit & drugs["sponsor_class"].eq("INDUSTRY")).sum(),
            "active_trials_of_any_kind": every.sum(),
            "people_in_active_drug_trials": drugs[hit]["enrollment"].sum(),
        }
    return pd.DataFrame(rows).T.sort_values("active_drug_trials")


def silent_results(trials):
    """Finished company trials in phase 2 or 3 that posted no results."""
    end_year = pd.to_numeric(trials["completion_date"].str[:4], errors="coerce")
    done = trials[
        is_drug(trials)
        & trials["sponsor_class"].eq("INDUSTRY")
        & trials["phase"].fillna("").str.contains("PHASE[23]")
        & trials["status"].eq("COMPLETED")
        & end_year.between(2010, 2024)
    ].copy()
    done["silent"] = ~done["has_results"] & ~done["has_publication"]
    return done[done["silent"]].sort_values("enrollment", ascending=False), done


def second_chances(trials):
    """Stopped drug trials, split by whether the reason says anything about the drug."""
    stopped = trials[is_drug(trials) & trials["status"].isin(STOPPED) & ~trials["purpose"].eq("DIAGNOSTIC")].copy()
    stopped["reason"] = stopped["why_stopped"].map(reason)
    stopped["about_the_drug"] = ~stopped["reason"].isin(NOT_THE_DRUG)
    return stopped.sort_values(["reason", "enrollment"], ascending=[True, False])


def early_signals(trials):
    """Approaches with far more trials in the recent window than the one before."""
    started = trials[trials["study_type"].eq("INTERVENTIONAL") & ~trials["status"].eq("WITHDRAWN")]
    text = words(started, "title", "interventions", "keywords")
    rows = {}
    for name, pattern in NEW_APPROACHES.items():
        group = started[text.str.contains(pattern)]
        recent = group[group["year"].between(*RECENT)]
        rows[name] = {
            "started_before": group["year"].between(*BEFORE).sum(),
            "started_recent": len(recent),
            "company_led_recent": recent["sponsor_class"].eq("INDUSTRY").sum(),
            "countries_recent": len({c for line in recent["countries"].fillna("") for c in line.split("; ") if c}),
            "sponsors_recent": recent["sponsor"].nunique(),
        }
    table = pd.DataFrame(rows).T
    return table.sort_values("started_recent", ascending=False)


def who_is_enrolled(trials, disease="alzheimers"):
    """Participants by race in one disease's trials that posted results, by kind of trial."""
    rows = trials[trials["disease"].eq(disease) & trials["study_type"].eq("INTERVENTIONAL")].copy()
    counted = rows[rows[["n_white", "n_black", "n_asian"]].notna().any(axis=1)].copy()
    drug, late = is_drug(counted), counted["phase"].fillna("").str.contains("PHASE[23]")
    counted["kind"] = "University or other drug trials"
    counted.loc[~drug, "kind"] = "Non-drug trials"
    counted.loc[drug & late & counted["sponsor_class"].eq("INDUSTRY"), "kind"] = "Company drug trials, phase 2 or 3"
    columns = ["n_white", "n_black", "n_asian", "n_other_race"]
    table = counted.groupby("kind")[columns].sum()
    table["trials"] = counted.groupby("kind").size()
    table["people"] = table[columns].sum(axis=1)
    for column in columns:
        table[column.replace("n_", "") + "_pct"] = (100 * table[column] / table["people"]).round(1)
    return table


def where_trials_run(trials, disease="alzheimers"):
    """Trials and sites per country, for one disease's active trials."""
    rows = trials[trials["disease"].eq(disease) & trials["status"].isin(ACTIVE)]
    counts = {}
    for line, sites in zip(rows["countries"].fillna(""), rows["n_sites"].fillna(0)):
        names = [c for c in line.split("; ") if c]
        for country in names:
            entry = counts.setdefault(country, {"trials": 0, "sites_upper_bound": 0})
            entry["trials"] += 1
            entry["sites_upper_bound"] += sites / len(names)
    table = pd.DataFrame(counts).T.sort_values("trials", ascending=False)
    return table.round(1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load()  # interventional and observational rows, with a year column
    trials = rows.drop_duplicates("nct_id")

    silent, finished = silent_results(trials)
    stopped = second_chances(trials)
    tables = {
        "symptom_gap": symptom_gap(trials),
        "symptom_gap_parkinsons": symptom_gap(rows, disease="parkinsons"),
        "silent_results": silent,
        "second_chances": stopped,
        "early_signals": early_signals(trials),
        "who_is_enrolled": who_is_enrolled(trials),
        "where_trials_run": where_trials_run(trials),
    }
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv")

    print(f"Symptom gap: {(tables['symptom_gap']['active_drug_trials'] == 0).sum()} symptoms with no active drug trial")
    print(f"Silent results: {len(silent)} of {len(finished)} finished company trials have neither results nor a paper")
    print(f"Second chances: {(~stopped['about_the_drug']).sum()} of {len(stopped)} stopped for reasons other than the drug")
    print(f"Saved {len(tables)} tables to {OUT}")


if __name__ == "__main__":
    main()
