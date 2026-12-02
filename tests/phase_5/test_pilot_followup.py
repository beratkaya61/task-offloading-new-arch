from __future__ import annotations

import copy
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.agreement import disagreement_rows
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS
from task_offloading.semantic.pilot_followup import (
    consolidate_pilot_reference,
    select_preflight_rows,
)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/semantic_benchmark/expanded_v2"


def _reference_inputs() -> tuple[list[dict[str, Any]], ...]:
    source = next(
        iter(
            load_jsonl(
                ROOT / "data/semantic_benchmark/main/annotations/"
                "annotator_a.single_human_reference.v1.3.jsonl"
            )
        )
    )
    source["naturalness"] = "acceptable"
    a = [copy.deepcopy(source)]
    b = [copy.deepcopy(source)]
    b[0]["annotation"]["privacy"] = {
        "status": "explicit",
        "data_class": "sensitive",
        "evidence": ["test evidence"],
        "confidence": 0.7,
    }
    difference = disagreement_rows(a, b)[0]
    decisions = [
        {
            "task_id": difference["task_id"],
            "field": "privacy",
            "task_content_sha256": source["task_content_sha256"],
            "decision": "annotator_b",
            "selected_annotation": difference["right"],
            "source_sha256": {"annotator_a": "a" * 64, "annotator_b": "b" * 64},
        }
    ]
    return a, b, decisions


def test_reference_preserves_raw_answers_and_recomputes_abstention() -> None:
    a, b, decisions = _reference_inputs()
    before = copy.deepcopy((a, b, decisions))
    reference = consolidate_pilot_reference(
        a,
        b,
        decisions,
        source_sha256=decisions[0]["source_sha256"],
    )[0]
    assert (a, b, decisions) == before
    assert reference["annotation"]["privacy"] == b[0]["annotation"]["privacy"]
    assert "privacy" not in reference["annotation"]["abstained_fields"]
    assert reference["field_sources"]["privacy"] == "annotator_b"
    for field in set(ANNOTATION_FIELDS) - {"privacy"}:
        assert reference["annotation"][field] == a[0]["annotation"][field]
    assert reference["naturalness_adjudicated"] is False


@pytest.mark.parametrize("problem", ["missing", "unresolved", "tampered", "source"])
def test_reference_rejects_incomplete_or_changed_decisions(problem: str) -> None:
    a, b, decisions = _reference_inputs()
    sources = dict(decisions[0]["source_sha256"])
    if problem == "missing":
        decisions = []
    elif problem == "unresolved":
        decisions[0]["decision"] = "unresolved"
        decisions[0]["selected_annotation"] = None
    elif problem == "tampered":
        decisions[0]["selected_annotation"]["data_class"] = "restricted"
    else:
        decisions[0]["source_sha256"]["annotator_a"] = "f" * 64
    with pytest.raises(ValueError):
        consolidate_pilot_reference(a, b, decisions, source_sha256=sources)


def test_small_batch_keeps_heldout_devices_and_has_no_test_or_pilot_overlap() -> None:
    tasks = {row["task_id"]: row for row in load_jsonl(DATA / "candidates.tasks.jsonl")}
    key = list(load_jsonl(DATA / "annotation/blinding_key.coordinator_only.jsonl"))
    selected = select_preflight_rows(key, tasks)
    assert selected == select_preflight_rows(list(reversed(key)), tasks)
    assert Counter(row["role"] for row in selected) == {
        "validation_reference": 64,
        "training_audit": 32,
    }
    assert Counter(row["wording_view"] for row in selected) == {
        "canonical": 48,
        "natural": 48,
    }
    assert len({row["alias"] for row in selected}) == 96
    validation_groups = {
        row["subject_group_id"] for row in key if row["role"] == "validation_reference"
    }
    assert {
        row["subject_group_id"]
        for row in selected
        if row["role"] == "validation_reference"
    } == validation_groups
    audit_groups = {
        row["subject_group_id"] for row in selected if row["role"] == "training_audit"
    }
    pilot_groups = {row["subject_group_id"] for row in key if row["role"] == "pilot"}
    assert not audit_groups & (pilot_groups | validation_groups)
    assert len(audit_groups) == 16
    assert {row["split"] for row in selected} == {"train", "validation"}
    assert {row["alias"] for row in selected} <= {row["alias"] for row in key}
