from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest

from task_offloading.semantic import load_jsonl, write_jsonl
from task_offloading.semantic.offloading_preflight import (
    decision_requirements,
    decision_signature,
    load_beliefs,
)
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[2]
RESULTS = Path("data/semantic_benchmark/expanded_v2/annotation/preflight/model_results")


def test_frozen_models_share_data_and_reveal_effective_input_equivalence() -> None:
    shared = load_preflight_data(ROOT)
    beliefs, audit = load_beliefs(ROOT, shared)
    assert set(beliefs) == {
        "reference",
        "constant",
        "rule",
        "tfidf",
        "e5_frozen",
        "e5_finetuned",
        "qwen3_8b_qlora",
    }
    assert all(len(values) == 59 for values in beliefs.values())
    assert all(
        req.semantic_confidence == 1.0
        for values in beliefs.values()
        for req in values.values()
    )
    for key in beliefs["reference"]:
        assert decision_signature(beliefs["qwen3_8b_qlora"][key]) == decision_signature(
            beliefs["e5_finetuned"][key]
        )
    assert audit["sources"]["qwen3_8b_qlora"]["effective_requirement_errors"] == 1
    assert audit["sources"]["tfidf"]["effective_requirement_errors"] == 1


def test_equivalent_human_numeric_thresholds_do_not_create_float_boundary_errors() -> (
    None
):
    annotation = copy.deepcopy(load_preflight_data(ROOT).validation_labels[0])
    annotation["reliability"]["min_success_probability"] = 0.995
    changed = copy.deepcopy(annotation)
    changed["reliability"]["min_success_probability"] = 0.9950000000000001
    assert decision_requirements(annotation) == decision_requirements(changed)


def test_mapping_preserves_annotations_and_ignores_uncalibrated_confidence() -> None:
    annotation = load_preflight_data(ROOT).validation_labels[0]
    before = copy.deepcopy(annotation)
    first = decision_requirements(annotation)
    changed = copy.deepcopy(annotation)
    changed["overall_confidence"] = 0.01
    assert decision_signature(first) == decision_signature(
        decision_requirements(changed)
    )
    assert annotation == before


@pytest.mark.parametrize("problem", ["missing", "order", "duplicate"])
def test_prediction_coverage_is_strict(tmp_path: Path, problem: str) -> None:
    shared = load_preflight_data(ROOT)
    shutil.copytree(ROOT / RESULTS, tmp_path / RESULTS)
    path = tmp_path / RESULTS / "predictions/tfidf.jsonl"
    rows = list(load_jsonl(path))
    if problem == "missing":
        rows.pop()
    elif problem == "order":
        rows.reverse()
    else:
        rows[1] = rows[0]
    write_jsonl(path, rows)
    with pytest.raises(ValueError, match="coverage/order"):
        load_beliefs(tmp_path, shared)
