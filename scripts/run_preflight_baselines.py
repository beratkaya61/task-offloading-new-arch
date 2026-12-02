"""Train supervised references on the same frozen rows used by Qwen QLoRA."""

from __future__ import annotations

import argparse
import gc
import time
from pathlib import Path
from typing import Any

import torch

from task_offloading.semantic import write_jsonl
from task_offloading.semantic.baselines import (
    ConstantProfileBaseline,
    RuleBasedBaseline,
    TfidfLogisticBaseline,
)
from task_offloading.semantic.encoder import (
    FrozenEncoderLogisticBaseline,
    load_e5_small,
)
from task_offloading.semantic.evaluation import evaluate_semantic_predictions
from task_offloading.semantic.experiment import load_json_object, write_json_atomic
from task_offloading.semantic.finetune import FineTunedEncoderBaseline
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results"
CACHE = ROOT / "models/huggingface"
SEED = 20261202


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--models", default="constant,rule,tfidf,e5_frozen,e5_finetuned"
    )
    args = parser.parse_args()
    torch.set_num_threads(8)
    shared = load_preflight_data(ROOT)
    schema = load_json_object(ROOT / "schemas/semantic_requirements.schema.json")
    for name in args.models.split(","):
        model: Any
        if name == "constant":
            model = ConstantProfileBaseline()
        elif name == "rule":
            model = RuleBasedBaseline()
        elif name == "tfidf":
            model = TfidfLogisticBaseline(random_seed=SEED)
        elif name == "e5_frozen":
            model = FrozenEncoderLogisticBaseline(
                load_e5_small(cache_folder=CACHE, device="cpu"),
                random_seed=SEED,
            )
        elif name == "e5_finetuned":
            model = FineTunedEncoderBaseline(cache_folder=CACHE, random_seed=SEED)
        else:
            raise ValueError(f"unknown baseline: {name}")
        print(
            f"START {name} train={len(shared.train_tasks)} "
            f"validation={len(shared.validation_tasks)}",
            flush=True,
        )
        started = time.perf_counter()
        model.fit(shared.train_tasks, shared.train_labels)
        fit_seconds = time.perf_counter() - started
        predictions = [model.predict(task) for task in shared.validation_tasks]
        metrics = evaluate_semantic_predictions(
            model_name=name,
            tasks=shared.validation_tasks,
            references=shared.validation_labels,
            predictions=predictions,
            semantic_schema=schema,
        )
        metrics["reference_claim"] = shared.metadata["validation_label_status"]
        write_jsonl(
            OUT / "predictions" / f"{name}.jsonl",
            [
                {
                    "task_id": task["task_id"],
                    "annotation": prediction.annotation,
                    "inference_ms": prediction.inference_ms,
                }
                for task, prediction in zip(
                    shared.validation_tasks, predictions, strict=True
                )
            ],
        )
        write_json_atomic(
            OUT / f"{name}.json",
            {
                "model": name,
                "status": "human_development_evaluation",
                "data_contract": shared.metadata,
                "metrics": metrics,
                "fit_seconds": fit_seconds,
                "device": "cpu",
                "seed": SEED,
                "model_role": "fixed_reference"
                if name in {"constant", "rule"}
                else "supervised",
                "fine_tuned_e5_epochs": 4 if name == "e5_finetuned" else None,
            },
        )
        print(
            f"DONE {name} macroF1={metrics['macro_f1_across_fields']:.4f} "
            f"exact={metrics['exact_record_accuracy']:.4f} "
            f"fit_seconds={fit_seconds:.1f}",
            flush=True,
        )
        del model
        gc.collect()


if __name__ == "__main__":
    main()
