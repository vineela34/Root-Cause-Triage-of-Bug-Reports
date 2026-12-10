"""Render publication figures from saved experimental artifacts only."""

import hashlib
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)


ROOT = Path(__file__).resolve().parents[1]
FIGURE_ROOT = ROOT / "results" / "figures"
FORMATS = ("png",)
PNG_DPI = 300
LABELS = ["concurrency", "memory", "semantic"]
PALETTE = {
    "blue": "#3B6C8E",
    "orange": "#B96C3B",
    "green": "#4E8067",
    "vermillion": "#A84F45",
    "purple": "#776487",
    "sky": "#6A9BAF",
    "yellow": "#B49343",
    "gray": "#747474",
    "light_gray": "#C6C6C2",
    "black": "#292929",
}

matplotlib.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.labelsize": 9,
    "axes.titlesize": 10,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "svg.hashsalt": "csi5187-publication-figures-v1",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def rel(path):
    return Path(path).as_posix()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def csv_data(path):
    return pd.read_csv(ROOT / path)


def json_data(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def assert_close(actual, expected, message, atol=1e-9):
    if not np.isclose(actual, expected, rtol=0, atol=atol):
        raise ValueError(f"{message}: expected {expected}, found {actual}")


def figure_style(ax, grid_axis="y"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, color="#D9DDE2", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)


def draw_confusion_matrix(ax, matrix, labels, xlabel, ylabel, cmap="Blues"):
    image = ax.imshow(matrix, cmap=cmap, interpolation="nearest")
    ax.set_xticks(np.arange(len(labels)), labels=labels, rotation=35, ha="right")
    ax.set_yticks(np.arange(len(labels)), labels=labels)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    threshold = max(matrix.max() / 2, 1)
    for row in range(matrix.shape[0]):
        for column in range(matrix.shape[1]):
            ax.text(
                column,
                row,
                f"{int(matrix[row, column])}",
                ha="center",
                va="center",
                color="white" if matrix[row, column] > threshold else PALETTE["black"],
                fontsize=8,
            )
    return image


def save_figure(figure, directory, basename):
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in FORMATS:
        path = directory / f"{basename}.{extension}"
        if extension == "png":
            figure.savefig(
                path,
                format=extension,
                dpi=PNG_DPI,
                bbox_inches="tight",
                metadata={"Software": "CSI5187 publication figure generator"},
            )
        elif extension == "svg":
            figure.savefig(
                path,
                format=extension,
                bbox_inches="tight",
                metadata={"Creator": "CSI5187 publication figure generator", "Date": None},
            )
        else:
            figure.savefig(
                path,
                format=extension,
                bbox_inches="tight",
                metadata={
                    "Creator": "CSI5187 publication figure generator",
                    "CreationDate": None,
                    "ModDate": None,
                },
            )
        paths.append(path)
    plt.close(figure)
    return paths


def render(records, identifier, directory, basename, source_paths, metadata, builder):
    missing = [rel(path) for path in source_paths if not (ROOT / path).is_file()]
    record = {
        "id": identifier,
        **metadata,
        "source_artifacts": [rel(path) for path in source_paths],
    }
    if missing:
        record.update({"status": "not_generated", "missing_sources": missing, "files": []})
        records.append(record)
        print(f"SKIP {identifier}: missing {', '.join(missing)}")
        return

    figure = builder()
    paths = save_figure(figure, FIGURE_ROOT / directory, basename)
    record["status"] = "generated"
    record["missing_sources"] = []
    record["files"] = [
        {
            "path": rel(path.relative_to(ROOT)),
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
            "dpi": PNG_DPI if path.suffix == ".png" else None,
        }
        for path in paths
    ]
    records.append(record)


def rq1_sources():
    return {
        "svm": Path("results") / "rq1" / "runs" / "rq1_svm_hard_canonical_v1" / "predictions.csv",
        "minilm": Path("results") / "rq1" / "runs" / "rq1_minilm_hard_canonical_v1" / "predictions.csv",
        "svm_ci": Path("results") / "sensitivity" / "rq1_svm_hard_canonical_v1_exclusion_v1" / "paired_macro_f1.csv",
        "minilm_ci": Path("results") / "sensitivity" / "rq1_minilm_hard_canonical_v1_exclusion_v1" / "paired_macro_f1.csv",
        "historical": Path("results") / "rq1_final.csv",
        "deletion": Path("results") / "rq3" / "tables" / "matched_keyword_deletion_comparisons_v1.csv",
        "lexical_metrics": Path("results") / "rq3" / "runs" / "lexical_diagnostics_postfreeze_v1" / "metrics.json",
        "lexical_ci": Path("results") / "rq3" / "runs" / "lexical_diagnostics_postfreeze_v1" / "paired_project_bootstrap.csv",
    }


def field_scores(path):
    predictions = csv_data(path)
    expected_conditions = {
        "full",
        "loo_title",
        "loo_description_clean",
        "loo_comments_model",
        "loi_title",
        "loi_description_clean",
        "loi_comments_model",
    }
    if set(predictions.condition) != expected_conditions:
        raise ValueError(f"Unexpected RQ1 conditions in {rel(path)}")
    if predictions.url.nunique() != 369 or predictions.project.nunique() != 61:
        raise ValueError(f"Unexpected RQ1 cohort in {rel(path)}")
    scores = {}
    for condition, group in predictions.groupby("condition", sort=False):
        if len(group) != 369 or group.url.nunique() != 369:
            raise ValueError(f"Invalid RQ1 prediction rows for {condition}")
        scores[condition] = float(
            f1_score(group.y_true, group.prediction, labels=LABELS, average="macro", zero_division=0)
        )
    return predictions, scores


def build_rq1_ablation():
    sources = rq1_sources()
    svm, svm_scores = field_scores(sources["svm"])
    minilm, minilm_scores = field_scores(sources["minilm"])
    if set(svm.url) != set(minilm.url) or set(svm.project) != set(minilm.project):
        raise ValueError("RQ1 SVM and MiniLM report cohorts differ")
    historical = csv_data(sources["historical"])
    historical_scores = historical[
        historical["mode"].eq("hard") | historical["setting"].eq("full")
    ].set_index("setting").macro_f1
    for setting in ("loo_title", "loi_title", "loo_description_clean", "loi_description_clean",
                    "loo_comments_model", "loi_comments_model"):
        assert_close(svm_scores[setting], historical_scores[setting], f"Historical SVM {setting}")
    assert_close(svm_scores["full"], float(historical_scores.loc["full"]), "Historical SVM full")

    conditions = [
        ("full", "Full input", "full"),
        ("loo_title", "Remove title", "loo"),
        ("loo_description_clean", "Remove description", "loo"),
        ("loo_comments_model", "Remove comments", "loo"),
        ("loi_title", "Title only", "loi"),
        ("loi_description_clean", "Description only", "loi"),
        ("loi_comments_model", "Comments only", "loi"),
    ]
    colors = {"full": PALETTE["gray"], "loo": PALETTE["blue"], "loi": PALETTE["green"]}
    figure, axes = plt.subplots(1, 2, figsize=(11.2, 4.1), sharey=True, constrained_layout=True)
    for ax, label, values in (
        (axes[0], "SVM", svm_scores),
        (axes[1], "MiniLM + logistic regression", minilm_scores),
    ):
        positions = np.arange(len(conditions))
        bars = ax.bar(
            positions,
            [values[key] for key, _, _ in conditions],
            color=[colors[family] for _, _, family in conditions],
            edgecolor="white",
            linewidth=0.6,
        )
        for bar, (_, _, family) in zip(bars, conditions):
            if family == "loi":
                bar.set_hatch("//")
                bar.set_edgecolor("#4B5563")
        ax.set_xticks(positions, [title for _, title, _ in conditions], rotation=28, ha="right")
        ax.set_title(label)
        ax.set_ylim(0, 1)
        ax.set_ylabel("Macro-F1")
        ax.text(0.99, 0.96, "n = 369", transform=ax.transAxes, ha="right", va="top", fontsize=8)
        figure_style(ax)
    legend = [
        Patch(facecolor=colors["full"], label="Full input"),
        Patch(facecolor=colors["loo"], label="Leave one field out"),
        Patch(facecolor=colors["loi"], hatch="//", edgecolor="#4B5563", label="Leave one field in"),
    ]
    figure.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, -0.18),
                  ncol=3, frameon=False)
    return figure


def build_rq1_field_effects():
    sources = rq1_sources()
    rows = []
    for model, path in (("SVM", sources["svm_ci"]), ("MiniLM", sources["minilm_ci"])):
        data = csv_data(path)
        data = data[data.cohort.eq("original")]
        if len(data) != 6 or not data.n.eq(369).all():
            raise ValueError(f"Unexpected paired RQ1 effect table for {model}")
        data = data.copy()
        data["model"] = model
        rows.append(data)
    effects = pd.concat(rows, ignore_index=True)
    display = {
        "loo_title_minus_full": ("Remove title", "title", "loo"),
        "loo_description_clean_minus_full": ("Remove description", "description", "loo"),
        "loo_comments_model_minus_full": ("Remove comments", "comments", "loo"),
        "loi_title_minus_full": ("Title only", "title", "loi"),
        "loi_description_clean_minus_full": ("Description only", "description", "loi"),
        "loi_comments_model_minus_full": ("Comments only", "comments", "loi"),
    }
    colors = {"title": PALETTE["blue"], "description": PALETTE["orange"], "comments": PALETTE["green"]}
    markers = {"loo": "o", "loi": "s"}
    figure, axes = plt.subplots(1, 2, figsize=(10.8, 4.8), sharex=True, constrained_layout=True)
    for ax, model in zip(axes, ("SVM", "MiniLM")):
        part = effects[effects.model.eq(model)].copy()
        part["label"] = part.comparison.map(lambda name: display[name][0])
        part["field"] = part.comparison.map(lambda name: display[name][1])
        part["intervention"] = part.comparison.map(lambda name: display[name][2])
        part = part.set_index("label").loc[[item[0] for item in display.values()]].reset_index()
        for row in part.itertuples(index=False):
            ax.errorbar(
                row.macro_f1_delta,
                row.label,
                xerr=[[row.macro_f1_delta - row.ci_low], [row.ci_high - row.macro_f1_delta]],
                fmt=markers[row.intervention],
                color=colors[row.field],
                ecolor=colors[row.field],
                capsize=2.5,
                markersize=5,
                linewidth=1.2,
            )
        ax.axvline(0, color=PALETTE["black"], linewidth=0.8)
        ax.set_title(model)
        ax.set_xlabel("Paired macro-F1 difference versus full input")
        figure_style(ax, grid_axis="x")
    axes[0].set_ylabel("Field intervention")
    legend = [
        Patch(facecolor=colors["title"], label="Title"),
        Patch(facecolor=colors["description"], label="Description"),
        Patch(facecolor=colors["comments"], label="Comments"),
        plt.Line2D([], [], color=PALETTE["black"], marker="o", linestyle="None", label="Leave one out"),
        plt.Line2D([], [], color=PALETTE["black"], marker="s", linestyle="None", label="Leave one in"),
    ]
    axes[1].legend(handles=legend, frameon=False, loc="lower left", fontsize=7)
    return figure


def build_rq1_deletion():
    path = rq1_sources()["deletion"]
    data = csv_data(path)
    if len(data) != 6 or not data.n.eq(369).all() or not data.projects.eq(61).all():
        raise ValueError("Unexpected matched deletion cohort")
    labels = [
        f"{row.model}\n{row.input_view}"
        for row in data.itertuples(index=False)
    ]
    x = np.arange(len(data))
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [1.35, 1]},
                                 constrained_layout=True)
    width = 0.36
    axes[0].bar(x - width / 2, data.normal_macro_f1, width, color=PALETTE["blue"], label="Normal")
    axes[0].bar(x + width / 2, data.deletion_macro_f1, width, color=PALETTE["vermillion"],
                label="Fixed-point deletion")
    axes[0].set_xticks(x, labels, rotation=25, ha="right")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Macro-F1")
    axes[0].text(0.99, 0.97, "n = 369; 61 projects", transform=axes[0].transAxes,
                 ha="right", va="top", fontsize=8)
    axes[0].legend(frameon=False, loc="lower left")
    figure_style(axes[0])

    axes[1].errorbar(
        data.paired_difference_deletion_minus_normal,
        np.arange(len(data)),
        xerr=[
            data.paired_difference_deletion_minus_normal - data.ci95_low,
            data.ci95_high - data.paired_difference_deletion_minus_normal,
        ],
        fmt="o",
        color=PALETTE["vermillion"],
        ecolor=PALETTE["vermillion"],
        capsize=3,
        linewidth=1.2,
    )
    axes[1].axvline(0, color=PALETTE["black"], linewidth=0.8)
    axes[1].set_yticks(np.arange(len(data)), labels=labels)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Deletion minus normal macro-F1")
    figure_style(axes[1], grid_axis="x")
    return figure


def build_rq1_lexical_baselines():
    sources = rq1_sources()
    metrics = json_data(sources["lexical_metrics"])
    intervals = csv_data(sources["lexical_ci"])
    names = ["keyword_only", "placeholder_only", "training_majority"]
    labels = ["Keyword-only", "Placeholder-only", "Training-fold majority"]
    values = [metrics[name]["macro_f1"] for name in names]
    comparisons = [
        "keyword_only_minus_training_majority",
        "placeholder_only_minus_training_majority",
        "keyword_only_minus_placeholder_only",
    ]
    effect = intervals.set_index("comparison").loc[comparisons].reset_index()
    if len(effect) != 3:
        raise ValueError("Expected three registered lexical bootstrap contrasts")
    figure, axes = plt.subplots(1, 2, figsize=(9.8, 4.2), gridspec_kw={"width_ratios": [0.85, 1.15]},
                                constrained_layout=True)
    colors = [PALETTE["blue"], PALETTE["orange"], PALETTE["gray"]]
    bars = axes[0].bar(np.arange(3), values, color=colors, edgecolor="white")
    axes[0].set_xticks(np.arange(3), labels, rotation=20, ha="right")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Macro-F1")
    axes[0].text(0.98, 0.97, "n = 369", transform=axes[0].transAxes, ha="right", va="top", fontsize=8)
    for bar, value in zip(bars, values):
        axes[0].text(bar.get_x() + bar.get_width() / 2, value + 0.015, f"{value:.3f}",
                     ha="center", va="bottom", fontsize=8)
    figure_style(axes[0])

    y = np.arange(len(effect))
    axes[1].errorbar(
        effect.delta_macro_f1,
        y,
        xerr=[effect.delta_macro_f1 - effect.ci95_low, effect.ci95_high - effect.delta_macro_f1],
        fmt="o",
        color=PALETTE["purple"],
        ecolor=PALETTE["purple"],
        capsize=3,
        linewidth=1.2,
    )
    axes[1].axvline(0, color=PALETTE["black"], linewidth=0.8)
    effect_labels = [
        "Keyword-only minus majority",
        "Placeholder-only minus majority",
        "Keyword-only minus placeholder-only",
    ]
    axes[1].set_yticks(y, effect_labels)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Paired macro-F1 difference")
    figure_style(axes[1], grid_axis="x")
    return figure


def rq2_sources():
    return {
        "subset": Path("results") / "rq2_diagnostic_subset.csv",
        "error_rates": Path("results") / "rq2_correctness_by_human_sufficiency.csv",
        "summary": Path("results") / "rq2_diagnostic_summary.csv",
        "aurc_ci": Path("results") / "sensitivity" / "contamination_exclusion_v3" / "rq2_paired_aurc.csv",
    }


def risk_curve(scores, correct):
    order = np.argsort(-np.asarray(scores, dtype=float), kind="mergesort")
    ranked = np.asarray(correct, dtype=int)[order]
    coverage = np.arange(1, len(ranked) + 1, dtype=float) / len(ranked)
    risk = 1 - np.cumsum(ranked) / np.arange(1, len(ranked) + 1)
    return coverage, risk, float(risk.mean())


def build_rq2_risk_coverage():
    sources = rq2_sources()
    data = csv_data(sources["subset"])
    if len(data) != 201 or data.project.nunique() != 47 or set(data.sufficient) != {0, 1}:
        raise ValueError("Unexpected RQ2 annotated OOF cohort")
    score_map = {
        "Confidence": data.confidence.to_numpy(),
        "Predicted sufficiency": data.p_sufficient.to_numpy(),
        "Confidence x sufficiency": (data.confidence * data.p_sufficient).to_numpy(),
    }
    computed = {name: risk_curve(score, data.correct.to_numpy()) for name, score in score_map.items()}
    saved = csv_data(sources["aurc_ci"])
    contrast = saved[(saved.cohort == "original") & (saved.comparison == "confidence_minus_combined_aurc")]
    if len(contrast) != 1:
        raise ValueError("Missing registered RQ2 AURC contrast")
    assert_close(computed["Confidence"][2] - computed["Confidence x sufficiency"][2],
                 float(contrast.iloc[0].delta), "RQ2 saved AURC contrast")

    figure, ax = plt.subplots(figsize=(6.8, 4.5), constrained_layout=True)
    colors = {
        "Confidence": PALETTE["blue"],
        "Predicted sufficiency": PALETTE["orange"],
        "Confidence x sufficiency": PALETTE["green"],
    }
    for name, (coverage, risk, aurc) in computed.items():
        ax.plot(coverage, risk, color=colors[name], linewidth=1.7,
                label=f"{name} (AURC = {aurc:.4f})")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Coverage")
    ax.set_ylabel("Selective risk (error rate)")
    ax.legend(frameon=False, loc="upper left")
    figure_style(ax)
    return figure


def build_rq2_roc_pr():
    sources = rq2_sources()
    data = csv_data(sources["subset"])
    if len(data) != 201 or data.project.nunique() != 47:
        raise ValueError("Unexpected RQ2 ROC/PR cohort")
    positive = 1 - data.sufficient.to_numpy(dtype=int)
    score = 1 - data.p_sufficient.to_numpy(dtype=float)
    fpr, tpr, _ = roc_curve(positive, score)
    precision, recall, _ = precision_recall_curve(positive, score)
    roc_auc = float(roc_auc_score(positive, score))
    ap = float(average_precision_score(positive, score))
    saved = csv_data(sources["summary"]).set_index("metric").value
    assert_close(roc_auc, float(saved["sufficiency_roc_auc"]), "RQ2 sufficiency ROC-AUC")
    assert_close(ap, float(saved["insufficient_average_precision"]), "RQ2 insufficient AP")
    prevalence = float(positive.mean())

    figure, axes = plt.subplots(1, 2, figsize=(9.4, 4.1), constrained_layout=True)
    axes[0].plot(fpr, tpr, color=PALETTE["blue"], linewidth=1.8,
                 label=f"ROC-AUC = {roc_auc:.3f}")
    axes[0].plot([0, 1], [0, 1], color=PALETTE["gray"], linestyle="--", linewidth=1)
    axes[0].set(xlim=(0, 1), ylim=(0, 1), xlabel="False-positive rate", ylabel="True-positive rate")
    axes[0].legend(frameon=False, loc="lower right")
    axes[0].set_title("ROC")
    figure_style(axes[0])

    axes[1].step(recall, precision, where="post", color=PALETTE["vermillion"], linewidth=1.8,
                 label=f"Average precision = {ap:.3f}")
    axes[1].axhline(prevalence, color=PALETTE["gray"], linestyle="--", linewidth=1,
                    label=f"Prevalence = {prevalence:.3f}")
    axes[1].set(xlim=(0, 1), ylim=(0, 1), xlabel="Recall", ylabel="Precision")
    axes[1].legend(frameon=False, loc="upper right")
    axes[1].set_title("Precision-recall")
    figure_style(axes[1])
    return figure


def build_rq2_confusion():
    sources = rq2_sources()
    data = csv_data(sources["subset"])
    matrix = confusion_matrix(
        data.sufficient.astype(int),
        (data.p_sufficient >= 0.5).astype(int),
        labels=[0, 1],
    )
    if matrix.sum() != 201 or data.project.nunique() != 47:
        raise ValueError("Unexpected RQ2 saved threshold cohort")
    summary = csv_data(sources["summary"]).set_index("metric").value
    assert_close(
        matrix[0, 0] / matrix[:, 0].sum(),
        float(summary["insufficient_precision"]),
        "RQ2 insufficient precision",
    )
    assert_close(
        matrix[0, 0] / matrix[0].sum(),
        float(summary["insufficient_recall"]),
        "RQ2 insufficient recall",
    )
    figure, ax = plt.subplots(figsize=(5.1, 4.5), constrained_layout=True)
    image = draw_confusion_matrix(
        ax,
        matrix,
        ["Insufficient", "Sufficient"],
        "Predicted class (p >= 0.5)",
        "Human-assessed class",
    )
    ax.set_title("n = 201; 47 projects")
    figure.colorbar(image, ax=ax, shrink=0.78, label="Reports")
    return figure


def build_rq2_error_by_sufficiency():
    sources = rq2_sources()
    data = csv_data(sources["error_rates"]).set_index("sufficient")
    summary = csv_data(sources["summary"]).set_index("metric").value
    expected = {0: (44, 16), 1: (157, 33)}
    for label, (n, errors) in expected.items():
        row = data.loc[label]
        if int(row.n) != n or int(round(n * (1 - row.correct_rate))) != errors:
            raise ValueError("RQ2 error-by-sufficiency table does not match the saved cohort")
    labels = ["Insufficient (n = 44)", "Sufficient (n = 157)"]
    values = [float(data.loc[0].error_rate), float(data.loc[1].error_rate)]
    colors = [PALETTE["vermillion"], PALETTE["blue"]]
    figure, ax = plt.subplots(figsize=(6.3, 4.2), constrained_layout=True)
    bars = ax.bar(np.arange(2), values, color=colors, width=0.58)
    for bar, label, value, errors in zip(bars, labels, values, (16, 33)):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.018, f"{errors} errors\n{value:.3f}",
                ha="center", va="bottom", fontsize=8)
    ax.set_xticks(np.arange(2), labels)
    ax.set_ylim(0, 0.55)
    ax.set_ylabel("Root-cause error rate")
    ax.text(
        0.98,
        0.96,
        "Insufficient minus sufficient:\n"
        f"{summary['error_rate_difference_insufficient_minus_sufficient']:+.3f} "
        f"[{summary['error_rate_bootstrap_ci_low']:+.3f}, "
        f"{summary['error_rate_bootstrap_ci_high']:+.3f}]\n"
        "95% project-cluster CI",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
    )
    figure_style(ax)
    return figure


def rq3_sources():
    return {
        "performance": Path("results") / "rq3" / "tables" / "normal_model_performance_v1.csv",
        "cost": Path("results") / "rq3" / "tables" / "computational_cost_v1.csv",
        "reviewers": Path("results") / "review_samples" / "repair_v1" / "human_evaluation_analysis_v1" / "reviewer_category_distributions.csv",
        "agreement": Path("results") / "review_samples" / "repair_v1" / "human_evaluation_analysis_v1" / "interreviewer_agreement_matrix.csv",
    }


def selected_rq3_rows():
    performance = csv_data(rq3_sources()["performance"])
    requested = [
        ("SVM", "report", "rq3_svm_report_delete_v1"),
        ("MiniLM + logistic regression", "report", "rq3_minilm_report_delete_v1"),
        ("Hybrid structural", "full", "rq3_hybrid_fixed_structural_v2_normal"),
        ("SetFit", "full", "setfit_delete_full_001"),
        ("Qwen3 8B zero-shot", "full", "qwen3_8b_zeroshot_colab_v1"),
        ("Qwen3 8B matched zero-shot", "report", "qwen3_8b_fewshot_colab_v1"),
        ("Qwen3 8B three-shot", "report", "qwen3_8b_fewshot_colab_v1"),
    ]
    selected = []
    for model, view, run_id in requested:
        rows = performance[
            performance.model.eq(model)
            & performance.input_view.eq(view)
            & performance.run_id.eq(run_id)
        ]
        if model == "Qwen3 8B matched zero-shot":
            rows = performance[performance.model.eq(model) & performance.input_view.eq(view)]
        if model == "Qwen3 8B three-shot":
            rows = performance[performance.model.eq(model) & performance.input_view.eq(view)]
        if len(rows) != 1 or int(rows.iloc[0].n) != 369:
            raise ValueError(f"Expected one 369-report RQ3 record for {model}/{view}")
        row = rows.iloc[0].copy()
        prediction_path = Path(row.prediction_file)
        predictions = pd.read_csv(ROOT / prediction_path)
        if "condition" in predictions.columns:
            predictions = predictions[predictions.condition.eq("normal")]
        if len(predictions) != 369 or predictions.url.nunique() != 369:
            raise ValueError(f"Unexpected RQ3 predictions for {model}/{view}")
        computed = float(f1_score(
            predictions.y_true.astype(str),
            predictions.prediction.fillna("__invalid__").astype(str),
            labels=LABELS,
            average="macro",
            zero_division=0,
        ))
        assert_close(computed, float(row.macro_f1), f"RQ3 {model}/{view} macro-F1")
        row["predictions"] = predictions
        selected.append(row)
    return selected


def build_rq3_macro_f1():
    rows = selected_rq3_rows()
    colors = [
        PALETTE["blue"], PALETTE["sky"], PALETTE["green"], PALETTE["orange"],
        PALETTE["purple"], PALETTE["vermillion"], PALETTE["vermillion"],
    ]
    labels = [
        "TF-IDF + LinearSVC\nreport; supervised",
        "MiniLM + logistic regression\nreport; supervised",
        "Structural hybrid\nfull; supervised",
        "SetFit\nfull; supervised",
        "Qwen3 zero-shot\nfull; zero-shot",
        "Qwen3 matched zero-shot\nreport; zero-shot",
        "Qwen3 three-shot\nreport; few-shot",
    ]
    values = [float(row.macro_f1) for row in rows]
    figure, ax = plt.subplots(figsize=(8.6, 5.2), constrained_layout=True)
    positions = np.arange(len(rows))
    ax.barh(positions, values, color=colors, height=0.68)
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("Macro-F1")
    for y, row, value in zip(positions, rows, values):
        ax.text(value + 0.012, y, f"{value:.4f}", va="center", fontsize=8)
    ax.text(0.99, 0.02, "n = 369 per condition", transform=ax.transAxes, ha="right", va="bottom", fontsize=8)
    figure_style(ax, grid_axis="x")
    return figure


def build_rq3_per_class_f1():
    rows = selected_rq3_rows()
    values = []
    labels = []
    for row in rows:
        predictions = row.predictions
        per_class = f1_score(
            predictions.y_true.astype(str),
            predictions.prediction.fillna("__invalid__").astype(str),
            labels=LABELS,
            average=None,
            zero_division=0,
        )
        values.append(per_class)
        labels.append(f"{row.model} ({row.input_view})")
    matrix = np.asarray(values, dtype=float)
    figure, ax = plt.subplots(figsize=(7.8, 5.1), constrained_layout=True)
    image = ax.imshow(matrix, cmap="viridis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(len(LABELS)), labels=LABELS, rotation=15, ha="right")
    ax.set_yticks(np.arange(len(labels)), labels=labels)
    ax.set_xlabel("Root-cause class")
    ax.set_ylabel("Model, input view")
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{matrix[i, j]:.3f}", ha="center", va="center",
                    color="white" if matrix[i, j] < 0.55 else PALETTE["black"], fontsize=8)
    figure.colorbar(image, ax=ax, shrink=0.82, label="Classwise F1")
    return figure


def build_rq3_qwen_cost():
    sources = rq3_sources()
    costs = csv_data(sources["cost"])
    selected = costs[costs.run_id.eq("qwen3_8b_fewshot_colab_v1")
                     & costs.model.isin(["Qwen3 8B matched zero-shot", "Qwen3 8B three-shot"])]
    selected = selected.set_index("model").loc[
        ["Qwen3 8B matched zero-shot", "Qwen3 8B three-shot"]
    ].reset_index()
    if len(selected) != 2 or selected.input_view.ne("report").any():
        raise ValueError("Missing matched Qwen3 report-view cost records")
    perf = csv_data(rq3_sources()["performance"])
    perf_rows = []
    for model in ("Qwen3 8B matched zero-shot", "Qwen3 8B three-shot"):
        row = perf[perf.model.eq(model)]
        if len(row) != 1:
            raise ValueError(f"Missing normal metric for {model}")
        perf_rows.append(row.iloc[0])
    names = ["Matched zero-shot", "Three-shot"]
    colors = [PALETTE["blue"], PALETTE["vermillion"]]
    figure, axes = plt.subplots(1, 3, figsize=(11.4, 4.3), constrained_layout=True)
    x = np.arange(2)
    width = 0.34
    for offset, metric, label, color in (
        (-width / 2, "macro_f1", "Macro-F1", PALETTE["blue"]),
        (width / 2, "accuracy", "Accuracy", PALETTE["orange"]),
    ):
        axes[0].bar(x + offset, [float(row[metric]) for row in perf_rows], width,
                    label=label, color=color)
    axes[0].set_xticks(x, names, rotation=15, ha="right")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Score")
    axes[0].legend(frameon=False)
    axes[0].set_title("Classification")
    axes[1].bar(x, selected.input_tokens, color=colors)
    axes[1].set_xticks(x, names, rotation=15, ha="right")
    axes[1].set_ylabel("Input tokens (sum)")
    axes[1].set_title("Input token use")
    axes[2].bar(x, selected.inference_seconds, color=colors)
    axes[2].set_xticks(x, names, rotation=15, ha="right")
    axes[2].set_ylabel("Inference latency (seconds, sum)")
    axes[2].set_title("Inference latency")
    for ax in axes:
        figure_style(ax)
    return figure


def build_rq3_reviewer_distributions():
    data = csv_data(rq3_sources()["reviewers"])
    if len(data) != 6 or int(data["Reviewer A count"].sum()) != 50 or int(data["Reviewer B count"].sum()) != 50:
        raise ValueError("Unexpected RQ3 reviewer distribution cohort")
    labels = [re.sub(r"^\d+\.\s*", "", str(value)) for value in data.Category]
    y = np.arange(len(data))
    height = 0.34
    figure, ax = plt.subplots(figsize=(8.4, 5.2), constrained_layout=True)
    ax.barh(y - height / 2, 100 * data["Reviewer A proportion"], height,
            color=PALETTE["blue"], label="Reviewer A (n = 50)")
    ax.barh(y + height / 2, 100 * data["Reviewer B proportion"], height,
            color=PALETTE["orange"], label="Reviewer B (n = 50)")
    ax.set_yticks(y, labels=labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 45)
    ax.set_xlabel("Share of reviewed errors (%)")
    ax.legend(frameon=False, loc="lower right")
    figure_style(ax, grid_axis="x")
    return figure


def build_rq3_agreement():
    data = csv_data(rq3_sources()["agreement"])
    matrix = data.iloc[:, 1:].to_numpy(dtype=int)
    if matrix.shape != (6, 6) or matrix.sum() != 50:
        raise ValueError("Unexpected RQ3 human agreement matrix")
    labels = [
        "Insufficient\nevidence",
        "Category\nambiguity",
        "Evidence\nmisread",
        "Misleading\nlexical cue",
        "Format\nfailure",
        "Other /\nunclear",
    ]
    figure, ax = plt.subplots(figsize=(7.2, 6.3), constrained_layout=True)
    image = draw_confusion_matrix(ax, matrix, labels, "Reviewer B category", "Reviewer A category")
    ax.text(0.98, 0.02, "n = 50; 33 exact agreements", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8)
    figure.colorbar(image, ax=ax, shrink=0.8, label="Reports")
    return figure


def rq4a_sources():
    return {
        "primary": Path("results") / "rq4" / "final" / "table_primary.csv",
        "supplementary": Path("results") / "rq4" / "final" / "table_supplementary.csv",
        "classwise": Path("results") / "rq4" / "final" / "table_classwise.csv",
        "bootstrap": Path("results") / "rq4" / "final" / "bootstrap_ci.csv",
    }


def build_rq4a_conditions():
    sources = rq4a_sources()
    primary = csv_data(sources["primary"]).set_index("condition")
    supplementary = csv_data(sources["supplementary"]).set_index("condition")
    conditions = [
        ("B0_no_reveal", "B0\nNo reveal"),
        ("B1_random_10_seed_summary", "B1\nRandom mean"),
        ("B2_length_control", "B2\nLength control"),
        ("B3_same_type_control", "B3\nMatched control"),
        ("B4_type_preference", "B4\nType preference"),
        ("REF_all_units", "REF\nAll units"),
    ]
    values, lower, upper = [], [], []
    for key, _ in conditions:
        row = primary.loc[key] if key in primary.index else supplementary.loc[key]
        values.append(float(row.macro_f1))
        if key == "B1_random_10_seed_summary":
            lower.append(values[-1] - float(row.macro_f1_min))
            upper.append(float(row.macro_f1_max) - values[-1])
        else:
            lower.append(0.0)
            upper.append(0.0)
    colors = [
        PALETTE["gray"], PALETTE["blue"], PALETTE["purple"],
        PALETTE["green"], PALETTE["orange"], PALETTE["black"],
    ]
    figure, ax = plt.subplots(figsize=(8.4, 4.7), constrained_layout=True)
    x = np.arange(len(conditions))
    ax.bar(x, values, color=colors, edgecolor="white")
    ax.errorbar(x[1], values[1], yerr=[[lower[1]], [upper[1]]], fmt="none",
                ecolor=PALETTE["black"], capsize=4, linewidth=1.2)
    ax.set_xticks(x, [label for _, label in conditions], rotation=15, ha="right")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Macro-F1")
    ax.text(0.99, 0.97, "n = 295; 58 projects", transform=ax.transAxes,
            ha="right", va="top", fontsize=8)
    ax.text(0.99, 0.89, "B1 whiskers: observed seed min-max, not a CI",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.5)
    figure_style(ax)
    return figure


def build_rq4a_b1_seeds():
    data = csv_data(rq4a_sources()["supplementary"])
    data = data[data.condition.str.startswith("B1_seed_")].copy()
    data["seed"] = data.condition.str.extract(r"_(\d+)$").astype(int)
    data = data.sort_values("seed")
    if len(data) != 10 or data.seed.tolist() != list(range(10)):
        raise ValueError("Expected the ten predeclared RQ4-A B1 seeds")
    mean = float(data.macro_f1.mean())
    primary = csv_data(rq4a_sources()["primary"]).set_index("condition")
    assert_close(mean, float(primary.loc["B1_random_10_seed_summary"].macro_f1), "RQ4-A B1 mean")
    figure, ax = plt.subplots(figsize=(7.2, 4.1), constrained_layout=True)
    ax.scatter(data.seed, data.macro_f1, color=PALETTE["blue"], s=35, zorder=3)
    ax.plot(data.seed, data.macro_f1, color=PALETTE["blue"], alpha=0.45, linewidth=1)
    ax.axhline(mean, color=PALETTE["vermillion"], linestyle="--", linewidth=1.3,
               label=f"Mean = {mean:.4f}")
    ax.set_xticks(data.seed)
    ax.set_xlabel("Predeclared random seed")
    ax.set_ylabel("Macro-F1")
    ax.set_ylim(0, 1)
    ax.legend(frameon=False)
    ax.text(0.99, 0.03, "10 runs; 295 reports and 58 projects per seed",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8)
    figure_style(ax)
    return figure


def build_rq4a_effect():
    ci = csv_data(rq4a_sources()["bootstrap"]).iloc[0]
    values = [float(ci.macro_f1_ci_low), float(ci.macro_f1_ci_high),
              float(ci.accuracy_ci_low), float(ci.accuracy_ci_high)]
    estimates = [
        float(csv_data(rq4a_sources()["primary"]).set_index("condition")
              .loc["B3_same_type_control"].macro_f1
              - csv_data(rq4a_sources()["primary"]).set_index("condition")
              .loc["B0_no_reveal"].macro_f1),
        float(csv_data(rq4a_sources()["primary"]).set_index("condition")
              .loc["B3_same_type_control"].accuracy
              - csv_data(rq4a_sources()["primary"]).set_index("condition")
              .loc["B0_no_reveal"].accuracy),
    ]
    expected = [float(ci.macro_f1_ci_low), float(ci.macro_f1_ci_high),
                float(ci.accuracy_ci_low), float(ci.accuracy_ci_high)]
    if not np.isfinite(expected).all():
        raise ValueError("RQ4-A paired intervals are missing")
    figure, ax = plt.subplots(figsize=(6.8, 3.7), constrained_layout=True)
    labels = ["Macro-F1", "Accuracy"]
    lower = [estimates[0] - values[0], estimates[1] - values[2]]
    upper = [values[1] - estimates[0], values[3] - estimates[1]]
    ax.errorbar(estimates, [1, 0], xerr=[lower, upper], fmt="o",
                color=PALETTE["green"], ecolor=PALETTE["green"], capsize=4, linewidth=1.3)
    ax.axvline(0, color=PALETTE["black"], linewidth=0.8)
    ax.set_yticks([1, 0], labels=labels)
    ax.set_xlabel("B3 minus B0")
    ax.set_xlim(-0.06, 0.07)
    figure_style(ax, grid_axis="x")
    return figure


def rq4b_sources():
    return {
        "predictions": Path("results") / "rq4b" / "egda_v1" / "public_predictions.csv",
        "summary": Path("results") / "rq4b" / "egda_v1" / "summary.json",
        "audit": Path("results") / "rq4b" / "egda_audit_v1" / "audit_summary.json",
        "rq2_subset": Path("results") / "rq2_diagnostic_subset.csv",
        "classifier": Path("src") / "egda.py",
        "run_manifest": Path("results") / "rq4b" / "egda_v1" / "manifest.json",
    }


def build_rq4b_architecture():
    figure, ax = plt.subplots(figsize=(15.2, 6.0), constrained_layout=True)
    ax.set_xlim(0, 1.14)
    ax.set_ylim(0, 1)
    ax.axis("off")
    nodes = {
        "input": (0.02, 0.41, 0.13, 0.19, "Title + cleaned\ndescription", PALETTE["light_gray"]),
        "classifier": (0.20, 0.64, 0.16, 0.22, "TF-IDF + LinearSVC\npredicted class,\ncompetitor and margin", PALETTE["sky"]),
        "sufficiency": (0.20, 0.12, 0.16, 0.22, "TF-IDF + balanced\nlogistic regression\npredicted sufficiency", "#B6D7C8"),
        "attribution": (0.41, 0.64, 0.17, 0.22, "Approximate normalized\nTF-IDF attribution\n(one source-field unit)", "#F7D794"),
        "source": (0.62, 0.64, 0.16, 0.22, "Verify source quote\nand character offsets", "#F5C6AA"),
        "counterfactual": (0.82, 0.64, 0.16, 0.22, "Remove evidence;\nre-score the original\nclass pair", "#D5C6E0"),
        "policy": (0.60, 0.12, 0.29, 0.22, "Diagnose only if margin >= 0.2,\npredicted sufficient, and removal\ncauses a positive fixed-pair drop", "#F1D0D6"),
        "diagnose": (0.98, 0.64, 0.14, 0.18, "Return predicted\nroot-cause category", "#B6D7C8"),
        "clarify": (0.98, 0.14, 0.14, 0.18, "Request missing\nreproduction details", "#F7D794"),
    }
    centers = {}
    for name, (x, y, width, height, _, _) in nodes.items():
        centers[name] = (x + width / 2, y + height / 2)

    def arrow(start, end, rad=0.0):
        ax.add_patch(FancyArrowPatch(
            centers[start], centers[end], arrowstyle="-|>", mutation_scale=10,
            linewidth=0.9, color=PALETTE["gray"],
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=31, shrinkB=31,
        ))

    for start, end, rad in (
        ("input", "classifier", -0.10),
        ("input", "sufficiency", 0.10),
        ("classifier", "attribution", 0),
        ("attribution", "source", 0),
        ("source", "counterfactual", 0),
        ("counterfactual", "policy", 0.12),
        ("sufficiency", "policy", 0),
        ("policy", "diagnose", -0.12),
        ("policy", "clarify", 0.12),
    ):
        arrow(start, end, rad)
    for _, (x, y, width, height, text, color) in nodes.items():
        box = FancyBboxPatch(
            (x, y), width, height,
            boxstyle="round,pad=0.012,rounding_size=0.015",
            linewidth=0.9,
            edgecolor=PALETTE["gray"],
            facecolor=color,
            zorder=2,
        )
        ax.add_patch(box)
        ax.text(x + width / 2, y + height / 2, text, ha="center", va="center",
                fontsize=8, zorder=3)
    return figure


def build_rq4b_compression():
    audit = json_data(rq4b_sources()["audit"])
    evidence = audit["evidence"]
    q = evidence["proportion"]
    bins = evidence["retention_by_proportion"]
    figure, axes = plt.subplots(1, 2, figsize=(9.6, 4.0), constrained_layout=True)
    axes[0].hlines(0, q["q1"], q["q3"], color=PALETTE["blue"], linewidth=4)
    axes[0].scatter([q["median"]], [0], color=PALETTE["vermillion"], s=55, zorder=3)
    axes[0].set_xlim(0, 1)
    axes[0].set_ylim(-0.45, 0.45)
    axes[0].set_yticks([0], ["Selected evidence"])
    axes[0].set_xlabel("Selected characters / report characters")
    axes[0].text(0.04, 0.89,
                 f"Q1 = {q['q1']:.1%}; median = {q['median']:.1%}; Q3 = {q['q3']:.1%}\n"
                 f"n = {evidence['reports']}; retained = {evidence['retained']}/{evidence['reports']}",
                 transform=axes[0].transAxes, va="top", fontsize=8)
    axes[0].grid(axis="x", color="#D9DDE2", linewidth=0.6)
    axes[0].set_axisbelow(True)

    labels = [row["proportion_bin"] for row in bins]
    rates = [row["retention_rate"] for row in bins]
    counts = [row["reports"] for row in bins]
    x = np.arange(len(bins))
    bars = axes[1].bar(x, rates, color=PALETTE["green"], width=0.65)
    for bar, count, rate in zip(bars, counts, rates):
        axes[1].text(bar.get_x() + bar.get_width() / 2, rate + 0.008,
                     f"{rate:.1%}\nn = {count}", ha="center", va="bottom", fontsize=7.5)
    axes[1].set_xticks(x, labels, rotation=18, ha="right")
    axes[1].set_ylim(0, 1.1)
    axes[1].set_ylabel("Prediction retention rate")
    axes[1].set_xlabel("Selected evidence proportion")
    figure_style(axes[1])
    return figure


def build_rq4b_contribution():
    sources = rq4b_sources()
    predictions = csv_data(sources["predictions"])
    matched = predictions[predictions.random_margin_drop.notna()]
    summary = json_data(sources["summary"])
    interval = summary["evidence"]["selected_minus_random_drop"]
    selected_mean = float(matched.margin_drop.mean())
    random_mean = float(matched.random_margin_drop.mean())
    difference = selected_mean - random_mean
    if len(matched) != 152 or int(matched.project.nunique()) != 44:
        raise ValueError("Unexpected EGDA matched counterfactual cohort")
    assert_close(difference, float(interval["mean"]), "EGDA matched contribution")

    figure, axes = plt.subplots(1, 2, figsize=(9.7, 4.0), gridspec_kw={"width_ratios": [0.85, 1.15]},
                                constrained_layout=True)
    axes[0].bar(
        [0, 1],
        [selected_mean, random_mean],
        color=[PALETTE["blue"], PALETTE["orange"]],
        width=0.6,
    )
    axes[0].set_xticks([0, 1], ["Selected unit", "Matched random"])
    axes[0].set_ylabel("Mean fixed-pair margin reduction")
    low = min(0, selected_mean, random_mean) - 0.05
    high = max(selected_mean, random_mean) + 0.08
    axes[0].set_ylim(low, high)
    axes[0].text(0.98, 0.96, "n = 152; 44 projects", transform=axes[0].transAxes,
                 ha="right", va="top", fontsize=8)
    figure_style(axes[0])

    axes[1].errorbar(
        difference,
        0,
        xerr=[[difference - interval["ci_low"]], [interval["ci_high"] - difference]],
        fmt="o",
        color=PALETTE["purple"],
        ecolor=PALETTE["purple"],
        capsize=4,
        linewidth=1.3,
    )
    axes[1].axvline(0, color=PALETTE["black"], linewidth=0.8)
    axes[1].set_yticks([0], ["Selected minus random"])
    axes[1].set_xlabel("Difference in margin reduction")
    axes[1].set_xlim(min(0, interval["ci_low"] - 0.03), interval["ci_high"] + 0.06)
    figure_style(axes[1], grid_axis="x")
    return figure


def build_rq4b_human_alignment():
    sources = rq4b_sources()
    summary = json_data(sources["summary"])["human_alignment"]
    means = summary["mean_metrics"]
    comparisons = [
        ("Selected minus random", summary["selected_minus_random_f1"]),
        ("Selected minus first unit", summary["selected_minus_first_f1"]),
    ]
    figure, axes = plt.subplots(1, 2, figsize=(9.7, 4.0), gridspec_kw={"width_ratios": [0.9, 1.1]},
                                constrained_layout=True)
    names = ["Selected", "Random, equal budget", "First unit"]
    keys = ["selected_f1", "random_f1", "first_f1"]
    values = [float(means[key]) for key in keys]
    colors = [PALETTE["blue"], PALETTE["orange"], PALETTE["gray"]]
    axes[0].bar(np.arange(3), values, color=colors, width=0.65)
    axes[0].set_xticks(np.arange(3), names, rotation=20, ha="right")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Character-overlap F1")
    axes[0].text(0.98, 0.96, "n = 198 uniquely locatable references",
                 transform=axes[0].transAxes, ha="right", va="top", fontsize=7.5)
    figure_style(axes[0])

    y = np.arange(2)
    point = [float(item[1]["mean"]) for item in comparisons]
    low = [float(item[1]["ci_low"]) for item in comparisons]
    high = [float(item[1]["ci_high"]) for item in comparisons]
    axes[1].errorbar(
        point,
        y,
        xerr=[np.asarray(point) - np.asarray(low), np.asarray(high) - np.asarray(point)],
        fmt="o",
        color=PALETTE["purple"],
        ecolor=PALETTE["purple"],
        capsize=4,
        linewidth=1.2,
    )
    axes[1].axvline(0, color=PALETTE["black"], linewidth=0.8)
    axes[1].set_yticks(y, [name for name, _ in comparisons])
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Paired F1 difference")
    figure_style(axes[1], grid_axis="x")
    return figure


def annotated_egda_predictions():
    sources = rq4b_sources()
    predictions = csv_data(sources["predictions"])
    annotations = csv_data(sources["rq2_subset"])[["url", "sufficient"]]
    merged = predictions.merge(annotations, on="url", how="inner", validate="one_to_one")
    if len(merged) != 201 or merged.project.nunique() != 47:
        raise ValueError("RQ4-B and saved annotated-cohort membership do not align")
    if merged.sufficient.value_counts().to_dict() != {1: 157, 0: 44}:
        raise ValueError("Unexpected RQ4-B human-sufficiency cohort")
    return merged


def build_rq4b_risk_coverage():
    sources = rq4b_sources()
    merged = annotated_egda_predictions()
    audit = json_data(sources["audit"])
    run = json_data(sources["summary"])
    margin = merged.sort_values(["margin", "url"], ascending=[False, True], kind="stable")
    egda = merged.assign(accepted=merged.decision.eq("categorize")).sort_values(
        ["accepted", "margin", "url"], ascending=[False, False, True], kind="stable"
    )
    curves = {}
    for name, part in (("Margin-only", margin), ("EGDA", egda)):
        errors = part.prediction.ne(part.truth).to_numpy(dtype=int)
        risk = np.cumsum(errors) / np.arange(1, len(errors) + 1)
        coverage = np.arange(1, len(errors) + 1) / len(errors)
        curves[name] = (coverage, risk, float(risk.mean()))

    matched = audit["policy"]
    egda_at_133 = egda.head(133)
    margin_at_133 = margin.head(133)
    if int(egda_at_133.prediction.ne(egda_at_133.truth).sum()) != matched["evidence_guided"]["incorrect"]:
        raise ValueError("EGDA 133-report risk does not match the saved audit")
    if int(margin_at_133.prediction.ne(margin_at_133.truth).sum()) != matched["margin_only"]["incorrect"]:
        raise ValueError("Margin-only 133-report risk does not match the saved audit")
    assert_close(curves["EGDA"][2], float(run["policy_annotated"]["aurc"]), "EGDA saved AURC")
    if not np.isclose(curves["Margin-only"][2], 0.201020, atol=0.000002):
        raise ValueError("Margin-only AURC differs from the registered saved-output value")

    figure, ax = plt.subplots(figsize=(6.8, 4.5), constrained_layout=True)
    for name, color in (("Margin-only", PALETTE["blue"]), ("EGDA", PALETTE["vermillion"])):
        coverage, risk, aurc = curves[name]
        ax.plot(coverage, risk, color=color, linewidth=1.7, label=f"{name} (AURC = {aurc:.4f})")
        point = 133 / 201
        ax.scatter([point], [risk[132]], color=color, marker="o", s=32, edgecolor="white", zorder=3)
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Coverage", ylabel="Selective risk (error rate)")
    interval = matched["paired_project_interval"]
    ax.legend(frameon=False, loc="upper left")
    ax.text(
        0.99,
        0.03,
        "n = 201; markers at 133/201 coverage\n"
        f"EGDA minus margin risk = {matched['evidence_minus_margin_risk']:+.4f} "
        f"[{interval['ci_low']:+.4f}, {interval['ci_high']:+.4f}]",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.5,
    )
    figure_style(ax)
    return figure


def build_rq4b_sufficiency_confusion():
    sources = rq4b_sources()
    audit = json_data(sources["audit"])
    matrix = np.asarray(
        audit["policy"]["sufficiency"]["confusion_matrix_rows_human_columns_predicted_order_0_1"],
        dtype=int,
    )
    if matrix.shape != (2, 2) or matrix.sum() != 201:
        raise ValueError("Unexpected EGDA sufficiency confusion matrix")
    figure, ax = plt.subplots(figsize=(5.3, 4.6), constrained_layout=True)
    image = draw_confusion_matrix(
        ax,
        matrix,
        ["Insufficient", "Sufficient"],
        "Predicted sufficiency",
        "Human-assessed sufficiency",
    )
    summary = audit["policy"]["sufficiency"]
    ax.set_title(
        f"n = 201; accuracy = {summary['accuracy']:.3f}; "
        f"insufficient recall = {summary['class_metrics']['insufficient']['recall']:.3f}"
    )
    figure.colorbar(image, ax=ax, shrink=0.78, label="Reports")
    return figure


def specifications():
    r1 = rq1_sources()
    r2 = rq2_sources()
    r3 = rq3_sources()
    r4a = rq4a_sources()
    r4b = rq4b_sources()
    rq3_pred_paths = [
        Path(row.prediction_file)
        for row in csv_data(r3["performance"]).itertuples(index=False)
        if row.model in {
            "SVM", "MiniLM + logistic regression", "Hybrid structural", "SetFit",
            "Qwen3 8B zero-shot", "Qwen3 8B matched zero-shot", "Qwen3 8B three-shot",
        }
    ]
    specs = [
        ("RQ1-F01", "rq1", "rq1_01_field_ablation", [r1["svm"], r1["minilm"], r1["historical"]],
         "Grouped field ablation", "Main manuscript",
         "Hard leave-one-out removes one field from the full input; leave-one-in uses only that field. Macro-F1 is computed from the canonical saved predictions.",
         "Field interventions are conditional input comparisons, not unique-information decompositions.",
         "Grouped five-fold project-held-out macro-F1 for hard leave-one-out and leave-one-in conditions on the 369-report, 61-project cohort. Panels compare SVM and MiniLM plus logistic regression; the leave-one-in conditions are hatched."),
        ("RQ1-F02", "rq1", "rq1_02_field_effects_ci", [r1["svm_ci"], r1["minilm_ci"]],
         "Paired field-intervention effects", "Main manuscript",
         "Macro-F1 difference for each field intervention versus full input; intervals are the saved project-cluster 95% CIs.",
         "CIs crossing zero do not establish a nonzero paired effect.",
         "Paired macro-F1 differences versus full input for hard leave-one-out and leave-one-in field conditions. Project-cluster 95% intervals use the saved 5,000-resample analyses (369 reports, 61 projects)."),
        ("RQ1-F03", "rq1", "rq1_03_keyword_deletion", [r1["deletion"]],
         "Fixed-point keyword deletion", "Main manuscript",
         "Normal and fixed-point deletion macro-F1; right panel shows saved paired deletion-minus-normal differences and project-cluster intervals.",
         "The six model/view configurations differ in representation and protocol; this is a matched within-configuration sensitivity comparison.",
         "Normal versus fixed-point keyword deletion across six matched RQ3 configurations, with paired deletion-minus-normal macro-F1 differences and saved 95% project-cluster confidence intervals (n = 369; 61 projects)."),
        ("RQ1-F04", "rq1", "rq1_04_lexical_baselines", [r1["lexical_metrics"], r1["lexical_ci"]],
         "Lexical and placeholder baselines", "Supplementary",
         "Macro-F1 for keyword-only, placeholder-only, and training-fold-majority baselines; paired difference intervals are from the saved project bootstrap.",
         "The keyword-selected cohort permits predictive lexical signal; keyword-only scores are not evidence of pure spuriousness.",
         "Keyword-only, placeholder-only, and training-fold-majority macro-F1 on 369 reports, alongside saved paired project-cluster intervals for differences between baselines."),
        ("RQ2-F01", "rq2", "rq2_01_risk_coverage", [r2["subset"], r2["aurc_ci"]],
         "Selective risk and coverage", "Main manuscript",
         "Risk is the cumulative error rate after stable descending-score ranking of the annotated OOF subset. AURC is the unweighted mean risk over all nonzero coverages.",
         "No pointwise uncertainty bands are shown because none are saved. The available paired AURC interval is annotated.",
         "Risk-coverage curves for confidence, predicted sufficiency, and their product on the 201 annotated OOF reports (47 projects). The confidence-minus-combined AURC difference and its saved project-cluster interval are shown; no thresholds were tuned."),
        ("RQ2-F02", "rq2", "rq2_02_sufficiency_roc_pr", [r2["subset"], r2["summary"]],
         "Diagnostic sufficiency discrimination", "Main manuscript",
         "ROC and precision-recall curves use saved held-out probabilities; positive class is human-assessed insufficient.",
         "Curves describe the annotated 201-report OOF cohort; no confidence bands are available in the saved outputs.",
         "ROC and precision-recall curves for identifying human-assessed insufficient reports from out-of-fold predicted-sufficiency scores (201 reports, 47 projects). The precision-recall baseline is the insufficient-class prevalence."),
        ("RQ2-F03", "rq2", "rq2_03_sufficiency_confusion", [r2["subset"]],
         "Sufficiency confusion matrix", "Main manuscript",
         "Counts at the pre-existing p(sufficient) >= 0.5 operating point; rows are human labels and columns are predicted labels.",
         "The threshold is the saved evaluation threshold, not selected from the held-out results.",
         "Confusion matrix for the cross-validated diagnostic-sufficiency classifier at p(sufficient) >= 0.5 on 201 annotated reports (47 projects)."),
        ("RQ2-F04", "rq2", "rq2_04_error_by_human_sufficiency", [r2["error_rates"], r2["summary"]],
         "Root-cause errors by human sufficiency", "Main manuscript",
         "Bars show the observed root-cause error rate in each human-sufficiency group; the interval applies to the insufficient-minus-sufficient difference.",
         "The observed association is not causal; no separate group-specific intervals are supplied.",
         "Root-cause error rates by human-assessed sufficiency (44 insufficient; 157 sufficient), with the saved paired project-cluster 95% interval for the rate difference."),
        ("RQ3-F01", "rq3", "rq3_01_model_macro_f1", [r3["performance"], *rq3_pred_paths],
         "Normal-condition macro-F1 comparison", "Main manuscript",
         "Macro-F1 is recomputed from each saved prediction file and checked against the consolidated performance table; view and protocol are stated per row.",
         "Descriptive comparison only; input views and evaluation protocols differ.",
         "Normal-condition macro-F1 for supervised and prompted model configurations on 369 reports. Input view and evaluation protocol are identified for each row; differing views and protocols preclude a controlled leaderboard interpretation."),
        ("RQ3-F02", "rq3", "rq3_02_per_class_f1", [r3["performance"], *rq3_pred_paths],
         "Per-class F1 comparison", "Supplementary",
         "Per-class F1 is computed from saved predictions using the three frozen root-cause labels; invalid generations remain errors for the named classes.",
         "No uncertainty intervals are available for this descriptive cross-model display.",
         "Classwise F1 for the normal-condition RQ3 configurations, computed from their saved 369-report predictions. Report/full input views and training/inference regimes differ."),
        ("RQ3-F03", "rq3", "rq3_03_qwen_zero_vs_three_shot_cost", [r3["cost"], r3["performance"]],
         "Matched Qwen3 zero-shot and three-shot", "Main manuscript",
         "Classification metrics and recorded input/generated tokens and inference seconds are summed over 369 reports; hardware is from the cost table.",
         "This is the matched report-view comparison; latency is recorded inference time, not end-to-end wall time or monetary cost.",
         "Matched report-view Qwen3 zero-shot and three-shot performance, token counts, and recorded inference latency on 369 reports; measurements were recorded on a Tesla T4."),
        ("RQ3-F04", "rq3", "rq3_04_error_category_reviewers", [r3["reviewers"]],
         "Human error-category distributions", "Supplementary",
         "Reviewer proportions are computed over the same 50 sampled errors per reviewer; categories are kept separate.",
         "Post-hoc descriptions of the sampled Qwen3 errors, not model reasoning.",
         "Reviewer A and Reviewer B distributions over six observable error categories in the same 50-report Qwen3 error sample. Counts are shown as percentages; reviewer judgments are not pooled."),
        ("RQ3-F05", "rq3", "rq3_05_reviewer_agreement", [r3["agreement"]],
         "Human reviewer agreement", "Supplementary",
         "Saved six-by-six primary-category cross-tabulation; rows are Reviewer A and columns Reviewer B.",
         "Agreement describes the sampled error coding only and is not root-cause model accuracy.",
         "Confusion matrix of primary error-category assignments for the 50 reviewed Qwen3 errors (Reviewer A rows; Reviewer B columns)."),
        ("RQ4A-F01", "rq4a", "rq4a_01_restoration_conditions", [r4a["primary"], r4a["supplementary"]],
         "Information-restoration conditions", "Main manuscript",
         "Macro-F1 for B0, B1 mean, B2, B3, B4, and REF. The B1 interval is its observed ten-seed range, not a confidence interval.",
         "REF is retrospective context, not a prospective policy or guaranteed ceiling.",
         "Macro-F1 for B0, B1, B2, B3, B4, and full-information REF on 295 reports across 58 projects. The B1 whisker denotes the observed range across ten predeclared random seeds."),
        ("RQ4A-F02", "rq4a", "rq4a_02_b1_seed_variability", [r4a["primary"], r4a["supplementary"]],
         "B1 random-seed variability", "Supplementary",
         "Ten saved seed-level macro-F1 results; dashed line is their arithmetic mean.",
         "Seeds are shown individually; no best-seed selection or confidence interval is implied.",
         "Macro-F1 for each of the ten predeclared B1 random-reveal seeds (295 reports and 58 projects per seed), with the mean across seeds."),
        ("RQ4A-F03", "rq4a", "rq4a_03_paired_effect", [r4a["primary"], r4a["bootstrap"]],
         "Paired restoration effect", "Main manuscript",
         "B3 minus B0 macro-F1 and accuracy differences with saved paired project-cluster 95% intervals.",
         "The intervals span zero; these data do not establish an average benefit.",
         "Paired B3 same-type restoration minus B0 no-reveal differences in macro-F1 and accuracy, with saved 5,000-resample project-cluster 95% intervals."),
        ("RQ4B-F01", "rq4b", "rq4b_01_egda_workflow", [r4b["classifier"], r4b["run_manifest"]],
         "EGDA architecture and workflow", "Main manuscript",
         "Workflow diagram of the evaluated deterministic TF-IDF/LinearSVC classifier, training-project sufficiency model, source-linked attribution, fixed-pair counterfactual, and fixed decision gate.",
         "This figure depicts the deterministic evaluated system, not the optional LLM-controlled notebook.",
         "Evaluated deterministic EGDA workflow: classify the report, rank and source-check one evidence unit, re-score the original class pair after removal, and diagnose only when the fixed margin, sufficiency, and positive margin-drop conditions pass."),
        ("RQ4B-F02", "rq4b", "rq4b_02_evidence_compression_retention", [r4b["audit"]],
         "Evidence compression and prediction retention", "Main manuscript",
         "Saved selected-evidence proportion quartiles and observed prediction-retention rates in the registered proportion strata.",
         "Retention means unchanged predicted label, not correctness; no stratum confidence intervals are available.",
         "Selected evidence occupies a median 21.36% of report text (IQR shown); prediction retention is shown across saved evidence-proportion strata. Overall, 360/369 selected-evidence inputs retain the original prediction."),
        ("RQ4B-F03", "rq4b", "rq4b_03_counterfactual_margin_contribution", [r4b["predictions"], r4b["summary"]],
         "Counterfactual evidence contribution", "Main manuscript",
         "Selected-minus-random reduction in the original predicted-versus-competing-class score difference for 152 matched reports; same class pair is retained after perturbation.",
         "A positive result is model-relative contribution under this removal intervention, not proof of software causality.",
         "Selected versus same-field length-matched random unit removal on 152 reports (44 projects). The paired selected-minus-random reduction in fixed-pair margin is +0.276753 (95% project-cluster CI [0.236511, 0.319804])."),
        ("RQ4B-F04", "rq4b", "rq4b_04_human_evidence_alignment", [r4b["summary"]],
         "Human evidence alignment", "Main manuscript",
         "Mean character-overlap F1 for selected, equal-budget random, and first-unit spans; paired project-cluster intervals are shown for selected-minus-control differences.",
         "Human spans are contextual evidence references and do not independently verify software causality.",
         "Character-overlap F1 between selected EGDA spans and 198 uniquely locatable human evidence references, compared with equal-budget random and first-unit spans. Paired project-cluster intervals are shown for the two selected-minus-control contrasts."),
        ("RQ4B-F05", "rq4b", "rq4b_05_selective_risk_coverage", [r4b["predictions"], r4b["audit"], r4b["summary"], r4b["rq2_subset"]],
         "EGDA selective risk and coverage", "Main manuscript",
         "Risk curves use the saved 201-report annotated cohort; margin-only ranks by original margin and URL tie-break, while EGDA places accepted diagnoses first. Saved paired CI concerns risk at the original 133/201 accepted sets.",
         "No pointwise confidence bands are available. The paired interval does not establish improved or equivalent performance.",
         "Selective risk-coverage curves for deterministic EGDA and descending-margin selection on the 201 annotated reports (47 projects). Markers show the registered 133/201 coverage comparison and its paired project-cluster interval."),
        ("RQ4B-F06", "rq4b", "rq4b_06_sufficiency_confusion", [r4b["audit"]],
         "EGDA sufficiency confusion matrix", "Supplementary",
         "Saved aggregate confusion matrix; rows are human labels and columns are predictions.",
         "This is the EGDA training-project sufficiency model, not the separate RQ2 embedding-based classifier.",
         "Confusion matrix for the deterministic EGDA sufficiency model on 201 annotated reports (47 projects). Rows are human-assessed labels; columns are predicted labels."),
    ]
    return specs


def build_index(records):
    lines = [
        "# Publication Figure Index",
        "",
        "Figures use saved experimental predictions, metrics, and audit summaries only. "
        "No model was retrained, no LLM inference was run, and no synthetic observations were added.",
        "",
        "Each generated figure is exported as a 300-DPI PNG. "
        "The folder contained no standalone legacy publication-plot assets before this render. "
        "The EGDA workflow was rendered from its saved implementation and run record.",
        "",
        "## Recommended main-manuscript figures",
        "",
    ]
    for record in records:
        if record["status"] == "generated" and record["recommendation"] == "Main manuscript":
            lines.extend(_index_entry(record))
    lines.extend(["", "## Recommended supplementary figures", ""])
    for record in records:
        if record["status"] == "generated" and record["recommendation"] == "Supplementary":
            lines.extend(_index_entry(record))
    missing = [record for record in records if record["status"] != "generated"]
    lines.extend(["", "## Figures not generated", ""])
    if not missing:
        lines.append("None. All requested figure families were generated from available saved sources.")
    else:
        for record in missing:
            lines.append(f"- **{record['id']} — {record['title']}:** missing source(s): "
                         + ", ".join(f"`{item}`" for item in record["missing_sources"]))
    lines.extend([
        "",
        "## Reproducibility",
        "",
        "Run `python scripts/generate_publication_figures.py` from the repository root. "
        "The script refuses to overwrite an existing index, manifest, or same-named figure. "
        "Source and output SHA-256 values are recorded in [figure_manifest.json](figure_manifest.json).",
        "",
    ])
    return "\n".join(lines)


def _index_entry(record):
    lines = [
        f"### {record['id']} — {record['title']}",
        "",
        f"**Use:** {record['recommendation']}.",
        f"**PNG:** [{Path(record['files'][0]['path']).name}]"
        f"({Path(record['files'][0]['path']).relative_to(Path('results/figures')).as_posix()}) "
        f"(300 DPI; SHA-256 `{record['files'][0]['sha256']}`)",
        f"**Sources:** " + ", ".join(f"`{item}`" for item in record["source_artifacts"]),
        f"**Cohort / metric:** {record['metric_definition']}",
        f"**Interpretation:** {record['interpretation']}",
        f"**Caption:** {record['caption']}",
        "",
    ]
    return lines


def main():
    if "--help" in sys.argv:
        print("Render all supported publication figures from saved artifacts. Existing outputs are never overwritten.")
        return
    FIGURE_ROOT.mkdir(parents=True, exist_ok=True)
    if (FIGURE_ROOT / "figure_manifest.json").exists() or (FIGURE_ROOT / "FIGURE_INDEX.md").exists():
        raise FileExistsError("Figure index or manifest already exists; preserve it and choose a new version.")

    records = []
    builders = {
        "RQ1-F01": build_rq1_ablation,
        "RQ1-F02": build_rq1_field_effects,
        "RQ1-F03": build_rq1_deletion,
        "RQ1-F04": build_rq1_lexical_baselines,
        "RQ2-F01": build_rq2_risk_coverage,
        "RQ2-F02": build_rq2_roc_pr,
        "RQ2-F03": build_rq2_confusion,
        "RQ2-F04": build_rq2_error_by_sufficiency,
        "RQ3-F01": build_rq3_macro_f1,
        "RQ3-F02": build_rq3_per_class_f1,
        "RQ3-F03": build_rq3_qwen_cost,
        "RQ3-F04": build_rq3_reviewer_distributions,
        "RQ3-F05": build_rq3_agreement,
        "RQ4A-F01": build_rq4a_conditions,
        "RQ4A-F02": build_rq4a_b1_seeds,
        "RQ4A-F03": build_rq4a_effect,
        "RQ4B-F01": build_rq4b_architecture,
        "RQ4B-F02": build_rq4b_compression,
        "RQ4B-F03": build_rq4b_contribution,
        "RQ4B-F04": build_rq4b_human_alignment,
        "RQ4B-F05": build_rq4b_risk_coverage,
        "RQ4B-F06": build_rq4b_sufficiency_confusion,
    }
    for identifier, directory, basename, sources, title, recommendation, metric, interpretation, caption in specifications():
        expected = [FIGURE_ROOT / directory / f"{basename}.{extension}" for extension in FORMATS]
        if any(path.exists() for path in expected):
            raise FileExistsError(f"Refusing to overwrite existing figure {identifier}")
        builder = builders[identifier]
        render(
            records,
            identifier,
            directory,
            basename,
            sources,
            {
                "title": title,
                "recommendation": recommendation,
                "metric_definition": metric,
                "interpretation": interpretation,
                "caption": caption,
            },
            builder,
        )

    source_paths = sorted({
        path
        for record in records
        for path in record["source_artifacts"]
        if (ROOT / path).is_file()
    })
    manifest = {
        "schema_version": 1,
        "generator": "scripts/generate_publication_figures.py",
        "matplotlib_version": matplotlib.__version__,
        "export_formats": list(FORMATS),
        "png_dpi": PNG_DPI,
        "palette": PALETTE,
        "generator_sha256": sha256(Path(__file__)),
        "source_sha256": {path: sha256(ROOT / path) for path in source_paths},
        "figures": records,
        "missing_source_count": sum(record["status"] != "generated" for record in records),
    }
    (FIGURE_ROOT / "figure_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    (FIGURE_ROOT / "FIGURE_INDEX.md").write_text(build_index(records), encoding="utf-8")
    generated = sum(record["status"] == "generated" for record in records)
    print(f"Generated {generated}/{len(records)} figure families as 300-DPI PNG.")
    if manifest["missing_source_count"]:
        print("Some figures were not generated; see results/figures/FIGURE_INDEX.md.")


if __name__ == "__main__":
    main()
