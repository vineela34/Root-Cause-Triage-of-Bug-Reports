import pandas as pd

from scripts.egda_component_ablation import metric_row


def test_empty_acceptance_reports_undefined_metrics():
    frame = pd.DataFrame({
        "truth": ["concurrency", "memory"],
        "prediction": ["concurrency", "semantic"],
        "human_sufficient": [False, True],
    })

    result = metric_row(frame, "empty", [False, False])

    assert result["accepted"] == 0
    assert result["rejected"] == 2
    assert result["coverage"] == 0
    assert result["selective_risk"] is None
    assert result["accepted_macro_f1"] is None
    assert result["human_insufficient_rejection_rate"] == 1
    assert result["human_sufficient_rejection_rate"] == 1
