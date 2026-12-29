"""Turn the raw JSON files into one table with a row per trial and disease."""
import json
import re
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
OUT = Path("data/trials.csv")
DROPPED = Path("data/off_topic.csv")

# The site's search also matches abbreviations: "Parkinson Disease" finds cancer trials
# that mention PD-1. Keep a trial only if it names the disease in its title,
# conditions or keywords.
MUST_MENTION = {
    "alzheimers": r"alzheimer|alzeimer|alzhiemer",
    "parkinsons": r"parkinson",
    "als": r"amyotrophic|\bals\b|motor neuron|lou gehrig|charcot disease",
    "huntingtons": r"huntington",
    "lewy_body": r"lewy",
}


# Results tables give race counts per arm, plus a total column when there is more than one arm.
RACE_GROUPS = {"White": "white", "Black or African American": "black", "Asian": "asian"}


def race_counts(study):
    """Participants by race from a trial's posted results, or an empty dict if it posted none."""
    results = study.get("resultsSection", {}).get("baselineCharacteristicsModule", {})
    for measure in results.get("measures", []):
        classes = measure.get("classes", [])
        if measure.get("title") != "Race (NIH/OMB)" or len(classes) != 1:
            continue
        counts = {}
        for category in classes[0].get("categories", []):
            arms = []
            for m in category.get("measurements", []):
                try:
                    arms.append((m["groupId"], int(m["value"])))
                except (KeyError, ValueError):
                    pass
            if arms:  # the last group id is the total column when the trial reports one
                counts[category["title"]] = sorted(arms)[-1][1]
        if counts:
            named = {RACE_GROUPS[t]: n for t, n in counts.items() if t in RACE_GROUPS}
            named["other_race"] = sum(counts.values()) - sum(named.values())
            return {f"n_{k}": v for k, v in named.items()}
    return {}


def to_row(study, disease):
    """Pick out the useful fields. Trials can leave fields blank, so use .get()."""
    p = study["protocolSection"]
    status = p.get("statusModule", {})
    design = p.get("designModule", {})
    interventions = p.get("armsInterventionsModule", {}).get("interventions", [])
    sponsor = p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
    locations = p.get("contactsLocationsModule", {}).get("locations", [])
    references = p.get("referencesModule", {}).get("references", [])
    outcomes = p.get("outcomesModule", {}).get("primaryOutcomes", [])
    nct_id = p["identificationModule"]["nctId"]
    return {
        "nct_id": nct_id,
        "disease": disease,
        "title": p["identificationModule"].get("briefTitle"),
        "conditions": "; ".join(p.get("conditionsModule", {}).get("conditions", [])),
        "keywords": "; ".join(p.get("conditionsModule", {}).get("keywords", [])),
        "study_type": design.get("studyType"),
        "purpose": design.get("designInfo", {}).get("primaryPurpose"),
        "status": status.get("overallStatus"),
        "why_stopped": status.get("whyStopped"),
        "phase": ", ".join(design.get("phases", [])),
        "interventions": "; ".join(i.get("name", "") for i in interventions),
        "intervention_types": "; ".join(sorted({i.get("type", "") for i in interventions})),
        "sponsor": sponsor.get("name"),
        "sponsor_class": sponsor.get("class"),
        "enrollment": design.get("enrollmentInfo", {}).get("count"),
        "start_date": status.get("startDateStruct", {}).get("date"),
        "completion_date": status.get("completionDateStruct", {}).get("date"),
        "last_update": status.get("lastUpdatePostDateStruct", {}).get("date"),
        "primary_outcomes": "; ".join(o.get("measure", "") for o in outcomes),
        "countries": "; ".join(sorted({l["country"] for l in locations if l.get("country")})),
        "n_sites": len(locations),
        "has_publication": any(r.get("type") in ("DERIVED", "RESULT") for r in references),
        "has_results": study.get("hasResults", False),
        "url": f"https://clinicaltrials.gov/study/{nct_id}",
        **race_counts(study),
    }


def main():
    rows = []
    for path in sorted(RAW_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        rows += [to_row(study, path.stem) for study in data["studies"]]
    table = pd.DataFrame(rows)

    text = table[["title", "conditions", "keywords"]].fillna("").agg(" ".join, axis=1)
    keep = [
        bool(re.search(MUST_MENTION[disease], words, re.IGNORECASE))
        for disease, words in zip(table["disease"], text)
    ]
    dropped = table[[not k for k in keep]]
    dropped.to_csv(DROPPED, index=False)
    table = table[keep]

    table.to_csv(OUT, index=False)
    print(f"Left out {len(dropped)} search results that never name the disease (see {DROPPED})")
    print(f"Saved {len(table)} rows ({table['nct_id'].nunique()} different trials) to {OUT}")


if __name__ == "__main__":
    main()
