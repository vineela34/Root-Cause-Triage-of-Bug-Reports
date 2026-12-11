import pandas as pd

from scripts.egda_oracle_margin_comparison import rank_by_margin, rank_oracle_first


def test_rankings_use_margin_then_url_and_prioritize_oracle_gate():
    frame = pd.DataFrame({
        "url": ["z", "a", "m", "b"],
        "margin": [0.8, 0.8, 0.7, 0.6],
    })
    oracle_pass = [False, False, True, False]

    margin_top_one = rank_by_margin(frame, 1)
    oracle_first_top_two = rank_oracle_first(frame, oracle_pass, 2)

    assert frame.loc[margin_top_one, "url"].tolist() == ["a"]
    assert set(frame.loc[oracle_first_top_two, "url"]) == {"a", "m"}
