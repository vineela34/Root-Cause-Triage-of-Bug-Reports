"""Evidence-guided diagnosis using fitted linear models and report-local spans."""

from collections import Counter
from dataclasses import dataclass
import hashlib
import re
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from src.repair_triage import triage


FIELDS = ("title", "description_clean")
MARGIN_THRESHOLD = 0.2
RANDOM_SEED = 42


@dataclass(frozen=True)
class Span:
    field: str
    start: int
    end: int


def report_text(report):
    return report["title"] + "\n" + report["description_clean"]


def units(report):
    result = []
    for field in FIELDS:
        text = report[field]
        for match in re.finditer(r"[^\n.!?]+(?:[.!?]+|(?=\n)|$)", text):
            start, end = match.span()
            while start < end and text[start].isspace():
                start += 1
            while end > start and text[end - 1].isspace():
                end -= 1
            if start < end:
                result.append(Span(field, start, end))
    return result


def make_classifier():
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LinearSVC(random_state=42)),
    ])


def make_sufficiency_classifier():
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
    ])


def quote(report, span):
    if span.field not in FIELDS or not 0 <= span.start < span.end <= len(report[span.field]):
        raise ValueError("Invalid source span")
    return report[span.field][span.start:span.end]


def classification(model, report):
    scores = model.decision_function([report_text(report)])[0]
    classes = model.named_steps["clf"].classes_
    order = np.argsort(-scores, kind="stable")
    return {
        "label": str(classes[order[0]]),
        "competitor": str(classes[order[1]]),
        "margin": float(scores[order[0]] - scores[order[1]]),
        "scores": {str(label): float(score) for label, score in zip(classes, scores)},
    }


def rank_evidence(model, report, prediction):
    vectorizer = model.named_steps["tfidf"]
    classifier = model.named_steps["clf"]
    labels = list(classifier.classes_)
    weights = classifier.coef_[labels.index(prediction["label"])] - (
        classifier.coef_[labels.index(prediction["competitor"])]
    )
    text = report_text(report)
    analyzer = vectorizer.build_analyzer()
    totals = Counter(analyzer(text))
    row = vectorizer.transform([text])
    contributions = dict(zip(row.indices, row.data * weights[row.indices]))
    vocabulary = vectorizer.vocabulary_
    candidates = []
    for span in units(report):
        counts = Counter(analyzer(quote(report, span)))
        score = sum(
            contributions.get(vocabulary[term], 0.0) * count / totals[term]
            for term, count in counts.items()
            if term in vocabulary and totals[term]
        )
        candidates.append((span, float(score)))
    return sorted(candidates, key=lambda x: -x[1])


def altered(report, span, retain=False):
    selected = quote(report, span)
    if retain:
        return {field: selected if field == span.field else "" for field in FIELDS}
    result = dict(report)
    result[span.field] = report[span.field][:span.start] + report[span.field][span.end:]
    return result


def fixed_margin(model, report, prediction):
    scores = classification(model, report)["scores"]
    return scores[prediction["label"]] - scores[prediction["competitor"]]


def matched_random(report, selected, report_id):
    length = selected.end - selected.start
    tolerance = max(20, int(length * 0.25))
    eligible = [
        span for span in units(report)
        if span != selected and span.field == selected.field
        and abs((span.end - span.start) - length) <= tolerance
    ]
    if not eligible:
        return None
    digest = hashlib.sha256(f"{RANDOM_SEED}:{report_id}".encode()).digest()
    return eligible[int.from_bytes(digest[:8], "big") % len(eligible)]


def diagnose(classifier, sufficiency, report, report_id):
    """Run actual inference and return a source-linked, model-relative trace."""
    started = time.perf_counter()
    prediction = classification(classifier, report)
    sufficient = int(sufficiency.predict([report_text(report)])[0])
    ranked = rank_evidence(classifier, report, prediction)
    trace = [{"action": "classify", **prediction, "predicted_sufficient": sufficient}]
    if not ranked:
        result = triage(prediction["label"], False)
        trace.append({"action": "clarify", "reason": "no_evidence_units"})
        return {"prediction": prediction, "sufficient": sufficient, "decision": result,
                "selected": None, "control": None, "trace": trace,
                "latency_seconds": time.perf_counter() - started}
    selected, contribution = ranked[0]
    removed = classification(classifier, altered(report, selected))
    retained = classification(classifier, altered(report, selected, retain=True))
    drop = prediction["margin"] - fixed_margin(classifier, altered(report, selected), prediction)
    control = matched_random(report, selected, report_id)
    control_drop = None
    if control:
        control_drop = prediction["margin"] - fixed_margin(classifier, altered(report, control), prediction)
    verified = bool(quote(report, selected)) and drop > 0
    accept = prediction["margin"] >= MARGIN_THRESHOLD and sufficient == 1 and verified
    decision = triage(prediction["label"], accept)
    trace.extend([
        {"action": "find_evidence", "field": selected.field, "start": selected.start,
         "end": selected.end, "attribution": contribution},
        {"action": "check_evidence", "source_verified": True, "margin_drop": drop,
         "positive_contribution": verified},
        {"action": "diagnose" if accept else "clarify",
         "reason": "policy_pass" if accept else "policy_threshold_or_verification"},
    ])
    return {
        "prediction": prediction, "sufficient": sufficient, "decision": decision,
        "selected": selected, "control": control, "attribution": contribution,
        "margin_drop": drop, "control_drop": control_drop,
        "removed_prediction": removed["label"], "retained_prediction": retained["label"],
        "trace": trace, "latency_seconds": time.perf_counter() - started,
    }
