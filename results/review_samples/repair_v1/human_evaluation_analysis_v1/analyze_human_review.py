#!/usr/bin/env python3
"""Validate private human-review sheets and write privacy-reviewed aggregates."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


CATEGORIES = [
    "1. Insufficient diagnostic evidence",
    "2. Root-cause category ambiguity",
    "3. Misinterpretation of observable evidence",
    "4. Prediction consistent with misleading lexical cues",
    "5. Output-format failure",
    "6. Other or unclear",
]

EXPECTED_PRIVATE_HASHES = {
    "error_coding_reviewer_a_completed.csv": (
        "993d274982fbab025174be8114a98ad71682a500e45c9795b6ee9d23a2118b18"
    ),
    "error_coding_reviewer_b_completed.csv": (
        "59fc7291eddbc1eb7e471ea93458092005bc5d4f89c239d8ca71c178b398aeee"
    ),
    "case_review_reviewer_a_completed.csv": (
        "76c717f915e9441c6f2f186ccb6e5232eda6b884edf069a45d9a46d1ab7b14ca"
    ),
    "case_review_reviewer_b_completed.csv": (
        "cb4548d63036483ec2185858bb8ea9868e1a9e968d0e2f87a878d1a3cb5d37e5"
    ),
    "CSI5187_Error_Adjudication_17.csv": (
        "e4aaed6d34e8f78a030f38931e984b116e1c86932c2ea9001eb74ef26cb1e2c2"
    ),
}

ERROR_JUDGMENT_FIELDS = {
    "Primary error category",
    "Supporting evidence",
    "Reviewer explanation",
}
CASE_JUDGMENT_FIELDS = {
    "Solution-related information present?",
    "Nature of solution reference",
    "Correspondence with linked patch content",
    "Presence in evaluated model inputs",
    "Filing-time availability verifiable?",
    "Supporting evidence",
    "Reviewer explanation",
}
STRUCTURED_CASE_FIELDS = [
    "Solution-related information present?",
    "Correspondence with linked patch content",
    "Presence in evaluated model inputs",
    "Filing-time availability verifiable?",
]

CASE_PATCH_NOTES = {
    "https://github.com/netty/netty/issues/440": {
        "case": "netty/netty#440",
        "case_id": "CASE-01",
        "issue_number": "440",
        "commit_sha": "6421bd388521945329b2bffa15a4636a59ca2b49",
        "report_observation": (
            "The description says a fix was made; its cleaned model-visible "
            "version retains that claim but omits the code example."
        ),
        "comment_observation": (
            "The modeled comments contain maintainer confirmation, available "
            "only in the full view."
        ),
        "patch_observation": (
            "The patch sets ST_CLOSED only when super.setClosed() succeeds. "
            "This is functionally aligned with the report's claim; the patch "
            "code itself is absent from the evaluated text."
        ),
    },
    "https://github.com/grpc/grpc-java/issues/6850": {
        "case": "grpc/grpc-java#6850",
        "case_id": "CASE-02",
        "issue_number": "6850",
        "commit_sha": "2c250ace523c7bf329b27dfb81099f936a7810a9",
        "report_observation": (
            "The raw description proposes unbinding after InterruptedException; "
            "that proposal is absent from the cleaned report input."
        ),
        "comment_observation": (
            "The modeled comments discuss closing the channel after an "
            "interrupted await; this discussion appears in the full view only."
        ),
        "patch_observation": (
            "The patch waits with future.awaitUninterruptibly() and checks "
            "bind success. It does not implement either proposed unbind or "
            "explicit close action."
        ),
    },
    "https://github.com/google/ExoPlayer/issues/789": {
        "case": "google/ExoPlayer#789",
        "case_id": "CASE-03",
        "issue_number": "789",
        "commit_sha": "e7926145c6798f14cda0939cfc4bb3aaa8306be0",
        "report_observation": (
            "The description proposes rearranging timestamp arithmetic; the "
            "cleaned model-visible text omits the code example."
        ),
        "comment_observation": (
            "The reviewers identified the description-derived proposal in "
            "both evaluated views; no separate comment-derived remedy was "
            "identified."
        ),
        "patch_observation": (
            "The patch replaces multiplication/division with "
            "Util.scaleLargeTimestamp(cumulativeTime, 1000, timescale), "
            "a related overflow-safe implementation rather than the proposed "
            "literal arithmetic."
        ),
    },
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def relative_path(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def compare_source_fields(
    completed: list[dict[str, str]],
    baseline: list[dict[str, str]],
    judgment_fields: set[str],
    identity_field: str,
) -> None:
    if not baseline:
        raise ValueError(f"Blank source worksheet is empty: {identity_field}")
    baseline_by_id = {row[identity_field]: row for row in baseline}
    expected_fields = set(baseline[0])
    if len(baseline_by_id) != len(baseline):
        raise ValueError(f"Duplicate {identity_field} values in blank baseline")
    if any(set(row) != expected_fields for row in completed + baseline):
        raise ValueError(f"Annotation schema changed for {identity_field}")
    if [row[identity_field] for row in completed] != [
        row[identity_field] for row in baseline
    ]:
        raise ValueError(f"Row order or membership changed for {identity_field}")
    for row in completed:
        source = baseline_by_id[row[identity_field]]
        for field, value in source.items():
            if field not in judgment_fields and row.get(field) != value:
                raise ValueError(
                    f"Source field changed: {identity_field}={row[identity_field]}, "
                    f"field={field}"
                )


def build_source_ledger(
    root: Path, input_dir: Path, expected_dir: Path
) -> dict[str, Any]:
    source_files: list[dict[str, Any]] = []
    for name, expected_hash in EXPECTED_PRIVATE_HASHES.items():
        path = input_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing private source file: {name}")
        observed_hash = sha256_file(path)
        if observed_hash != expected_hash:
            raise ValueError(f"Source SHA-256 mismatch: {name}")
        source_files.append(
            {
                "file": relative_path(path, root),
                "sha256": observed_hash,
                "expected_sha256": expected_hash,
                "expected_hash_matches": True,
                "contains_raw_text_or_reviewer_notes": True,
                "publication_status": "private source; not copied to aggregate outputs",
            }
        )

    reference_paths = [
        expected_dir.parent / "error_coding_reviewer_a.csv",
        expected_dir.parent / "error_coding_reviewer_b.csv",
        expected_dir.parent / "case_review_reviewer_a.csv",
        expected_dir.parent / "case_review_reviewer_b.csv",
        root / "results/review_samples/repair_v1/qwen_report_normal_error_sample.csv",
        root / "results/review_samples/repair_v1/manifest.json",
        root / "data/processed/gold_v1.csv",
        root / "results/rq3/runs/qwen3_8b_zeroshot_colab_v1/report_normal.csv",
        root / "results/rq3/runs/qwen3_8b_zeroshot_colab_v1/full_normal.csv",
        root / "results/sensitivity/contamination_exclusion_v3/manifest.json",
    ]
    reference_files: list[dict[str, Any]] = []
    for path in reference_paths:
        if not path.is_file():
            raise FileNotFoundError(f"Missing validation reference: {path.name}")
        reference_files.append(
            {
                "file": relative_path(path, root),
                "sha256": sha256_file(path),
            }
        )

    summary_path = input_dir / "CSI5187_Human_Review_Results.md"
    summary_present = summary_path.is_file()
    ledger = {
        "schema_version": 1,
        "private_completed_sources": source_files,
        "validation_references": reference_files,
        "prior_review_summary": {
            "expected_file": relative_path(summary_path, root),
            "available": summary_present,
            "note": (
                "Not available in the supplied Results directory; all reported "
                "statistics were recomputed from the source worksheets."
            ),
        },
    }
    return ledger


def validate_error_sheets(
    root: Path, input_dir: Path, expected_dir: Path
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, Any]]:
    reviewer_a = read_csv(input_dir / "error_coding_reviewer_a_completed.csv")
    reviewer_b = read_csv(input_dir / "error_coding_reviewer_b_completed.csv")
    baseline_a = read_csv(expected_dir.parent / "error_coding_reviewer_a.csv")
    baseline_b = read_csv(expected_dir.parent / "error_coding_reviewer_b.csv")
    if not reviewer_a or len(reviewer_a) != 50 or len(reviewer_b) != 50:
        raise ValueError("Completed error worksheets must each contain 50 rows")
    if set(baseline_a[0]) != set(baseline_b[0]):
        raise ValueError("Blank error-coding reviewer schemas differ")

    compare_source_fields(
        reviewer_a, baseline_a, ERROR_JUDGMENT_FIELDS, "Report ID"
    )
    compare_source_fields(reviewer_b, baseline_b, ERROR_JUDGMENT_FIELDS, "Report ID")
    if [r["Report ID"] for r in reviewer_a] != [
        r["Report ID"] for r in reviewer_b
    ]:
        raise ValueError("Reviewer error worksheets have different report order")

    ids_a = [row["Report ID"] for row in reviewer_a]
    ids_b = [row["Report ID"] for row in reviewer_b]
    urls_a = [row["Issue URL"] for row in reviewer_a]
    urls_b = [row["Issue URL"] for row in reviewer_b]
    if len(set(ids_a)) != 50 or len(set(urls_a)) != 50:
        raise ValueError("Error review has duplicate report IDs or URLs")
    if len(set(ids_b)) != 50 or len(set(urls_b)) != 50:
        raise ValueError("Reviewer B has duplicate report IDs or URLs")

    sample = read_csv(
        root / "results/review_samples/repair_v1/qwen_report_normal_error_sample.csv"
    )
    gold = {row["url"]: row for row in read_csv(root / "data/processed/gold_v1.csv")}
    predictions = {
        row["url"]: row
        for row in read_csv(
            root
            / "results/rq3/runs/qwen3_8b_zeroshot_colab_v1/report_normal.csv"
        )
    }
    sample_by_url = {row["url"]: row for row in sample}
    if len(sample) != 50 or len(sample_by_url) != 50:
        raise ValueError("Frozen error sample is not 50 unique URLs")
    if set(urls_a) != set(sample_by_url) or set(urls_b) != set(sample_by_url):
        raise ValueError("Completed worksheets do not match frozen sample membership")

    for row_a, row_b in zip(reviewer_a, reviewer_b):
        if row_a["Issue URL"] != row_b["Issue URL"]:
            raise ValueError("Reviewer report IDs map to different issue URLs")
        if row_a["Primary error category"] not in CATEGORIES:
            raise ValueError("Invalid Reviewer A error category")
        if row_b["Primary error category"] not in CATEGORIES:
            raise ValueError("Invalid Reviewer B error category")
        for row in (row_a, row_b):
            if any(not row[field].strip() for field in ERROR_JUDGMENT_FIELDS):
                raise ValueError("Incomplete error-coding judgment fields")
            source = sample_by_url[row["Issue URL"]]
            gold_row = gold[row["Issue URL"]]
            prediction = predictions[row["Issue URL"]]
            expected_prediction = (
                prediction["prediction"]
                if prediction["status"] == "valid"
                else "__invalid__"
            )
            if row["Project"] != source["project"] or row["Project"] != gold_row["project"]:
                raise ValueError("Project field differs from frozen sources")
            if row["Ground-truth category"] != gold_row["root_cause"]:
                raise ValueError("Ground-truth category differs from frozen gold")
            if row["Ground-truth category"] != source["y_true"]:
                raise ValueError("Ground-truth category differs from frozen sample")
            if row["Predicted category"] != expected_prediction:
                raise ValueError("Prediction differs from saved Qwen output")
            if row["Predicted category"] != source["prediction"]:
                raise ValueError("Prediction differs from frozen error sample")
            if row["Prediction status"] != prediction["status"]:
                raise ValueError("Prediction validity status differs from source")
            if row["Raw model output"] != prediction["raw_output"]:
                raise ValueError("Raw model output differs from saved prediction")
            if row["Title"] != gold_row["title"]:
                raise ValueError("Report title differs from frozen gold")
            if row["Model-visible description"] != gold_row["description_clean"]:
                raise ValueError("Model-visible description differs from frozen gold")
            if row["Predicted category"] == row["Ground-truth category"]:
                raise ValueError("The frozen error sample contains a correct output")

    project_count = len({row["Project"] for row in reviewer_a})
    if project_count != 25:
        raise ValueError(f"Expected 25 projects, found {project_count}")
    return reviewer_a, reviewer_b, {
        "report_count": 50,
        "project_count": project_count,
        "unique_report_ids": True,
        "same_membership_and_order": True,
        "all_rows_match_frozen_gold_and_predictions": True,
    }


def validate_case_sheets(
    root: Path, input_dir: Path, expected_dir: Path
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, Any]]:
    reviewer_a = read_csv(input_dir / "case_review_reviewer_a_completed.csv")
    reviewer_b = read_csv(input_dir / "case_review_reviewer_b_completed.csv")
    baseline_a = read_csv(expected_dir.parent / "case_review_reviewer_a.csv")
    baseline_b = read_csv(expected_dir.parent / "case_review_reviewer_b.csv")
    if len(reviewer_a) != 3 or len(reviewer_b) != 3:
        raise ValueError("Archived report worksheets must each contain three cases")
    if set(baseline_a[0]) != set(baseline_b[0]):
        raise ValueError("Blank case-review reviewer schemas differ")
    compare_source_fields(reviewer_a, baseline_a, CASE_JUDGMENT_FIELDS, "Case ID")
    compare_source_fields(reviewer_b, baseline_b, CASE_JUDGMENT_FIELDS, "Case ID")

    gold = {row["url"]: row for row in read_csv(root / "data/processed/gold_v1.csv")}
    reports = {
        row["url"]: row
        for row in read_csv(
            root
            / "results/rq3/runs/qwen3_8b_zeroshot_colab_v1/report_normal.csv"
        )
    }
    full = {
        row["url"]: row
        for row in read_csv(
            root / "results/rq3/runs/qwen3_8b_zeroshot_colab_v1/full_normal.csv"
        )
    }
    if [(r["Case ID"], r["Issue URL"]) for r in reviewer_a] != [
        (r["Case ID"], r["Issue URL"]) for r in reviewer_b
    ]:
        raise ValueError("Archived-review reviewers have different case membership")
    if [row["Issue URL"] for row in reviewer_a] != list(CASE_PATCH_NOTES):
        raise ValueError("Archived cases differ from the prespecified order")

    required_fields = {
        "Solution-related information present?": {"Yes", "No", "Unclear"},
        "Correspondence with linked patch content": {
            "Full",
            "Partial",
            "None",
            "Unclear",
        },
        "Presence in evaluated model inputs": {
            "Report only",
            "Full only",
            "Report and full",
            "Neither",
            "Unclear",
        },
        "Filing-time availability verifiable?": {
            "Verifiable",
            "Not verifiable",
            "Unclear",
        },
    }
    match_count = 0
    for row_a, row_b in zip(reviewer_a, reviewer_b):
        url = row_a["Issue URL"]
        if url not in CASE_PATCH_NOTES:
            raise ValueError(f"Unexpected archived case: {url}")
        case_info = CASE_PATCH_NOTES[url]
        commit_url = f"{url.rsplit('/issues/', 1)[0]}/commit/{case_info['commit_sha']}"
        if (
            row_a["Case ID"] != case_info["case_id"]
            or row_a["Issue number"] != case_info["issue_number"]
            or row_a["Linked commit SHA"] != case_info["commit_sha"]
            or row_a["Linked commit URL"] != commit_url
            or row_a["Linked patch URL"] != commit_url + ".patch"
        ):
            raise ValueError(f"Unexpected case identifier or linked commit: {url}")
        gold_row = gold[url]
        source_pairs = {
            "Project": gold_row["project"],
            "Issue number": gold_row["issue_number"],
            "Title": gold_row["title"],
            "Archived description": gold_row["description"],
            "Cleaned description": gold_row["description_clean"],
            "Extracted code text": gold_row["code_text"],
            "Extracted stack text": gold_row["stack_text"],
            "Model comments field": gold_row["comments_model"],
            "Archived issue created": gold_row["created"],
            "Linked fix authored": gold_row["fix_authored"],
            "Linked fix committed": gold_row["fix_committed"],
        }
        for field, expected in source_pairs.items():
            if row_a[field] != expected or row_b[field] != expected:
                raise ValueError(f"Archived case source field mismatch: {field}")
        if not sha256_text(row_a["Qwen report-view input"]) == reports[url]["input_sha256"]:
            raise ValueError("Report-view case input hash differs from V1 prediction")
        if not sha256_text(row_a["Qwen full-view input"]) == full[url]["input_sha256"]:
            raise ValueError("Full-view case input hash differs from V1 prediction")

        for row in (row_a, row_b):
            for field in CASE_JUDGMENT_FIELDS:
                if not row[field].strip():
                    raise ValueError(f"Incomplete archived-case judgment: {field}")
            for field, allowed in required_fields.items():
                if row[field] not in allowed:
                    raise ValueError(
                        f"Invalid archived-case judgment for {field}: {row[field]}"
                    )
        for field in STRUCTURED_CASE_FIELDS:
            if row_a[field] != row_b[field]:
                raise ValueError(f"Reviewer structured case judgment differs: {field}")
            match_count += 1
    if match_count != 12:
        raise ValueError(f"Expected 12 matching structured case judgments, got {match_count}")
    return reviewer_a, reviewer_b, {
        "case_count": 3,
        "structured_field_agreements": match_count,
        "structured_fields_per_case": 4,
        "source_fields_match_frozen_gold": True,
        "evaluated_input_hashes_match_saved_v1": True,
        "filing_time_claim": "not established",
    }


def validate_proposal(
    input_dir: Path,
    reviewer_a: dict[str, dict[str, str]],
    reviewer_b: dict[str, dict[str, str]],
) -> dict[str, Any]:
    proposal = read_csv(input_dir / "CSI5187_Error_Adjudication_17.csv")
    if len(proposal) != 17:
        raise ValueError("Third-pass proposal must contain 17 disagreement records")
    ids = {row["Report ID"] for row in proposal}
    if ids != reviewer_a.keys() - {
        report_id
        for report_id in reviewer_a
        if reviewer_a[report_id]["Primary error category"]
        == reviewer_b[report_id]["Primary error category"]
    }:
        raise ValueError("Third-pass proposal does not match the 17 disagreements")
    for row in proposal:
        source_a = reviewer_a[row["Report ID"]]
        source_b = reviewer_b[row["Report ID"]]
        expected_fields = {
            "Issue URL": source_a["Issue URL"],
            "Ground-truth category": source_a["Ground-truth category"],
            "Predicted category": source_a["Predicted category"],
            "Reviewer A category": source_a["Primary error category"],
            "Reviewer B category": source_b["Primary error category"],
        }
        if any(row[field] != expected for field, expected in expected_fields.items()):
            raise ValueError("Third-pass proposal changed an original reviewer field")
        if row["Proposed category"] not in CATEGORIES:
            raise ValueError("Invalid proposed category in third-pass file")
    adjudicated = [
        row
        for row in proposal
        if any(
            row[field].strip()
            for field in (
                "Adjudicated category",
                "Adjudication evidence",
                "Adjudication rationale",
            )
        )
    ]
    if adjudicated:
        raise ValueError("Unexpected approval/adjudication fields were populated")
    if any(row["Student review status"] != "Pending team approval" for row in proposal):
        raise ValueError("Unexpected team-approval status in third-pass proposal")
    if any(
        not all(row[field].strip() for field in (
            "Proposed category",
            "Proposed evidence",
            "Proposed rationale",
            "Proposal provenance",
        ))
        for row in proposal
    ):
        raise ValueError("Incomplete third-pass proposal record")
    return {
        "records": 17,
        "classification": "machine-assisted proposal, not independent review",
        "approved_or_adjudicated_records": 0,
        "student_review_status": "Pending team approval",
        "used_in_reviewer_statistics": False,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[4]
    input_dir = root / "local_only/human_evaluation_v1/Results"
    output_dir = Path(__file__).resolve().parent
    output_dir.mkdir(parents=True, exist_ok=True)

    ledger = build_source_ledger(root, input_dir, input_dir)
    reviewer_a, reviewer_b, error_validation = validate_error_sheets(
        root, input_dir, input_dir
    )
    cases_a, cases_b, case_validation = validate_case_sheets(
        root, input_dir, input_dir
    )

    by_id_a = {row["Report ID"]: row for row in reviewer_a}
    by_id_b = {row["Report ID"]: row for row in reviewer_b}
    count_a = Counter(row["Primary error category"] for row in reviewer_a)
    count_b = Counter(row["Primary error category"] for row in reviewer_b)
    matrix = [
        [
            sum(
                by_id_a[report_id]["Primary error category"] == category_a
                and by_id_b[report_id]["Primary error category"] == category_b
                for report_id in by_id_a
            )
            for category_b in CATEGORIES
        ]
        for category_a in CATEGORIES
    ]
    agreements = sum(matrix[index][index] for index in range(len(CATEGORIES)))
    n = len(reviewer_a)
    expected_agreement = sum(
        count_a[category] * count_b[category] for category in CATEGORIES
    ) / (n * n)
    kappa = (agreements / n - expected_agreement) / (1 - expected_agreement)
    category_12_a = {
        row["Report ID"]
        for row in reviewer_a
        if row["Primary error category"] in CATEGORIES[:2]
    }
    category_12_b = {
        row["Report ID"]
        for row in reviewer_b
        if row["Primary error category"] in CATEGORIES[:2]
    }
    both_category_12 = category_12_a & category_12_b
    exact_in_intersection = sum(
        by_id_a[report_id]["Primary error category"]
        == by_id_b[report_id]["Primary error category"]
        for report_id in both_category_12
    )
    disagreements = sorted(
        [
            {
                "Report ID": report_id,
                "Issue URL": by_id_a[report_id]["Issue URL"],
                "Project": by_id_a[report_id]["Project"],
                "Reviewer A category": by_id_a[report_id]["Primary error category"],
                "Reviewer B category": by_id_b[report_id]["Primary error category"],
            }
            for report_id in by_id_a
            if by_id_a[report_id]["Primary error category"]
            != by_id_b[report_id]["Primary error category"]
        ],
        key=lambda row: row["Report ID"],
    )

    expected_counts_a = [12, 13, 16, 2, 1, 6]
    expected_counts_b = [17, 12, 14, 0, 1, 6]
    expected_matrix = [
        [11, 1, 0, 0, 0, 0],
        [2, 7, 2, 0, 0, 2],
        [4, 2, 10, 0, 0, 0],
        [0, 0, 2, 0, 0, 0],
        [0, 0, 0, 0, 1, 0],
        [0, 2, 0, 0, 0, 4],
    ]
    if [count_a[c] for c in CATEGORIES] != expected_counts_a:
        raise ValueError("Reviewer A category counts differ from validated results")
    if [count_b[c] for c in CATEGORIES] != expected_counts_b:
        raise ValueError("Reviewer B category counts differ from validated results")
    if matrix != expected_matrix or agreements != 33 or len(disagreements) != 17:
        raise ValueError("Agreement matrix or disagreement count is unexpected")
    if (
        len(category_12_a) != 25
        or len(category_12_b) != 29
        or len(both_category_12) != 21
        or exact_in_intersection != 18
    ):
        raise ValueError("Categories 1–2 overlap does not match validated result")

    category_rows = []
    for index, category in enumerate(CATEGORIES):
        category_rows.append(
            {
                "Category ID": index + 1,
                "Category": category,
                "Reviewer A count": count_a[category],
                "Reviewer A proportion": f"{count_a[category] / n:.4f}",
                "Reviewer B count": count_b[category],
                "Reviewer B proportion": f"{count_b[category] / n:.4f}",
                "Exact category agreements": matrix[index][index],
            }
        )
    write_csv(
        output_dir / "reviewer_category_distributions.csv",
        [
            "Category ID",
            "Category",
            "Reviewer A count",
            "Reviewer A proportion",
            "Reviewer B count",
            "Reviewer B proportion",
            "Exact category agreements",
        ],
        category_rows,
    )

    matrix_rows = []
    for index, category in enumerate(CATEGORIES):
        matrix_rows.append(
            {
                "Reviewer A \\ Reviewer B": category,
                **{
                    CATEGORIES[column]: matrix[index][column]
                    for column in range(len(CATEGORIES))
                },
            }
        )
    write_csv(
        output_dir / "interreviewer_agreement_matrix.csv",
        ["Reviewer A \\ Reviewer B", *CATEGORIES],
        matrix_rows,
    )
    write_csv(
        output_dir / "disagreement_inventory.csv",
        [
            "Report ID",
            "Issue URL",
            "Project",
            "Reviewer A category",
            "Reviewer B category",
        ],
        disagreements,
    )

    agreement_summary = {
        "n_reports": n,
        "n_projects": error_validation["project_count"],
        "raw_agreement_count": agreements,
        "raw_agreement": agreements / n,
        "expected_chance_agreement": expected_agreement,
        "cohen_kappa_unweighted_nominal": kappa,
        "category_order": CATEGORIES,
        "disagreement_count": len(disagreements),
        "reviewer_A_category_1_or_2_count": len(category_12_a),
        "reviewer_B_category_1_or_2_count": len(category_12_b),
        "both_reviewers_category_1_or_2_same_report_count": len(both_category_12),
        "same_category_within_that_intersection": exact_in_intersection,
        "cross_category_within_that_intersection": len(both_category_12)
        - exact_in_intersection,
        "interpretation_boundary": (
            "Independent reviewer observations for the sampled errors; not "
            "adjudicated labels and not evidence of model-internal reasoning."
        ),
    }
    write_json(output_dir / "interreviewer_agreement_metrics.json", agreement_summary)

    cases_by_url_b = {row["Issue URL"]: row for row in cases_b}
    case_rows = []
    for row_a in cases_a:
        url = row_a["Issue URL"]
        row_b = cases_by_url_b[url]
        patch_note = CASE_PATCH_NOTES[url]
        case_rows.append(
            {
                "Case": patch_note["case"],
                "Issue URL": url,
                "Reviewer A solution information": row_a[
                    "Solution-related information present?"
                ],
                "Reviewer B solution information": row_b[
                    "Solution-related information present?"
                ],
                "Reviewer A patch correspondence": row_a[
                    "Correspondence with linked patch content"
                ],
                "Reviewer B patch correspondence": row_b[
                    "Correspondence with linked patch content"
                ],
                "Reviewer A evaluated-view presence": row_a[
                    "Presence in evaluated model inputs"
                ],
                "Reviewer B evaluated-view presence": row_b[
                    "Presence in evaluated model inputs"
                ],
                "Reviewer A filing-time judgment": row_a[
                    "Filing-time availability verifiable?"
                ],
                "Reviewer B filing-time judgment": row_b[
                    "Filing-time availability verifiable?"
                ],
                "Structured field agreements": sum(
                    row_a[field] == row_b[field] for field in STRUCTURED_CASE_FIELDS
                ),
                "Description-derived observation": patch_note["report_observation"],
                "Comment-derived observation": patch_note["comment_observation"],
                "Linked-patch source inspection": patch_note["patch_observation"],
                "Linked patch URL": row_a["Linked patch URL"],
                "Filing-time conclusion": "Not established by archived fields",
            }
        )
    write_csv(
        output_dir / "archived_report_assessment_summary.csv",
        list(case_rows[0]),
        case_rows,
    )

    proposal_status = validate_proposal(input_dir, by_id_a, by_id_b)
    ledger["validation"] = {
        "error_sheets": error_validation,
        "case_sheets": case_validation,
        "third_pass_proposal": proposal_status,
    }
    write_json(output_dir / "source_hash_ledger.json", ledger)

    output_files = [
        "reviewer_category_distributions.csv",
        "interreviewer_agreement_matrix.csv",
        "disagreement_inventory.csv",
        "interreviewer_agreement_metrics.json",
        "archived_report_assessment_summary.csv",
        "source_hash_ledger.json",
    ]
    script_path = Path(__file__).resolve()
    tokenizer_notebook = root / "notebooks/qwen3_8b_tokenizer_replay_v1.ipynb"
    if not tokenizer_notebook.is_file():
        raise FileNotFoundError("Tokenizer replay notebook is missing")
    manifest = {
        "analysis_id": "human_evaluation_analysis_v1",
        "schema_version": 1,
        "scope": {
            "error_analysis": "50 frozen Qwen3 report-only zero-shot errors",
            "archived_case_review": "three prespecified archived reports",
            "project_count": error_validation["project_count"],
            "source_review_sheets_preserved_privately": True,
        },
        "method": {
            "agreement": "raw agreement and unweighted nominal Cohen kappa",
            "disagreement_inventory": "report identifiers and categorical judgments only",
            "free_text_reviewer_notes_published": False,
            "third_pass_proposal": (
                "machine-assisted proposal only; not independent review, "
                "not approved, and excluded from reviewer statistics"
            ),
            "patch_review": (
                "linked public patches inspected directly; patch text is not "
                "reproduced in output"
            ),
        },
        "tokenizer_replay": {
            "status": "prepared_not_executed",
            "notebook": {
                "file": relative_path(tokenizer_notebook, root),
                "sha256": sha256_file(tokenizer_notebook),
            },
            "model_weights_loaded": False,
            "reason": (
                "No local Transformers dependency was installed; replay is "
                "provided for Colab using the pinned tokenizer revision."
            ),
            "original_v1_token_id_hash_available": False,
        },
        "source_hash_ledger_sha256": sha256_file(output_dir / "source_hash_ledger.json"),
        "analysis_script": relative_path(script_path, root),
        "analysis_script_sha256": sha256_file(script_path),
        "outputs": {
            name: sha256_file(output_dir / name) for name in output_files
        },
    }
    write_json(output_dir / "analysis_manifest.json", manifest)
    print(
        "Validated 50 error annotations (33/50 agreement; "
        f"kappa={kappa:.9f}), 17 disagreements, and 12/12 structured "
        "archived-case judgments."
    )
    print(f"Outputs: {relative_path(output_dir, root)}")


if __name__ == "__main__":
    main()
