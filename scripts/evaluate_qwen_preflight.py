"""Evaluate a fully trained Qwen adapter on the frozen human development set."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

import torch

from task_offloading.semantic import write_jsonl
from task_offloading.semantic.evaluation import evaluate_semantic_predictions
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.llm_lora import SupervisedLlmBaseline
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "models/huggingface"
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results"


def main() -> None:
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", type=Path, required=True)
    args = parser.parse_args()
    shared = load_preflight_data(ROOT)
    metadata = load_json_object(args.adapter / "training_metadata.json")
    if (
        not metadata.get("training_complete")
        or metadata["training_rows"] != len(shared.train_tasks)
        or metadata["training_contract"]["training_fingerprint"]
        != shared.metadata["training_fingerprint"]
    ):
        raise ValueError("adapter is incomplete or trained on different data")
    codec_state = load_json_object(args.adapter / "label_codec.json")
    codec = SupervisedLlmBaseline(
        cache_folder=CACHE,
        model_id=metadata["model_id"],
        shots=0,
        label_encoding="codes",
        max_new_tokens=128,
        quantization="4bit",
    )
    codec.prepare_label_space(shared.train_labels)
    if codec._codebook != codec_state["codebook"]:
        raise ValueError("saved training codebook differs from inference codebook")
    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.adapter, local_files_only=True)
    options: dict[str, Any] = {
        "cache_dir": CACHE,
        "local_files_only": True,
        "dtype": torch.float16,
        "device_map": {"": torch.cuda.current_device()},
        "quantization_config": BitsAndBytesConfig(  # type: ignore[no-untyped-call]
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        ),
    }
    if metadata.get("model_revision"):
        options["revision"] = metadata["model_revision"]
    base: Any = AutoModelForCausalLM.from_pretrained(metadata["model_id"], **options)
    model: Any = PeftModel.from_pretrained(base, args.adapter)
    model.config.use_cache = True
    model.eval()
    codec.attach_loaded_model(model, tokenizer)
    predictions = []
    for index, task in enumerate(shared.validation_tasks, 1):
        predictions.append(codec.predict(task))
        print(f"qwen_qlora {index}/{len(shared.validation_tasks)}", flush=True)
    metrics = evaluate_semantic_predictions(
        model_name="qwen3_8b_qlora",
        tasks=shared.validation_tasks,
        references=shared.validation_labels,
        predictions=predictions,
        semantic_schema=load_json_object(
            ROOT / "schemas/semantic_requirements.schema.json"
        ),
    )
    metrics["reference_claim"] = shared.metadata["validation_label_status"]
    metrics["cost"]["note"] = (
        "local QLoRA inference; token counts and hardware energy not measured"
    )
    write_jsonl(
        OUT / "predictions/qwen3_8b_qlora.jsonl",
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
        OUT / "qwen3_8b_qlora.json",
        {
            "model": "qwen3_8b_qlora",
            "status": "human_development_evaluation",
            "data_contract": shared.metadata,
            "training": metadata,
            "adapter_artifact": {
                "path": args.adapter.as_posix(),
                "weights_committed": False,
                "files": {
                    name: {
                        "sha256": sha256(args.adapter / name),
                        "bytes": (args.adapter / name).stat().st_size,
                    }
                    for name in (
                        "adapter_config.json",
                        "adapter_model.safetensors",
                        "label_codec.json",
                        "tokenizer_config.json",
                        "tokenizer.json",
                        "chat_template.jinja",
                        "special_tokens_map.json",
                    )
                    if (args.adapter / name).is_file()
                },
            },
            "metrics": metrics,
            "unparsable_outputs": codec.unparsable_count,
            "out_of_vocabulary_fields": codec.invalid_field_count,
            "confidence_status": "constant_uncalibrated_0.7",
            "device": torch.cuda.get_device_name(0),
            "elapsed_seconds": time.perf_counter() - started,
        },
    )
    print(f"macroF1={metrics['macro_f1_across_fields']:.4f}", flush=True)


if __name__ == "__main__":
    main()
