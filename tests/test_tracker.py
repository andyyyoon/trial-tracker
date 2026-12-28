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
