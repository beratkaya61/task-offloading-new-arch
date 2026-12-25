"""Audit training diversity and existing development errors without final-test scoring.

These are descriptive counts, not a new model evaluation or a novelty claim.
Training labels are still machine constructions. Development labels are the
existing 59 human references. No new predictions or training are performed.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.experiment import sha256, write_json_atomic
from task_offloading.semantic.offloading_preflight import (
    decision_requirements,
    decision_signature,
    load_beliefs,
)
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/semantic_benchmark/expanded_v2"
OUTPUT = DATA / "annotation/preflight/offloading/contribution_readiness.20261204.json"
MODELS = ("tfidf", "e5_finetuned", "qwen3_8b_qlora")
FIELDS = (
    "allowed_tiers",
    "max_latency_s",
    "min_success_probability",
    "min_accuracy",
)


def main() -> None:
    shared = load_preflight_data(ROOT)
    train_ids = {task["task_id"] for task in shared.train_tasks}
    train_metadata = {
        row["task_id"]: row
        for row in load_jsonl(DATA / "candidates.tasks.jsonl")
        if row["task_id"] in train_ids
    }
    if set(train_metadata) != train_ids:
        raise ValueError("missing training metadata")
    domains: Counter[str] = Counter()
    signatures: set[tuple[Any, ...]] = set()
    permissions: Counter[str] = Counter()
    permission_groups: dict[str, set[str]] = defaultdict(set)
    patterns: Counter[str] = Counter()
    pattern_groups: dict[str, set[str]] = defaultdict(set)
    all_groups: set[str] = set()
    for task, annotation in zip(shared.train_tasks, shared.train_labels, strict=True):
        row = train_metadata[task["task_id"]]
        if row["design_strata"]["split"] != "train":
            raise ValueError("non-training row in training diversity analysis")
        group = str(row["grouping"]["subject_group_id"])
        all_groups.add(group)
        domains[str(row["design_strata"]["scenario_domain"])] += 1
        req = decision_requirements(annotation)
        signatures.add(decision_signature(req))
        permission = "+".join(sorted(tier.value for tier in req.allowed_tiers))
        permissions[permission] += 1
        permission_groups[permission].add(group)
        pattern = (
            "+".join(
                name
                for name, bound in (
                    ("deadline", req.max_latency_s),
                    ("reliability", req.min_success_probability),
                    ("accuracy", req.min_accuracy),
                )
                if bound is not None
            )
            or "no_numeric_bound"
        )
        patterns[pattern] += 1
        pattern_groups[pattern].add(group)
    if all_groups & set(shared.validation_groups):
        raise ValueError("training and development subject groups overlap")
    beliefs, bridge = load_beliefs(ROOT, shared)
    errors: dict[str, Any] = {}
    for name in MODELS:
        counts = dict.fromkeys(FIELDS, 0)
        error_ids: list[str] = []
        for task_id, req in beliefs[name].items():
            ref = beliefs["reference"][task_id]
            different = False
            for field in FIELDS:
                if getattr(req, field) != getattr(ref, field):
                    counts[field] += 1
                    different = True
            if different:
                error_ids.append(task_id)
        errors[name] = {"field_error_counts": counts, "error_task_ids": error_ids}
    common_error_ids = sorted(
        set.intersection(*(set(errors[name]["error_task_ids"]) for name in MODELS))
    )
    common_errors = []
    truth = dict(
        zip(
            (row["task_id"] for row in shared.validation_tasks),
            shared.validation_labels,
            strict=True,
        )
    )
    for task_id in common_error_ids:
        common_errors.append(
            {
                "task_id": task_id,
                "reference_latency_annotation": truth[task_id]["latency"],
                "reference_projected_deadline_s": beliefs["reference"][
                    task_id
                ].max_latency_s,
                "predicted_projected_deadline_s": {
                    name: beliefs[name][task_id].max_latency_s for name in MODELS
                },
            }
        )
    sources = {
        "data/semantic_benchmark/expanded_v2/candidates.tasks.jsonl",
        "data/semantic_benchmark/expanded_v2/candidates.construction_labels.jsonl",
        "data/semantic_benchmark/expanded_v2/annotation/preflight/model_input_manifest.v1.json",
        "data/semantic_benchmark/expanded_v2/annotation/preflight/adjudication/preflight_reference.v1.jsonl",
        "scripts/audit_contribution_readiness.py",
        "src/task_offloading/domain/models.py",
        "src/task_offloading/semantic/offloading_preflight.py",
        "src/task_offloading/semantic/preflight_data.py",
        "src/task_offloading/sim/trace_hybrid.py",
    }
    payload = {
        "date": "2026-12-04",
        "status": "descriptive_training_and_existing_development_audit_only",
        "data_contract": shared.metadata,
        "training": {
            "rows": len(train_ids),
            "subject_groups": len(all_groups),
            "domain_row_counts": dict(sorted(domains.items())),
            "distinct_effective_contracts": len(signatures),
            "effective_permissions": {
                key: {"rows": count, "subject_groups": len(permission_groups[key])}
                for key, count in sorted(permissions.items())
            },
            "numeric_bound_combinations": {
                key: {"rows": count, "subject_groups": len(pattern_groups[key])}
                for key, count in sorted(patterns.items())
            },
            "labels_are_machine_construction_with_sampled_human_audit": True,
            "distinct_contracts_are_not_independent_subject_groups": True,
        },
        "existing_development": {
            "rows": len(shared.validation_tasks),
            "subject_groups": len(set(shared.validation_groups)),
            "model_effective_errors": errors,
            "common_error_details": common_errors,
            "equivalent_effective_inputs": bridge["equivalent_effective_inputs"],
        },
        "source_sha256": {path: sha256(ROOT / path) for path in sorted(sources)},
        "prediction_sha256": {
            name: bridge["sources"][name]["predictions_sha256"] for name in MODELS
        },
        "final_test_scored": False,
        "new_training_or_predictions": False,
        "dynamic_resource_allocation_implemented": False,
        "novelty_or_superiority_demonstrated_by_this_audit": False,
    }
    write_json_atomic(OUTPUT, payload)
    print(
        f"Audited {len(train_ids)} training rows / {len(all_groups)} subject groups / "
        f"{len(signatures)} effective contracts and {len(shared.validation_tasks)} "
        "existing development rows. No final-test scoring or training."
    )


if __name__ == "__main__":
    main()
