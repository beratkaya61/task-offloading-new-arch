"""Evaluate saved fixed-topology policies on 42 balanced benchmark scenarios."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import torch
from sb3_contrib import MaskablePPO

from run_workflow_rl_comparison import (
    FixedNetworkResourcePolicy,
    FixedNetworkResourceScores,
    WorkflowEnv,
    WorkflowSimulator,
    fixed_network_scenario,
    make_sim,
    summarize_outcomes,
    write_json_atomic,
)


def select_scenarios(manifest):
    """Choose one verification regime per deadline/load pair, using episode zero."""
    cells = manifest["cells"]
    indices = [
        i for i in range(len(cells))
        if (i // 7) % 3 == ((i // 21) + i % 7) % 3
    ]
    if len(cells) != 126 or len(indices) != 42:
        raise ValueError("Preview requires the complete fixed-topology scenario grid")
    base = int(manifest["evaluation_seed_formula"].split()[0])
    return [(cells[i], base + i * 100000) for i in indices]


def evaluate_checkpoint(run, output, seed, method, scenarios, parameters):
    torch.set_num_threads(1)
    factory = partial(
        make_sim, count=parameters["task_count"], multilevel=True,
        diverse=True, expanded=True, fixed_topology=True,
    )
    env = WorkflowEnv(
        factory,
        success_reward=parameters["success_reward"],
        incomplete_penalty=parameters["incomplete_penalty"],
        per_workflow_reward=parameters["per_workflow_reward"],
        structured=True,
        avoidable_wait_penalty=parameters["avoidable_wait_penalty"],
        shaping_gamma=parameters["gamma"] if parameters["dispatch_shaping"] else None,
        remote_cost=parameters["remote_cost"],
        energy_weight=parameters["energy_weight"],
        late_remote_cost=parameters["late_remote_cost"],
        latency_weight=parameters["latency_weight"],
        urgent_shaping=(
            0.0 if method == "dqn" and parameters.get("dqn_curriculum_per")
            else parameters.get("urgent_shaping", 0.0)
        ),
    )
    folder = run / f"seed_{seed:02d}"
    if not folder.is_dir():
        folder = run
    if method == "ppo":
        checkpoint = folder / f"ppo_{seed}.zip"
        model = MaskablePPO(
            FixedNetworkResourcePolicy, env, device="cpu", n_steps=512,
            batch_size=64, gamma=parameters["gamma"], verbose=0,
        )
        with zipfile.ZipFile(checkpoint) as archive:
            model.policy.load_state_dict(torch.load(
                io.BytesIO(archive.read("policy.pth")),
                map_location="cpu", weights_only=True,
            ))

        def predict(obs, mask):
            return int(model.predict(obs, action_masks=mask, deterministic=True)[0])

    else:
        checkpoint = folder / f"dqn_{seed}.pt"
        model = FixedNetworkResourceScores(
            len(env.workflow_ids), env.workflow_feature_width,
        )
        model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
        model.eval()

        def predict(obs, mask):
            with torch.no_grad():
                values = model(torch.as_tensor(obs)).numpy()
            return int(np.argmax(np.where(mask, values, -np.inf)))

    destination = output / f"{method}_seed_{seed:02d}.json"
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    rows = []
    if destination.exists():
        saved = json.loads(destination.read_text(encoding="utf-8"))
        if saved["checkpoint_sha256"] != digest:
            raise ValueError("Preview checkpoint changed")
        rows = saved["rows"]
    if [(r["cell"], r["scenario_seed"]) for r in rows] != scenarios[:len(rows)]:
        raise ValueError("Invalid preview result prefix")
    # Reuse any matching records already evaluated by the full benchmark.
    full_file = folder / "results.json"
    full_rows = (
        json.loads(full_file.read_text(encoding="utf-8")) if full_file.exists() else []
    )
    recorded = {
        (tuple(row["cell"]), row["scenario_seed"]): row[method]
        for row in full_rows if method in row
    }
    for cell, scenario_seed in scenarios[len(rows):]:
        result = recorded.get((tuple(cell), scenario_seed))
        if result is None:
            capacity, deadline, verifier, load = cell
            physical, flows, events = fixed_network_scenario(
                (parameters["task_count"], capacity, deadline, verifier),
                scenario_seed, offered_load=load,
            )
            started = time.perf_counter()
            obs = env.start_scenario(WorkflowSimulator(physical, flows, verification=events))
            done = False
            while not done:
                action = predict(obs, env.action_masks())
                obs, _, done, _, info = env.step(action)
            result = summarize_outcomes(info["workflow_results"])
            result["wall_seconds"] = time.perf_counter() - started
        rows.append({"cell": cell, "scenario_seed": scenario_seed, method: result})
        write_json_atomic(destination, {"checkpoint_sha256": digest, "rows": rows})
    print(f"Preview completed: {method.upper()} seed {seed}, {len(rows)} scenarios", flush=True)
    return destination


def pause_full_benchmarks(run, parent_pid):
    """Suspend only the actual evaluation workers once both checkpoints are saved."""
    import psutil

    root = run.resolve()
    state = root / "benchmark_pause.json"
    paused = json.loads(state.read_text(encoding="utf-8")) if state.exists() else []
    known = {(entry["pid"], entry["create_time"]) for entry in paused}
    for worker in psutil.Process(parent_pid).children(recursive=True):
        try:
            args = worker.cmdline()
            if (
                worker.name().lower() != "python.exe"
                or not args or args[-2:-1] != ["--output"]
                or worker.exe().lower().endswith("scripts\\python.exe")
            ):
                continue
            output = Path(args[-1]).resolve()
            if output.parent != root or not output.name.startswith("seed_"):
                continue
            seed = int(output.name.split("_")[1])
            if not (output / f"checkpoint_history_{seed}.json").is_file():
                continue
            key = (worker.pid, worker.create_time())
            if worker.status() != psutil.STATUS_STOPPED:
                worker.suspend()
                print(f"Full benchmark paused: seed {seed}", flush=True)
            if key not in known:
                paused.append({"seed": seed, "pid": worker.pid, "create_time": key[1]})
                known.add(key)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if paused:
        write_json_atomic(state, paused)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--greedy-reference", type=Path, required=True)
    parser.add_argument("--benchmark-parent-pid", type=int)
    parser.add_argument("--seed-zero-run", type=Path,
                        help="Optional matching legacy run containing seed zero.")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    manifest = json.loads((args.run / "manifest.json").read_text(encoding="utf-8"))
    reference = json.loads(
        (args.greedy_reference / "manifest.json").read_text(encoding="utf-8")
    )
    for key in ("cells", "fixed_topology", "evaluation_seed_formula"):
        if manifest[key] != reference[key]:
            raise ValueError(f"Preview differs from Greedy reference: {key}")
    for key in ("task_count", "episodes_per_cell", "evaluation_capacity_scale"):
        if manifest["parameters"][key] != reference["parameters"][key]:
            raise ValueError(f"Preview differs from Greedy reference: {key}")
    if args.seed_zero_run is not None:
        zero_manifest = json.loads(
            (args.seed_zero_run / "manifest.json").read_text(encoding="utf-8")
        )
        if (
            any(zero_manifest[key] != manifest[key] for key in (
                "cells", "fixed_topology", "evaluation_seed_formula"
            ))
            or any(
                zero_manifest["parameters"][key] != manifest["parameters"][key]
                for key in ("task_count", "episodes_per_cell", "evaluation_capacity_scale",
                            "steps", "curriculum", "hard_sampling")
            )
            or zero_manifest["parameters"]["seed_offset"] != 0
            or zero_manifest["parameters"]["seeds"] != 1
        ):
            raise ValueError("Seed-zero run uses a different experimental configuration")
    scenarios = select_scenarios(manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.output / "manifest.json", {
        "run": str(args.run), "greedy_reference": str(args.greedy_reference),
        "seed_zero_run": str(args.seed_zero_run) if args.seed_zero_run else None,
        "scenarios": scenarios, "tasks_per_seed": len(scenarios) * manifest["parameters"]["task_count"],
    })
    reference_rows = json.loads(
        (args.greedy_reference / "results.json").read_text(encoding="utf-8")
    )
    reference_by_key = {
        (tuple(row["cell"]), row["scenario_seed"]): row["greedy_energy"]
        for row in reference_rows if "greedy_energy" in row
    }
    write_json_atomic(args.output / "greedy.json", [
        {"cell": cell, "scenario_seed": seed,
         "greedy_energy": reference_by_key[(tuple(cell), seed)]}
        for cell, seed in scenarios
    ])
    seeds = range(manifest["parameters"]["seed_offset"],
                  manifest["parameters"]["seed_offset"] + manifest["parameters"]["seeds"])
    seed_runs = {seed: args.run for seed in seeds}
    if args.seed_zero_run is not None:
        seed_runs[0] = args.seed_zero_run
    pending = {(method, seed) for method in ("ppo", "dqn") for seed in seed_runs}
    futures = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        while pending or any(not future.done() for future in futures):
            if args.benchmark_parent_pid is not None:
                pause_full_benchmarks(args.run, args.benchmark_parent_pid)
            for method, seed in sorted(pending, key=lambda item: (item[0] != "ppo", item[1])):
                run = seed_runs[seed]
                folder = run / f"seed_{seed:02d}"
                if not folder.is_dir():
                    folder = run
                # Both markers are written after the corresponding checkpoint is saved.
                if ((folder / f"plr_{method}_{seed}.json").is_file()
                    or (method == "dqn" and (folder / f"per_dqn_{seed}.json").is_file())
                    or (folder / f"checkpoint_history_{seed}.json").is_file()):
                    futures.append(executor.submit(
                        evaluate_checkpoint, run, args.output, seed, method,
                        scenarios, manifest["parameters"],
                    ))
                    pending.remove((method, seed))
            for future in futures:
                if future.done():
                    future.result()
            if pending or any(not future.done() for future in futures):
                time.sleep(2)
    print("All preview evaluations completed.", flush=True)


if __name__ == "__main__":
    main()
