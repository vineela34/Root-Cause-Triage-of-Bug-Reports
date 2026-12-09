import numpy as np
import pandas as pd

from scripts.lexical_diagnostics_postfreeze import feature_matrices, fit_oof


def test_placeholder_features_ignore_non_text_columns_and_count_matches():
    rows = pd.DataFrame({
        "title": ["thread thread", "ordinary report"],
        "description": ["", ""],
        "description_clean": ["", ""],
        "comments_model": ["", ""],
        "project": ["thread", "thread"],
        "root_cause": ["memory", "concurrency"],
    })
    keyword, placeholder = feature_matrices(rows)
    assert keyword.tolist() == [[1, 0], [0, 0]]
    assert placeholder.tolist() == [[1, 2], [0, 0]]


def test_majority_is_fit_on_each_training_fold():
    labels = np.array(["memory", "memory", "semantic", "semantic", "concurrency"])
    folds = np.array([1, 2, 3, 4, 5])
    features = np.zeros((5, 2), dtype=int)
    predictions = fit_oof(features, labels, folds, majority=True)
    assert predictions.tolist() == ["semantic", "semantic", "memory", "memory", "memory"]
