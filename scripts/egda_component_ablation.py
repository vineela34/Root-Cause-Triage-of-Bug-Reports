"""Exploratory component ablations over saved EGDA predictions.

This script does not fit models or perform inference. Human annotations are
read locally and are never copied into the public output bundle.
"""

import argparse
import hashlib
import json
import platform
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import f1_score


ROOT = Path(__file__).resolve().parents[1]
LABELS = ["concurrency", "memory", "semantic"]
DEFAULT_OUTPUT = Path("results/rq4_supplementary/egda_component_ablation_v1")
DEFAULT_PRIVATE_OUTPUT = Path("local_only/egda_component_ablation_v1")
PUBLIC_PREDICTIONS = Path("results/rq4b/egda_v1/public_predictions.csv")
PRIVATE_PREDICTIONS = Path("results/rq4b/egda_v1/predictions_and_counterfactuals.csv")
HUMAN_ALIGNMENT = Path("results/rq4b/egda_v1/human_alignment.csv")
ANNOTATIONS = Path("data/interim/sufficiency_labels.csv")
GOLD = Path("data/processed/gold_v1.csv")
ORACLE_RUN = Path("results/rq2/runs/rq2_sufficiency_oracle_v1")
PUBLIC_CORE_INPUTS = {
    "core_egda_summary.json": Path("results/rq4b/egda_v1/summary.json"),
    "core_sufficiency_metrics.json": Path("results/rq4b/egda_v1/sufficiency_metrics.json"),
    "core_statistical_comparisons.csv": Path("results/rq4b/egda_v1/statistical_comparisons.csv"),
    "core_egda_audit_summary.json": Path("results/rq4b/egda_audit_v1/audit_summary.json"),
}

POLICIES = {
    "always_predict": (),
    "margin_only": ("margin_pass",),
    "sufficiency_only": ("predicted_sufficient",),
    "evidence_contribution_only": ("positive_evidence_contribution",),
    "margin_plus_sufficiency": ("margin_pass", "predicted_sufficient"),
    "margin_plus_evidence_contribution": ("margin_pass", "positive_evidence_contribution"),
    "sufficiency_plus_evidence_contribution": (
        "predicted_sufficient", "positive_evidence_contribution"
    ),
    "complete_egda": (
        "margin_pass", "predicted_sufficient", "positive_evidence_contribution"
    ),
    "human_sufficiency_oracle": (
        "margin_pass", "human_sufficient", "positive_evidence_contribution"
    ),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metric_row(frame, name, accepted):
    accepted = pd.Series(np.asarray(accepted, dtype=bool), index=frame.index)
    selected = frame.loc[accepted]
    rejected = frame.loc[~accepted]
    n = len(frame)
    sufficient = frame["human_sufficient"].eq(1)
    insufficient = frame["human_sufficient"].eq(0)
    error = selected["prediction"].ne(selected["truth"])
    accepted_count = len(selected)
    correct = int((~error).sum())
    incorrect = int(error.sum())
    return {
        "configuration": name,
        "reports": n,
        "accepted": accepted_count,
        "rejected": len(rejected),
        "coverage": accepted_count / n if n else None,
        "correct_accepted": correct,
        "incorrect_accepted": incorrect,
        "selective_risk": incorrect / accepted_count if accepted_count else None,
        "accepted_macro_f1": (
            float(f1_score(
                selected["truth"], selected["prediction"], labels=LABELS,
                average="macro", zero_division=0,
            ))
            if accepted_count else None
        ),
        "human_insufficient_reports": int(insufficient.sum()),
        "human_insufficient_rejected": int((~accepted & insufficient).sum()),
        "human_insufficient_rejection_rate": (
            float((~accepted & insufficient).sum() / insufficient.sum())
            if insufficient.sum() else None
        ),
        "human_sufficient_reports": int(sufficient.sum()),
        "human_sufficient_rejected": int((~accepted & sufficient).sum()),
        "human_sufficient_rejection_rate": (
            float((~accepted & sufficient).sum() / sufficient.sum())
            if sufficient.sum() else None
        ),
    }


def cluster_bootstrap_differences(frame, policies, accepted_sets, draws=5000, seed=42):
    projects = sorted(frame["project"].unique())
    groups = [np.flatnonzero(frame["project"].to_numpy() == project) for project in projects]
    errors = frame["prediction"].ne(frame["truth"]).to_numpy()
    rng = np.random.default_rng(seed)
    comparisons = []
    reference = "complete_egda"
    pairs = [
        (name, reference, "natural")
        for name in policies if name != reference
    ] + [
        (name, reference, "matched_133")
        for name in policies if name != reference
    ]

    def risk(indices, accepted):
        chosen = indices[accepted[indices]]
        if chosen.size == 0:
            return None
        return float(errors[chosen].mean())

    observed = {}
    bootstrap = {pair: [] for pair in pairs}
    invalid = {pair: 0 for pair in pairs}
    for left, right, level in pairs:
        observed[(left, right, level)] = tuple(
            float(errors[accepted].mean()) if accepted.any() else None
            for accepted in (
                accepted_sets[(left, level)], accepted_sets[(right, level)]
            )
        )

    for _ in range(draws):
        sampled_projects = rng.integers(0, len(projects), size=len(projects))
        indices = np.concatenate([groups[index] for index in sampled_projects])
        for left, right, level in pairs:
            left_risk = risk(indices, accepted_sets[(left, level)])
            right_risk = risk(indices, accepted_sets[(right, level)])
            if left_risk is None or right_risk is None:
                invalid[(left, right, level)] += 1
                continue
            bootstrap[(left, right, level)].append(left_risk - right_risk)

    for left, right, level in pairs:
        left_risk, right_risk = observed[(left, right, level)]
        values = np.asarray(bootstrap[(left, right, level)], dtype=float)
        if left_risk is None or right_risk is None or not len(values):
            estimate = low = high = None
        else:
            estimate = left_risk - right_risk
            low, high = np.quantile(values, [0.025, 0.975])
            low, high = float(low), float(high)
        comparisons.append({
            "comparison": f"{left}_minus_{right}",
            "coverage_level": level,
            "left_risk": left_risk,
            "right_risk": right_risk,
            "risk_difference": estimate,
            "ci95_low": low,
            "ci95_high": high,
            "projects": len(projects),
            "draws": draws,
            "usable_draws": len(values),
            "invalid_draws": invalid[(left, right, level)],
            "seed": seed,
            "method": "paired percentile bootstrap resampling projects with replacement",
        })
    return pd.DataFrame(comparisons)


def locate_reference(report, reference_text):
    text = str(reference_text).strip()
    if not text:
        return None, "empty"
    pattern = r"\s+".join(re.escape(part) for part in re.split(r"\s+", text))
    fields = ("title", "description_clean")
    matches = [
        (field, match.start(), match.end())
        for field in fields
        for match in re.finditer(pattern, report[field], re.IGNORECASE)
    ]
    if len(matches) == 1:
        return matches[0], "unique_whitespace_normalized"
    return None, "ambiguous" if matches else "unlocatable"


def short_excerpt(text, limit=90):
    cleaned = re.sub(r"\s+", " ", str(text)).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def select_cases(frame):
    aligned = frame.loc[frame["selected_f1"].notna()].copy()
    accepted = frame["decision"].eq("categorize")
    correct = frame["prediction"].eq(frame["truth"])
    positive = frame["positive_evidence_contribution"]
    cases = {}

    candidates = aligned.loc[accepted & correct].sort_values(
        ["selected_f1", "url"], ascending=[False, True], kind="stable"
    )
    if candidates.empty:
        raise ValueError("No correct accepted case with locatable human evidence")
    cases["A"] = candidates.iloc[0]

    candidates = aligned.loc[accepted & correct & positive].sort_values(
        ["selected_f1", "margin", "url"],
        ascending=[True, False, True], kind="stable",
    )
    if candidates.empty:
        raise ValueError("No low-overlap correct accepted positive-contribution case")
    cases["B"] = candidates.iloc[0]

    candidates = frame.loc[accepted & ~correct & positive].sort_values(
        ["margin", "url"], ascending=[False, True], kind="stable"
    )
    if candidates.empty:
        raise ValueError("No incorrect accepted positive-contribution case")
    cases["C"] = candidates.iloc[0]

    model_gate_count = frame[
        ["margin_pass", "predicted_sufficient", "positive_evidence_contribution"]
    ].sum(axis=1)
    candidates = frame.loc[
        frame["human_sufficient"].eq(0) & frame["decision"].eq("abstain")
    ].copy()
    candidates["_passed_model_gates"] = model_gate_count.loc[candidates.index]
    candidates = candidates.sort_values(
        ["_passed_model_gates", "margin", "url"],
        ascending=[False, False, True], kind="stable",
    )
    if candidates.empty:
        raise ValueError("No human-insufficient clarified case")
    cases["D"] = candidates.iloc[0]

    if len({row["url"] for row in cases.values()}) != 4:
        raise ValueError("Case selection did not produce four distinct reports")
    return cases


def write_case_review(cases, reports, annotations, private_dir):
    annotation_rows = annotations.set_index("url")
    report_rows = reports.set_index("url")
    lines = [
        "# EGDA Exploratory Case Review",
        "",
        "Local review copy. Contains report excerpts and row-level human annotations. "
        "Do not publish or add to the public verification bundle without approval.",
        "",
        "Cases were selected using the predeclared ranking rules in the public run "
        "README. Ties are broken by ascending issue URL.",
        "Quoted report and annotation excerpts are capped at 90 characters. "
        "Offsets identify the full saved span.",
    ]
    structured = []
    for code, row in cases.items():
        report = report_rows.loc[row["url"]]
        annotation = annotation_rows.loc[row["url"]]
        selected_field = row["field"]
        start, end = int(row["start"]), int(row["end"])
        selected_text = report[selected_field][start:end]
        selected_excerpt = short_excerpt(selected_text)
        reference_span, reference_status = locate_reference(
            report, annotation["evidence_span"]
        )
        reference_excerpt = short_excerpt(annotation["evidence_span"])
        after_removal = float(row["margin"] - row["margin_drop"])
        conditions = {
            "classification_margin_at_least_0_2": bool(row["margin_pass"]),
            "model_predicted_sufficient": bool(row["predicted_sufficient"]),
            "source_verified_and_positive_fixed_pair_contribution": bool(
                row["positive_evidence_contribution"]
            ),
        }
        item = {
            "case": code,
            "selection_criterion": {
                "A": "Correct accepted prediction with maximum uniquely locatable human evidence overlap",
                "B": "Correct accepted prediction with minimum uniquely locatable human overlap among positive-contribution cases, then larger contribution and margin",
                "C": "Incorrect accepted prediction with the largest margin among positive-contribution cases",
                "D": "Human-insufficient abstention that requests clarification, with the most model gates passed, then largest margin",
            }[code],
            "url": row["url"],
            "project": row["project"],
            "report_excerpt": selected_excerpt,
            "gold_category": row["truth"],
            "predicted_category": row["prediction"],
            "selected_evidence_excerpt": selected_excerpt,
            "selected_evidence_char_length": len(selected_text),
            "selected_field": selected_field,
            "selected_start": start,
            "selected_end": end,
            "human_evidence_reference_excerpt": reference_excerpt,
            "human_evidence_reference_char_length": len(str(annotation["evidence_span"])),
            "human_reference_location_status": reference_status,
            "human_reference_field_offsets": reference_span,
            "character_overlap_f1": float(row["selected_f1"]),
            "classification_margin_original_predicted_vs_competitor": float(row["margin"]),
            "classification_margin_after_evidence_removal_fixed_pair": after_removal,
            "counterfactual_contribution_fixed_pair": float(row["margin_drop"]),
            "evidence_only_prediction": row["retained_prediction"],
            "human_sufficiency": int(row["human_sufficient"]),
            "predicted_sufficiency": int(row["predicted_sufficient"]),
            "final_decision": row["decision"],
            "decision_interpretation": (
                "Abstention requests the fixed reproduction-information question."
                if row["decision"] == "abstain"
                else "The system issues the predicted category."
            ),
            "decision_conditions": conditions,
            "competitor_class_fixed_from_original_report": row["competitor"],
        }
        interpretations = {
            "A": (
                "The selected span overlaps the human reference and supports the "
                "correct predicted category in this report. This single case does "
                "not establish causal software evidence."
            ),
            "B": (
                "The predicted category is correct and the selected span has a "
                "positive fixed-pair contribution, despite zero character overlap "
                "with the human reference. Model-relative contribution and human "
                "evidence relevance are distinct."
            ),
            "C": (
                "The accepted prediction is incorrect despite a high original "
                "margin and positive fixed-pair contribution. Counterfactual "
                "support for the model's class is not root-cause correctness."
            ),
            "D": (
                "The human-insufficient report is clarified. The failed model "
                "gate(s) shown below explain the decision, rather than a claim "
                "about unobserved controller reasoning or clarification utility."
            ),
        }
        item["interpretation"] = interpretations[code]
        structured.append(item)
        lines.extend([
            "",
            f"## Case {code}",
            "",
            f"**Issue:** {row['url']}",
            f"**Selection:** {item['selection_criterion']}.",
            f"**Gold / predicted:** {row['truth']} / {row['prediction']}.",
            f"**Report excerpt and selected evidence ({selected_field}[{start}:{end}]):**",
            "",
            f"> {selected_excerpt}",
            "",
            f"**Human evidence reference ({reference_status}):**",
            "",
            f"> {reference_excerpt}",
            "",
            f"**Character-overlap F1:** {float(row['selected_f1']):.6f}.",
            f"**Original fixed-pair margin:** {float(row['margin']):.6f}.",
            f"**Margin after evidence removal, fixed original class pair:** {after_removal:.6f}.",
            f"**Counterfactual contribution:** {float(row['margin_drop']):.6f}.",
            f"**Evidence-only prediction:** {row['retained_prediction']}.",
            f"**Human / predicted sufficiency:** {int(row['human_sufficient'])} / {int(row['predicted_sufficient'])}.",
            f"**Final decision:** {row['decision']}"
            + (
                " (requests the fixed reproduction-information question)."
                if row["decision"] == "abstain" else "."
            ),
            "**Condition checks:** "
            + ", ".join(f"{name}={value}" for name, value in conditions.items())
            + ".",
            "",
            f"**Interpretation:** {item['interpretation']}",
        ])
    (private_dir / "four_case_analysis.json").write_text(
        json.dumps(structured, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (private_dir / "four_case_analysis_for_review.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return structured


def add_hashes(paths):
    return {str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path) for path in paths}


def verify_registered_egda_artifacts():
    run_dir = ROOT / "results/rq4b/egda_v1"
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["input_sha256"].items():
        if sha256(ROOT / relative) != expected:
            raise ValueError(f"Registered EGDA input hash mismatch: {relative}")
    for name, expected in manifest["output_sha256"].items():
        if sha256(run_dir / name) != expected:
            raise ValueError(f"Registered EGDA output hash mismatch: {name}")
    release = json.loads(
        (run_dir / "public_release_manifest.json").read_text(encoding="utf-8")
    )
    if sha256(run_dir / release["source_file"]) != release["source_sha256"]:
        raise ValueError("Registered public-export source hash mismatch")
    if sha256(run_dir / release["public_file"]) != release["public_sha256"]:
        raise ValueError("Registered public-export hash mismatch")
    return manifest, release


def build_bundle(output_dir, script_path, source_predictions):
    bundle = output_dir / "supplementary_analysis_bundle_v1.zip"
    files = [
        output_dir / "RUN_README.md",
        output_dir / "component_ablation.csv",
        output_dir / "matched_coverage_133.csv",
        output_dir / "paired_project_bootstrap.csv",
        output_dir / "condition_redundancy.csv",
        output_dir / "human_sufficiency_oracle.csv",
        output_dir / "case_selection_criteria.json",
        output_dir / "public_release_manifest.json",
        output_dir / "validation_report.json",
        output_dir / "manifest.json",
        ORACLE_RUN / "README.md",
        script_path,
    ]
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, f"egda_component_ablation_v1/{path.name}")
        archive.write(source_predictions, "egda_component_ablation_v1/inputs/public_predictions.csv")
        for path in sorted((output_dir / "inputs").glob("core_*")):
            archive.write(
                path, f"egda_component_ablation_v1/inputs/{path.name}"
            )
        for name in (
            "README.md",
            "manifest.json", "aurc.csv", "paired_project_bootstrap.csv",
            "diagnostics.json", "rq2_sufficiency_oracle.py", "integration_validation.json",
        ):
            path = ORACLE_RUN / name
            if path.exists():
                archive.write(path, f"rq2_sufficiency_oracle_v1/{name}")
    return bundle


def run(output_dir, private_dir, draws):
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite run directory: {output_dir}")
    output_dir.mkdir(parents=True)
    private_dir.mkdir(parents=True, exist_ok=True)

    egda_manifest, release_manifest = verify_registered_egda_artifacts()
    public = pd.read_csv(ROOT / PUBLIC_PREDICTIONS, keep_default_na=False)
    inputs_dir = output_dir / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)
    public_input_copy = inputs_dir / "public_predictions.csv"
    public_input_copy.write_bytes((ROOT / PUBLIC_PREDICTIONS).read_bytes())
    core_input_copies = {}
    for name, source in PUBLIC_CORE_INPUTS.items():
        target = inputs_dir / name
        target.write_bytes((ROOT / source).read_bytes())
        core_input_copies[name] = target
    annotations = pd.read_csv(ROOT / ANNOTATIONS, keep_default_na=False)
    alignment = pd.read_csv(ROOT / HUMAN_ALIGNMENT, keep_default_na=False)
    gold = pd.read_csv(ROOT / GOLD, keep_default_na=False)
    if len(public) != 369 or public.url.duplicated().any():
        raise ValueError("Public EGDA predictions are not 369 unique reports")
    if len(annotations) != 201 or annotations.url.duplicated().any():
        raise ValueError("Expected 201 unique human annotations")
    public_truth = public.merge(
        gold[["url", "project", "root_cause"]],
        on="url", how="left", validate="one_to_one",
        suffixes=("", "_gold"),
    )
    if (
        len(public_truth) != 369
        or public_truth[["project_gold", "root_cause"]].isna().any().any()
        or not public_truth["project"].eq(public_truth["project_gold"]).all()
        or not public_truth["truth"].eq(public_truth["root_cause"]).all()
    ):
        raise ValueError("Saved public prediction labels or project keys differ from frozen gold")
    checked_annotations = annotations.merge(
        gold[["url", "project", "title", "description_clean"]],
        on="url", how="left", validate="one_to_one",
        suffixes=("_annotation", "_gold"),
    )
    for field in ("project", "title", "description_clean"):
        if not checked_annotations[f"{field}_annotation"].eq(
            checked_annotations[f"{field}_gold"]
        ).all():
            raise ValueError(f"Annotation source text differs from frozen gold: {field}")

    data = public.merge(
        annotations[["url", "sufficient", "evidence_span"]],
        on="url", how="inner", validate="one_to_one",
    ).merge(
        alignment[["url", "selected_f1", "status"]],
        on="url", how="left", validate="one_to_one",
    ).merge(
        gold[["url", "title", "description_clean"]],
        on="url", how="left", validate="one_to_one",
    )
    if len(data) != 201 or data["project"].nunique() != 47:
        raise ValueError("Annotated EGDA cohort differs from expected 201 reports / 47 projects")
    data["selected_f1"] = pd.to_numeric(data["selected_f1"], errors="coerce")
    if data[["selected_f1", "status", "title", "description_clean"]].isna().any().any():
        if data[["status", "title", "description_clean"]].isna().any().any():
            raise ValueError("Missing selected evidence audit or source report fields")
    if not data["sufficient"].isin([0, 1]).all():
        raise ValueError("Human sufficiency labels must be binary")

    data["human_sufficient"] = data["sufficient"].astype(int)
    data["margin_pass"] = data["margin"].astype(float).ge(0.2)
    data["predicted_sufficient"] = data["predicted_sufficient"].astype(int).eq(1)
    if data["source_verified"].dtype == object:
        source_verified = data["source_verified"].map(
            {"True": True, "False": False, True: True, False: False}
        )
    else:
        source_verified = data["source_verified"].astype(bool)
    if source_verified.isna().any():
        raise ValueError("Saved source-verification flags are malformed")
    data["source_verified"] = source_verified
    data["positive_evidence_contribution"] = (
        data["source_verified"]
        & pd.to_numeric(data["margin_drop"], errors="coerce").gt(0)
    )
    data["human_sufficient"] = data["human_sufficient"].eq(1)
    data["decision"] = data["decision"].astype(str)
    data["margin"] = pd.to_numeric(data["margin"], errors="raise")
    data["margin_drop"] = pd.to_numeric(data["margin_drop"], errors="coerce")

    natural_rows = []
    natural_sets = {}
    for name, conditions in POLICIES.items():
        accepted = (
            data[list(conditions)].all(axis=1).to_numpy()
            if conditions else np.ones(len(data), dtype=bool)
        )
        natural_sets[(name, "natural")] = accepted
        natural_rows.append(metric_row(data, name, accepted))
    natural = pd.DataFrame(natural_rows)

    expected_egda = data["decision"].eq("categorize").to_numpy()
    if not np.array_equal(natural_sets[("complete_egda", "natural")], expected_egda):
        raise ValueError("Reconstructed complete EGDA gate differs from saved decision")

    # Predeclared matched-coverage ordering: gate-passing reports first,
    # then original margin descending, then URL ascending. Always-predict uses
    # margin and URL only because every report passes its empty gate set.
    matched_rows = []
    matched_sets = {}
    for name, conditions in POLICIES.items():
        accepted = natural_sets[(name, "natural")]
        order = data.assign(_policy_accept=accepted).sort_values(
            ["_policy_accept", "margin", "url"],
            ascending=[False, False, True], kind="stable",
        )
        chosen_urls = set(order.head(133)["url"])
        selected = data["url"].isin(chosen_urls).to_numpy()
        if selected.sum() != 133:
            raise ValueError("Matched-coverage ranking failed to select exactly 133 reports")
        matched_sets[(name, "matched_133")] = selected
        matched_rows.append(metric_row(data, f"{name}_matched_133", selected))
    pd.DataFrame(matched_rows).to_csv(output_dir / "matched_coverage_133.csv", index=False)
    oracle_rows = natural.loc[
        natural.configuration.eq("human_sufficiency_oracle")
    ].copy()
    oracle_matched = pd.DataFrame(matched_rows).loc[
        pd.DataFrame(matched_rows).configuration.eq(
            "human_sufficiency_oracle_matched_133"
        )
    ].copy()
    pd.concat([oracle_rows, oracle_matched], ignore_index=True).to_csv(
        output_dir / "human_sufficiency_oracle.csv", index=False
    )
    natural.to_csv(output_dir / "component_ablation.csv", index=False)

    accepted_full = natural_sets[("complete_egda", "natural")]
    gate_names = ["margin_pass", "predicted_sufficient", "positive_evidence_contribution"]
    redundancy = []
    for gate in gate_names:
        other_gates = [other for other in gate_names if other != gate]
        without_gate = data[other_gates].all(axis=1).to_numpy()
        accepted_when_removed = int(without_gate.sum())
        additional = int((without_gate & ~data[gate].to_numpy()).sum())
        redundancy.append({
            "condition": gate,
            "reports_passing_condition": int(data[gate].sum()),
            "full_egda_accepted": int(accepted_full.sum()),
            "accepted_if_condition_omitted": accepted_when_removed,
            "additional_acceptances_if_omitted": additional,
            "redundant_given_other_conditions": additional == 0,
        })
    pd.DataFrame(redundancy).to_csv(output_dir / "condition_redundancy.csv", index=False)

    accepted_sets = {**natural_sets, **matched_sets}
    bootstrap = cluster_bootstrap_differences(
        data, POLICIES, accepted_sets, draws=draws, seed=42,
    )
    bootstrap.to_csv(output_dir / "paired_project_bootstrap.csv", index=False)

    report_columns = ["url", "project", "title", "description_clean"]
    reports = data[report_columns].copy()
    cases = select_cases(data)
    case_records = write_case_review(cases, reports, annotations, private_dir)
    case_selection = {
        "A": "Correct accepted prediction with maximum uniquely locatable human evidence overlap. Tie-break by URL ascending.",
        "B": "Correct accepted prediction with minimum uniquely locatable human overlap among positive-contribution cases, then larger contribution, margin, and URL ascending.",
        "C": "Incorrect accepted prediction with the largest original margin among positive-contribution cases. Tie-break by URL ascending.",
        "D": "Human-insufficient abstention requesting clarification with the most model gates passed, then largest original margin and URL ascending.",
    }
    (output_dir / "case_selection_criteria.json").write_text(
        json.dumps({"selection_criteria": case_selection,
                    "case_details_location": "local_only/egda_component_ablation_v1/",
                    "private_annotation_values_included": False},
                   indent=2) + "\n", encoding="utf-8"
    )
    release_manifest = {
        "source": "results/rq4b/egda_v1/public_predictions.csv",
        "source_sha256": sha256(ROOT / PUBLIC_PREDICTIONS),
        "public_copy": "inputs/public_predictions.csv",
        "public_copy_sha256": sha256(public_input_copy),
        "rows": len(public),
        "human_annotation_columns_included": False,
        "aggregate_inputs": {
            name: {
                "source": str(PUBLIC_CORE_INPUTS[name]).replace("\\", "/"),
                "sha256": sha256(path),
            }
            for name, path in core_input_copies.items()
        },
    }
    if release_manifest["source_sha256"] != release_manifest["public_copy_sha256"]:
        raise ValueError("Public prediction export changed while copying")
    (output_dir / "public_release_manifest.json").write_text(
        json.dumps(release_manifest, indent=2) + "\n", encoding="utf-8"
    )

    source_paths = [
        ROOT / PUBLIC_PREDICTIONS, ROOT / PRIVATE_PREDICTIONS,
        ROOT / HUMAN_ALIGNMENT, ROOT / ANNOTATIONS, ROOT / GOLD,
        ROOT / "src/egda.py", ROOT / "scripts/evaluate_egda.py",
        ROOT / "scripts/audit_egda_saved.py", Path(__file__).resolve(),
        *[ROOT / source for source in PUBLIC_CORE_INPUTS.values()],
        *[
            ROOT / ORACLE_RUN / name
            for name in (
                "README.md", "manifest.json", "aurc.csv",
                "paired_project_bootstrap.csv", "diagnostics.json",
                "rq2_sufficiency_oracle.py", "integration_validation.json",
            )
        ],
    ]
    manifest = {
        "run_id": output_dir.name,
        "status": "exploratory saved-output analysis; no fitting or inference",
        "cohort": {"reports": len(data), "projects": int(data.project.nunique()),
                   "human_sufficiency_annotated": len(data)},
        "definitions": {
            "margin_pass": "saved original classification margin >= 0.2",
            "predicted_sufficient": "saved fold-held-out sufficiency prediction equals 1",
            "positive_evidence_contribution": "source_verified and saved fixed-original-class-pair margin_drop > 0",
            "complete_egda": "margin_pass AND predicted_sufficient AND positive_evidence_contribution",
            "human_sufficiency_oracle": "replace predicted_sufficient with held-out human_sufficient; exploratory oracle only",
            "matched_coverage": "133/201 per configuration, gate-passing reports first, then original margin descending, URL ascending",
            "risk": "incorrect accepted root-cause predictions divided by accepted reports",
            "macro_f1": "macro-F1 on accepted reports over the three fixed labels; undefined when no reports are accepted",
            "counterfactual_margin": "fixed original predicted and competitor class scores; competitor is not recomputed after removal",
        },
        "bootstrap": {
            "method": "paired percentile project-cluster resampling with replacement",
            "draws": draws, "seed": 42, "projects": int(data.project.nunique()),
            "estimand": "risk difference between named configurations at their natural or matched-133 operating point",
        },
        "case_selection": case_selection,
        "private_case_details": "local_only/egda_component_ablation_v1/four_case_analysis_for_review.md",
        "source_sha256": add_hashes(source_paths),
        "software": {
            "python": platform.python_version(),
            "numpy": np.__version__, "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        },
    }

    run_readme = f"""# Exploratory RQ4-B Component Ablation

This run uses the existing saved predictions and annotations only. It does not
fit models, rerun inference, or alter frozen results.

## Reproduction

Run `python scripts/egda_component_ablation.py` from the repository root in the
existing project environment. The script requires the saved EGDA prediction
outputs and the local, ignored `data/interim/sufficiency_labels.csv`. It refuses
to overwrite an existing run. To reproduce elsewhere, pass a new `--output-dir`
and `--private-output-dir`.

The public ZIP contains the script, public prediction export, released
aggregate EGDA metrics, aggregate output tables, and the integrated RQ2 oracle
outputs. It excludes human annotation
rows and the four row-level case analyses. Human-group results require access to
the annotation source whose relative path and SHA-256 are in the manifest.

## Manuscript-to-artifact map

| Result | Artifact |
|---|---|
| Natural component ablations and human-sufficiency oracle | `component_ablation.csv` |
| Matched-coverage policy comparison | `matched_coverage_133.csv` |
| Paired project-cluster risk intervals | `paired_project_bootstrap.csv` |
| Gate redundancy | `condition_redundancy.csv` |
| Oracle summary table | `human_sufficiency_oracle.csv` |
| Four qualitative cases | Local-only review file, pending team approval |
| Reproduction details and source provenance | `RUN_README.md` and `manifest.json` |

## Policy and matched-coverage definitions

The fixed model gates are: original classification margin at least 0.2,
predicted sufficient, and source-verified positive fixed-class-pair margin
contribution. The human-sufficiency oracle substitutes the held-out human label
for predicted sufficiency and is not deployable.

Natural operating points apply only each configuration's stated gates.
Matched-coverage comparisons select 133 of 201 reports per configuration,
ranking gate-passing reports first, then original classification margin
descending, then URL ascending. This ordering was fixed before interpreting
results and does not tune thresholds.

The risk intervals are paired project-cluster percentile intervals using
{draws:,} draws and seed 42. For each resample, both risks are computed on the
same sampled projects. Macro-F1 uses the three fixed root-cause labels and is
undefined if a policy accepts no reports.

## Interpretation and boundaries

These are exploratory, retrospective comparisons conditional on frozen
out-of-fold predictions. The oracle uses held-out human sufficiency labels.
Counterfactual contribution holds the original predicted and competitor
classes fixed. Neither source grounding nor a positive fixed-pair contribution
establishes software-cause correctness. The detailed four-case analysis
contains row-level annotations and remains under `local_only/`.

## Manuscript-to-artifact mapping

| Analysis | Artifact |
|---|---|
| Natural component operating points and human rejection rates | `component_ablation.csv` |
| Predefined matched-coverage comparison | `matched_coverage_133.csv` |
| Paired project-cluster risk contrasts | `paired_project_bootstrap.csv` |
| Gate necessity and redundancy | `condition_redundancy.csv` |
| Human-sufficiency oracle operating points | `human_sufficiency_oracle.csv` |
| Deterministic case-selection rules | `case_selection_criteria.json` |
| Full four-case review with annotation excerpts | local-only review file, not in the ZIP |
| RQ2 oracle AURC and bootstrap comparisons | `../rq2/runs/rq2_sufficiency_oracle_v1/` |
"""
    (output_dir / "RUN_README.md").write_text(run_readme, encoding="utf-8")

    validation = {
        "validation_status": "passed",
        "rows": len(data),
        "projects": int(data.project.nunique()),
        "annotated_reports": int(len(data)),
        "human_insufficient": int(data.human_sufficient.eq(0).sum()),
        "human_sufficient": int(data.human_sufficient.eq(1).sum()),
        "saved_complete_egda_decisions_match_gate_reconstruction": True,
        "registered_egda_input_and_output_hashes_verified": True,
        "public_prediction_rows_match_frozen_gold": True,
        "annotation_source_fields_match_frozen_gold": True,
        "predictions_unchanged": True,
        "model_fit_or_inference_performed": False,
        "private_annotation_values_written_to_public_output": False,
        "full_case_analysis_local_only": True,
        "matched_coverage_count": 133,
    }
    (output_dir / "validation_report.json").write_text(
        json.dumps(validation, indent=2) + "\n", encoding="utf-8"
    )
    output_paths = [
        output_dir / "component_ablation.csv",
        output_dir / "matched_coverage_133.csv",
        output_dir / "paired_project_bootstrap.csv",
        output_dir / "condition_redundancy.csv",
        output_dir / "human_sufficiency_oracle.csv",
        output_dir / "case_selection_criteria.json",
        output_dir / "public_release_manifest.json",
        public_input_copy,
        *core_input_copies.values(),
        output_dir / "RUN_README.md",
        output_dir / "validation_report.json",
    ]
    manifest["output_sha256"] = {
        str(path.relative_to(output_dir)).replace("\\", "/"): sha256(path)
        for path in output_paths
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    script_path = Path(__file__).resolve()
    bundle = build_bundle(output_dir, script_path, public_input_copy)
    (output_dir / "bundle_sha256.txt").write_text(
        f"{sha256(bundle)}  {bundle.name}\n", encoding="utf-8"
    )
    return data, natural, bootstrap, case_records, bundle


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--private-output-dir", default=str(DEFAULT_PRIVATE_OUTPUT))
    parser.add_argument("--bootstrap-draws", type=int, default=5000)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    private_dir = Path(args.private_output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    if not private_dir.is_absolute():
        private_dir = ROOT / private_dir
    if args.bootstrap_draws <= 0:
        parser.error("--bootstrap-draws must be positive")
    _, summary, bootstrap, _, bundle = run(
        output_dir, private_dir, args.bootstrap_draws,
    )
    print(summary.to_string(index=False))
    print(bootstrap.to_string(index=False))
    print(f"Bundle: {bundle.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
