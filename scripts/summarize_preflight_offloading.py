"""Validate all paired runs and report conditional episode-level uncertainty."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import math
from pathlib import Path
from typing import Any

import numpy as np

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS
from task_offloading.semantic.bootstrap import TaskLevelScores
from task_offloading.semantic.evaluation import _field_exact
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.offloading_preflight import (
    decision_requirements,
    decision_signature,
    load_beliefs,
)
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/offloading"
METHODS = (
    "reference",
    "constant",
    "rule",
    "tfidf",
    "e5_frozen",
    "e5_finetuned",
    "qwen3_8b_qlora",
)
METRICS = (
    "success_rate",
    "hard_violation_rate",
    "deadline_miss_rate",
    "reliability_violation_rate",
    "accuracy_violation_rate",
    "drop_rate",
    "latency_mean_ms",
    "latency_p95_ms",
    "latency_p99_ms",
    "queue_wait_mean_ms",
    "device_energy_mean_mj",
    "device_energy_per_success_mj",
    "action_max_share",
    "decision_overhead_mean_ms",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="paired_20261202")
    args = parser.parse_args()
    source = OUT / f"results.{args.tag}.json"
    raw = load_json_object(source)
    if raw["status"] != "complete_development_offloading":
        raise ValueError("smoke or partial runs cannot enter the final comparison")
    shared = load_preflight_data(ROOT)
    contract = raw["contract"]
    if contract["data_contract"] != shared.metadata:
        raise ValueError("offloading data differs from semantic comparison")
    _, current_bridge = load_beliefs(ROOT, shared)
    if current_bridge != contract["bridge"]:
        raise ValueError("cached model outputs changed after the offloading run")
    model_folder = OUT.parent / "model_results"
    projection_cases = []
    for name in current_bridge["sources"]:
        recorded = load_json_object(model_folder / f"{name}.json")
        predictions = list(load_jsonl(model_folder / "predictions" / f"{name}.jsonl"))
        recomputed = TaskLevelScores(
            shared.validation_labels, [p["annotation"] for p in predictions]
        ).metrics()
        if any(
            not math.isclose(recorded["metrics"][key], value, abs_tol=1e-12)
            for key, value in recomputed.items()
        ):
            raise ValueError(f"{name} predictions do not match its semantic result")
        for task, reference, prediction in zip(
            shared.validation_tasks, shared.validation_labels, predictions, strict=True
        ):
            fields = [
                field
                for field in ANNOTATION_FIELDS
                if not _field_exact(reference, prediction["annotation"], field)
            ]
            if fields:
                reference_input = decision_signature(decision_requirements(reference))
                predicted_input = decision_signature(
                    decision_requirements(prediction["annotation"])
                )
                projection_cases.append(
                    {
                        "method": name,
                        "task_id": task["task_id"],
                        "field_errors": fields,
                        "effective_input_changed": reference_input != predicted_input,
                        "reference_decision_input": reference_input,
                        "predicted_decision_input": predicted_input,
                    }
                )
    if contract["ppo_seeds"] != 5 or contract["test_episodes"] != 60:
        raise ValueError("five complete training seeds and 60 episodes are required")
    if set(raw["regimes"]) != {"0.0", "0.5"}:
        raise ValueError("both preview regimes are required")
    spec = importlib.util.spec_from_file_location(
        "preflight_statistics", ROOT / "scripts/summarize_offloading_results.py"
    )
    assert spec and spec.loader
    stats = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stats)
    draws = np.random.default_rng(20261202).integers(0, 60, (2000, 60))
    summary: dict[str, Any] = {
        "status": "complete_development_offloading",
        "source_sha256": sha256(source),
        "contract_fingerprint": raw["contract_fingerprint"],
        "run_contract": contract,
        "execution": raw.get("execution"),
        "policy_checkpoint_sha256": {},
        "data_contract": shared.metadata,
        "regimes": {},
        "bridge": contract["bridge"],
        "uncertainty_unit": "physical_episode_conditional_on_the_fixed_59_texts",
        "bootstrap_resamples": 2000,
        "ppo_training_seed_repetitions": 5,
        "extractor_training_seed_repetitions": 1,
        "bootstrap_includes_new_semantic_text_sampling_uncertainty": False,
        "independent_final_test": False,
    }
    for noise, regime in raw["regimes"].items():
        summary["policy_checkpoint_sha256"][noise] = {}
        rows = {**regime["baselines"], **regime["ppo"]}
        for condition in ("ppo_semantic", "ppo_semantic_penalty"):
            weights = []
            for name in METHODS:
                runs = regime["ppo"][f"{condition}[{name}]"]
                if sorted(run["seed"] for run in runs) != list(range(5)):
                    raise ValueError(
                        f"missing/duplicate seed for {noise}/{condition}/{name}"
                    )
                if any(len(run["per_episode"]["success_rate"]) != 60 for run in runs):
                    raise ValueError("missing evaluation episodes")
                weights.append([run["checkpoint_sha256"] for run in runs])
            if any(w != weights[0] for w in weights):
                raise ValueError("extractors were evaluated with different PPO weights")
            summary["policy_checkpoint_sha256"][noise][condition] = weights[0]
        no_sem = regime["ppo"]["ppo_no_semantic[reference]"]
        if sorted(r["seed"] for r in no_sem) != list(range(5)):
            raise ValueError("semantic-off control is incomplete")
        summary["policy_checkpoint_sha256"][noise]["ppo_no_semantic"] = [
            run["checkpoint_sha256"] for run in no_sem
        ]
        episode_values: dict[str, Any] = {}
        entries: dict[str, Any] = {}
        for name, value in rows.items():
            runs = value if isinstance(value, list) else [value]
            episode_values[name] = {}
            entries[name] = {}
            for metric in METRICS:
                values = np.asarray(
                    [run["per_episode"][metric] for run in runs], dtype=float
                )
                if values.shape[1] != 60 or not np.isfinite(values).all():
                    raise ValueError(f"non-finite or unaligned metric: {name}/{metric}")
                means = values.mean(axis=0)
                episode_values[name][metric] = means
                low, high = np.percentile(means[draws].mean(axis=1), [2.5, 97.5])
                entries[name][metric] = {
                    "mean": float(means.mean()),
                    "ci95": [float(low), float(high)],
                    "training_seed_sd": float(values.mean(axis=1).std(ddof=1))
                    if len(runs) > 1
                    else None,
                }
        contrasts = []
        pairs: list[tuple[str, str]] = []
        for prefix in ("ppo_semantic", "greedy"):
            pairs.extend(
                (f"{prefix}[{m}]", f"{prefix}[tfidf]") for m in METHODS if m != "tfidf"
            )
        pairs += [
            ("ppo_semantic[reference]", "ppo_no_semantic[reference]"),
            ("greedy[reference]", "greedy_no_semantic"),
        ]
        pairs += [(f"ppo_semantic[{m}]", f"greedy[{m}]") for m in METHODS]
        pairs += [(f"ppo_semantic[{m}]", f"ppo_semantic_penalty[{m}]") for m in METHODS]
        for metric in ("success_rate", "hard_violation_rate"):
            family = []
            for left, right in pairs:
                diff = episode_values[left][metric] - episode_values[right][metric]
                samples = diff[draws].mean(axis=1)
                low, high = np.percentile(samples, [2.5, 97.5])
                p = float(
                    min(1.0, 2 * min(np.mean(samples <= 0), np.mean(samples >= 0)))
                )
                family.append(
                    {
                        "left": left,
                        "right": right,
                        "metric": metric,
                        "difference": float(diff.mean()),
                        "ci95": [float(low), float(high)],
                        "p_raw": p,
                    }
                )
            adjusted = stats.holm_adjust([item["p_raw"] for item in family])
            for item, p in zip(family, adjusted, strict=True):
                item["p_holm"] = p
            contrasts.extend(family)
        for family in contract["bridge"]["equivalent_effective_inputs"]:
            if len(family) < 2:
                continue
            for prefix in ("greedy", "ppo_semantic", "ppo_semantic_penalty"):
                first = family[0]
                for name in family[1:]:
                    for metric in METRICS:
                        if metric == "decision_overhead_mean_ms":
                            continue
                        left_raw = rows[f"{prefix}[{first}]"]
                        right_raw = rows[f"{prefix}[{name}]"]
                        left_runs = (
                            left_raw if isinstance(left_raw, list) else [left_raw]
                        )
                        right_runs = (
                            right_raw if isinstance(right_raw, list) else [right_raw]
                        )
                        for left_run, right_run in zip(
                            left_runs, right_runs, strict=True
                        ):
                            if not np.array_equal(
                                left_run["per_episode"][metric],
                                right_run["per_episode"][metric],
                            ):
                                raise ValueError(
                                    "equivalent inputs differ within a training seed"
                                )
                        if not np.array_equal(
                            episode_values[f"{prefix}[{first}]"][metric],
                            episode_values[f"{prefix}[{name}]"][metric],
                        ):
                            raise ValueError(
                                "equivalent decision inputs produced different outcomes"
                            )
        summary["regimes"][noise] = {
            "rows": entries,
            "paired_contrasts": contrasts,
            "equivalent_input_outcomes_verified": True,
        }
    latency_diagnostic = {}
    for name, provenance in contract["bridge"]["sources"].items():
        bounded = []
        for task, annotation in zip(
            shared.validation_tasks, shared.validation_labels, strict=True
        ):
            limit = decision_requirements(annotation).max_latency_s
            if limit is not None:
                bounded.append(
                    provenance["latency_ms_by_task"][task["task_id"]] / 1000 > limit
                )
        latency_diagnostic[name] = {
            "bounded_texts": len(bounded),
            "extractor_alone_exceeds_deadline_texts": sum(bounded),
            "fraction": sum(bounded) / len(bounded) if bounded else None,
            "kind": "synchronous_uncached_inference_deadline_lower_bound",
            "queue_feedback_simulated": False,
            "latencies_from_semantic_run_with_method_specific_hardware": True,
        }
    summary["cached_latency_diagnostic"] = latency_diagnostic
    write_json_atomic(OUT / f"comparison.{args.tag}.json", summary)
    write_json_atomic(
        OUT / f"projection_audit.{args.tag}.json",
        {
            "validation_fingerprint": shared.metadata["validation_fingerprint"],
            "decision_signature_fields": [
                "allowed_tiers",
                "max_latency_s",
                "min_success_probability",
                "min_accuracy",
                "fixed_confidence",
            ],
            "cases": projection_cases,
            "raw_annotations_changed": False,
        },
    )
    with (OUT / f"comparison.{args.tag}.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["preview_noise", "condition", *METRICS])
        for noise, regime in summary["regimes"].items():
            for name, entry in regime["rows"].items():
                writer.writerow([noise, name, *[entry[m]["mean"] for m in METRICS]])
    print(
        "Verified common data, policy weights, five seeds, physical episodes "
        "and equivalent-input outcomes."
    )


if __name__ == "__main__":
    main()
