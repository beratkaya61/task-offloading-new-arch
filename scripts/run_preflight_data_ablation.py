"""Compare D1924 and D4311 training on exactly the same human validation set."""

from __future__ import annotations

from pathlib import Path

import torch

from task_offloading.semantic import load_jsonl, write_jsonl
from task_offloading.semantic.baselines import TfidfLogisticBaseline, visible_text
from task_offloading.semantic.bootstrap import TaskLevelScores, bootstrap_intervals
from task_offloading.semantic.encoder import (
    FrozenEncoderLogisticBaseline,
    load_e5_small,
)
from task_offloading.semantic.evaluation import evaluate_semantic_predictions
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results"
V3 = ROOT / "data/semantic_benchmark/main/benchmark_v3"


def main() -> None:
    torch.set_num_threads(8)
    shared = load_preflight_data(ROOT)
    tasks_path = V3 / "train_augmented_tasks.jsonl"
    labels_path = V3 / "train_augmented_labels.jsonl"
    tasks = list(load_jsonl(tasks_path))
    labels = {row["task_id"]: row["annotation"] for row in load_jsonl(labels_path)}
    if len(tasks) != 1924 or set(labels) != {task["task_id"] for task in tasks}:
        raise ValueError("historical D1924 artifact is incomplete")
    if {visible_text(task).casefold() for task in tasks} & {
        visible_text(task).casefold() for task in shared.validation_tasks
    }:
        raise ValueError("historical training overlaps the new human validation text")
    annotations = [labels[task["task_id"]] for task in tasks]
    schema = load_json_object(ROOT / "schemas/semantic_requirements.schema.json")
    output = {}
    for name in ("tfidf", "e5_frozen"):
        model = (
            TfidfLogisticBaseline(random_seed=20261202)
            if name == "tfidf"
            else (
                FrozenEncoderLogisticBaseline(
                    load_e5_small(
                        cache_folder=ROOT / "models/huggingface", device="cpu"
                    ),
                    random_seed=20261202,
                )
            )
        )
        model.fit(tasks, annotations)
        predictions = [model.predict(task) for task in shared.validation_tasks]
        metrics = evaluate_semantic_predictions(
            model_name=f"{name}_D1924",
            tasks=shared.validation_tasks,
            references=shared.validation_labels,
            predictions=predictions,
            semantic_schema=schema,
        )
        metrics["reference_claim"] = shared.metadata["validation_label_status"]
        current = load_json_object(OUT / f"{name}.json")
        if (
            current["data_contract"]["validation_fingerprint"]
            != shared.metadata["validation_fingerprint"]
        ):
            raise ValueError("D4311 comparison uses different validation references")
        current_predictions = list(load_jsonl(OUT / "predictions" / f"{name}.jsonl"))
        if [r["task_id"] for r in current_predictions] != [
            t["task_id"] for t in shared.validation_tasks
        ]:
            raise ValueError("D4311 prediction order differs")
        intervals = bootstrap_intervals(
            {
                "D1924": TaskLevelScores(
                    shared.validation_labels, [p.annotation for p in predictions]
                ),
                "D4311": TaskLevelScores(
                    shared.validation_labels,
                    [p["annotation"] for p in current_predictions],
                ),
            },
            baseline="D1924",
            clusters=shared.validation_groups,
            resamples=1000,
            seed=20261202,
        )
        output[name] = {
            "D1924": metrics,
            "D4311": current["metrics"],
            "paired_device_bootstrap": intervals,
        }
        write_jsonl(
            OUT / "data_ablation" / f"{name}_D1924.predictions.jsonl",
            [
                {"task_id": task["task_id"], "annotation": prediction.annotation}
                for task, prediction in zip(
                    shared.validation_tasks, predictions, strict=True
                )
            ],
        )
        print(
            f"{name}: D1924={metrics['macro_f1_across_fields']:.4f} "
            f"D4311={current['metrics']['macro_f1_across_fields']:.4f}",
            flush=True,
        )
    write_json_atomic(
        OUT / "data_ablation/results.v1.json",
        {
            "status": "supplementary_exploratory_development_ablation",
            "validation_fingerprint": shared.metadata["validation_fingerprint"],
            "validation_rows": 59,
            "training_rows": [1924, 4311],
            "historical_tasks_sha256": sha256(tasks_path),
            "historical_labels_sha256": sha256(labels_path),
            "methods": output,
            "main_four_model_comparison_still_uses_D4311_for_every_model": True,
            "contrast_includes_both_training_size_and_wording_context_diversity": True,
        },
    )


if __name__ == "__main__":
    main()
