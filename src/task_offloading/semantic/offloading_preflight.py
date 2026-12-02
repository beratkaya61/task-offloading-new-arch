"""Frozen human-reference predictions bridged to one shared decision contract."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from enum import Enum
from pathlib import Path
from typing import Any

from task_offloading.domain import TaskRequirements
from task_offloading.semantic import load_jsonl
from task_offloading.semantic.experiment import load_json_object, sha256
from task_offloading.semantic.preflight_data import PreflightData
from task_offloading.sim import Scenario
from task_offloading.sim.trace_hybrid import annotation_to_requirements

METHODS = ("constant", "rule", "tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora")


def decision_requirements(annotation: Mapping[str, Any]) -> TaskRequirements:
    """Raw-label track: no fallback; uncalibrated confidence is held constant."""
    raw = annotation_to_requirements(annotation, conservative=False)
    return dataclasses.replace(
        raw,
        semantic_confidence=1.0,
        max_latency_s=(
            round(raw.max_latency_s, 12) if raw.max_latency_s is not None else None
        ),
        min_success_probability=(
            round(raw.min_success_probability, 12)
            if raw.min_success_probability is not None
            else None
        ),
        min_accuracy=(
            round(raw.min_accuracy, 12) if raw.min_accuracy is not None else None
        ),
    )


def decision_signature(requirements: TaskRequirements) -> tuple[Any, ...]:
    """Only values actually consumed by the current atomic-offloading policy."""
    return (
        tuple(sorted(tier.value for tier in requirements.allowed_tiers)),
        requirements.max_latency_s,
        requirements.min_success_probability,
        requirements.min_accuracy,
        requirements.semantic_confidence,
    )


def fingerprint(value: Any) -> str:
    def normalized(item: Any) -> Any:
        if dataclasses.is_dataclass(item) and not isinstance(item, type):
            return normalized(dataclasses.asdict(item))
        if isinstance(item, Enum):
            return item.value
        if isinstance(item, Mapping):
            return {str(k): normalized(v) for k, v in item.items()}
        if isinstance(item, set | frozenset):
            return sorted(normalized(v) for v in item)
        if isinstance(item, tuple | list):
            return [normalized(v) for v in item]
        return item

    text = json.dumps(normalized(value), sort_keys=True, allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def physical_fingerprint(scenario: Scenario) -> str:
    """Belief-independent identity of all tasks, true constraints and events."""
    return fingerprint(
        dataclasses.replace(
            scenario,
            tasks=tuple(
                dataclasses.replace(task, believed_requirements=None)
                for task in scenario.tasks
            ),
        )
    )


def with_beliefs(
    scenario: Scenario,
    task_ids: Sequence[str],
    beliefs: Mapping[str, TaskRequirements],
) -> Scenario:
    return dataclasses.replace(
        scenario,
        tasks=tuple(
            dataclasses.replace(task, believed_requirements=beliefs[task_id])
            for task, task_id in zip(scenario.tasks, task_ids, strict=True)
        ),
    )


def load_beliefs(
    root: Path, shared: PreflightData
) -> tuple[dict[str, dict[str, TaskRequirements]], dict[str, Any]]:
    folder = root / (
        "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results"
    )
    ids = [task["task_id"] for task in shared.validation_tasks]
    truth = {
        task_id: decision_requirements(annotation)
        for task_id, annotation in zip(ids, shared.validation_labels, strict=True)
    }
    beliefs = {"reference": truth}
    provenance: dict[str, Any] = {}
    for name in METHODS:
        result_path = folder / f"{name}.json"
        prediction_path = folder / "predictions" / f"{name}.jsonl"
        result = load_json_object(result_path)
        if result["data_contract"] != shared.metadata:
            raise ValueError(f"{name} does not match the common data contract")
        rows = list(load_jsonl(prediction_path))
        if [row["task_id"] for row in rows] != ids:
            raise ValueError(f"{name} prediction coverage/order differs")
        if name == "qwen3_8b_qlora" and (
            not result["training"]["training_complete"]
            or result["training"]["training_rows"] != len(shared.train_tasks)
        ):
            raise ValueError("full task-specific Qwen training is required")
        mapped = {
            task_id: decision_requirements(row["annotation"])
            for task_id, row in zip(ids, rows, strict=True)
        }
        beliefs[name] = mapped
        signatures = [decision_signature(mapped[i]) for i in ids]
        provenance[name] = {
            "result_sha256": sha256(result_path),
            "predictions_sha256": sha256(prediction_path),
            "effective_decision_input_fingerprint": fingerprint(signatures),
            "effective_requirement_errors": sum(
                decision_signature(mapped[i]) != decision_signature(truth[i])
                for i in ids
            ),
            "latency_ms_by_task": {row["task_id"]: row["inference_ms"] for row in rows},
        }
    groups: dict[str, list[str]] = {}
    for name, source in provenance.items():
        groups.setdefault(source["effective_decision_input_fingerprint"], []).append(
            name
        )
    return beliefs, {
        "sources": provenance,
        "equivalent_effective_inputs": list(groups.values()),
        "confidence_policy": "constant_1_for_all_sources_no_calibrated_claim",
        "fallback": False,
        "numeric_normalization_decimal_places": 12,
        "used_fields": ["execution_policy", "latency", "reliability", "accuracy"],
        "inactive_fields": {
            "domain": "not consumed by the current numerical policy",
            "energy_priority": "global energy reward, no per-task priority mapping",
            "divisibility": "atomic offloading; no task splitting",
            "privacy": "class alone does not forbid a tier; raw track has no fallback",
        },
        "validation_domain_counts": dict(
            Counter(row["domain"].get("value") for row in shared.validation_labels)
        ),
    }
