"""Replay measured Qwen workflow contracts through the shared MEC simulator."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np
import torch
from sb3_contrib import MaskablePPO

from run_workflow_rl_comparison import (
    FIXED_CLOUD_GHZ,
    FixedNetworkResourcePolicy,
    FixedNetworkResourceScores,
    WorkflowEnv,
    WorkflowSimulator,
    fixed_network_scenario,
    make_sim,
    summarize_outcomes,
    write_json_atomic,
)
from task_offloading.domain import ExecutionTier
from task_offloading.semantic.workflow_contract import ContractStatus, WorkflowIntent
from task_offloading.sim.workflow import Stage, StageKind


def decode(payload):
    try:
        return WorkflowIntent.from_prediction(payload)
    except (ValueError, TypeError):
        return None


def select_requests(prediction_dir, data_file):
    metrics = json.loads((prediction_dir / "results.json").read_text(encoding="utf-8"))
    if hashlib.sha256(data_file.read_bytes()).hexdigest() != metrics["data_sha256"]:
        raise ValueError("Qwen prediction file belongs to a different text split")
    texts = {
        row["id"]: row for row in (
            json.loads(line) for line in data_file.read_text(encoding="utf-8").splitlines()
        )
    }
    predictions = json.loads((prediction_dir / "predictions.json").read_text(encoding="utf-8"))
    if len(predictions) != len(texts) or len({row["id"] for row in predictions}) != len(texts):
        raise ValueError("Qwen predictions must cover every text exactly once")
    groups = defaultdict(list)
    abstention = {"expected_abstentions": 0, "correct_abstentions": 0,
                  "unsupported_admitted": 0, "supported_requests": 0,
                  "supported_admitted": 0}
    for row in predictions:
        if row["reference"] != texts[row["id"]]["label"]:
            raise ValueError("Qwen reference differs from the labeled request")
        truth = WorkflowIntent.from_prediction(row["reference"])
        predicted = decode(row["prediction"])
        admitted = predicted is not None and predicted.status is ContractStatus.SUPPORTED
        if truth.status is ContractStatus.SUPPORTED:
            abstention["supported_requests"] += 1
            abstention["supported_admitted"] += int(admitted)
            key = (truth.stage_plan, truth.base_tiers, truth.verified_tiers)
            groups[key].append(row)
        else:
            abstention["expected_abstentions"] += 1
            abstention["correct_abstentions"] += int(not admitted)
            abstention["unsupported_admitted"] += int(admitted)
    if len(groups) != 6 or min(map(len, groups.values())) < 350:
        raise ValueError("Expected six supported classes with at least 350 requests each")
    rng = random.Random(20261229)
    # Balanced by contract type, without consulting prediction correctness.
    selected = [row for group in groups.values() for row in rng.sample(group, 350)]
    rng.shuffle(selected)
    return selected, abstention


def build_cases(selected):
    cases = []
    for index, (load, verifier) in enumerate(product(
        (0.3, 0.5, 1.0, 1.5, 2.5, 3.0, 4.0),
        ("all_pass", "honest_mixed", "false_approval"),
    )):
        seed = 160000000000000 + index
        physical, templates, events = fixed_network_scenario(
            (100, FIXED_CLOUD_GHZ, 1.8, verifier), seed, offered_load=load,
        )
        rng = random.Random(seed + 1)
        truths, beliefs, blocked, ids = [], {}, set(), []
        for template, request in zip(templates, selected[index*100:(index+1)*100], strict=True):
            truth = WorkflowIntent.from_prediction(request["reference"])
            local = frozenset({ExecutionTier.DEVICE})
            final = replace(template.stages[-1], base_tiers=local, verified_tiers=local)
            if len(truth.stage_plan) == 3:
                stages = (
                    Stage(StageKind.TRANSFORM, rng.uniform(20e6, 80e6)),
                    Stage(StageKind.VERIFY, rng.uniform(5e6, 20e6)),
                    final,
                )
            else:
                stages = (final,)
            # Workload characteristics are supplied by the simulation. The
            # semantic outputs supply only permissions, plan and deadline.
            neutral = replace(template, stages=stages, deadline_s=1.0)
            actual = truth.bind_for_evaluation(neutral)
            truths.append(actual)
            ids.append(request["id"])
            prediction = decode(request["prediction"])
            try:
                if prediction is None:
                    raise ValueError("malformed prediction")
                beliefs[actual.workflow_id] = prediction.bind_for_evaluation(neutral)
            except ValueError:
                blocked.add(actual.workflow_id)
                beliefs[actual.workflow_id] = neutral
        cases.append((load, verifier, seed, physical, tuple(truths), events, beliefs, blocked, ids))
    return cases


def greedy_action(env, deferred):
    sim = env.sim
    while True:
        actions = tuple(a for a in sim.actions() if a.workflow_id not in deferred)
        if not actions:
            return env.wait_index
        key = min(
            {a.workflow_id for a in actions},
            key=lambda k: (sim.beliefs[k].arrival_s + sim.beliefs[k].deadline_s, k),
        )
        flow = sim.beliefs[key]
        deadline = flow.arrival_s + flow.deadline_s

        def rank(outcome, finish):
            late = finish > deadline
            cost = ((finish, outcome.device_energy_j) if late
                    else (outcome.device_energy_j, finish))
            return (not outcome.completed, late, *cost)

        previews = {a: sim.preview(a) for a in actions if a.workflow_id == key}
        chosen = min(previews, key=lambda a: (
            *rank(previews[a], sim.now_s + previews[a].total_latency_s),
            a.target.target_id, a.slices,
        ))
        immediate = rank(previews[chosen], sim.now_s + previews[chosen].total_latency_s)
        if any(rank(p.outcome, p.finish_s) < immediate
               for p in sim.preview_released_cpu(key)):
            deferred.add(key)
            continue
        return env.dispatch_indices[chosen]


def evaluate_policy(method, seed, checkpoints, cases, output, conditions):
    torch.set_num_threads(1)
    env = WorkflowEnv(partial(
        make_sim, count=100, multilevel=True, diverse=True, expanded=True,
        fixed_topology=True,
    ), structured=True)
    if method in {"ppo", "dqn"}:
        folder = checkpoints / f"seed_{seed:02d}"
        if not folder.is_dir():
            folder = checkpoints
    if method == "ppo":
        model = MaskablePPO(FixedNetworkResourcePolicy, env, device="cpu", n_steps=512)
        with zipfile.ZipFile(folder / f"ppo_{seed}.zip") as z:
            model.policy.load_state_dict(torch.load(
                io.BytesIO(z.read("policy.pth")), map_location="cpu", weights_only=True
            ))
    elif method == "dqn":
        model = FixedNetworkResourceScores(len(env.workflow_ids), env.workflow_feature_width)
        model.load_state_dict(torch.load(
            folder / f"dqn_{seed}.pt",
            map_location="cpu", weights_only=True,
        ))
        model.eval()
    records = []
    for load, verifier, scenario_seed, physical, flows, events, beliefs, blocked, ids in cases:
        for condition in conditions:
            predicted = condition == "qwen_contract"
            sim = WorkflowSimulator(
                physical, flows, verification=events, beliefs=beliefs if predicted else None
            )
            obs = env.start_scenario(sim)
            deferred = set()
            started = time.perf_counter()
            forced = 0
            while not sim.done:
                reject = next((key for key in env.workflow_ids if
                               predicted and key in blocked and sim.ready(key)), None)
                now = sim.now_s
                if reject is not None:
                    action = env.wait_index + 1 + env.workflow_ids.index(reject)
                    forced += 1
                elif method == "greedy":
                    action = greedy_action(env, deferred)
                elif method == "ppo":
                    action = int(model.predict(
                        obs, action_masks=env.action_masks(), deterministic=True
                    )[0])
                else:
                    with torch.no_grad():
                        scores = model(torch.as_tensor(obs)).numpy()
                    action = int(np.argmax(np.where(env.action_masks(), scores, -np.inf)))
                obs, _, _, _, _ = env.step(action)
                if sim.now_s != now:
                    deferred.clear()
            result = summarize_outcomes(sim.results())
            records.append({
                "scenario_seed": scenario_seed, "offered_load": load, "verifier": verifier,
                "condition": condition, "rejected_by_validation": forced,
                "wall_seconds": time.perf_counter() - started, **result,
            })
        write_json_atomic(output / f"{method}_seed_{seed:02d}.json", records)
    print(f"Pipeline {method} seed {seed} complete: {len(records)} evaluations", flush=True)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--ppo-run", type=Path)
    parser.add_argument("--dqn-run", type=Path)
    parser.add_argument("--dqn-seed-zero-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--condition", choices=("both", "qwen_contract"), default="both")
    parser.add_argument("--methods", nargs="+", choices=("greedy", "ppo", "dqn"),
                        default=["greedy", "ppo", "dqn"])
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(5)))
    args = parser.parse_args()
    if "ppo" in args.methods and args.ppo_run is None:
        parser.error("--ppo-run is required when evaluating PPO")
    if "dqn" in args.methods and args.dqn_run is None:
        parser.error("--dqn-run is required when evaluating DQN")
    if len(set(args.methods)) != len(args.methods) or len(set(args.seeds)) != len(args.seeds):
        parser.error("methods and seeds must be unique")
    conditions = ("reference_contract", "qwen_contract") if args.condition == "both" else ("qwen_contract",)
    args.output.mkdir(parents=True)
    requests, abstention = select_requests(args.predictions, args.data)
    cases = build_cases(requests)
    policy_configs = {}
    if "greedy" in args.methods:
        policy_configs["greedy"] = {
            "policy": "Energy Greedy + Wait",
            "training_strategy": [],
        }
    for method, name, run in (
        ("ppo", "Maskable PPO", args.ppo_run),
        ("dqn", "Double DQN", args.dqn_run),
    ):
        if method not in args.methods:
            continue
        trained = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        parameters = dict(trained["parameters"])
        if method == "dqn":
            parameters.update(trained.get("dqn_training_overrides") or {})
        strategies = [
            label for key, label in (
                ("curriculum", "Curriculum Learning"),
                ("hard_sampling", "Hard Sampling"),
                ("prioritized_level_replay", "Prioritized Level Replay"),
                ("prioritized_experience_replay", "Prioritized Experience Replay"),
                ("urgent_shaping", "Deadline-aware Reward Shaping"),
            ) if parameters.get(key)
        ]
        policy_configs[method] = {"policy": name, "training_strategy": strategies}
    # The same reference/prediction pairs are used for every policy and seed.
    write_json_atomic(args.output / "manifest.json", {
        "status": "offline_qwen_prediction_replay",
        "predictions": str(args.predictions),
        "supported_tasks": len(requests), "episodes": len(cases),
        "ppo_run": str(args.ppo_run) if args.ppo_run else None,
        "dqn_run": str(args.dqn_run) if args.dqn_run else None,
        "dqn_seed_zero_run": str(args.dqn_seed_zero_run) if args.dqn_seed_zero_run else None,
        "seeds": args.seeds,
        "policy_configurations": policy_configs,
        "semantic_conditions": {
            "reference_contract": "Reference workflow contract",
            "qwen_contract": "Qwen3-8B QLoRA workflow contract",
        },
        "evaluated_conditions": conditions,
        "shared_mechanisms": ["Conditional Permission", "Dynamic CPU Allocation", "Wait"],
        "scenario_ids": [{"seed": case[2], "request_ids": case[-1]} for case in cases],
        "abstention": abstention,
        "live_inference_latency_included": False,
    })
    jobs = [("greedy", 0, None)] if "greedy" in args.methods else []
    jobs += [
        (method, seed, args.dqn_seed_zero_run
         if method == "dqn" and seed == 0 and args.dqn_seed_zero_run else run)
        for method, run in (("ppo", args.ppo_run), ("dqn", args.dqn_run))
        if method in args.methods
        for seed in args.seeds
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(evaluate_policy, m, s, r, cases, args.output, conditions)
                   for m, s, r in jobs]
        for future in as_completed(futures):
            future.result()
    print("All semantic pipeline evaluations completed.", flush=True)


if __name__ == "__main__":
    main()
