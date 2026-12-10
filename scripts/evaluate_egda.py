"""Run the post-freeze deterministic EGDA evaluation or classify one new report."""

import argparse
import hashlib
import json
import platform
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, f1_score, matthews_corrcoef

from src.egda import (
    FIELDS, MARGIN_THRESHOLD, Span, diagnose, make_classifier,
    make_sufficiency_classifier, quote, report_text, units,
)


ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data/processed/gold_v1.csv"
FOLDS = ROOT / "results/rq3/configs/canonical_rq3_folds.csv"
ANNOTATIONS = ROOT / "data/interim/sufficiency_labels.csv"
OUTPUT = ROOT / "results/rq4b/deterministic_egda_v1"
SOURCES = {
    GOLD: "5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e",
    FOLDS: "8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c",
}
LABELS = ["concurrency", "memory", "semantic"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_inputs():
    for path, expected in SOURCES.items():
        if digest(path) != expected:
            raise ValueError(f"Frozen input hash mismatch: {path.name}")
    gold = pd.read_csv(GOLD, keep_default_na=False)
    folds = pd.read_csv(FOLDS, keep_default_na=False)
    human = pd.read_csv(ANNOTATIONS, keep_default_na=False)
    for name, frame in (("gold", gold), ("folds", folds), ("annotations", human)):
        if not frame.url.is_unique or frame.url.eq("").any():
            raise ValueError(f"Missing or duplicate {name} URLs")
    if len(gold) != 369 or len(folds) != 369 or len(human) != 201:
        raise ValueError("Unexpected frozen cohort size")
    if set(gold.url) != set(folds.url) or not set(human.url).issubset(set(gold.url)):
        raise ValueError("Input cohort membership mismatch")
    data = gold.merge(folds, on="url", validate="one_to_one", suffixes=("", "_fold"))
    if not data.project.eq(data.project_fold).all():
        raise ValueError("Project mismatch between gold and folds")
    if set(data.fold_id) != set(range(1, 6)) or not data.groupby("project").fold_id.nunique().eq(1).all():
        raise ValueError("Canonical folds are not project-disjoint")
    if set(data.root_cause) != set(LABELS) or not human.sufficient.isin([0, 1]).all():
        raise ValueError("Invalid classification or sufficiency labels")
    checked = human.merge(
        gold[["url", "project", *FIELDS]], on="url",
        suffixes=("_annotation", "_gold"), validate="one_to_one",
    )
    for field in ("project", *FIELDS):
        if not checked[f"{field}_annotation"].eq(checked[f"{field}_gold"]).all():
            raise ValueError(f"Annotation source field differs from gold: {field}")
    return data, human


def fit_models(data, human, excluded_fold):
    train = data if excluded_fold is None else data[data.fold_id != excluded_fold]
    if excluded_fold is not None:
        held = data[data.fold_id == excluded_fold]
        if not len(held) or set(train.project) & set(held.project):
            raise ValueError("Invalid held-out project partition")
    annotated = train.merge(human[["url", "sufficient"]], on="url", validate="one_to_one")
    if set(train.root_cause) != set(LABELS) or set(annotated.sufficient) != {0, 1}:
        raise ValueError("Training fold lacks a required class")
    texts = [report_text(r) for r in train[list(FIELDS)].to_dict("records")]
    annotated_texts = [report_text(r) for r in annotated[list(FIELDS)].to_dict("records")]
    classifier = make_classifier().fit(texts, train.root_cause)
    sufficiency = make_sufficiency_classifier().fit(annotated_texts, annotated.sufficient)
    return classifier, sufficiency, len(train), len(annotated)


def reference_span(report, text):
    text = str(text).strip()
    if not text:
        return None, "empty"
    pattern = r"\s+".join(re.escape(part) for part in re.split(r"\s+", text))
    matches = [
        Span(field, m.start(), m.end())
        for field in FIELDS for m in re.finditer(pattern, report[field], re.IGNORECASE)
    ]
    if len(matches) == 1:
        return matches[0], "unique_whitespace_normalized"
    return None, "ambiguous" if matches else "unlocatable"


def overlap(candidate, reference):
    intersection = max(0, min(candidate.end, reference.end) - max(candidate.start, reference.start)) if candidate.field == reference.field else 0
    precision = intersection / (candidate.end - candidate.start)
    recall = intersection / (reference.end - reference.start)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def alignment_controls(report, selected, report_id):
    length = selected.end - selected.start
    first = units(report)[0]
    first = Span(first.field, first.start, min(first.end, first.start + length))
    eligible = [field for field in FIELDS if len(report[field]) >= length]
    seed = int.from_bytes(hashlib.sha256(f"alignment:42:{report_id}".encode()).digest()[:8], "big")
    choices = [(field, start) for field in eligible for start in range(len(report[field]) - length + 1)]
    field, start = choices[seed % len(choices)]
    return Span(field, start, start + length), first


def cluster_interval(values, projects, seed=42, draws=5000):
    values, projects = np.asarray(values, dtype=float), np.asarray(projects)
    names = np.unique(projects)
    if len(names) < 2:
        raise ValueError("Need at least two projects for cluster bootstrap")
    indices = [np.flatnonzero(projects == p) for p in names]
    rng = np.random.default_rng(seed)
    sample_means = []
    for sample in rng.integers(len(names), size=(draws, len(names))):
        sample_means.append(float(values[np.concatenate([indices[i] for i in sample])].mean()))
    low, high = np.quantile(sample_means, [0.025, 0.975])
    return {"n": len(values), "projects": len(names), "mean": float(values.mean()),
            "ci_low": float(low), "ci_high": float(high), "draws": draws, "seed": seed}


def evaluate(data, human):
    records, traces, alignment, fold_info = [], [], [], []
    annotations = human.set_index("url")
    for fold in sorted(data.fold_id.unique()):
        fit_start = time.perf_counter()
        classifier, sufficiency, n_train, n_annotated = fit_models(data, human, fold)
        fit_seconds = time.perf_counter() - fit_start
        fold_info.append({"fold": int(fold), "training_reports": n_train,
                          "training_annotations": n_annotated, "fit_seconds": fit_seconds})
        for row in data[data.fold_id == fold].itertuples(index=False):
            report = {"title": row.title, "description_clean": row.description_clean}
            result = diagnose(classifier, sufficiency, report, row.url)
            pred, span = result["prediction"], result["selected"]
            record = {
                "url": row.url, "project": row.project, "fold": int(fold),
                "truth": row.root_cause, "prediction": pred["label"],
                "competitor": pred["competitor"], "margin": pred["margin"],
                **{f"score_{k}": v for k, v in pred["scores"].items()},
                "predicted_sufficient": result["sufficient"],
                "decision": result["decision"]["action"],
                "annotated": row.url in annotations.index,
                "latency_seconds": result["latency_seconds"],
            }
            if span:
                record.update({
                    "field": span.field, "start": span.start, "end": span.end,
                    "attribution": result["attribution"], "source_verified": quote(report, span) == report[span.field][span.start:span.end],
                    "margin_drop": result["margin_drop"], "random_margin_drop": result["control_drop"],
                    "removed_prediction": result["removed_prediction"],
                    "retained_prediction": result["retained_prediction"],
                    "random_field": result["control"].field if result["control"] else None,
                    "random_start": result["control"].start if result["control"] else None,
                    "random_end": result["control"].end if result["control"] else None,
                })
            if row.url in annotations.index:
                annotation = annotations.loc[row.url]
                record["human_sufficient"] = int(annotation.sufficient)
                reference, status = reference_span(report, annotation.evidence_span)
                entry = {"url": row.url, "project": row.project, "status": status}
                if span and reference:
                    random, first = alignment_controls(report, span, row.url)
                    for name, candidate in (("selected", span), ("random", random), ("first", first)):
                        for metric, value in zip(("precision", "recall", "f1"), overlap(candidate, reference)):
                            entry[f"{name}_{metric}"] = value
                alignment.append(entry)
            records.append(record)
            for step, action in enumerate(result["trace"], 1):
                traces.append({"url": row.url, "fold": int(fold), "step": step, **action})
    return pd.DataFrame(records), pd.DataFrame(alignment), traces, fold_info


def summarize(records, alignment):
    truth, pred = records.truth, records.prediction
    summary = {
        "classification": {
            "n": len(records), "macro_f1": float(f1_score(truth, pred, labels=LABELS, average="macro", zero_division=0)),
            "weighted_f1": float(f1_score(truth, pred, labels=LABELS, average="weighted", zero_division=0)),
            "mcc": float(matthews_corrcoef(truth, pred)), "accuracy": float(accuracy_score(truth, pred)),
        },
        "inference_latency_seconds": {
            "sum": float(records.latency_seconds.sum()), "median": float(records.latency_seconds.median()),
        },
    }
    subset = records[records.annotated].copy()
    diagnosed = subset[subset.decision == "categorize"]
    ranking = subset.assign(accepted=subset.decision.eq("categorize")).sort_values(
        ["accepted", "margin", "url"], ascending=[False, False, True], kind="stable"
    )
    errors = ranking.prediction.ne(ranking.truth).to_numpy().astype(int)
    summary["policy_annotated"] = {
        "n": len(subset), "diagnoses": len(diagnosed), "clarifications": len(subset) - len(diagnosed),
        "coverage": float(len(diagnosed) / len(subset)),
        "selective_error": float(diagnosed.prediction.ne(diagnosed.truth).mean()) if len(diagnosed) else None,
        "aurc": float(np.mean(np.cumsum(errors) / np.arange(1, len(errors) + 1))),
        "ranking": "diagnoses first, then margin descending; URL ascending breaks ties",
        "clarification_template": "steps or minimal input and observed behavior",
    }
    eligible = records[records.field.notna()]
    paired = eligible[eligible.random_margin_drop.notna()]
    summary["evidence"] = {
        "eligible": len(eligible), "source_verified": int(eligible.source_verified.sum()),
        "mean_selected_margin_drop": float(eligible.margin_drop.mean()),
        "retained_original_prediction": int(eligible.retained_prediction.eq(eligible.prediction).sum()),
        "random_control_matched": len(paired), "random_control_unmatched": len(eligible) - len(paired),
        "selected_minus_random_drop": cluster_interval(
            paired.margin_drop - paired.random_margin_drop, paired.project
        ),
    }
    aligned = alignment[alignment.selected_f1.notna()]
    summary["human_alignment"] = {
        "annotated": len(alignment), "status_counts": alignment.status.value_counts().to_dict(),
        "eligible": len(aligned),
        "mean_metrics": {f"{control}_{metric}": float(aligned[f"{control}_{metric}"].mean())
                         for control in ("selected", "random", "first")
                         for metric in ("precision", "recall", "f1")},
        "selected_minus_random_f1": cluster_interval(aligned.selected_f1 - aligned.random_f1, aligned.project),
        "selected_minus_first_f1": cluster_interval(aligned.selected_f1 - aligned.first_f1, aligned.project),
    }
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--single", action="store_true", help="Read a title/description JSON report from stdin")
    parser.add_argument("--exclude-fold", type=int, choices=range(1, 6))
    args = parser.parse_args()
    if not args.single and args.exclude_fold is not None:
        parser.error("--exclude-fold requires --single")
    data, human = load_inputs()
    if args.single:
        report = json.load(sys.stdin)
        if not isinstance(report, dict) or set(report) != set(FIELDS) or not all(isinstance(report[k], str) for k in FIELDS):
            raise ValueError("Single input must contain only string title and description_clean")
        classifier, sufficiency, _, _ = fit_models(data, human, args.exclude_fold)
        result = diagnose(classifier, sufficiency, report, "single")
        result["selected"] = vars(result["selected"]) if result["selected"] else None
        result["control"] = vars(result["control"]) if result["control"] else None
        print(json.dumps(result, indent=2))
        return
    if OUTPUT.exists():
        raise FileExistsError("Versioned run already exists; choose a new run instead")
    source_paths = [GOLD, FOLDS, ANNOTATIONS, ROOT / "src/egda.py",
                    ROOT / "src/repair_triage.py", Path(__file__).resolve()]
    source_hashes = {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in source_paths}
    start = time.perf_counter()
    records, alignment, traces, fold_info = evaluate(data, human)
    summary = summarize(records, alignment)
    total = time.perf_counter() - start
    if len(records) != 369 or not records.url.is_unique or sum(records.annotated) != 201:
        raise ValueError("OOF coverage mismatch")
    if any(digest(ROOT / p) != h for p, h in source_hashes.items()):
        raise ValueError("Input or source changed during evaluation")
    OUTPUT.mkdir(parents=True)
    records.to_csv(OUTPUT / "predictions_and_counterfactuals.csv", index=False)
    alignment.to_csv(OUTPUT / "human_alignment.csv", index=False)
    with (OUTPUT / "execution_traces.jsonl").open("x", encoding="utf-8") as handle:
        for trace in traces:
            handle.write(json.dumps(trace, ensure_ascii=False) + "\n")
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    output_hashes = {p.name: digest(p) for p in OUTPUT.iterdir() if p.is_file()}
    manifest = {
        "run_id": OUTPUT.name, "status": "post-freeze deterministic evaluation",
        "input_sha256": source_hashes, "output_sha256": output_hashes,
        "classifier": "TF-IDF unigram/bigram min_df=2 sublinear_tf=True; LinearSVC random_state=42",
        "sufficiency": "separate TF-IDF and class-balanced logistic regression; outer-training annotations only",
        "input": "title newline cleaned description; no comments",
        "policy": f"diagnose iff margin >= {MARGIN_THRESHOLD}, predicted sufficient, and selected removal reduces original predicted-versus-competitor margin",
        "evidence_budget": "one sentence-like source-field unit",
        "attribution": "normalized TF-IDF class coefficient difference allocated by within-unit feature occurrence count; cross-unit bigrams are unallocated; sublinear TF shared proportionally",
        "random_removal": "one other unit in same field, length difference <= max(20 characters, 25%); seeded per URL",
        "alignment": "unique case-insensitive whitespace-normalized span within one field; character overlap; random same-length span and first unit truncated to selected length",
        "folds": fold_info, "evaluation_seconds": total,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "scope": "Grounding and model-relative contributions do not establish software root-cause correctness.",
    }
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
