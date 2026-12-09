"""Reproduce lexical diagnostics on the frozen canonical project folds."""

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score

from scripts.contamination_sensitivity import classification, paired_interval
from src.masking import load_selection_keywords, mask
from src.rq3_classical import text as full_text
from src.rq3_setfit import validate_fold_mapping, validate_gold
from src.shortcut_baseline import has_any, load_keywords

RUN = Path("results/rq3/runs/lexical_diagnostics_postfreeze_v1")
GOLD = Path("data/processed/gold_v1.csv")
FOLDS = Path("results/rq3/configs/canonical_rq3_folds.csv")
LABELS = ["concurrency", "memory", "semantic"]
SEED = 42
RESAMPLES = 5000
EXPECTED_HASHES = {
    GOLD: "5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e",
    FOLDS: "8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c",
    Path("data/raw/keywordSearch/constants.py"): "04f36a0650a84d9b9114ee04b76447c132e1cab6c3876c271ec8c75eadc0705e",
    Path("src/masking.py"): "31d80171d2e173298d0a1dce838c215e96daf95df35fc517e756ab627ce3699f",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def feature_matrices(data):
    concurrency, memory = load_keywords()
    _, regex = load_selection_keywords()
    raw = (data["title"].fillna("").astype(str) + " "
           + data["description"].fillna("").astype(str)).str.lower()
    keyword = np.array([[has_any(value, concurrency), has_any(value, memory)]
                        for value in raw], dtype=int)
    counts = np.array([mask(value, regex).count("<KW>") for value in full_text(data)],
                      dtype=int)
    placeholder = np.column_stack((counts > 0, counts)).astype(int)
    return keyword, placeholder


def fit_oof(features, labels, folds, majority=False):
    predictions = np.empty(len(labels), dtype=object)
    for fold in range(1, 6):
        train = folds != fold
        test = folds == fold
        classifier = (DummyClassifier(strategy="most_frequent") if majority
                      else LogisticRegression(max_iter=1000))
        classifier.fit(features[train], labels[train])
        predictions[test] = classifier.predict(features[test])
    return predictions


def main():
    if RUN.exists():
        raise FileExistsError(f"Refusing to overwrite {RUN}")
    for path, expected in EXPECTED_HASHES.items():
        if digest(path) != expected:
            raise ValueError(f"Frozen source hash mismatch: {path}")
    data = pd.read_csv(GOLD)
    validate_gold(data, ("title", "description", "description_clean", "comments_model"))
    if len(data) != 369 or data.project.nunique() != 61:
        raise ValueError("Unexpected frozen cohort size or project count")
    aligned = validate_fold_mapping(data, pd.read_csv(FOLDS))
    folds = aligned.fold_id.to_numpy()
    labels = data.root_cause.to_numpy()
    keyword, placeholder = feature_matrices(data)
    predictions = {
        "keyword_only": fit_oof(keyword, labels, folds),
        "placeholder_only": fit_oof(placeholder, labels, folds),
        "training_majority": fit_oof(placeholder, labels, folds, majority=True),
    }

    oof = data[["url", "project", "root_cause"]].rename(columns={"root_cause": "y_true"}).copy()
    oof["fold_id"] = folds
    oof["concurrency_keyword_present"] = keyword[:, 0]
    oof["memory_keyword_present"] = keyword[:, 1]
    oof["placeholder_present"] = placeholder[:, 0]
    oof["placeholder_count"] = placeholder[:, 1]
    for condition, values in predictions.items():
        oof[condition] = values

    metrics = {}
    for condition, values in predictions.items():
        metrics[condition] = {
            **classification(labels, values),
            "confusion_matrix": {
                "labels": LABELS,
                "rows_true_columns_predicted": confusion_matrix(labels, values, labels=LABELS).tolist(),
            },
        }
    prevalence = []
    for label in LABELS:
        selected = labels == label
        prevalence.append({
            "root_cause": label,
            "reports": int(selected.sum()),
            "reports_with_placeholder": int(placeholder[selected, 0].sum()),
            "prevalence": float(placeholder[selected, 0].mean()),
            "total_placeholder_count": int(placeholder[selected, 1].sum()),
        })

    pairs = []
    for first, second in [
        ("training_majority", "keyword_only"),
        ("training_majority", "placeholder_only"),
        ("placeholder_only", "keyword_only"),
    ]:
        a = oof[["url", "project", "y_true", first]].rename(columns={first: "prediction"})
        b = oof[["url", "project", "y_true", second]].rename(columns={second: "prediction"})
        low, high = paired_interval(a, b, seed=SEED, resamples=RESAMPLES)
        pairs.append({
            "comparison": f"{second}_minus_{first}",
            "delta_macro_f1": float(f1_score(labels, predictions[second], labels=LABELS,
                                             average="macro", zero_division=0)
                                    - f1_score(labels, predictions[first], labels=LABELS,
                                               average="macro", zero_division=0)),
            "ci95_low": low, "ci95_high": high,
        })

    RUN.mkdir(parents=True)
    oof.to_csv(RUN / "oof_predictions.csv", index=False, lineterminator="\n")
    pd.DataFrame(prevalence).to_csv(RUN / "placeholder_prevalence.csv", index=False, lineterminator="\n")
    pd.DataFrame(pairs).to_csv(RUN / "paired_project_bootstrap.csv", index=False, lineterminator="\n")
    (RUN / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    sources = [
        *EXPECTED_HASHES, Path("src/shortcut_baseline.py"), Path("src/rq3_classical.py"),
        Path("src/rq3_setfit.py"), Path("scripts/contamination_sensitivity.py"),
        Path("scripts/lexical_diagnostics_postfreeze.py"),
    ]
    outputs = ["oof_predictions.csv", "placeholder_prevalence.csv",
               "paired_project_bootstrap.csv", "metrics.json"]
    manifest = {
        "run_id": RUN.name,
        "execution": "post-freeze CPU-only diagnostic; no historical artifacts overwritten",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort": {"reports": len(data), "projects": int(data.project.nunique()),
                   "labels": LABELS, "folds": 5},
        "keyword_only": {
            "features": ["concurrency regex present", "memory regex present"],
            "input": "lowercased title plus raw description",
            "provenance": "features from historical shortcut baseline; canonical frozen folds",
        },
        "placeholder_only": {
            "features": ["binary <KW> presence", "count of <KW>"],
            "input": "title plus cleaned description plus comments_model; historical whole-text masker",
            "provenance": "new diagnostic; historical standalone protocol not recovered",
        },
        "fitting": {
            "logistic_regression": "sklearn LogisticRegression(max_iter=1000), other defaults",
            "majority": "sklearn DummyClassifier(strategy=most_frequent)",
            "preprocessing": "fixed regex features only; no learned preprocessing",
            "training": "fit on four canonical folds; predict held-out fifth fold",
        },
        "bootstrap": {
            "implementation": "scripts.contamination_sensitivity.paired_interval",
            "sampling": "paired project clusters with replacement; percentile 95% CI",
            "seed": SEED, "resamples": RESAMPLES,
        },
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scipy": scipy.__version__,
                     "scikit_learn": sklearn.__version__},
        "source_sha256": {str(path).replace("\\", "/"): digest(path) for path in sources},
        "output_sha256": {name: digest(RUN / name) for name in outputs},
    }
    (RUN / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"metrics": metrics, "prevalence": prevalence, "paired": pairs}, indent=2))


if __name__ == "__main__":
    main()
