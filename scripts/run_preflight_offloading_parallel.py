"""Run independent PPO seeds concurrently and strictly merge their results."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)

ROOT = Path(__file__).resolve().parents[1]


def merge_parts(parts: list[dict[str, Any]], seeds: int) -> dict[str, Any]:
    if len(parts) != seeds:
        raise ValueError("missing seed shards")
    contract = parts[0]["contract"]
    if any(
        p["contract_fingerprint"] != parts[0]["contract_fingerprint"]
        or p["contract"] != contract
        for p in parts
    ):
        raise ValueError("parallel seeds used different contracts")
    if any(p["status"] != "complete_seed_shard" for p in parts):
        raise ValueError("a seed shard is incomplete")
    result = {
        "contract": contract,
        "contract_fingerprint": parts[0]["contract_fingerprint"],
        "regimes": {},
    }
    for noise in parts[0]["regimes"]:
        first = parts[0]["regimes"][noise]
        combined: dict[str, Any] = {"baselines": first["baselines"], "ppo": {}}
        for key in first["ppo"]:
            runs = [run for part in parts for run in part["regimes"][noise]["ppo"][key]]
            if sorted(run["seed"] for run in runs) != list(range(seeds)):
                raise ValueError(f"missing or duplicate training seed: {noise}/{key}")
            combined["ppo"][key] = sorted(runs, key=lambda run: run["seed"])
        result["regimes"][noise] = combined
    result["status"] = (
        "complete_development_offloading"
        if seeds == 5
        and contract["ppo_steps_requested"] >= 150_000
        and contract["test_episodes"] == 60
        else "smoke_only"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="paired_20261202")
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--timesteps", type=int, default=150_000)
    parser.add_argument("--train-episodes", type=int, default=400)
    parser.add_argument("--test-episodes", type=int, default=60)
    parser.add_argument("--noise", default="0,0.5")
    args = parser.parse_args()
    if not args.tag or any(
        c not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for c in args.tag
    ):
        raise ValueError("unsafe run tag")
    handles = []
    children = []
    environment = os.environ.copy()
    environment.update(
        PYTHONPATH=str(ROOT / "src"), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
    )
    try:
        for seed in range(args.seeds):
            path = ROOT / "logs" / f"preflight_offloading_{args.tag}_seed{seed}.log"
            handle = path.open("w", encoding="utf-8")
            handles.append(handle)
            command = [
                sys.executable,
                "-u",
                "scripts/run_preflight_offloading.py",
                "--tag",
                args.tag,
                "--seeds",
                str(args.seeds),
                "--seed-index",
                str(seed),
                "--timesteps",
                str(args.timesteps),
                "--train-episodes",
                str(args.train_episodes),
                "--test-episodes",
                str(args.test_episodes),
                "--noise",
                args.noise,
                "--resume",
            ]
            children.append(
                subprocess.Popen(
                    command,
                    cwd=ROOT,
                    env=environment,
                    stdout=handle,
                    stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            )
        print(f"Started {args.seeds} independent training-seed workers", flush=True)
        while any(child.poll() is None for child in children):
            completed = [i for i, child in enumerate(children) if child.poll() == 0]
            write_json_atomic(
                ROOT
                / "artifacts/preflight_offloading"
                / args.tag
                / "parallel_progress.json",
                {"completed_seeds": completed, "requested_seeds": args.seeds},
            )
            time.sleep(5)
        if any(child.returncode != 0 for child in children):
            raise RuntimeError(
                f"worker failure: {[p.returncode for p in children]}; see per-seed logs"
            )
    finally:
        for handle in handles:
            handle.close()
    paths = [
        ROOT / "artifacts/preflight_offloading" / args.tag / f"results.seed{i}.json"
        for i in range(args.seeds)
    ]
    result = merge_parts([load_json_object(p) for p in paths], args.seeds)
    result["execution"] = {
        "parallel_seed_workers": args.seeds,
        "seed_shard_sha256": [sha256(p) for p in paths],
    }
    out = (
        ROOT
        / "data/semantic_benchmark/expanded_v2/annotation/preflight/offloading"
        / f"results.{args.tag}.json"
    )
    write_json_atomic(out, result)
    print(f"{result['status']}: {out}", flush=True)


if __name__ == "__main__":
    main()
