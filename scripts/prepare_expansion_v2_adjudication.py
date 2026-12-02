"""Prepare the offline human referee form without changing raw A/B answers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from task_offloading.semantic import audit_submission, load_jsonl
from task_offloading.semantic.adjudication_form import render_pilot_adjudication_form
from task_offloading.semantic.experiment import load_json_object, sha256

ROOT = Path(__file__).resolve().parents[1]
ANN = ROOT / "data" / "semantic_benchmark" / "expanded_v2" / "annotation"
OUTPUT = ROOT / "artifacts/semantic_annotation/expanded_v2/pilot_review.html"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", choices=("pilot", "preflight"), default="pilot")
    session = parser.parse_args().session
    base = ANN if session == "pilot" else ANN / "preflight"
    plan = load_json_object(
        base
        / (
            "annotation_plan.v2.json"
            if session == "pilot"
            else "preflight_plan.v1.json"
        )
    )
    manifest = load_json_object(
        base
        / "submissions"
        / (
            "submission_manifest.pilot.v2.json"
            if session == "pilot"
            else "submission_manifest.preflight.v1.json"
        )
    )
    wrapper = load_json_object(ROOT / "schemas/human_annotation_record.v2.schema.json")
    semantic = load_json_object(ROOT / "schemas/semantic_requirements.schema.json")
    submissions = {}
    source_hashes = {}
    corpus = []
    for who in ("annotator_a", "annotator_b"):
        path = base / "submissions" / f"{who}.{session}.jsonl"
        digest = sha256(path)
        if digest != manifest["submissions"][who]["sha256"]:
            raise ValueError(f"original {who} submission checksum changed")
        packet_entry = plan["packets"][f"{who}/pilot" if session == "pilot" else who]
        packet = ROOT / packet_entry["packet"]
        if sha256(packet) != packet_entry["packet_sha256"]:
            raise ValueError(f"original {who} packet checksum changed")
        corpus = list(load_jsonl(packet))
        rows = list(load_jsonl(path))
        audit = audit_submission(
            rows,
            corpus,
            wrapper,
            semantic,
            annotator_id=who,
            expected_protocol_version="2.0.0",
        )
        if not audit.is_valid:
            raise ValueError(f"{who} submission invalid: {audit.issues}")
        submissions[who] = rows
        source_hashes[who] = digest
    document = render_pilot_adjudication_form(
        corpus,
        submissions["annotator_a"],
        submissions["annotator_b"],
        source_sha256=source_hashes,
        session=session,
    )
    output = OUTPUT.with_name(f"{session}_review.html")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(document, encoding="utf-8")
    for who, digest in source_hashes.items():
        if sha256(base / "submissions" / f"{who}.{session}.jsonl") != digest:
            raise OSError("raw submission changed while rendering")
    print(
        json.dumps(
            {"form": str(output), "session": session, "raw_answers_unchanged": True}
        )
    )


if __name__ == "__main__":
    main()
