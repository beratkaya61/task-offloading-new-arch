"""Human pilot reference construction and deterministic small-batch selection."""

from __future__ import annotations

import copy
import random
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from task_offloading.semantic.agreement import disagreement_rows
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS


def consolidate_pilot_reference(
    annotator_a: Sequence[Mapping[str, Any]],
    annotator_b: Sequence[Mapping[str, Any]],
    decisions: Sequence[Mapping[str, Any]],
    *,
    source_sha256: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Use agreed fields and source-bound human choices without changing inputs."""

    a = {str(row["task_id"]): row for row in annotator_a}
    b = {str(row["task_id"]): row for row in annotator_b}
    if len(a) != len(annotator_a) or len(b) != len(annotator_b):
        raise ValueError("duplicate original task ids")
    differences = {
        (row["task_id"], row["field"]): row
        for row in disagreement_rows(annotator_a, annotator_b)
    }
    chosen: dict[tuple[str, str], Mapping[str, Any]] = {}
    for decision in decisions:
        key = (str(decision["task_id"]), str(decision["field"]))
        if key not in differences or key in chosen:
            raise ValueError("unknown or duplicate referee decision")
        if decision.get("source_sha256") != dict(source_sha256):
            raise ValueError("referee decision has different original source hashes")
        who = decision.get("decision")
        if who not in {"annotator_a", "annotator_b"}:
            raise ValueError("unresolved referee decision cannot become a reference")
        side = "left" if who == "annotator_a" else "right"
        expected = differences[key][side]
        if decision.get("selected_annotation") != expected:
            raise ValueError("selected answer differs from the original human answer")
        if decision.get("task_content_sha256") != a[key[0]]["task_content_sha256"]:
            raise ValueError("referee decision refers to different task text")
        chosen[key] = decision
    if set(chosen) != set(differences):
        raise ValueError("not every pilot disagreement has a referee decision")
    result: list[dict[str, Any]] = []
    for task_id, original in sorted(a.items()):
        annotation = copy.deepcopy(original["annotation"])
        field_sources = dict.fromkeys(ANNOTATION_FIELDS, "agreement_A_B")
        for field in ANNOTATION_FIELDS:
            selected_decision = chosen.get((task_id, field))
            if selected_decision is not None:
                annotation[field] = copy.deepcopy(
                    selected_decision["selected_annotation"]
                )
                field_sources[field] = str(selected_decision["decision"])
        annotation["abstained_fields"] = [
            field
            for field in ANNOTATION_FIELDS
            if annotation[field]["status"] in {"not_stated", "ambiguous"}
        ]
        annotation["overall_confidence"] = sum(
            float(annotation[field]["confidence"]) for field in ANNOTATION_FIELDS
        ) / len(ANNOTATION_FIELDS)
        result.append(
            {
                "reference_version": "1.0.0",
                "task_id": task_id,
                "task_content_sha256": original["task_content_sha256"],
                "label_status": "double_human_pilot_reference_with_referee_resolution",
                "annotation": annotation,
                "field_sources": field_sources,
                "agreed_field_payload_source": "annotator_a",
                "confidence_provenance": "mean_of_selected_original_field_confidences",
                "naturalness_votes": {
                    "annotator_a": original["naturalness"],
                    "annotator_b": b[task_id]["naturalness"],
                },
                "naturalness_adjudicated": False,
                "source_sha256": dict(source_sha256),
            }
        )
    return result


def select_preflight_rows(
    key: Sequence[Mapping[str, Any]],
    tasks: Mapping[str, Mapping[str, Any]],
    *,
    seed: int = 20261202,
) -> list[dict[str, Any]]:
    """Choose existing planned canonical/natural pairs without reading labels.

    Keep one pair from each of the 32 validation devices and two training-audit
    devices per domain. Exclude pilot devices from the audit. No test rows enter.
    """

    pilot_groups = {
        str(row["subject_group_id"]) for row in key if row["role"] == "pilot"
    }
    pairs: dict[tuple[str, str, str, str, str], dict[str, dict[str, Any]]] = (
        defaultdict(dict)
    )
    required: dict[str, set[str]] = defaultdict(set)
    for row in key:
        role = str(row["role"])
        if role not in {"validation_reference", "training_audit"}:
            continue
        task = tasks[str(row["task_id"])]
        group = str(row["subject_group_id"])
        domain = str(task["design_strata"]["scenario_domain"])
        split = str(task["design_strata"]["split"])
        if split != ("validation" if role == "validation_reference" else "train"):
            raise ValueError("preflight role and source split disagree")
        if role == "training_audit" and group in pilot_groups:
            continue
        if role == "validation_reference":
            required[domain].add(group)
        pair_key = (
            role,
            domain,
            group,
            str(row["scenario_family_id"]),
            str(task["grouping"]["semantic_profile_id"]),
        )
        view = str(row["wording_view"])
        if view in {"canonical", "natural"}:
            pairs[pair_key][view] = dict(row)
    available: dict[tuple[str, str, str], list[list[dict[str, Any]]]] = defaultdict(
        list
    )
    for pair_key, views in sorted(pairs.items()):
        if set(views) == {"canonical", "natural"}:
            available[pair_key[:3]].append([views["canonical"], views["natural"]])
    domains = sorted(required)
    if len(domains) != 8 or any(len(groups) != 4 for groups in required.values()):
        raise ValueError("expected eight domains with four validation devices each")
    rng = random.Random(seed)
    selected: list[dict[str, Any]] = []
    for domain in domains:
        for group in sorted(required[domain]):
            options = available.get(("validation_reference", domain, group))
            if not options:
                raise ValueError("a validation device lacks an eligible natural pair")
            selected.extend(rng.choice(options))
        audit_groups = sorted(
            group
            for role, candidate_domain, group in available
            if role == "training_audit" and candidate_domain == domain
        )
        if len(audit_groups) < 2:
            raise ValueError("domain lacks two eligible training-audit devices")
        for group in sorted(rng.sample(audit_groups, 2)):
            selected.extend(rng.choice(available[("training_audit", domain, group)]))
    if len(selected) != 96 or len({row["alias"] for row in selected}) != 96:
        raise ValueError("preflight selection is incomplete or contains duplicates")
    return selected
