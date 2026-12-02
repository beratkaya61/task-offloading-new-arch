"""Assemble an equal-supervision comparison only after all four models finish."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.baselines import semantic_signature
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS
from task_offloading.semantic.bootstrap import TaskLevelScores, bootstrap_intervals
from task_offloading.semantic.evaluation import _field_exact
from task_offloading.semantic.experiment import load_json_object, write_json_atomic
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results"
EXPECTED = ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args()
    shared = load_preflight_data(ROOT)
    methods = {}
    scores = {}
    errors = {}
    missing = [name for name in EXPECTED if not (OUT / f"{name}.json").exists()]
    if missing and not args.allow_incomplete:
        raise RuntimeError(f"supervised comparison incomplete; missing: {missing}")
    for name in ("constant", "rule", *EXPECTED):
        path = OUT / f"{name}.json"
        if not path.exists():
            continue
        result = load_json_object(path)
        if any(
            result["data_contract"][key] != shared.metadata[key]
            for key in (
                "training_fingerprint",
                "validation_fingerprint",
            )
        ):
            raise ValueError(f"{name} used different training or evaluation data")
        if name == "qwen3_8b_qlora" and not result["training"]["training_complete"]:
            raise ValueError("a smoke adapter cannot enter the supervised table")
        predictions = list(load_jsonl(OUT / "predictions" / f"{name}.jsonl"))
        if [p["task_id"] for p in predictions] != [
            t["task_id"] for t in shared.validation_tasks
        ]:
            raise ValueError(f"{name} predictions are not aligned to the common tasks")
        scores[name] = TaskLevelScores(
            shared.validation_labels,
            [p["annotation"] for p in predictions],
        )
        if result["metrics"]["task_count"] != len(predictions) or any(
            not math.isclose(result["metrics"][key], value, abs_tol=1e-12)
            for key, value in scores[name].metrics().items()
        ):
            raise ValueError(f"{name} stored metrics disagree with saved predictions")
        methods[name] = result
        field_errors = []
        for task, reference, prediction in zip(
            shared.validation_tasks, shared.validation_labels, predictions, strict=True
        ):
            for field in ANNOTATION_FIELDS:
                if _field_exact(reference, prediction["annotation"], field):
                    continue
                field_errors.append(
                    {
                        "task_id": task["task_id"],
                        "task_text": task["task_text"],
                        "field": field,
                        "reference": reference[field],
                        "prediction": prediction["annotation"][field],
                        "same_learned_class_but_numeric_difference": (
                            semantic_signature(reference, field)
                            == semantic_signature(prediction["annotation"], field)
                        ),
                    }
                )
        errors[name] = field_errors
    intervals = (
        bootstrap_intervals(
            scores,
            baseline="tfidf",
            clusters=shared.validation_groups,
            resamples=1000,
            seed=20261202,
        )
        if "tfidf" in scores
        else {}
    )
    write_json_atomic(
        OUT / "comparison.preflight.v1.json",
        {
            "status": "complete_supervised_development_comparison"
            if not missing
            else "incomplete",
            "missing_supervised_methods": missing,
            "data_contract": shared.metadata,
            "methods": methods,
            "bootstrap_intervals": intervals,
            "bootstrap_unit": "device_group",
            "bootstrap_resamples": 1000,
            "not_final_test_evidence": True,
            "prompt_only_qwen_is_not_in_this_supervised_table": True,
            "training_seed": 20261202,
            "training_seed_repetitions": 1,
            "validation_text_views": {
                view: shared.validation_views.count(view)
                for view in sorted(set(shared.validation_views))
            },
            "validation_is_synthetic_text_with_human_labels": True,
            "numeric_extraction_is_shared_deterministic_parser": True,
            "intervals_include_training_seed_variance": False,
            "compute_budgets_and_inference_hardware_differ_by_method": True,
        },
    )
    with (OUT / "comparison.preflight.v1.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "method",
                "training_rows",
                "validation_rows",
                "macro_f1",
                "exact_record",
                "schema_validity",
                "privacy_recall",
                "mean_inference_ms",
            ]
        )
        for name, result in methods.items():
            metrics = result["metrics"]
            row = [
                name,
                shared.metadata["training_rows"],
                shared.metadata["validation_rows"],
                metrics["macro_f1_across_fields"],
                metrics["exact_record_accuracy"],
                metrics["schema_validity"],
                metrics["critical_privacy"]["recall"],
                metrics["inference_latency_ms"]["mean"],
            ]
            writer.writerow(row)
            print(
                name,
                f"macroF1={metrics['macro_f1_across_fields']:.4f}",
                f"exact={metrics['exact_record_accuracy']:.4f}",
            )
    write_json_atomic(
        OUT / "error_analysis.preflight.v1.json",
        {
            "validation_fingerprint": shared.metadata["validation_fingerprint"],
            "missing_supervised_methods": missing,
            "errors": errors,
            "used_to_change_this_runs_model_parameters": False,
        },
    )
    construction = {
        row["task_id"]: row["annotation"]
        for row in load_jsonl(
            ROOT
            / "data/semantic_benchmark/expanded_v2/candidates.construction_labels.jsonl"
        )
    }
    reference_differences = [
        {
            "task_id": task["task_id"],
            "field": field,
            "human_reference": reference[field],
            "construction_label": construction[task["task_id"]][field],
        }
        for task, reference in zip(
            shared.validation_tasks, shared.validation_labels, strict=True
        )
        for field in ANNOTATION_FIELDS
        if not _field_exact(reference, construction[task["task_id"]], field)
    ]
    write_json_atomic(
        OUT / "reference_construction_audit.preflight.v1.json",
        {
            "status": "posthoc_development_reference_audit",
            "validation_fingerprint": shared.metadata["validation_fingerprint"],
            "validation_rows": len(shared.validation_tasks),
            "differences": reference_differences,
            "human_reference_and_training_labels_changed": False,
            "used_to_change_this_runs_model_parameters": False,
            "does_not_establish_cause_of_model_errors": True,
        },
    )


if __name__ == "__main__":
    main()
