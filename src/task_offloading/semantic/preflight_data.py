"""One checksum-verified train/development contract for every supervised model."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.experiment import load_json_object, sha256


@dataclass(frozen=True)
class PreflightData:
    train_tasks: list[dict[str, Any]]
    train_labels: list[dict[str, Any]]
    validation_tasks: list[dict[str, Any]]
    validation_labels: list[dict[str, Any]]
    validation_groups: list[str]
    validation_views: list[str]
    metadata: dict[str, Any]


def _fingerprint(value: Any) -> str:
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_preflight_data(root: Path, manifest_path: Path | None = None) -> PreflightData:
    """Return identical training rows and separate human validation references."""

    root = root.resolve()
    manifest_path = manifest_path or root / (
        "data/semantic_benchmark/expanded_v2/annotation/preflight/"
        "model_input_manifest.v1.json"
    )
    manifest = load_json_object(manifest_path)

    def verified(name: str) -> Path:
        entry = manifest[name]
        path = (root / str(entry["path"])).resolve()
        if not path.is_relative_to(root) or sha256(path) != entry["sha256"]:
            raise ValueError(f"{name} path or checksum mismatch")
        return path

    tasks_path = verified("training_tasks")
    labels_path = verified("base_training_labels")
    reference_path = verified("human_reference")
    key_path = verified("original_task_lookup")
    task_rows = list(load_jsonl(tasks_path))
    tasks = {row["task_id"]: row for row in task_rows}
    if len(tasks) != len(task_rows):
        raise ValueError("duplicate source task ids")
    train = {
        key: task
        for key, task in tasks.items()
        if task["design_strata"]["split"] == "train"
    }
    if len(train) != manifest["training_tasks"]["rows"]:
        raise ValueError("training row count does not match the frozen contract")
    label_rows = [row for row in load_jsonl(labels_path) if row["split"] == "train"]
    labels = {row["task_id"]: row["annotation"] for row in label_rows}
    if len(labels) != len(label_rows) or set(labels) != set(train):
        raise ValueError("training labels are duplicate, missing, or cross-split")
    key = {row["alias"]: row for row in load_jsonl(key_path)}
    reference_rows = list(load_jsonl(reference_path))
    reference = {row["task_id"]: row for row in reference_rows}
    if len(reference) != len(reference_rows):
        raise ValueError("duplicate human reference aliases")
    validation_aliases = list(manifest["validation_aliases"])
    audit_aliases = list(manifest["training_audit_aliases"])
    excluded = set(manifest["excluded_aliases"])
    if (
        len(validation_aliases) != len(set(validation_aliases))
        or len(audit_aliases) != len(set(audit_aliases))
        or set(validation_aliases) & (set(audit_aliases) | excluded)
    ):
        raise ValueError("validation, audit, or quality-exclusion sets overlap")

    def visible(task: dict[str, Any]) -> dict[str, Any]:
        return {
            name: task[name]
            for name in ("task_id", "language", "task_text", "user_policy_text")
        }

    train_tasks = [visible(train[task_id]) for task_id in sorted(train)]
    train_labels = [copy.deepcopy(labels[task["task_id"]]) for task in train_tasks]
    train_groups = {row["grouping"]["subject_group_id"] for row in train.values()}
    validation_tasks = []
    validation_labels = []
    groups = []
    views = []
    for alias in validation_aliases:
        item = key[alias]
        task = tasks[item["task_id"]]
        ref = reference[alias]
        if (
            item["role"] != "validation_reference"
            or task["design_strata"]["split"] != "validation"
            or ref["annotation_role"] != "validation_reference"
            or ref["excluded_as_jointly_unnatural"]
            or item["subject_group_id"] in train_groups
            or task["task_id"] in train
        ):
            raise ValueError("validation data leaked into training or is ineligible")
        annotation = copy.deepcopy(ref["annotation"])
        annotation["task_id"] = task["task_id"]
        validation_tasks.append(visible(task))
        validation_labels.append(annotation)
        groups.append(item["subject_group_id"])
        views.append(item["wording_view"])
    for alias in audit_aliases:
        if key[alias]["role"] != "training_audit" or key[alias]["task_id"] not in train:
            raise ValueError("training audit contains a non-training task")
    if not validation_tasks:
        raise ValueError("human validation set is empty")
    metadata = {
        "training_rows": len(train_tasks),
        "validation_rows": len(validation_tasks),
        "validation_devices": len(set(groups)),
        "training_fingerprint": _fingerprint([train_tasks, train_labels]),
        "validation_fingerprint": _fingerprint([validation_tasks, validation_labels]),
        "training_label_status": "machine_construction_with_sampled_human_audit",
        "human_audited_training_rows": len(audit_aliases),
        "validation_label_status": "double_human_with_referee_resolution",
        "evaluation_labels_used_for_training": False,
        "test_data_used": False,
    }
    return PreflightData(
        train_tasks,
        train_labels,
        validation_tasks,
        validation_labels,
        groups,
        views,
        metadata,
    )
