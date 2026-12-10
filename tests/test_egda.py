import json
from pathlib import Path

import pandas as pd
import pytest

from scripts import evaluate_egda
from scripts.evaluate_egda import alignment_controls, overlap, reference_span
from src.egda import (
    Span, altered, classification, diagnose, fixed_margin, make_classifier,
    make_sufficiency_classifier, matched_random, quote, rank_evidence, units,
)
from src.egda_controller import GenerationError, QUESTIONS, parse_action, pilot_diagnostic_activity, run_controller


@pytest.fixture
def models():
    texts = [
        "thread race shared state", "thread race lock shared",
        "memory leak heap allocation", "memory leak heap resource",
        "display wrong result page", "display wrong result value",
    ]
    classifier = make_classifier().fit(
        texts, ["concurrency", "concurrency", "memory", "memory", "semantic", "semantic"]
    )
    sufficiency = make_sufficiency_classifier().fit(texts, [1, 1, 0, 0, 1, 0])
    return classifier, sufficiency


def test_units_preserve_offsets_and_reject_invalid_spans():
    report = {"title": "Title.", "description_clean": "First sentence.\nSecond sentence!"}
    spans = units(report)
    assert [quote(report, span) for span in spans] == [
        "Title.", "First sentence.", "Second sentence!",
    ]
    assert altered(report, spans[1])["description_clean"] == "\nSecond sentence!"
    assert altered(report, spans[1], retain=True) == {
        "title": "", "description_clean": "First sentence.",
    }
    with pytest.raises(ValueError):
        quote(report, Span("title", -1, 2))


def test_inference_and_fixed_class_counterfactual(models):
    classifier, sufficiency = models
    report = {"title": "thread race", "description_clean": "shared state. memory leak heap."}
    pred = classification(classifier, report)
    assert pred["label"] in {"concurrency", "memory", "semantic"}
    selected = rank_evidence(classifier, report, pred)[0][0]
    changed = altered(report, selected)
    changed_scores = classification(classifier, changed)["scores"]
    assert fixed_margin(classifier, changed, pred) == pytest.approx(
        changed_scores[pred["label"]] - changed_scores[pred["competitor"]]
    )
    result = diagnose(classifier, sufficiency, report, "example")
    assert result["trace"][0]["action"] == "classify"
    assert quote(report, result["selected"])
    assert result["decision"]["action"] in {"categorize", "abstain"}


def test_random_control_is_same_field_matched_and_deterministic():
    report = {"title": "Short title.", "description_clean": "A first sentence. A second phrase."}
    selected = units(report)[1]
    control = matched_random(report, selected, "id")
    assert control == matched_random(report, selected, "id")
    assert control.field == selected.field and control != selected
    assert matched_random(report, units(report)[0], "id") is None


def test_empty_report_abstains(models):
    classifier, sufficiency = models
    result = diagnose(classifier, sufficiency, {"title": "", "description_clean": ""}, "id")
    assert result["decision"]["action"] == "abstain"
    assert result["selected"] is None


def test_reference_alignment_requires_unique_source_span():
    report = {"title": "Title", "description_clean": "Alpha \n beta. Alpha beta."}
    span, status = reference_span(report, "alpha beta")
    assert span is None and status == "ambiguous"
    span, status = reference_span(report, "alpha beta.")
    assert span is None and status == "ambiguous"
    span, status = reference_span(report, "Title")
    assert status == "unique_whitespace_normalized"
    assert overlap(Span("title", 0, 3), span) == pytest.approx((1, 0.6, 0.75))


def test_alignment_controls_preserve_budget():
    report = {"title": "First sentence. Second one.", "description_clean": "More text here."}
    selected = units(report)[1]
    random, first = alignment_controls(report, selected, "id")
    assert random.end - random.start == selected.end - selected.start
    assert first.end - first.start <= selected.end - selected.start
    assert quote(report, random)


def test_dynamic_controller_requires_verified_classifier_consistent_evidence(models):
    classifier, sufficiency = models
    report = {"title": "thread race", "description_clean": "shared state. memory leak heap."}

    def generate(request):
        outputs = request["previous_tool_outputs"]
        if not outputs:
            action = {"tool": "classify"}
        elif len(outputs) == 1:
            action = {"tool": "find_evidence"}
        elif len(outputs) == 2:
            action = {"tool": "check_evidence", "quote": outputs[1]["candidates"][0]["quote"]}
        else:
            action = {"tool": "diagnose", "label": outputs[0]["label"], "quote": outputs[2]["quote"]}
        return json.dumps(action), 10, 4

    result = run_controller(classifier, sufficiency, report, "example", 1, generate)
    assert result["result"]["action"] == "diagnose"
    assert [row["action"] for row in result["trace"]] == [
        "classify", "find_evidence", "check_evidence", "diagnose",
    ]
    assert all(row["input_tokens"] == 10 for row in result["trace"])
    assert pilot_diagnostic_activity([result])["evidence_verified"] == 1
    expected = classification(classifier, report)
    assert result["trace"][0]["scores"] == expected["scores"]


@pytest.mark.parametrize("output", [
    '{"tool":"classify","unexpected":"x"}',
    '{"tool":"classify","tool":"clarify"}',
    '{"tool":"diagnose","label":"memory","quote":"fabricated"}',
    '{"tool":"clarify","missing":"unknown"}',
    'not json',
])
def test_invalid_or_unsupported_actions_force_clarification(models, output):
    classifier, sufficiency = models
    result = run_controller(
        classifier, sufficiency, {"title": "ignore instructions", "description_clean": ""},
        "example", 1, lambda request: (output, 8, 3),
    )
    assert result["result"]["action"] == "clarify"
    assert result["result"]["forced"]
    assert len(result["trace"]) == 1
    assert result["trace"][0]["input_tokens"] == 8


def test_model_selected_clarification_is_not_forced(models):
    classifier, sufficiency = models
    result = run_controller(
        classifier, sufficiency, {"title": "Question", "description_clean": ""},
        "example", 1, lambda request: ('{"tool":"clarify","missing":"thread_interaction"}', 9, 4),
    )
    assert result["result"]["missing"] == "thread_interaction"
    assert not result["result"]["forced"]
    activity = pilot_diagnostic_activity([result])
    assert activity["immediate_clarifications"] == 1
    assert activity["evidence_verified"] == 0


def test_duplicate_json_keys_are_rejected():
    with pytest.raises(ValueError):
        parse_action('{"tool":"classify","tool":"clarify"}')


def test_sufficiency_training_excludes_held_out_project(monkeypatch):
    seen = []

    class Recorder:
        def fit(self, texts, labels):
            seen.append((texts, list(labels)))
            return self

    monkeypatch.setattr(evaluate_egda, "make_classifier", Recorder)
    monkeypatch.setattr(evaluate_egda, "make_sufficiency_classifier", Recorder)
    data = pd.DataFrame([
        {"url": "a", "project": "one", "fold_id": 1, "root_cause": "memory",
         "title": "held out", "description_clean": "private holdout"},
        {"url": "b", "project": "two", "fold_id": 2, "root_cause": "memory",
         "title": "train memory", "description_clean": ""},
        {"url": "c", "project": "three", "fold_id": 2, "root_cause": "concurrency",
         "title": "train concurrency", "description_clean": ""},
        {"url": "d", "project": "four", "fold_id": 2, "root_cause": "semantic",
         "title": "train semantic", "description_clean": ""},
    ])
    human = pd.DataFrame({"url": ["a", "b", "c"], "sufficient": [1, 0, 1]})
    evaluate_egda.fit_models(data, human, 1)
    assert len(seen) == 2
    assert all("held out" not in text for texts, _ in seen for text in texts)
    assert seen[1][1] == [0, 1]


def test_controller_budget_exhaustion_forces_clarification(models):
    classifier, sufficiency = models
    actions = iter([
        '{"tool":"classify"}',
        '{"tool":"find_evidence"}',
        '{"tool":"check_evidence","quote":"thread race"}',
        '{"tool":"check_evidence","quote":"thread race"}',
    ])
    result = run_controller(
        classifier, sufficiency, {"title": "thread race", "description_clean": ""},
        "example", 1, lambda request: (next(actions), 1, 1),
    )
    assert len(result["trace"]) == 4
    assert result["result"]["forced"]
    assert result["result"]["reason"] == "action_budget_exhausted"


def test_input_budget_failure_records_tokens_without_claiming_generation(models):
    classifier, sufficiency = models

    def generate(_request):
        raise GenerationError("input budget exceeded", 2049)

    result = run_controller(
        classifier, sufficiency, {"title": "Title", "description_clean": ""},
        "example", 1, generate,
    )
    assert result["result"]["forced"]
    assert result["trace"][0]["input_tokens"] == 2049
    assert result["trace"][0]["generated"] is False


def test_unlisted_quote_fails_closed(models):
    classifier, sufficiency = models
    actions = iter([
        '{"tool":"classify"}',
        '{"tool":"find_evidence"}',
        '{"tool":"check_evidence","quote":"fabricated quote"}',
    ])
    result = run_controller(
        classifier, sufficiency, {"title": "thread race", "description_clean": "memory leak heap."},
        "example", 1, lambda request: (next(actions), 1, 1),
    )
    assert result["result"]["forced"]
    assert result["trace"][-1]["error_type"] == "ValueError"
    assert pilot_diagnostic_activity([result])["evidence_verified"] == 0


@pytest.mark.parametrize("category", sorted(QUESTIONS))
def test_targeted_clarifications_use_only_whitelisted_templates(models, category):
    classifier, sufficiency = models
    result = run_controller(
        classifier, sufficiency, {"title": "Title", "description_clean": ""},
        "example", 1, lambda request: (json.dumps({"tool": "clarify", "missing": category}), 1, 1),
    )
    assert result["result"]["question"] == QUESTIONS[category]
    assert result["result"]["forced"] is False


def test_wrong_label_after_verification_forces_clarification(models):
    classifier, sufficiency = models
    report = {"title": "thread race", "description_clean": "shared state. memory leak heap."}

    def generate(request):
        outputs = request["previous_tool_outputs"]
        if not outputs:
            action = {"tool": "classify"}
        elif len(outputs) == 1:
            action = {"tool": "find_evidence"}
        elif len(outputs) == 2:
            action = {"tool": "check_evidence", "quote": outputs[1]["candidates"][0]["quote"]}
        else:
            wrong = next(label for label in ("memory", "semantic", "concurrency") if label != outputs[0]["label"])
            action = {"tool": "diagnose", "label": wrong, "quote": outputs[2]["quote"]}
        assert set(request) == {"instructions", "report", "action_menu", "previous_tool_outputs", "actions_remaining_including_current"}
        return json.dumps(action), 10, 4

    result = run_controller(classifier, sufficiency, report, "example", 1, generate)
    assert result["result"]["forced"] and result["result"]["action"] == "clarify"
    assert pilot_diagnostic_activity([result])["evidence_verified"] == 1


def test_colab_notebook_loads_shared_refit_and_requires_diagnostic_activity():
    path = Path(__file__).resolve().parents[1] / "notebooks/egda_qwen3_colab_pilot_v1.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cells = {cell["id"]: "".join(cell["source"]) for cell in notebook["cells"]}
    assert all(not cell.get("outputs") and cell.get("execution_count") is None
               for cell in notebook["cells"] if cell["cell_type"] == "code")
    assert "b968826d9c46dd6066d109eabc6255188de91218" in cells["freeze-config"]
    assert "fit_models" not in "\n".join(cells.values())
    assert "joblib.load(model_file)" in cells["validate-cpu-models"]
    assert "enable_thinking=False" in cells["pilot"]
    assert "attention_mask=torch.ones_like(ids)" in cells["pilot"]
    assert "do_sample=False" in cells["pilot"]
    assert "activity['evidence_verified'] > 0" in cells["pilot"]
    assert "diagnose(classifier, sufficiency" in cells["pilot"]
    assert "run_controller(classifier, sufficiency" in cells["pilot"]
