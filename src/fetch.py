"""Download every trial for each disease from ClinicalTrials.gov and save the raw responses."""
import json
import time
from pathlib import Path

import requests

URL = "https://clinicaltrials.gov/api/v2/studies"
RAW_DIR = Path("data/raw")

# file name -> what to search for
DISEASES = {
    "alzheimers": "Alzheimer Disease",
    "parkinsons": "Parkinson Disease",
    "als": "Amyotrophic Lateral Sclerosis",
    "huntingtons": "Huntington Disease",
    "lewy_body": "Lewy Body Dementia",
}

# Only the parts we use. Full records include long result tables and are far bigger.
FIELDS = [
    "IdentificationModule",
    "StatusModule",
    "SponsorCollaboratorsModule",
    "ConditionsModule",
    "DesignModule",
    "ArmsInterventionsModule",
    "OutcomesModule",
    "ContactsLocationsModule",
    "ReferencesModule",
    "BaselineCharacteristicsModule",
    "HasResults",
]


def fetch_all(condition):
    """Ask for 1000 trials at a time until there are no more pages."""
    params = {
        "query.cond": condition,
        "pageSize": 500,
        "countTotal": "true",
        "fields": ",".join(FIELDS),
    }
    studies, total = [], None
    while True:
        response = requests.get(URL, params=params, timeout=120)
        response.raise_for_status()  # stop with a clear error if the request failed
        page = response.json()
        studies += page["studies"]
        total = page.get("totalCount", total)  # only the first page has the total
        if "nextPageToken" not in page:
            return {"totalCount": total, "studies": studies}
        params["pageToken"] = page["nextPageToken"]
        time.sleep(1)  # be polite to the site


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name, condition in DISEASES.items():
        data = fetch_all(condition)
        path = RAW_DIR / f"{name}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        print(f"{condition}: saved {len(data['studies'])} of {data['totalCount']} trials to {path}")


if __name__ == "__main__":
    main()
