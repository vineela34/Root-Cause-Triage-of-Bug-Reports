"""Audit saved deterministic EGDA outputs without fitting or invoking models."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, matthews_corrcoef

from scripts.evaluate_egda import ROOT, alignment_controls, digest, load_inputs, overlap, reference_span
from src.egda import Span, altered, quote, report_text, units


RUN = ROOT / "results/rq4b/deterministic_egda_v1"
OUTPUT = ROOT / "results/rq4b/deterministic_egda_audit_v1"
LABELS = ["concurrency", "memory", "semantic"]


def describe(series):
    a = pd.Series(series, dtype=float)
    if a.empty:
        return {"n": 0}
    return {"n": len(a), "min": float(a.min()), "q1": float(a.quantile(0.25)),
            "median": float(a.median()), "q3": float(a.quantile(0.75)),
            "max": float(a.max())}


def matched_risk_interval(frame, draws=5000, seed=42):
    groups = sorted(frame.project.unique())
    by_project = [frame[frame.project == project] for project in groups]
    rng = np.random.default_rng(seed)
    values, invalid = [], 0
    for selected in rng.integers(len(groups), size=(draws, len(groups))):
        sample = pd.concat([by_project[i] for i in selected], ignore_index=True)
        risks = []
        for column in ("egda_accept", "margin_accept"):
            part = sample[sample[column]]
            if part.empty:
                break
            risks.append(float(part.error.mean()))
        if len(risks) == 2:
            values.append(risks[0] - risks[1])
        else:
            invalid += 1
    if not values:
        raise ValueError("No valid project bootstrap draws")
    low, high = np.quantile(values, [0.025, 0.975])
    return {"draws": draws, "usable": len(values), "invalid": invalid, "seed": seed,
            "ci_low": float(low), "ci_high": float(high),
            "method": "paired project resampling of the fixed original accepted sets; risk is computed separately in each resample"}


def main():
    if OUTPUT.exists():
        raise FileExistsError("Versioned audit already exists")
    manifest = json.loads((RUN / "manifest.json").read_text())
    for path, expected in manifest["input_sha256"].items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Original input hash mismatch: {path}")
    for name, expected in manifest["output_sha256"].items():
        if digest(RUN / name) != expected:
            raise ValueError(f"Original output hash mismatch: {name}")
    gold, human = load_inputs()
    predictions = pd.read_csv(RUN / "predictions_and_counterfactuals.csv")
    alignment = pd.read_csv(RUN / "human_alignment.csv")
    data = predictions.merge(gold[["url", "title", "description_clean"]], on="url",
                             validate="one_to_one").merge(
        human[["url", "sufficient", "inferred_category", "evidence_span", "missing_info"]],
        on="url", how="left", validate="one_to_one")
    if len(data) != 369 or not data.url.is_unique or data.sufficient.notna().sum() != 201:
        raise ValueError("Saved prediction or annotation membership mismatch")
    annotated = data[data.sufficient.notna()].copy()
    annotated["error"] = annotated.prediction.ne(annotated.truth)
    annotated["egda_accept"] = annotated.decision.eq("categorize")
    ordered = annotated.sort_values(["margin", "url"], ascending=[False, True], kind="stable")
    accepted_urls = set(ordered.head(133).url)
    annotated["margin_accept"] = annotated.url.isin(accepted_urls)
    if annotated.egda_accept.sum() != 133 or annotated.margin_accept.sum() != 133:
        raise ValueError("Unexpected original policy coverage")
    comparisons = {}
    for name, part in (
        ("always_predict", annotated),
        ("margin_only", annotated[annotated.margin_accept]),
        ("evidence_guided", annotated[annotated.egda_accept]),
    ):
        correct = int((~part.error).sum())
        comparisons[name] = {
            "n": len(part), "correct": correct, "incorrect": int(part.error.sum()),
            "risk": float(part.error.mean()), "accuracy": float(1 - part.error.mean()),
            "macro_f1": float(f1_score(part.truth, part.prediction, labels=LABELS, average="macro", zero_division=0)),
            "weighted_f1": float(f1_score(part.truth, part.prediction, labels=LABELS, average="weighted", zero_division=0)),
            "mcc": float(matthews_corrcoef(part.truth, part.prediction)),
        }
    comparisons["margin_ranking"] = "descending original top-versus-second score difference; URL ascending for ties"
    comparisons["evidence_minus_margin_risk"] = comparisons["evidence_guided"]["risk"] - comparisons["margin_only"]["risk"]
    comparisons["paired_project_interval"] = matched_risk_interval(annotated)
    comparisons["always_sufficient_accuracy"] = float(annotated.sufficient.eq(1).mean())
    comparisons["sufficiency"] = json.loads((RUN / "sufficiency_metrics.json").read_text())

    evidence_rows, aligned_rows = [], []
    align_by_url = alignment.set_index("url")
    for row in data.itertuples(index=False):
        report = {"title": row.title, "description_clean": row.description_clean}
        selected = Span(row.field, int(row.start), int(row.end))
        all_units = units(report)
        same = [span for span in all_units if span.field == selected.field and span != selected]
        selected_length = selected.end - selected.start
        tolerance = max(20, int(selected_length * 0.25))
        gaps = [abs((span.end - span.start) - selected_length) for span in same]
        matchable = [gap for gap in gaps if gap <= tolerance]
        matched = pd.notna(row.random_start)
        if matched != bool(matchable):
            raise ValueError("Saved random control does not match candidate eligibility")
        retained = altered(report, selected, retain=True)
        if retained[selected.field] != quote(report, selected) or any(
            retained[field] != "" for field in retained if field != selected.field
        ):
            raise ValueError("Evidence-only input retains unintended content")
        report_length = len(report_text(report))
        evidence_rows.append({
            "url": row.url, "project": row.project, "truth": row.truth,
            "field": selected.field, "evidence_chars": selected_length,
            "report_chars_with_separator": report_length,
            "proportion": selected_length / report_length,
            "unit_count": len(all_units), "same_field_alternatives": len(same),
            "other_field_units": sum(span.field != selected.field for span in all_units),
            "nearest_same_field_length_gap": min(gaps) if gaps else None,
            "length_tolerance": tolerance, "matched": matched,
            "unmatched_reason": "" if matched else ("no_same_field_alternative" if not same else "length_mismatch"),
            "retained": row.retained_prediction == row.prediction,
            "title_only": bool(report["title"].strip()) and not report["description_clean"].strip(),
        })
        if pd.notna(row.sufficient):
            reference, status = reference_span(report, row.evidence_span)
            saved = align_by_url.loc[row.url]
            if status != saved.status:
                raise ValueError("Human reference status mismatch")
            item = {"sufficient": int(row.sufficient), "status": status,
                    "nonempty": bool(str(row.evidence_span).strip()),
                    "inferred_none": row.inferred_category == "none",
                    "missing_info_nonempty": bool(str(row.missing_info).strip())}
            if reference is not None:
                random, first = alignment_controls(report, selected, row.url)
                item.update({"selected_chars": selected_length,
                             "random_chars": random.end - random.start,
                             "first_chars": first.end - first.start})
                for name, span in (("selected", selected), ("random", random), ("first", first)):
                    p, r, f = overlap(span, reference)
                    for metric, value in (("precision", p), ("recall", r), ("f1", f)):
                        if not np.isclose(value, saved[f"{name}_{metric}"]):
                            raise ValueError("Saved overlap mismatch")
                        item[f"{name}_{metric}"] = value
            aligned_rows.append(item)
    e = pd.DataFrame(evidence_rows)
    h = pd.DataFrame(aligned_rows)
    e["proportion_bin"] = pd.cut(e.proportion, bins=[-0.001, 0.1, 0.25, 0.5, 1.0],
                                 labels=["0-0.10", ">0.10-0.25", ">0.25-0.50", ">0.50-1.00"])
    bins = e.groupby("proportion_bin", observed=False).agg(
        reports=("url", "size"), retained=("retained", "sum")).reset_index()
    bins["retention_rate"] = bins.retained / bins.reports
    e["match_status"] = np.where(e.matched, "matched", "unmatched")
    projects = e.groupby(["match_status", "project"], as_index=False).size().rename(columns={"size": "reports"})
    classes = e.groupby(["match_status", "truth"], as_index=False).size().rename(columns={"size": "reports"})
    eligible = h[h.status.eq("unique_whitespace_normalized")]
    human_groups = {}
    for status in (0, 1):
        group = h[h.sufficient.eq(status)]
        valid = eligible[eligible.sufficient.eq(status)]
        human_groups[str(status)] = {
            "n": len(group), "nonempty": int(group.nonempty.sum()),
            "inferred_none": int(group.inferred_none.sum()),
            "missing_info_nonempty": int(group.missing_info_nonempty.sum()),
            "status_counts": group.status.value_counts().to_dict(), "eligible": len(valid),
            "mean_f1": {name: float(valid[f"{name}_f1"].mean()) for name in ("selected", "random", "first")},
        }
    summary = {
        "policy": comparisons,
        "evidence": {
            "reports": len(e), "selected_chars": describe(e.evidence_chars),
            "report_chars_with_newline_separator": describe(e.report_chars_with_separator),
            "proportion": describe(e.proportion), "single_unit_reports": int(e.unit_count.eq(1).sum()),
            "title_only_reports": int(e.title_only.sum()), "field_counts": e.field.value_counts().to_dict(),
            "retained": int(e.retained.sum()), "retention_by_proportion": bins.to_dict("records"),
            "evidence_only_unintended_content": 0,
        },
        "random_control": {
            "matched": int(e.matched.sum()), "unmatched": int((~e.matched).sum()),
            "unmatched_reasons": e.loc[~e.matched, "unmatched_reason"].value_counts().to_dict(),
            "cohorts": {
                name: {"n": len(part), "projects": int(part.project.nunique()),
                       "unit_count": describe(part.unit_count),
                       "same_field_alternatives": describe(part.same_field_alternatives),
                       "nearest_same_field_length_gap": describe(part.nearest_same_field_length_gap.dropna()),
                       "evidence_chars": describe(part.evidence_chars),
                       "report_chars": describe(part.report_chars_with_separator),
                       "selected_fields": part.field.value_counts().to_dict()}
                for name, part in e.groupby("match_status")
            },
        },
        "human_alignment": {
            "annotation_reference": "Human evidence_span; insufficient records have inferred_category=none and require missing_info, so their spans are contextual evidence, not necessarily support for a root-cause category.",
            "groups": human_groups, "eligible": len(eligible),
            "random_exact_budget": int(eligible.random_chars.eq(eligible.selected_chars).sum()),
            "first_equal_budget": int(eligible.first_chars.eq(eligible.selected_chars).sum()),
            "first_shorter_budget": int(eligible.first_chars.lt(eligible.selected_chars).sum()),
            "selected_length": describe(eligible.selected_chars),
            "random_length": describe(eligible.random_chars),
            "first_length": describe(eligible.first_chars),
        },
        "margin_formula": "(score_original_predicted - score_original_competitor) on original minus the same fixed class-pair score difference on perturbed text; the strongest alternative is not recomputed",
    }
    if summary["random_control"]["matched"] != 152 or summary["evidence"]["retained"] != 360:
        raise ValueError("Saved findings changed")
    OUTPUT.mkdir(parents=True)
    bins.to_csv(OUTPUT / "retention_by_evidence_proportion.csv", index=False)
    projects.to_csv(OUTPUT / "random_control_projects.csv", index=False)
    classes.to_csv(OUTPUT / "random_control_classes.csv", index=False)
    (OUTPUT / "audit_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    sources = [RUN / "manifest.json", RUN / "predictions_and_counterfactuals.csv",
               RUN / "human_alignment.csv", RUN / "sufficiency_metrics.json",
               ROOT / "src/egda.py", ROOT / "scripts/evaluate_egda.py",
               ROOT / "data/processed/gold_v1.csv", ROOT / "data/interim/sufficiency_labels.csv",
               ROOT / "results/rq3/configs/canonical_rq3_folds.csv", Path(__file__).resolve()]
    source_hashes = {str(path.relative_to(ROOT)).replace("\\", "/"): digest(path) for path in sources}
    outputs = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in OUTPUT.iterdir()}
    (OUTPUT / "manifest.json").write_text(json.dumps(
        {"scope": "saved-output post-freeze audit; no model fitting or inference",
         "source_sha256": source_hashes, "output_sha256": outputs}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
