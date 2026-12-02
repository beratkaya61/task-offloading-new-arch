"""Finalize the human pilot reference and prepare the small model-check batch."""

from __future__ import annotations

import copy
from collections import Counter
from pathlib import Path

from task_offloading.semantic import (
    audit_submission,
    build_blind_packet,
    load_jsonl,
    packet_issues,
    render_annotation_form,
    write_jsonl,
)
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.pilot_followup import (
    consolidate_pilot_reference,
    select_preflight_rows,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/semantic_benchmark/expanded_v2"
ANN = DATA / "annotation"
OUT = ANN / "preflight"
FORMS = ROOT / "artifacts/semantic_annotation/expanded_v2"
SEED = 20261202


def main() -> None:
    manifest_path = ANN / "submissions/submission_manifest.pilot.v2.json"
    manifest = load_json_object(manifest_path)
    plan = load_json_object(ANN / "annotation_plan.v2.json")
    referee = manifest["adjudication"]
    if referee["separate_human_adjudicator"] != "confirmed_by_user":
        raise ValueError("separate human referee has not been confirmed")
    wrapper = load_json_object(ROOT / "schemas/human_annotation_record.v2.schema.json")
    schema = load_json_object(ROOT / "schemas/semantic_requirements.schema.json")
    inputs = {}
    hashes = {}
    original_paths = []
    for who, entry in manifest["submissions"].items():
        path = ROOT / entry["path"]
        if sha256(path) != entry["sha256"]:
            raise ValueError("original pilot submission checksum changed")
        packet_entry = plan["packets"][f"{who}/pilot"]
        packet_path = ROOT / packet_entry["packet"]
        if sha256(packet_path) != packet_entry["packet_sha256"]:
            raise ValueError("original pilot packet checksum changed")
        rows = list(load_jsonl(path))
        audit = audit_submission(
            rows,
            list(load_jsonl(packet_path)),
            wrapper,
            schema,
            annotator_id=who,
            expected_protocol_version="2.0.0",
        )
        if not audit.is_valid:
            raise ValueError(f"pilot submission invalid: {audit.issues}")
        inputs[who] = rows
        hashes[who] = entry["sha256"]
        original_paths.append((path, entry["sha256"]))
    decision_path = ROOT / referee["decision_file"]["path"]
    if sha256(decision_path) != referee["decision_file"]["sha256"]:
        raise ValueError("referee decision checksum changed")
    references = consolidate_pilot_reference(
        inputs["annotator_a"],
        inputs["annotator_b"],
        list(load_jsonl(decision_path)),
        source_sha256=hashes,
    )
    # Reuse the existing schema/evidence audit in memory, not as a new A delivery.
    by_id = {row["task_id"]: row["annotation"] for row in references}
    checked_rows = copy.deepcopy(inputs["annotator_a"])
    for row in checked_rows:
        row["annotation"] = by_id[row["task_id"]]
    checked = audit_submission(
        checked_rows,
        list(load_jsonl(ROOT / plan["packets"]["annotator_a/pilot"]["packet"])),
        wrapper,
        schema,
        annotator_id="annotator_a",
        expected_protocol_version="2.0.0",
    )
    if not checked.is_valid:
        raise ValueError(f"merged pilot reference invalid: {checked.issues}")
    key_path = ANN / "blinding_key.coordinator_only.jsonl"
    if sha256(key_path) != plan["blinding_key_sha256"]:
        raise ValueError("original coordinator key checksum changed")
    tasks_path = DATA / "candidates.tasks.jsonl"
    tasks = {row["task_id"]: row for row in load_jsonl(tasks_path)}
    selected = select_preflight_rows(list(load_jsonl(key_path)), tasks, seed=SEED)
    corpus = [
        {
            "task_id": row["alias"],
            "language": tasks[row["task_id"]]["language"],
            "task_text": tasks[row["task_id"]]["task_text"],
            "user_policy_text": tasks[row["task_id"]].get("user_policy_text"),
        }
        for row in selected
    ]
    packets = {}
    for index, who in enumerate(("annotator_a", "annotator_b")):
        packet = build_blind_packet(
            corpus,
            annotator_id=who,
            seed=SEED + index,
            packet_version="2.0.0",
            protocol_version="2.0.0",
        )
        issues = packet_issues(
            packet,
            corpus,
            annotator_id=who,
            packet_version="2.0.0",
            protocol_version="2.0.0",
        )
        if issues:
            raise ValueError(f"preflight packet invalid: {issues}")
        packet_path = OUT / "packets" / f"{who}.preflight.jsonl"
        write_jsonl(packet_path, packet)
        form_path = FORMS / who / "preflight.html"
        form_path.parent.mkdir(parents=True, exist_ok=True)
        form_path.write_text(
            render_annotation_form(
                packet,
                annotator_id=who,
                packet_sha256=sha256(packet_path),
                submission_slug=f"{who}.expanded_v2.preflight",
                collect_naturalness=True,
            ),
            encoding="utf-8",
        )
        packets[who] = {
            "packet": packet_path.relative_to(ROOT).as_posix(),
            "packet_sha256": sha256(packet_path),
            "form": form_path.relative_to(ROOT).as_posix(),
            "expected_submission_filename": f"{who}.expanded_v2.preflight.jsonl",
        }
    reference_path = ANN / "adjudication/pilot_reference.v1.jsonl"
    write_jsonl(reference_path, references)
    guide_path = ROOT / "docs/ETIKETLEYICI_KILAVUZ_KARTI_V2.md"
    preflight_plan = {
        "plan_version": "1.0.0",
        "created_on": "2026-12-02",
        "seed": SEED,
        "purpose": "early_human_validation_and_training_label_audit",
        "tasks_per_annotator": len(selected),
        "role_counts": dict(Counter(row["role"] for row in selected)),
        "wording_counts": dict(Counter(row["wording_view"] for row in selected)),
        "validation_device_count": 32,
        "training_audit_device_count": 16,
        "selection_uses_model_predictions_or_label_values": False,
        "test_tasks_included": False,
        "subset_of_existing_main_annotation": True,
        "reuse_completed_labels_in_main_annotation": True,
        "pilot_reference": reference_path.relative_to(ROOT).as_posix(),
        "pilot_reference_sha256": sha256(reference_path),
        "pilot_referee_file": decision_path.relative_to(ROOT).as_posix(),
        "pilot_referee_sha256": sha256(decision_path),
        "source_tasks_sha256": sha256(tasks_path),
        "source_coordinator_key_sha256": sha256(key_path),
        "guide": guide_path.relative_to(ROOT).as_posix(),
        "guide_sha256": sha256(guide_path),
        "guide_revision": "2026-12-02-pilot-clarification",
        "protocol_version": "2.0.0",
        "packets": packets,
        "comparison_contract": {
            "all_supervised_methods_use_same_training_texts_and_labels": True,
            "training_audit_labels_are_not_evaluation_labels": True,
            "human_validation_labels_never_enter_training": True,
            "qwen_qlora_required_before_supervised_comparison_is_complete": True,
            "prompt_only_qwen_is_a_separate_track": True,
            "validation_is_exploratory_not_final_test_evidence": True,
            "construction_labels_remain_explicitly_machine_labels": True,
        },
        "pilot_limitations": {
            "raw_inter_annotator_agreement_unchanged": True,
            "adjudication_does_not_mean_kappa_quality_gate_passed": True,
            "referee_rationales_provided": False,
            "pilot_naturalness_not_adjudicated": True,
        },
    }
    write_json_atomic(OUT / "preflight_plan.v1.json", preflight_plan)
    referee["pilot_reference"] = {
        "path": reference_path.relative_to(ROOT).as_posix(),
        "sha256": sha256(reference_path),
        "record_count": len(references),
        "source_referee_sha256": sha256(decision_path),
        "status": "pilot_only_semantic_reference_not_final_benchmark",
    }
    referee["no_final_adjudicated_labels_created"] = False
    referee["status"] = "pilot_semantic_reference_created_main_benchmark_pending"
    manifest["analysis"]["review_status"] = "pilot_referee_choices_applied"
    write_json_atomic(manifest_path, manifest)
    for path, digest in original_paths:
        if sha256(path) != digest:
            raise OSError("raw pilot answer changed")
    print(f"pilot_reference={len(references)}; preflight_per_annotator={len(selected)}")
    print(f"roles={preflight_plan['role_counts']}; test_tasks=0")
    print(f"forms={FORMS}")


if __name__ == "__main__":
    main()
