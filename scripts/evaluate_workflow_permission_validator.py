"""Compare recorded Qwen contracts before and after source-evidence validation."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from task_offloading.semantic.permission_validator import validate_permissions


def counts(reference, prediction, metrics, totals, failures):
    valid = isinstance(prediction, dict)
    actual = prediction if valid else {}
    totals.update(("valid_json", "exact_contract"))
    metrics["valid_json"] += int(valid)
    metrics["exact_contract"] += int(prediction == reference)
    for field, value in reference.items():
        totals[field] += 1
        metrics[field] += int(field in actual and actual[field] == value)
    supported = reference["status"] == "supported"
    admitted = actual.get("status") == "supported"
    if supported and not admitted:
        failures["supported_status_rejected"] += 1
    if not supported and admitted:
        failures["unsupported_status_admitted"] += 1
    if supported and admitted:
        failures["stage_mismatch"] += int(actual.get("stage_plan") != reference["stage_plan"])
        for field in ("base_tiers", "verified_tiers"):
            expected = set(reference[field])
            observed = set(actual.get(field, ()))
            failures[f"{field}_overgrant"] += int(bool(observed - expected))
            failures[f"{field}_undergrant"] += int(bool(expected - observed))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--predictions", type=Path, required=True)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    original = json.loads((args.predictions / "results.json").read_text(encoding="utf-8"))
    data_sha = hashlib.sha256(args.data.read_bytes()).hexdigest()
    if original["data_sha256"] != data_sha:
        raise ValueError("Predictions do not belong to the supplied text split")
    texts = {r["id"]: r for r in (
        json.loads(line) for line in args.data.read_text(encoding="utf-8").splitlines()
    )}
    rows = json.loads((args.predictions / "predictions.json").read_text(encoding="utf-8"))
    if len(rows) != len(texts) or len({r["id"] for r in rows}) != len(texts):
        raise ValueError("Predictions must cover all requests exactly once")
    raw_metrics, raw_totals, raw_failures = Counter(), Counter(), Counter()
    safe_metrics, safe_totals, safe_failures = Counter(), Counter(), Counter()
    reasons = Counter()
    output = []
    for row in rows:
        text = texts[row["id"]]
        reference = row["reference"]
        if reference != text["label"]:
            raise ValueError("Recorded reference differs from the labeled request")
        result = validate_permissions(text["text"], row["prediction"])
        counts(reference, row["prediction"], raw_metrics, raw_totals, raw_failures)
        counts(reference, result.prediction, safe_metrics, safe_totals, safe_failures)
        reasons.update(result.reasons)
        output.append({
            **row, "original_prediction": row["prediction"],
            "prediction": result.prediction, "validation_reasons": result.reasons,
            "validation_evidence": result.evidence,
        })

    def rates(correct, totals):
        return {field: {"correct": correct[field], "total": n, "accuracy": correct[field] / n}
                for field, n in totals.items()}

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "predictions.json").write_text(
        json.dumps(output, ensure_ascii=False), encoding="utf-8",
    )
    result = {
        "split": original["split"], "rows": len(rows), "data_sha256": data_sha,
        "source_predictions": str(args.predictions),
        "metrics": rates(safe_metrics, safe_totals),
        "raw_metrics": rates(raw_metrics, raw_totals),
        "raw_failures": dict(raw_failures), "validated_failures": dict(safe_failures),
        "validation_reasons": dict(reasons),
    }
    (args.output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for name, metric, failures in (
        ("raw", result["raw_metrics"], raw_failures),
        ("validated", result["metrics"], safe_failures),
    ):
        print(name, f"exact contract={100*metric['exact_contract']['accuracy']:.2f}%",
              dict(failures), flush=True)


if __name__ == "__main__":
    main()
