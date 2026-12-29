"""Checks for the rules most likely to give wrong numbers. Run: python -m pytest"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from make_table import MUST_MENTION, to_row
from trends import compare, reason


def test_pd1_cancer_trial_is_not_parkinsons():
    pattern = MUST_MENTION["parkinsons"]
    assert not re.search(pattern, "PD-1 antibody in lung cancer", re.IGNORECASE)
    assert re.search(pattern, "Exercise in Parkinson's Disease", re.IGNORECASE)


def test_trial_with_blank_fields_still_makes_a_row():
    row = to_row({"protocolSection": {"identificationModule": {"nctId": "NCT1"}}}, "als")
    assert row["nct_id"] == "NCT1"
    assert row["status"] is None


def test_reasons_for_stopping():
    assert reason("Did not demonstrate efficacy over placebo") == "Drug did not work"
    assert reason("Slow enrollment") == "Could not recruit"
    assert reason("Business decision, not due to safety concerns") == "Company or business decision"
    assert reason(float("nan")) == "Not stated"


def test_compare_counts():
    group = pd.DataFrame({
        "status": ["COMPLETED", "TERMINATED", "WITHDRAWN", "RECRUITING"],
        "year": [2018, 2023, 2023, 2024],
    })
    result = compare(group)
    assert result["started_before"] == 1
    assert result["started_recent"] == 2  # the withdrawn trial never started
    assert result["stopped"] == 2 and result["ended"] == 3


def test_race_counts_uses_the_total_column():
    from make_table import race_counts

    study = {"resultsSection": {"baselineCharacteristicsModule": {"measures": [{
        "title": "Race (NIH/OMB)",
        "classes": [{"categories": [
            {"title": "White", "measurements": [
                {"groupId": "BG000", "value": "40"},
                {"groupId": "BG001", "value": "60"},
                {"groupId": "BG002", "value": "100"},
            ]},
            {"title": "Black or African American", "measurements": [{"groupId": "BG002", "value": "10"}]},
            {"title": "Unknown or Not Reported", "measurements": [{"groupId": "BG002", "value": "5"}]},
        ]}],
    }]}}}
    counts = race_counts(study)
    assert counts["n_white"] == 100  # the arms are 40 and 60, so 100 is the total, not a fourth arm
    assert counts["n_black"] == 10
    assert counts["n_other_race"] == 5
    assert race_counts({}) == {}


def test_a_business_decision_is_not_about_the_drug():
    from openings import NOT_THE_DRUG

    assert reason("Study was terminated for business reasons") in NOT_THE_DRUG
    assert reason("Did not demonstrate efficacy over placebo") not in NOT_THE_DRUG


def test_one_disease_counts_trials_that_also_name_another():
    """A trial listed under two diseases must still count for the one asked for."""
    import pandas as pd
    from openings import symptom_gap

    both = {
        "nct_id": "NCT1", "title": "A drug for fatigue", "conditions": "Parkinson Disease; Alzheimer Disease",
        "keywords": "", "primary_outcomes": "", "study_type": "INTERVENTIONAL", "purpose": "TREATMENT",
        "status": "RECRUITING", "intervention_types": "DRUG", "sponsor_class": "OTHER", "enrollment": 30,
    }
    rows = pd.DataFrame([{**both, "disease": "alzheimers"}, {**both, "disease": "parkinsons"}])
    # Dropping duplicates first would keep only the Alzheimer's row and lose this trial.
    assert symptom_gap(rows, disease="parkinsons").loc["Fatigue", "active_drug_trials"] == 1
