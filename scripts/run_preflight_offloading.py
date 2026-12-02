"""Evaluate the six frozen extractors with shared, newly trained PPO policies."""

from __future__ import annotations

import argparse
import dataclasses
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sb3_contrib import MaskablePPO
from stable_baselines3.common.callbacks import BaseCallback

from task_offloading.env import ScenarioPoolEnv
from task_offloading.experiment_config import (
    ENERGY_REFERENCE_J,
    LATENCY_REFERENCE_S,
    PPO_HYPERPARAMETERS,
)
from task_offloading.policies import fixed_target, greedy, random_valid
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.offloading_preflight import (
    decision_requirements,
    fingerprint,
    load_beliefs,
    physical_fingerprint,
    with_beliefs,
)
from task_offloading.semantic.preflight_data import load_preflight_data
from task_offloading.sim import PhysicsConfig
from task_offloading.sim.trace_hybrid import (
    HybridConfig,
    PhysicalPools,
    SemanticItem,
    build_episode,
    load_nep_layer,
)

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261202
OUT = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight/offloading"


class TrainingProgress(BaseCallback):
    def _on_step(self) -> bool:
        if self.num_timesteps % 10_000 == 0:
            print(f"training_step={self.num_timesteps}", flush=True)
        return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="full_20261202")
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--timesteps", type=int, default=150_000)
    parser.add_argument("--train-episodes", type=int, default=400)
    parser.add_argument("--test-episodes", type=int, default=60)
    parser.add_argument("--noise", default="0,0.5")
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--seed-index", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.seed_index is not None and not 0 <= args.seed_index < args.seeds:
        raise ValueError("seed index is outside the requested seed set")
    if not args.tag or any(
        c not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for c in args.tag
    ):
        raise ValueError("unsafe run tag")
    if min(args.seeds, args.timesteps, args.train_episodes, args.test_episodes) < 1:
        raise ValueError("run counts must be positive")
    torch.set_num_threads(args.threads)
    spec = importlib.util.spec_from_file_location(
        "preflight_legacy_evaluation", ROOT / "scripts/run_offloading_experiment.py"
    )
    assert spec and spec.loader
    evaluator = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = evaluator
    spec.loader.exec_module(evaluator)
    shared = load_preflight_data(ROOT)
    beliefs, bridge = load_beliefs(ROOT, shared)
    pool_path = ROOT / "artifacts/preflight_offloading/physical_pools.pkl"
    pool_manifest = load_json_object(pool_path.with_suffix(".manifest.json"))
    if sha256(pool_path) != pool_manifest["pool_sha256"]:
        raise ValueError("physical pool checksum differs from source manifest")
    with pool_path.open("rb") as handle:
        pools: PhysicalPools = pickle.load(handle)
    nep = load_nep_layer(ROOT / "configs/data_profiles/nep_quantiles_v1.json")
    config = HybridConfig(
        nep_percentiles=nep["nep_percentiles"],
        nep_edge_load_quantiles=nep["nep_edge_load_quantiles"],
        nep_rtt_ms_quantiles=nep["nep_rtt_ms_quantiles"],
    )
    train_items = [
        SemanticItem(task["task_id"], req, req)
        for task, annotation in zip(
            shared.train_tasks, shared.train_labels, strict=True
        )
        for req in (decision_requirements(annotation),)
    ]
    eval_items = [
        SemanticItem(key, value, value)
        for key, value in sorted(beliefs["reference"].items())
    ]
    rng = np.random.default_rng(SEED)
    train = tuple(
        build_episode(
            rng=rng,
            pools=pools,
            windows=pools.train_windows,
            semantic_items=train_items,
            config=config,
        )[0]
        for _ in range(args.train_episodes)
    )
    rng = np.random.default_rng(SEED + 1)
    base = [
        build_episode(
            rng=rng,
            pools=pools,
            windows=pools.test_windows,
            semantic_items=eval_items,
            config=config,
        )
        for _ in range(args.test_episodes)
    ]
    used = {task_id for _, task_ids in base for task_id in task_ids}
    if args.test_episodes >= 60 and used != set(beliefs["reference"]):
        raise ValueError("not all 59 human-reference texts were evaluated")
    physical_ids = [physical_fingerprint(scenario) for scenario, _ in base]
    scenarios = {
        name: [with_beliefs(scenario, task_ids, source) for scenario, task_ids in base]
        for name, source in beliefs.items()
    }
    if any(
        [physical_fingerprint(s) for s in items] != physical_ids
        for items in scenarios.values()
    ):
        raise ValueError("physical tasks, true labels or exogenous events differ")
    physics = PhysicsConfig(
        latency_reference_s=LATENCY_REFERENCE_S, energy_reference_j=ENERGY_REFERENCE_J
    )
    contract = {
        "data_contract": shared.metadata,
        "bridge": bridge,
        "physical_pool_sources": pool_manifest["sources"],
        "training_episodes_fingerprint": fingerprint(
            [physical_fingerprint(s) for s in train]
        ),
        "evaluation_episode_fingerprints": physical_ids,
        "evaluation_task_ids": [ids for _, ids in base],
        "ppo_hyperparameters": PPO_HYPERPARAMETERS,
        "cpu_threads": args.threads,
        "ppo_steps_requested": args.timesteps,
        "ppo_seeds": args.seeds,
        "preview_noise_regimes": [float(s) for s in args.noise.split(",")],
        "test_episodes": args.test_episodes,
        "tasks_per_episode": 64,
        "policy_training_labels": "construction_reference_only_no_evaluation_labels",
        "same_policy_weights_for_every_extractor_within_condition_seed": True,
        "semantic_extractors_retrained_here": False,
        "extractor_training_seed_repetitions": 1,
        "semantic_inference_latency_is_not_in_physical_latency": True,
        "development_evaluation_not_independent_test": True,
        "code_sha256": {
            p: sha256(ROOT / p)
            for p in (
                "scripts/run_preflight_offloading.py",
                "scripts/run_offloading_experiment.py",
                "src/task_offloading/semantic/offloading_preflight.py",
                "src/task_offloading/env/__init__.py",
                "src/task_offloading/sim/trace_hybrid.py",
            )
        },
    }
    digest = fingerprint(contract)
    result_path = OUT / f"results.{args.tag}.json"
    checkpoint_dir = ROOT / "artifacts/preflight_offloading" / args.tag
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    if args.seed_index is not None:
        result_path = checkpoint_dir / f"results.seed{args.seed_index}.json"
    result: dict[str, Any] = {
        "status": "running",
        "contract": contract,
        "contract_fingerprint": digest,
        "regimes": {},
    }
    if args.resume and result_path.exists():
        result = load_json_object(result_path)
        if result["contract_fingerprint"] != digest:
            raise ValueError("refusing to resume a different run contract")
    write_json_atomic(result_path, result)
    for noise in contract["preview_noise_regimes"]:
        regime = result["regimes"].setdefault(str(noise), {"baselines": {}, "ppo": {}})
        for name, items in scenarios.items():
            key = f"greedy[{name}]"
            if key not in regime["baselines"]:
                regime["baselines"][key] = evaluator._run(
                    items,
                    lambda env, _obs: greedy(semantic=True)(env),
                    physics=physics,
                    semantic_observation=True,
                    noise=noise,
                )
                print(
                    f"noise={noise} {key} "
                    f"success={regime['baselines'][key]['success_rate']:.4f}",
                    flush=True,
                )
                write_json_atomic(result_path, result)
        off_physics = dataclasses.replace(physics, mask_semantic_permissions=False)
        for label, policy in (
            ("greedy_no_semantic", greedy(semantic=False)),
            ("always_local", fixed_target("local")),
            ("always_edge_0", fixed_target("edge_0")),
            ("always_cloud", fixed_target("cloud")),
            ("random_valid", random_valid(SEED)),
        ):
            if label not in regime["baselines"]:
                regime["baselines"][label] = evaluator._run(
                    scenarios["reference"],
                    lambda env, _obs, p=policy: p(env),
                    physics=off_physics,
                    semantic_observation=False,
                    noise=noise,
                )
                write_json_atomic(result_path, result)
        for condition, semantic, masked in (
            ("ppo_semantic", True, True),
            ("ppo_no_semantic", False, False),
            ("ppo_semantic_penalty", True, False),
        ):
            current_physics = physics if masked else off_physics
            eval_sets = scenarios if semantic else {"reference": scenarios["reference"]}
            selected_seeds = (
                range(args.seeds) if args.seed_index is None else (args.seed_index,)
            )
            for seed in selected_seeds:
                keys = [f"{condition}[{name}]" for name in eval_sets]
                if all(
                    any(run["seed"] == seed for run in regime["ppo"].get(key, []))
                    for key in keys
                ):
                    continue
                checkpoint = checkpoint_dir / f"noise{noise}_{condition}_seed{seed}.zip"
                sidecar = checkpoint.with_suffix(".manifest.json")
                env = ScenarioPoolEnv(
                    train,
                    current_physics,
                    semantic_observation=semantic,
                    preview_noise_sigma=noise,
                    noise_seed=SEED,
                )
                started = time.perf_counter()
                if args.resume and checkpoint.exists() and sidecar.exists():
                    saved = load_json_object(sidecar)
                    if (
                        saved["contract_fingerprint"] != digest
                        or saved["timesteps"] < args.timesteps
                    ):
                        raise ValueError(
                            "checkpoint is incomplete or from another contract"
                        )
                    model = MaskablePPO.load(checkpoint, env=env, device="cpu")
                else:
                    print(
                        f"TRAIN noise={noise} {condition} seed={seed} "
                        f"steps={args.timesteps}",
                        flush=True,
                    )
                    model = MaskablePPO(
                        "MultiInputPolicy",
                        env,
                        seed=seed,
                        verbose=0,
                        device="cpu",
                        **PPO_HYPERPARAMETERS,
                    )
                    model.learn(
                        total_timesteps=args.timesteps, callback=TrainingProgress()
                    )
                    model.save(checkpoint)
                    write_json_atomic(
                        sidecar,
                        {
                            "contract_fingerprint": digest,
                            "timesteps": model.num_timesteps,
                        },
                    )
                for name, items in eval_sets.items():
                    key = f"{condition}[{name}]"
                    if any(run["seed"] == seed for run in regime["ppo"].get(key, [])):
                        continue

                    def choose(env: Any, obs: Any, active_model: Any = model) -> int:
                        action, _ = active_model.predict(
                            obs, deterministic=True, action_masks=env.action_masks()
                        )
                        return int(action)

                    scores = evaluator._run(
                        items,
                        choose,
                        physics=current_physics,
                        semantic_observation=semantic,
                        noise=noise,
                    )
                    scores.update(
                        seed=seed,
                        checkpoint_sha256=sha256(checkpoint),
                        elapsed_train_and_eval_seconds=time.perf_counter() - started,
                    )
                    regime["ppo"].setdefault(key, []).append(scores)
                    print(
                        f"DONE noise={noise} {key} seed={seed} "
                        f"success={scores['success_rate']:.4f}",
                        flush=True,
                    )
                    write_json_atomic(result_path, result)
                env.close()
        print(f"Completed noise regime {noise}", flush=True)
    result["status"] = (
        "complete_seed_shard"
        if args.seed_index is not None
        else (
            "complete_development_offloading"
            if args.seeds == 5
            and args.timesteps >= 150_000
            and args.test_episodes == 60
            else "smoke_only"
        )
    )
    write_json_atomic(result_path, result)
    print(result["status"], flush=True)


if __name__ == "__main__":
    main()
