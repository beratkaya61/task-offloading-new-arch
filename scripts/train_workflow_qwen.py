"""Train Qwen QLoRA on synthetic workflow contracts, without test data."""
# ruff: noqa: E501, RUF001

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from task_offloading.semantic.llm_lora import make_collator

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = (
    "Türkçe görevi JSON iş akışı sözleşmesine çevir. status alanı supported, "
    "unknown, conflict veya unsupported olabilir. Destekleniyorsa stage_plan, "
    "base_tiers, verified_tiers, verification_required alanlarını yaz. "
    "Tüm durumlarda deadline_ms alanını da yaz. Yalnız JSON döndür."
)


class WorkflowDataset(Dataset):  # type: ignore[type-arg]
    def __init__(self, rows: list[dict], tokenizer: object, max_length: int) -> None:  # type: ignore[type-arg]
        self.rows = []
        for row in rows:
            messages = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": row["text"]},
            ]
            prompt = tokenizer.apply_chat_template(  # type: ignore[attr-defined]
                messages,
                add_generation_prompt=True,
                tokenize=False,
                enable_thinking=False,
            )
            full = tokenizer.apply_chat_template(  # type: ignore[attr-defined]
                [
                    *messages,
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            row["label"], ensure_ascii=False, separators=(",", ":")
                        ),
                    },
                ],
                add_generation_prompt=False,
                tokenize=False,
                enable_thinking=False,
            )
            prefix = tokenizer(prompt, add_special_tokens=False)["input_ids"]  # type: ignore[operator]
            ids = tokenizer(full, add_special_tokens=False)["input_ids"]  # type: ignore[operator]
            if (
                len(ids) > max_length
                or ids[: len(prefix)] != prefix
                or len(ids) <= len(prefix)
            ):
                raise ValueError(
                    f"invalid or truncated training example {row['id']}: {len(ids)} tokens"
                )
            self.rows.append(
                {
                    "input_ids": torch.tensor(ids),
                    "attention_mask": torch.ones(len(ids), dtype=torch.long),
                    "labels": torch.tensor([-100] * len(prefix) + ids[len(prefix) :]),
                }
            )

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int) -> dict[str, torch.Tensor]:
        return self.rows[index]


def evaluate_adapter(args) -> None:
    """Measure the saved workflow adapter on a separate labeled split."""
    split_path = args.data / f"{args.split}.jsonl"
    rows = [
        json.loads(line) for line in split_path.read_text(encoding="utf-8").splitlines()
    ]
    if args.limit:
        rows = rows[: args.limit]
    args.output.mkdir(parents=True, exist_ok=False)
    tokenizer = AutoTokenizer.from_pretrained(
        args.evaluate_adapter, local_files_only=True
    )
    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    base = AutoModelForCausalLM.from_pretrained(
        "Qwen/Qwen3-8B",
        cache_dir=ROOT / "models/huggingface",
        local_files_only=True,
        dtype=torch.float16,
        device_map={"": torch.cuda.current_device()},
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        ),
    )
    model = PeftModel.from_pretrained(base, args.evaluate_adapter)
    model.eval()
    from collections import Counter

    correct, totals = Counter(), Counter()
    predictions = []
    started = time.perf_counter()
    for offset in range(0, len(rows), args.eval_batch_size):
        batch = rows[offset : offset + args.eval_batch_size]
        prompts = [
            tokenizer.apply_chat_template(
                [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": row["text"]},
                ],
                add_generation_prompt=True,
                tokenize=False,
                enable_thinking=False,
            )
            for row in batch
        ]
        inputs = tokenizer(
            prompts, padding=True, return_tensors="pt", add_special_tokens=False
        ).to(model.device)
        with torch.inference_mode():
            generated = model.generate(
                **inputs,
                max_new_tokens=256,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        outputs = tokenizer.batch_decode(
            generated[:, inputs["input_ids"].shape[1] :], skip_special_tokens=True
        )
        for row, raw in zip(batch, outputs, strict=True):
            reference = row["label"]
            try:
                prediction = json.loads(raw.strip())
            except (ValueError, TypeError):
                prediction = None
            valid = isinstance(prediction, dict)
            correct["valid_json"] += int(valid)
            correct["exact_contract"] += int(prediction == reference)
            totals.update(("valid_json", "exact_contract"))
            for field, expected in reference.items():
                totals[field] += 1
                correct[field] += int(
                    valid and field in prediction and prediction[field] == expected
                )
            predictions.append(
                {
                    "id": row["id"],
                    "reference": reference,
                    "prediction": prediction,
                    "raw": raw,
                }
            )
        if len(predictions) % 100 == 0 or len(predictions) == len(rows):
            print(f"Qwen evaluation {len(predictions)}/{len(rows)}", flush=True)
    (args.output / "predictions.json").write_text(
        json.dumps(predictions, ensure_ascii=False), encoding="utf-8"
    )
    (args.output / "results.json").write_text(
        json.dumps(
            {
                "split": args.split,
                "rows": len(rows),
                "data_sha256": hashlib.sha256(split_path.read_bytes()).hexdigest(),
                "metrics": {
                    key: {
                        "correct": correct[key],
                        "total": total,
                        "accuracy": correct[key] / total,
                    }
                    for key, total in totals.items()
                },
                "wall_seconds": time.perf_counter() - started,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-updates", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--accumulation", type=int, default=8)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--seed", type=int, default=20261226)
    parser.add_argument("--evaluate-adapter", type=Path)
    parser.add_argument(
        "--split", choices=("development", "holdout"), default="holdout"
    )
    parser.add_argument("--eval-batch-size", type=int, default=4)
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required")
    if args.evaluate_adapter is not None:
        if args.eval_batch_size < 1 or args.limit < 0:
            parser.error("invalid evaluation arguments")
        evaluate_adapter(args)
        return
    if (
        args.accumulation < 1
        or args.epochs < 1
        or args.limit < 0
        or args.max_updates < 0
    ):
        parser.error("invalid training arguments")
    args.output.mkdir(parents=True, exist_ok=False)
    train_path = args.data / "train.jsonl"
    rows = [
        json.loads(line) for line in train_path.read_text(encoding="utf-8").splitlines()
    ]
    if args.limit:
        rows = rows[: args.limit]
    if not rows:
        raise ValueError("training data is empty")
    torch.manual_seed(args.seed)
    cache = ROOT / "models/huggingface"
    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen3-8B", cache_dir=cache, local_files_only=True
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    dataset = WorkflowDataset(rows, tokenizer, args.max_length)
    lengths = [len(row["input_ids"]) for row in dataset.rows]
    config = {
        "train_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
        "train_rows_available": len(rows),
        "epochs": args.epochs,
        "accumulation": args.accumulation,
        "max_updates": args.max_updates,
        "max_length": args.max_length,
        "token_lengths": {
            "min": min(lengths),
            "max": max(lengths),
            "mean": sum(lengths) / len(lengths),
        },
        "seed": args.seed,
        "label_origin": "synthetic_templates",
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (args.output / "training_config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    model = AutoModelForCausalLM.from_pretrained(
        "Qwen/Qwen3-8B",
        cache_dir=cache,
        local_files_only=True,
        dtype=torch.float16,
        device_map={"": torch.cuda.current_device()},
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        ),
    )
    model.config.use_cache = False
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False}
    )
    model.enable_input_require_grads()
    model = get_peft_model(
        model,
        LoraConfig(
            r=8,
            lora_alpha=16,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        ),
    )
    import bitsandbytes as bnb

    optimizer = bnb.optim.PagedAdamW8bit(
        [p for p in model.parameters() if p.requires_grad], lr=2e-4, weight_decay=0.01
    )
    loader = DataLoader(
        dataset,
        batch_size=1,
        shuffle=True,
        generator=torch.Generator().manual_seed(args.seed),
        collate_fn=make_collator(int(tokenizer.pad_token_id)),
    )
    model.train()
    optimizer.zero_grad(set_to_none=True)
    updates = 0
    microsteps = 0
    losses = []
    start = time.perf_counter()
    stopped = False
    for epoch in range(args.epochs):
        for index, batch in enumerate(loader):
            batch = {key: val.to("cuda") for key, val in batch.items()}
            divisor = min(
                args.accumulation,
                len(loader) - (index // args.accumulation) * args.accumulation,
            )
            raw = model(**batch).loss
            if not torch.isfinite(raw):
                raise FloatingPointError("non-finite training loss")
            (raw / divisor).backward()
            losses.append(float(raw.detach()))
            microsteps += 1
            if (index + 1) % args.accumulation == 0 or index + 1 == len(loader):
                torch.nn.utils.clip_grad_norm_(
                    [p for p in model.parameters() if p.requires_grad], 1.0
                )
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)
                updates += 1
                if updates % 10 == 0 or updates == 1:
                    print(
                        json.dumps(
                            {
                                "epoch": epoch + 1,
                                "updates": updates,
                                "microsteps": microsteps,
                                "loss": sum(losses[-divisor:]) / divisor,
                                "seconds": time.perf_counter() - start,
                            }
                        ),
                        flush=True,
                    )
                if args.max_updates and updates >= args.max_updates:
                    stopped = True
                    break
        if stopped:
            break
    model.save_pretrained(args.output / "adapter")
    tokenizer.save_pretrained(args.output / "adapter")
    result = config | {
        "status": "development_training_complete",
        "updates": updates,
        "microsteps": microsteps,
        "stopped_by_limit": stopped,
        "seconds": time.perf_counter() - start,
        "final_loss_mean": sum(losses[-min(20, len(losses)) :]) / min(20, len(losses)),
        "max_gpu_allocated_bytes": torch.cuda.max_memory_allocated(),
    }
    (args.output / "training_result.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
