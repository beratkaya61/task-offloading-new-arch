from __future__ import annotations

import copy
import dataclasses
import importlib.util
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from task_offloading.domain import TaskRequirements
from task_offloading.env import TaskOffloadingEnv
from task_offloading.semantic.offloading_preflight import (
    physical_fingerprint,
    with_beliefs,
)
from task_offloading.sim.trace_hybrid import (
    EDGE_HOSTS,
    HybridConfig,
    PhysicalPools,
    SemanticItem,
    WorkloadWindow,
    build_episode,
)


def _scenario() -> Any:
    window = WorkloadWindow("unit", (0.03,) * 4, (8000.0,) * 4, (800.0,) * 4)
    pools = PhysicalPools(
        np.array([1.0, 1.1]),
        {
            "raspberry_pi_4b": 1.0,
            **{host: 0.1 + i * 0.1 for i, host in enumerate(EDGE_HOSTS)},
        },
        (window,),
        (window,),
        np.array([[50.0, 100.0, 150.0]]),
    )
    req = TaskRequirements(min_accuracy=0.5)
    return build_episode(
        rng=np.random.default_rng(3),
        pools=pools,
        windows=(window,),
        semantic_items=[SemanticItem("one", req, req)],
        config=HybridConfig(episode_tasks=4),
    )[0]


def test_pairing_changes_beliefs_without_changing_physics_or_true_requirements() -> (
    None
):
    base = _scenario()
    changed = with_beliefs(
        base, ["one"] * 4, {"one": TaskRequirements(max_latency_s=0.05)}
    )
    assert physical_fingerprint(base) == physical_fingerprint(changed)
    assert all(
        a.requirements == b.requirements
        for a, b in zip(base.tasks, changed.tasks, strict=True)
    )
    true_changed = dataclasses.replace(
        base,
        tasks=(
            dataclasses.replace(
                base.tasks[0], requirements=TaskRequirements(min_accuracy=0.99)
            ),
            *base.tasks[1:],
        ),
    )
    assert physical_fingerprint(base) != physical_fingerprint(true_changed)
    with pytest.raises(ValueError):
        with_beliefs(base, ["one"], {"one": TaskRequirements()})


def test_hidden_true_requirements_do_not_leak_into_observation_or_action_mask() -> None:
    belief = {"one": TaskRequirements(min_accuracy=0.7)}
    base = with_beliefs(_scenario(), ["one"] * 4, belief)
    different_truth = dataclasses.replace(
        base,
        tasks=tuple(
            dataclasses.replace(t, requirements=TaskRequirements(min_accuracy=0.999))
            for t in base.tasks
        ),
    )
    first = TaskOffloadingEnv(base)
    second = TaskOffloadingEnv(different_truth)
    a, _ = first.reset(seed=0)
    b, _ = second.reset(seed=0)
    assert all(np.array_equal(a[key], b[key]) for key in a)
    assert np.array_equal(first.action_masks(), second.action_masks())


def test_parallel_merge_requires_every_seed_and_identical_contracts() -> None:
    path = (
        Path(__file__).resolve().parents[2]
        / "scripts/run_preflight_offloading_parallel.py"
    )
    spec = importlib.util.spec_from_file_location("parallel_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parts = [
        {
            "status": "complete_seed_shard",
            "contract": {"ppo_steps_requested": 2048, "test_episodes": 4},
            "contract_fingerprint": "same",
            "regimes": {"0.0": {"baselines": {}, "ppo": {"case": [{"seed": i}]}}},
        }
        for i in range(2)
    ]
    assert module.merge_parts(parts, 2)["status"] == "smoke_only"
    bad = copy.deepcopy(parts)
    bad[1]["regimes"]["0.0"]["ppo"]["case"][0]["seed"] = 0
    with pytest.raises(ValueError, match="duplicate"):
        module.merge_parts(bad, 2)
    bad = copy.deepcopy(parts)
    bad[1]["contract_fingerprint"] = "different"
    with pytest.raises(ValueError, match="contracts"):
        module.merge_parts(bad, 2)
