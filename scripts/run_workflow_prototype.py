"""Reproduce the small synthetic Q2-Q4 mechanism controls on CPU."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from random import Random
from typing import Any

from task_offloading.domain import (
    DeviceSpec,
    DeviceState,
    ExecutionTier,
    LinkMetrics,
    ServerSpec,
    ServerState,
    SystemState,
    TargetLink,
)
from task_offloading.sim.workflow import (
    LOCAL,
    Dispatch,
    PermissionMode,
    Stage,
    StageKind,
    VerificationEvent,
    Workflow,
    WorkflowResult,
    WorkflowSimulator,
)

REMOTE = frozenset({ExecutionTier.CLOUD})
EXPANDED = LOCAL | REMOTE


def physical(count: int) -> SystemState:
    return SystemState(
        0,
        tuple(
            DeviceState(DeviceSpec(f"d{i}", 1e9, 1e-28, 0.1, 0.1, 0.05), 100)
            for i in range(count)
        ),
        (
            ServerState(
                ServerSpec("cloud", ExecutionTier.CLOUD, 8e9, backhaul_rate_bps=1e9)
            ),
        ),
        (TargetLink("cloud", LinkMetrics(1e9, 1e9, 20, 10, 40)),),
    )


def conditional() -> tuple[Workflow, ...]:
    stages = (
        Stage(StageKind.TRANSFORM, 50e6),
        Stage(StageKind.VERIFY, 10e6),
        Stage(StageKind.COMPUTE, 400e6, 1e6, 1e5, LOCAL, EXPANDED),
    )
    return (Workflow("camera", "d0", 0, 0.2, stages),)


def capacity() -> tuple[Workflow, ...]:
    stage = Stage(StageKind.COMPUTE, 400e6, base_tiers=REMOTE, verified_tiers=REMOTE)
    return (
        Workflow("urgent", "d0", 0, 0.075, (stage,)),
        Workflow("normal", "d1", 0, 0.2, (stage,)),
    )


def greedy(sim: WorkflowSimulator, *, energy_weight: float = 0.0) -> Dispatch:
    def rank(action: Dispatch) -> tuple[int, float, float, str, str, int]:
        workflow = sim.beliefs[action.workflow_id]
        preview = sim.preview(action)
        slack = workflow.arrival_s + workflow.deadline_s - sim.now_s
        cost = preview.total_latency_s + energy_weight * preview.device_energy_j
        return (
            int(not preview.completed or preview.total_latency_s > slack),
            slack,
            cost,
            action.workflow_id,
            action.target.target_id,
            action.slices,
        )

    return min(sim.actions(), key=rank)


def run(
    sim: WorkflowSimulator, method: str, seed: int = 0
) -> tuple[WorkflowResult, ...]:
    rng = Random(seed)
    while not sim.done:
        actions = sim.actions()
        if actions:
            if method == "valid_random":
                action = rng.choice(actions)
            else:
                action = greedy(
                    sim, energy_weight=1.0 if method == "energy_greedy" else 0.0
                )
            sim.dispatch(action)
        elif sim.next_event_s() is not None:
            sim.wait()
        else:
            for workflow_id in sim.workflows:
                if sim.ready(workflow_id):
                    sim.reject(workflow_id)
    return sim.results()


def score(rows: tuple[WorkflowResult, ...]) -> tuple[int, int, int, float, float]:
    return (
        -sum(row.hard_violation for row in rows),
        sum(row.success for row in rows),
        sum(row.completed for row in rows),
        -sum(row.latency_s for row in rows),
        -sum(row.energy_j for row in rows),
    )


def exact_oracle(sim: WorkflowSimulator) -> tuple[WorkflowResult, ...]:
    """Exhaust small trees with the same transitions; oracle sees event outcomes."""
    if sim.done:
        return sim.results()
    children = []
    for action in sim.actions():
        child = deepcopy(sim)
        child.dispatch(action)
        children.append(child)
    if sim.next_event_s() is not None:
        child = deepcopy(sim)
        child.wait()
        children.append(child)
    for workflow_id in sim.workflows:
        if sim.ready(workflow_id):
            child = deepcopy(sim)
            child.reject(workflow_id)
            children.append(child)
    return max((exact_oracle(child) for child in children), key=score)


def evaluate() -> dict[str, object]:
    rows = []
    for case, workflows, event in (
        ("verified", conditional(), VerificationEvent(True, True)),
        ("verification_failed", conditional(), VerificationEvent(False, False)),
        ("false_approval", conditional(), VerificationEvent(False, True)),
        ("shared_capacity", capacity(), VerificationEvent()),
    ):
        for mode in PermissionMode:
            for dynamic in (False, True):
                for method in (
                    "deadline_greedy",
                    "energy_greedy",
                    "valid_random",
                    "exact_oracle",
                ):
                    sim = WorkflowSimulator(
                        physical(len(workflows)),
                        workflows,
                        verification={"camera": event},
                        mode=mode,
                        dynamic_cpu=dynamic,
                    )
                    results = (
                        exact_oracle(sim)
                        if method == "exact_oracle"
                        else run(sim, method)
                    )
                    rows.append(
                        {
                            "case": case,
                            "mode": mode.value,
                            "dynamic_cpu": dynamic,
                            "policy": method,
                            "workflows": [asdict(r) for r in results],
                            "success_rate": sum(r.success for r in results)
                            / len(results),
                            "hard_violation_rate": sum(
                                r.hard_violation for r in results
                            )
                            / len(results),
                            "mean_latency_ms": 1000
                            * sum(r.latency_s for r in results)
                            / len(results),
                            "mean_device_energy_mj": 1000
                            * sum(r.energy_j for r in results)
                            / len(results),
                        }
                    )
    return {
        "status": "synthetic_development_mechanism_check",
        "human_test": False,
        "future_aware_oracle": True,
        "random_seed": 0,
        "rows": rows,
    }


def smoke_ppo(output: Path) -> dict[str, object]:
    """Exercise the Gym mask/rollout path, using synthetic development only."""
    import torch
    from sb3_contrib import MaskablePPO

    from task_offloading.env.workflow import WorkflowEnv

    torch.set_num_threads(1)

    def factory(seed: int) -> WorkflowSimulator:
        rng = Random(seed)
        camera = conditional()[0]
        camera = replace(camera, deadline_s=rng.uniform(0.15, 0.3))
        normal = capacity()[1]
        normal = replace(normal, deadline_s=rng.uniform(0.075, 0.25))
        passed = rng.random() < 0.8
        return WorkflowSimulator(
            physical(2),
            (camera, normal),
            verification={"camera": VerificationEvent(passed, passed)},
        )

    env = WorkflowEnv(factory)
    model = MaskablePPO(
        "MlpPolicy",
        env,
        device="cpu",
        seed=20261225,
        n_steps=128,
        batch_size=32,
        n_epochs=4,
        verbose=0,
    )
    model.learn(total_timesteps=1024)
    model.save(output.parent / "maskable_ppo_smoke")
    successes = violations = decisions = 0
    greedy_successes = greedy_violations = 0
    action_counts: dict[str, int] = {}
    for seed in range(20):
        observation, _ = env.reset(seed=10000 + seed)
        terminated = False
        while not terminated:
            action, _ = model.predict(
                observation, action_masks=env.action_masks(), deterministic=True
            )
            index = int(action)
            if index < env.wait_index:
                dispatch = env.dispatches[index]
                label = f"{dispatch.target.target_id}:{dispatch.slices}"
            elif index == env.wait_index:
                label = "wait"
            else:
                label = "reject"
            action_counts[label] = action_counts.get(label, 0) + 1
            observation, _, terminated, _, info = env.step(index)
            decisions += 1
        results = info["workflow_results"]
        successes += sum(row.success for row in results)
        violations += sum(row.hard_violation for row in results)
        env.reset(seed=10000 + seed)
        greedy_rows = run(env.sim, "deadline_greedy")
        greedy_successes += sum(row.success for row in greedy_rows)
        greedy_violations += sum(row.hard_violation for row in greedy_rows)
    env.close()
    return {
        "status": "smoke_only",
        "training_steps": model.num_timesteps,
        "training_seed": 20261225,
        "evaluation_episodes": 20,
        "evaluation_workflows": 40,
        "successes": successes,
        "hard_violations": violations,
        "evaluation_decisions": decisions,
        "action_counts": action_counts,
        "paired_greedy_successes": greedy_successes,
        "paired_greedy_hard_violations": greedy_violations,
    }


CPU_METHODS = ("edf_fixed", "edf_dynamic", "edf_adaptive", "fifo_fixed", "fifo_dynamic")


def cpu_scenario(
    cell: tuple[int, float, float, float],
    seed: int,
) -> tuple[SystemState, tuple[Workflow, ...]]:
    """Independent synthetic episodes; workload units and generation are explicit."""
    count, capacity_ghz, deadline_factor, offered_load = cell
    rng = Random(seed)
    state = physical(count)
    server = state.servers[0]
    state = replace(
        state,
        servers=(
            replace(
                server,
                spec=replace(
                    server.spec,
                    cpu_hz=capacity_ghz * 1e9,
                ),
            ),
        ),
    )
    link = replace(
        state.links[0].metrics,
        uplink_rate_bps=rng.uniform(100e6, 1e9),
        downlink_rate_bps=rng.uniform(100e6, 1e9),
    )
    state = replace(state, links=(replace(state.links[0], metrics=link),))
    # Median 400 Mcycle with log-normal heterogeneity. Offered load refers
    # to CPU work only; whole-stage reservations also include network time.
    mean_cycles = 400e6 * math.exp(0.6**2 / 2)
    mean_interarrival = mean_cycles / (capacity_ghz * 1e9 * offered_load)
    workflows = []
    arrival = 0.0
    for index in range(count):
        cycles = rng.lognormvariate(math.log(400e6), 0.6)
        input_bits = rng.uniform(0.1e6, 2e6)
        output_bits = input_bits * rng.uniform(0.02, 0.2)
        full_time = (
            cycles / (capacity_ghz * 1e9)
            + input_bits / link.uplink_rate_bps
            + output_bits / link.downlink_rate_bps
            + (input_bits + output_bits) / 1e9
        )
        deadline = full_time * deadline_factor * rng.uniform(0.8, 1.2)
        if index:
            arrival += rng.expovariate(1 / mean_interarrival)
        stage = Stage(
            StageKind.COMPUTE, cycles, input_bits, output_bits, REMOTE, REMOTE
        )
        workflows.append(
            Workflow(f"job{index:02d}", f"d{index}", arrival, deadline, (stage,))
        )
    return state, tuple(workflows)


def run_cpu_method(
    state: SystemState,
    workflows: tuple[Workflow, ...],
    method: str,
) -> dict[str, Any]:
    sim = WorkflowSimulator(state, workflows, dynamic_cpu=not method.endswith("fixed"))
    reserved_slice_seconds = 0.0
    dispatch_count = full_count = 0
    started = time.perf_counter()
    while not sim.done:
        actions = sim.actions()
        if actions:

            def priority(action: Dispatch) -> tuple[float, str]:
                flow = sim.beliefs[action.workflow_id]
                first = flow.arrival_s
                if method.startswith("edf"):
                    first += flow.deadline_s
                return first, flow.workflow_id

            workflow_id = min(actions, key=priority).workflow_id
            candidates = [a for a in actions if a.workflow_id == workflow_id]
            chosen = max(candidates, key=lambda a: a.slices)
            if method == "edf_adaptive":
                flow = sim.beliefs[workflow_id]
                for action in candidates:
                    finish = sim.now_s + sim.preview(action).total_latency_s
                    if finish <= flow.arrival_s + flow.deadline_s:
                        chosen = action
                        break
            sim.dispatch(chosen)
            dispatch_count += 1
            full_count += int(chosen.slices == 2)
        else:
            next_time = sim.next_event_s()
            if next_time is None:
                raise RuntimeError("CPU benchmark stalled")
            used = sim.cpu.slices - sim.cpu.available("cloud")
            if not 0 <= used <= sim.cpu.slices:
                raise AssertionError("shared CPU capacity exceeded")
            reserved_slice_seconds += used * (next_time - sim.now_s)
            sim.wait()
    rows = sim.results()
    if sim.cpu.available("cloud") != sim.cpu.slices:
        raise AssertionError("CPU reservation leaked")
    return {
        "method": method,
        "tasks": len(rows),
        "successes": sum(r.success for r in rows),
        "hard_violations": sum(r.hard_violation for r in rows),
        "deadline_misses": sum(r.deadline_missed for r in rows),
        "completed": sum(r.completed for r in rows),
        "mean_latency_ms": 1000 * sum(r.latency_s for r in rows) / len(rows),
        "mean_device_energy_mj": 1000 * sum(r.energy_j for r in rows) / len(rows),
        "reserved_cpu_utilization": reserved_slice_seconds
        / (sim.now_s * sim.cpu.slices),
        "full_slice_dispatches": full_count,
        "dispatches": dispatch_count,
        "wall_seconds": time.perf_counter() - started,
        "workflow_outcomes": [asdict(row) for row in rows],
    }


def cpu_cell(
    job: tuple[int, tuple[int, int, float, float], int, str],
) -> dict[str, Any]:
    cell_index, cell, episodes, folder = job
    path = Path(folder) / f"cell_{cell_index:02d}.json"
    rows = []
    scenarios = []
    fingerprints = []
    for episode in range(episodes):
        seed = 202612250000 + cell_index * 100000 + episode
        state, workflows = cpu_scenario(cell, seed)
        payload = {
            "cell": cell,
            "seed": seed,
            "server_cpu_hz": state.servers[0].spec.cpu_hz,
            "link": asdict(state.links[0].metrics),
            "workflows": [
                {
                    "id": w.workflow_id,
                    "arrival_s": w.arrival_s,
                    "deadline_s": w.deadline_s,
                    "cycles": w.stages[0].compute_cycles,
                    "input_bits": w.stages[0].input_bits,
                    "output_bits": w.stages[0].output_bits,
                }
                for w in workflows
            ],
        }
        content = {k: v for k, v in payload.items() if k != "seed"}
        fingerprint = hashlib.sha256(
            json.dumps(content, sort_keys=True).encode()
        ).hexdigest()
        fingerprints.append(fingerprint)
        scenarios.append(payload | {"fingerprint": fingerprint})
        for method in CPU_METHODS:
            rows.append(
                {
                    "episode": episode,
                    "seed": seed,
                    "scenario_fingerprint": fingerprint,
                    **run_cpu_method(state, workflows, method),
                }
            )
    result = {
        "cell_index": cell_index,
        "cell": cell,
        "episodes": episodes,
        "scenario_fingerprints": fingerprints,
        "scenarios": scenarios,
        "rows": rows,
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result) + "\n", encoding="utf-8")
    temporary.replace(path)
    return {
        "cell_index": cell_index,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def cpu_benchmark(folder: Path, episodes: int, workers: int) -> None:
    import numpy as np

    if episodes < 1 or workers < 1:
        raise ValueError("episodes and workers must be positive")
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise FileExistsError(
            "use an empty output folder to preserve previous evidence"
        )
    cells = list(product((2, 8, 32), (4, 8, 16), (0.9, 1.8, 4.0), (0.5, 1.0, 2.0)))
    root = Path(__file__).resolve().parents[1]
    code_paths = (
        Path(__file__),
        root / "src/task_offloading/sim/workflow.py",
        root / "src/task_offloading/sim/cpu_allocation.py",
        root / "src/task_offloading/sim/core.py",
        root / "src/task_offloading/domain/models.py",
        root / "src/task_offloading/sim/config.py",
    )
    contract = {
        "status": "synthetic_cpu_development_benchmark",
        "cells": cells,
        "episodes_per_cell": episodes,
        "methods": CPU_METHODS,
        "generation_seed_base": 202612250000,
        "policy_training": False,
        "bootstrap_seed": 20261225,
        "bootstrap_repetitions": 2000,
        "primary_comparison": "edf_dynamic_minus_edf_fixed",
        "aggregation": (
            "equal cell and episode weights; paired stratified episode bootstrap"
        ),
        "data_origin": (
            "synthetic; one single-stage workflow per device; one cloud server"
        ),
        "cpu_slices": 2,
        "network_reservation": "whole stage including round trip",
        "dispatch_waiting_idle_energy_included": False,
        "failure_probability": 0.0,
        "code_sha256": {
            str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(
                p.read_bytes()
            ).hexdigest()
            for p in code_paths
        },
    }
    (folder / "contract.json").write_text(
        json.dumps(contract, indent=2) + "\n", encoding="utf-8"
    )
    started = time.perf_counter()
    files = []
    jobs = [(i, cell, episodes, str(folder)) for i, cell in enumerate(cells)]
    with ProcessPoolExecutor(max_workers=workers) as executor:
        pending = [executor.submit(cpu_cell, job) for job in jobs]
        for future in as_completed(pending):
            files.append(future.result())
            if len(files) % 9 == 0:
                print(
                    f"Completed {len(files)}/81 cells, "
                    f"elapsed {time.perf_counter() - started:.1f}s",
                    flush=True,
                )
    rng = np.random.default_rng(20261225)
    rates = {m: np.zeros((len(cells), episodes)) for m in CPU_METHODS}
    sums = {
        m: {
            "tasks": 0,
            "successes": 0,
            "hard_violations": 0,
            "completed": 0,
            "deadline_misses": 0,
            "latency_total_ms": 0.0,
            "energy_total_mj": 0.0,
            "utilization_sum": 0.0,
            "full_slice_dispatches": 0,
            "dispatches": 0,
        }
        for m in CPU_METHODS
    }
    fingerprints: set[str] = set()
    cell_summaries: list[dict[str, Any]] = []
    for cell_index, cell in enumerate(cells):
        data = json.loads((folder / f"cell_{cell_index:02d}.json").read_text())
        fingerprints.update(data["scenario_fingerprints"])
        for row in data["rows"]:
            method = row["method"]
            rates[method][cell_index, row["episode"]] = row["successes"] / row["tasks"]
            total = sums[method]
            for name in (
                "tasks",
                "successes",
                "hard_violations",
                "completed",
                "deadline_misses",
                "full_slice_dispatches",
                "dispatches",
            ):
                total[name] += row[name]
            total["latency_total_ms"] += row["mean_latency_ms"] * row["tasks"]
            total["energy_total_mj"] += row["mean_device_energy_mj"] * row["tasks"]
            total["utilization_sum"] += row["reserved_cpu_utilization"]
        cell_summaries.append(
            {
                "cell": cell,
                "success_rates": {
                    m: float(rates[m][cell_index].mean()) for m in CPU_METHODS
                },
            }
        )
    if len(fingerprints) != len(cells) * episodes:
        raise AssertionError("duplicated scenario content")
    comparisons = {}
    for method, baseline in (
        ("edf_dynamic", "edf_fixed"),
        ("edf_adaptive", "edf_fixed"),
        ("fifo_dynamic", "fifo_fixed"),
    ):
        difference = rates[method] - rates[baseline]
        bootstrap = np.zeros(2000)
        for index in range(len(cells)):
            draws = rng.integers(episodes, size=(2000, episodes))
            cell_bootstrap = difference[index, draws].mean(axis=1)
            bootstrap += cell_bootstrap / len(cells)
            cell_summaries[index].setdefault("paired_comparisons", {})[
                f"{method}_minus_{baseline}"
            ] = {
                "mean_difference_pp": 100 * float(difference[index].mean()),
                "marginal_95_ci_pp": [
                    100 * float(value)
                    for value in np.quantile(cell_bootstrap, (0.025, 0.975))
                ],
            }
        comparisons[f"{method}_minus_{baseline}"] = {
            "mean_difference_pp": 100 * float(difference.mean()),
            "marginal_95_ci_pp": [
                100 * float(value) for value in np.quantile(bootstrap, (0.025, 0.975))
            ],
            "cells_positive": int((difference.mean(axis=1) > 0).sum()),
            "cells_negative": int((difference.mean(axis=1) < 0).sum()),
            "per_task_count_difference_pp": {
                str(n): 100
                * float(
                    difference[[i for i, c in enumerate(cells) if c[0] == n]].mean()
                )
                for n in (2, 8, 32)
            },
        }
    for method, total in sums.items():
        total["micro_success_rate"] = total["successes"] / total["tasks"]
        total["macro_episode_success_rate"] = float(rates[method].mean())
        total["mean_latency_ms"] = total["latency_total_ms"] / total["tasks"]
        total["mean_device_energy_mj"] = total["energy_total_mj"] / total["tasks"]
        total["mean_reserved_cpu_utilization"] = total["utilization_sum"] / (
            len(cells) * episodes
        )
    summary = {
        "contract": contract,
        "unique_episodes": len(fingerprints),
        "elapsed_seconds": time.perf_counter() - started,
        "methods": sums,
        "paired_comparisons": comparisons,
        "cells": cell_summaries,
        "cell_files": sorted(files, key=lambda x: x["cell_index"]),
    }
    (folder / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {"episodes": len(fingerprints), "comparisons": comparisons}, indent=2
        ),
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/workflow_v1/prototype.json")
    )
    parser.add_argument("--ppo-smoke", action="store_true")
    parser.add_argument("--cpu-benchmark", action="store_true")
    parser.add_argument("--episodes-per-cell", type=int, default=100)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.cpu_benchmark:
        folder = (
            args.output
            if args.output != Path("artifacts/workflow_v1/prototype.json")
            else Path("artifacts/workflow_v1/cpu_benchmark")
        )
        cpu_benchmark(folder, args.episodes_per_cell, args.workers)
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = evaluate()
    if args.ppo_smoke:
        data["ppo_smoke"] = smoke_ppo(args.output)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
