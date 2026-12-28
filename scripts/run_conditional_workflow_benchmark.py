"""Paired synthetic development benchmark for runtime permissions and CPU shares."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from random import Random
from typing import Any

import numpy as np
from run_workflow_prototype import EXPANDED, cpu_scenario
from run_workflow_prototype import physical as base_physical

from task_offloading.domain import (
    ExecutionTier,
    LinkMetrics,
    ServerSpec,
    ServerState,
    SystemState,
    TargetLink,
)
from task_offloading.sim.workflow import (
    LOCAL,
    PermissionMode,
    Stage,
    StageKind,
    VerificationEvent,
    Workflow,
    WorkflowSimulator,
)

VERIFIERS = ("all_pass", "honest_mixed", "false_approval")
FIXED_DEVICE_COUNT = 50
FIXED_DEVICE_GHZ = 1.8  # One Raspberry Pi 4B core reserved for this workload.
FIXED_EDGE_GHZ = (10.2,) * 5  # Jetson Orin Nano Super: 6 x 1.7 GHz.
FIXED_CLOUD_GHZ = 25.6  # EC2 c7i.4xlarge: 8 physical cores x 3.2 GHz.
FIXED_ARRIVAL_REFERENCE_GHZ = 48.0
FIXED_DEADLINE_DEVICE_GHZ = 1.5
FIXED_DEADLINE_EDGE_GHZ = 6.0
FIXED_DEADLINE_CLOUD_GHZ = 16.0
FIXED_TASK_CPU_POWER_W = 0.9
FIXED_TX_POWER_W = 0.5
FIXED_RX_POWER_W = 0.3
FIXED_WAIT_POWER_W = 0.05
# Episode-level task energy allowances, not the capacity of a physical battery.
FIXED_NORMAL_ENERGY_J = (30.0, 120.0)
FIXED_LIMITED_ENERGY_J = (5.0, 20.0)
FIXED_LIMITED_ENERGY_PROBABILITY = 0.3
FIXED_NEAR_RATE_MBPS = (50, 200)
FIXED_OTHER_RATE_MBPS = (10, 100)
FIXED_BACKHAUL_MBPS = (100, 1000)
FIXED_CLOUD_ONE_WAY_MS = (5, 25)
DEADLINE_PROFILES = {"stress": (0.9, 1.8, 4.0), "relaxed": (1.8, 3.0, 5.0)}
METHODS = tuple(
    f"{mode.value}_{cpu}" for mode in PermissionMode for cpu in ("fixed", "dynamic")
)
WAIT_METHODS = tuple(f"{method}_wait" for method in METHODS)
COMPARISONS = (
    ("conditional_dynamic", "strict_dynamic"),
    ("conditional_dynamic", "loose_dynamic"),
    ("conditional_dynamic", "conditional_fixed"),
)
WAIT_COMPARISONS = (
    ("conditional_dynamic_wait", "conditional_dynamic"),
    ("conditional_fixed_wait", "conditional_fixed"),
    ("conditional_dynamic_wait", "conditional_fixed_wait"),
)


def isolated_duration(
    physical: SystemState, workflow: Workflow, allowed: frozenset[ExecutionTier]
) -> float:
    """Fastest nominal legal path with all server capacity available."""
    device_rate = physical.device(workflow.source_device_id).spec.cpu_hz
    final = workflow.stages[-1]
    preparation = sum(
        stage.compute_cycles / device_rate for stage in workflow.stages[:-1]
    )
    durations = []
    if ExecutionTier.DEVICE in allowed:
        durations.append(final.compute_cycles / device_rate)
    for server in physical.servers:
        spec = server.spec
        if spec.tier not in allowed:
            continue
        link = physical.link(spec.server_id, workflow.source_device_id)
        duration = (
            final.compute_cycles / spec.cpu_hz
            + final.input_bits / link.uplink_rate_bps
            + final.output_bits / link.downlink_rate_bps
        )
        if spec.tier is ExecutionTier.CLOUD:
            assert spec.backhaul_rate_bps is not None
            duration += (
                final.input_bits + final.output_bits
            ) / spec.backhaul_rate_bps + 2 * spec.one_way_propagation_s
        durations.append(duration)
    return preparation + min(durations)


def scenario(
    cell: tuple[int, float, float, str],
    seed: int,
    *,
    multilevel: bool = False,
    offered_load: float = 1.0,
    diverse: bool = False,
    expanded: bool = False,
) -> tuple[SystemState, tuple[Workflow, ...], dict[str, VerificationEvent]]:
    count, capacity, factor, verifier = cell
    physical, atomic = cpu_scenario((count, capacity, factor, offered_load), seed)
    rng = Random(seed + 1000000000)
    if multilevel:
        edge_ratio = rng.uniform(0.25, 0.8) if diverse else 0.5
        edge = ServerState(
            ServerSpec("edge", ExecutionTier.EDGE, capacity * edge_ratio * 1e9)
        )
        cloud_link = physical.links[0].metrics
        edge_link = LinkMetrics(
            cloud_link.uplink_rate_bps,
            cloud_link.downlink_rate_bps,
            cloud_link.snr_db,
            cloud_link.distance_m,
            cloud_link.path_loss_db,
        )
        if diverse:
            edge_link = replace(
                edge_link,
                uplink_rate_bps=rng.uniform(50e6, 1e9),
                downlink_rate_bps=rng.uniform(50e6, 1e9),
            )
            cloud = physical.servers[0]
            physical = replace(
                physical,
                servers=(
                    replace(
                        cloud,
                        spec=replace(
                            cloud.spec,
                            backhaul_rate_bps=rng.uniform(100e6, 1e9),
                            one_way_propagation_s=rng.uniform(0.001, 0.015),
                        ),
                    ),
                ),
            )
        physical = replace(
            physical,
            servers=(edge, *physical.servers),
            links=(TargetLink("edge", edge_link), *physical.links),
        )
    if diverse:
        physical = replace(
            physical,
            devices=tuple(
                replace(
                    device, spec=replace(device.spec, cpu_hz=rng.uniform(0.6e9, 1.5e9))
                )
                for device in physical.devices
            ),
        )
        if expanded:
            physical = replace(
                physical,
                devices=tuple(
                    replace(device, battery_j=rng.uniform(0.03, 0.25))
                    if rng.random() < 0.3
                    else device
                    for device in physical.devices
                ),
                links=tuple(
                    replace(
                        link,
                        metrics=replace(
                            link.metrics,
                            uplink_rate_bps=link.metrics.uplink_rate_bps
                            * rng.uniform(0.2, 1.5),
                            downlink_rate_bps=link.metrics.downlink_rate_bps
                            * rng.uniform(0.2, 1.5),
                        ),
                    )
                    for link in physical.links
                ),
            )
        if seed % 2 == 0:
            # Alternate short bursts and quieter periods at the same nominal load.
            adjusted = []
            previous = arrival = 0.0
            for index, flow in enumerate(atomic):
                multiplier = 0.3 if (index // 8) % 2 == 0 else 1.7
                arrival += (flow.arrival_s - previous) * multiplier
                previous = flow.arrival_s
                adjusted.append(replace(flow, arrival_s=arrival))
            atomic = tuple(adjusted)
    flows = []
    events = {}
    for flow in atomic:
        analysis = replace(
            flow.stages[0],
            base_tiers=LOCAL,
            verified_tiers=EXPANDED | {ExecutionTier.EDGE} if multilevel else EXPANDED,
        )
        transform = Stage(StageKind.TRANSFORM, rng.uniform(20e6, 80e6))
        verify = Stage(StageKind.VERIFY, rng.uniform(5e6, 20e6))
        local_s = (transform.compute_cycles + verify.compute_cycles) / physical.device(
            flow.source_device_id
        ).spec.cpu_hz
        # Atomic deadlines already include the factor and a per-job jitter.
        # Apply the same nominal factor to the local preparation stages.
        flows.append(
            replace(
                flow,
                deadline_s=flow.deadline_s + factor * local_s,
                stages=(transform, verify, analysis),
            )
        )
        if diverse and multilevel:
            # Independent local, edge-only, conditional, and unrestricted jobs.
            kind = rng.randrange(5)
            if kind < 2:
                tiers = LOCAL if kind == 0 else LOCAL | {ExecutionTier.EDGE}
                flows[-1] = replace(
                    flow,
                    stages=(replace(analysis, base_tiers=tiers, verified_tiers=tiers),),
                )
            elif kind == 2:
                flows[-1] = replace(
                    flows[-1],
                    stages=(
                        transform,
                        verify,
                        replace(analysis, verified_tiers=LOCAL | {ExecutionTier.EDGE}),
                    ),
                )
            elif kind == 3:
                flows[-1] = replace(
                    flow,
                    stages=(replace(analysis, base_tiers=analysis.verified_tiers),),
                )
            # Set the deadline before sampling verification, using the nominal
            # fastest permitted path. Failed verification can still make it late.
            selected = flows[-1]
            nominal = isolated_duration(
                physical, selected, selected.stages[-1].verified_tiers
            )
            flows[-1] = replace(
                selected, deadline_s=nominal * factor * rng.uniform(0.8, 1.2)
            )
        actual = rng.random() < (1.0 if verifier == "all_pass" else 0.75)
        false_positive = rng.random() < 0.1
        observed = actual or (verifier == "false_approval" and false_positive)
        events[flow.workflow_id] = VerificationEvent(actual, observed)
    return physical, tuple(flows), events


def fixed_network_scenario(
    cell: tuple[int, float, float, str], seed: int, *, offered_load: float = 1.0
) -> tuple[SystemState, tuple[Workflow, ...], dict[str, VerificationEvent]]:
    """Hardware-informed CPU capacity with independent arrivals and deadlines."""
    count, capacity, factor, verifier = cell
    if capacity != FIXED_CLOUD_GHZ:
        raise ValueError("fixed network uses the declared cloud capacity")
    _, original_flows, events = scenario(
        (count, FIXED_ARRIVAL_REFERENCE_GHZ, factor, verifier),
        seed,
        multilevel=True,
        offered_load=offered_load,
        diverse=True,
        expanded=True,
    )
    rng = Random(seed + 2500000000)
    devices = tuple(
        replace(
            device,
            spec=replace(
                device.spec,
                cpu_hz=FIXED_DEVICE_GHZ * 1e9,
                energy_coefficient_j_per_cycle_hz2=FIXED_TASK_CPU_POWER_W
                / (FIXED_DEVICE_GHZ * 1e9) ** 3,
                tx_power_w=FIXED_TX_POWER_W,
                rx_power_w=FIXED_RX_POWER_W,
                idle_power_w=FIXED_WAIT_POWER_W,
            ),
            battery_j=rng.uniform(
                *(
                    FIXED_LIMITED_ENERGY_J
                    if rng.random() < FIXED_LIMITED_ENERGY_PROBABILITY
                    else FIXED_NORMAL_ENERGY_J
                )
            ),
        )
        for device in base_physical(FIXED_DEVICE_COUNT).devices
    )
    servers = (
        *(
            ServerState(ServerSpec(f"edge_{i}", ExecutionTier.EDGE, ghz * 1e9))
            for i, ghz in enumerate(FIXED_EDGE_GHZ)
        ),
        ServerState(
            ServerSpec(
                "cloud",
                ExecutionTier.CLOUD,
                FIXED_CLOUD_GHZ * 1e9,
                backhaul_rate_bps=rng.uniform(*FIXED_BACKHAUL_MBPS) * 1e6,
                one_way_propagation_s=rng.uniform(*FIXED_CLOUD_ONE_WAY_MS) * 1e-3,
            )
        ),
    )
    source_links = {}
    for index, device in enumerate(devices):
        links = {}
        for target_index, server in enumerate(servers):
            if server.spec.tier is ExecutionTier.CLOUD:
                links[server.spec.server_id] = links[
                    f"edge_{index % len(FIXED_EDGE_GHZ)}"
                ]
                continue
            nearest = target_index == index % len(FIXED_EDGE_GHZ)
            low, high = FIXED_NEAR_RATE_MBPS if nearest else FIXED_OTHER_RATE_MBPS
            links[server.spec.server_id] = LinkMetrics(
                rng.uniform(low, high) * 1e6,
                rng.uniform(low, high) * 1e6,
                20,
                10 if nearest else 100,
                40 if nearest else 60,
            )
        source_links[device.spec.device_id] = links
    # Generic link features describe the mean of the device-specific rates.
    representatives = tuple(
        TargetLink(
            server.spec.server_id,
            LinkMetrics(
                sum(
                    links[server.spec.server_id].uplink_rate_bps
                    for links in source_links.values()
                )
                / len(devices),
                sum(
                    links[server.spec.server_id].downlink_rate_bps
                    for links in source_links.values()
                )
                / len(devices),
                20,
                100,
                60,
            ),
        )
        for server in servers
    )
    physical = SystemState(
        0, devices, servers, representatives, source_links=source_links
    )
    # Freeze the service-level reference separately from provisioned resources.
    # Capacity sensitivity must not resample arrivals or shorten deadlines.
    deadline_reference = replace(
        physical,
        devices=tuple(
            replace(
                device,
                spec=replace(device.spec, cpu_hz=FIXED_DEADLINE_DEVICE_GHZ * 1e9),
            )
            for device in devices
        ),
        servers=tuple(
            replace(
                server,
                spec=replace(
                    server.spec,
                    cpu_hz=(
                        FIXED_DEADLINE_EDGE_GHZ
                        if server.spec.tier is ExecutionTier.EDGE
                        else FIXED_DEADLINE_CLOUD_GHZ
                    )
                    * 1e9,
                ),
            )
            for server in servers
        ),
    )
    device_ids = [device.spec.device_id for device in devices]
    assignment = []
    while len(assignment) < count:
        rng.shuffle(device_ids)
        assignment.extend(device_ids)
    flows = []
    for original, source in zip(original_flows, assignment, strict=False):
        flow = replace(original, source_device_id=source)
        nominal = isolated_duration(
            deadline_reference, flow, flow.stages[-1].verified_tiers
        )
        flows.append(replace(flow, deadline_s=nominal * factor * rng.uniform(0.8, 1.2)))
    return physical, tuple(flows), events


def evaluate_method(
    physical: SystemState,
    flows: tuple[Workflow, ...],
    events: dict[str, VerificationEvent],
    mode: PermissionMode,
    dynamic: bool,
    wait_aware: bool = False,
    energy_aware: bool = False,
) -> dict[str, Any]:
    sim = WorkflowSimulator(
        physical, flows, verification=events, mode=mode, dynamic_cpu=dynamic
    )
    reserved_area = 0.0
    dispatches = full_dispatches = 0
    deferrals = 0
    deferred: set[str] = set()
    started = time.perf_counter()
    while not sim.done:
        actions = tuple(a for a in sim.actions() if a.workflow_id not in deferred)
        if actions:
            # EDF sees only arrived, ready stages. Event outcomes remain private
            # until verification completes in the shared simulator.
            flow_id = min(
                {a.workflow_id for a in actions},
                key=lambda key: (
                    sim.beliefs[key].arrival_s + sim.beliefs[key].deadline_s,
                    key,
                ),
            )
            candidates = [a for a in actions if a.workflow_id == flow_id]
            previews = {a: sim.preview(a) for a in candidates}
            flow = sim.beliefs[flow_id]
            deadline = flow.arrival_s + flow.deadline_s

            def rank(outcome, finish, deadline=deadline):
                late = finish > deadline
                cost = (
                    (outcome.device_energy_j, finish)
                    if energy_aware and not late
                    else (finish, outcome.device_energy_j)
                )
                return (not outcome.completed, late, *cost)

            chosen = min(
                candidates,
                key=lambda a: (
                    *rank(previews[a], sim.now_s + previews[a].total_latency_s),
                    a.target.target_id,
                    a.slices,
                ),
            )
            if wait_aware:
                immediate = previews[chosen]
                deadline = flow.arrival_s + flow.deadline_s
                immediate_finish = sim.now_s + immediate.total_latency_s
                immediate_rank = rank(immediate, immediate_finish)
                forecasts = sim.preview_released_cpu(flow_id)
                if any(
                    rank(forecast.outcome, forecast.finish_s) < immediate_rank
                    for forecast in forecasts
                ):
                    deferred.add(flow_id)
                    deferrals += 1
                    continue
            sim.dispatch(chosen)
            dispatches += 1
            full_dispatches += int(chosen.slices == 2)
        else:
            next_s = sim.next_event_s()
            if next_s is None:
                raise RuntimeError("workflow scheduler stalled")
            used = sum(
                sim.cpu.slices - sim.cpu.available(server.spec.server_id)
                for server in sim.physical.servers
            )
            if not 0 <= used <= sim.cpu.slices * len(sim.physical.servers):
                raise AssertionError("CPU capacity exceeded")
            reserved_area += used * (next_s - sim.now_s)
            sim.wait()
            deferred.clear()
    if any(
        sim.cpu.available(server.spec.server_id) != sim.cpu.slices
        for server in sim.physical.servers
    ):
        raise AssertionError("CPU reservation leaked")
    rows = sim.results()
    return {
        "method": f"{mode.value}_{'dynamic' if dynamic else 'fixed'}"
        + ("_wait" if wait_aware else ""),
        "tasks": len(rows),
        "successes": sum(r.success for r in rows),
        "hard_violations": sum(r.hard_violation for r in rows),
        "deadline_misses": sum(r.deadline_missed for r in rows),
        "completed": sum(r.completed for r in rows),
        "mean_latency_ms": 1000 * sum(r.latency_s for r in rows) / len(rows),
        "mean_device_energy_mj": 1000 * sum(r.energy_j for r in rows) / len(rows),
        "reserved_cpu_utilization": reserved_area
        / (sim.now_s * sim.cpu.slices * len(sim.physical.servers)),
        "dispatches": dispatches,
        "full_slice_dispatches": full_dispatches,
        "intentional_deferrals": deferrals,
        "wall_seconds": time.perf_counter() - started,
        "workflow_outcomes": [asdict(r) for r in rows],
    }


def run_cell(
    job: tuple[int, tuple[int, int, float, str], int, str, bool],
) -> dict[str, Any]:
    index, cell, episodes, folder, include_wait = job
    records = []
    scenarios = []
    for episode in range(episodes):
        # Disjoint seed namespace from the previous atomic CPU experiment.
        seed = 202612260000 + index * 100000 + episode
        physical, flows, events = scenario(cell, seed)
        payload = {
            "cell": cell,
            "server_cpu_hz": physical.servers[0].spec.cpu_hz,
            "link": asdict(physical.links[0].metrics),
            "workflows": [
                {
                    "id": w.workflow_id,
                    "arrival_s": w.arrival_s,
                    "deadline_s": w.deadline_s,
                    "stages": [
                        {
                            "kind": s.kind.value,
                            "compute_cycles": s.compute_cycles,
                            "input_bits": s.input_bits,
                            "output_bits": s.output_bits,
                        }
                        for s in w.stages
                    ],
                }
                for w in flows
            ],
            "verification": {key: asdict(event) for key, event in events.items()},
        }
        fingerprint = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode()
        ).hexdigest()
        scenarios.append(payload | {"seed": seed, "fingerprint": fingerprint})
        for mode in PermissionMode:
            for dynamic in (False, True):
                for wait_aware in (False, True) if include_wait else (False,):
                    records.append(
                        {
                            "episode": episode,
                            "seed": seed,
                            "scenario_fingerprint": fingerprint,
                            **evaluate_method(
                                physical, flows, events, mode, dynamic, wait_aware
                            ),
                        }
                    )
    path = Path(folder) / f"cell_{index:02d}.json"
    data = {"cell_index": index, "cell": cell, "scenarios": scenarios, "rows": records}
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data) + "\n", encoding="utf-8")
    temporary.replace(path)
    return {
        "cell_index": index,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def summarize(
    folder: Path, contract: dict[str, Any], files: list[dict[str, Any]]
) -> dict[str, Any]:
    cells = contract["cells"]
    episodes = contract["episodes_per_cell"]
    methods_in_run = contract["methods"]
    metrics = ("success_rate", "hard_violation_rate")
    values = {
        m: {key: np.zeros((len(cells), episodes)) for key in metrics}
        for m in methods_in_run
    }
    counts = {
        m: {
            "tasks": 0,
            "successes": 0,
            "hard_violations": 0,
            "deadline_misses": 0,
            "completed": 0,
            "intentional_deferrals": 0,
            "latency_total_ms": 0.0,
            "energy_total_mj": 0.0,
        }
        for m in methods_in_run
    }
    fingerprints: set[str] = set()
    verification_counts = {
        verifier: {"workflows": 0, "actual_failures": 0, "false_approvals": 0}
        for verifier in VERIFIERS
    }
    cell_rows: list[dict[str, Any]] = []
    for index, cell in enumerate(cells):
        data = json.loads((folder / f"cell_{index:02d}.json").read_text())
        fingerprints.update(s["fingerprint"] for s in data["scenarios"])
        verifier_counts = verification_counts[cell[3]]
        for item in data["scenarios"]:
            for event in item["verification"].values():
                verifier_counts["workflows"] += 1
                verifier_counts["actual_failures"] += int(not event["actual_pass"])
                verifier_counts["false_approvals"] += int(
                    not event["actual_pass"] and event["observed_pass"]
                )
        for row in data["rows"]:
            method = row["method"]
            values[method]["success_rate"][index, row["episode"]] = (
                row["successes"] / row["tasks"]
            )
            values[method]["hard_violation_rate"][index, row["episode"]] = (
                row["hard_violations"] / row["tasks"]
            )
            for key in (
                "tasks",
                "successes",
                "hard_violations",
                "deadline_misses",
                "completed",
                "intentional_deferrals",
            ):
                counts[method][key] += row[key]
            counts[method]["latency_total_ms"] += row["tasks"] * row["mean_latency_ms"]
            counts[method]["energy_total_mj"] += (
                row["tasks"] * row["mean_device_energy_mj"]
            )
        cell_rows.append(
            {
                "cell": cell,
                "methods": {
                    m: {key: float(values[m][key][index].mean()) for key in metrics}
                    for m in methods_in_run
                },
            }
        )
    if len(fingerprints) != len(cells) * episodes:
        raise AssertionError("duplicate scenario content")
    rng = np.random.default_rng(contract["bootstrap_seed"])
    comparisons = {}
    comparisons_in_run = COMPARISONS + (
        WAIT_COMPARISONS if contract.get("wait_aware") else ()
    )
    for method, baseline in comparisons_in_run:
        entry = {}
        for metric in metrics:
            difference = values[method][metric] - values[baseline][metric]
            boot = np.zeros(contract["bootstrap_repetitions"])
            for index in range(len(cells)):
                draws = rng.integers(episodes, size=(len(boot), episodes))
                boot += difference[index, draws].mean(axis=1) / len(cells)
            entry[metric] = {
                "mean_difference_pp": 100 * float(difference.mean()),
                "marginal_95_ci_pp": [
                    100 * float(v) for v in np.quantile(boot, (0.025, 0.975))
                ],
            }
        comparisons[f"{method}_minus_{baseline}"] = entry
    methods = {}
    for method in methods_in_run:
        total = counts[method]
        methods[method] = {
            **total,
            **{f"macro_{key}": float(values[method][key].mean()) for key in metrics},
            "micro_success_rate": total["successes"] / total["tasks"],
            "micro_hard_violation_rate": total["hard_violations"] / total["tasks"],
            "mean_latency_ms": total["latency_total_ms"] / total["tasks"],
            "mean_device_energy_mj": total["energy_total_mj"] / total["tasks"],
            "by_verifier": {
                verifier: {
                    key: float(
                        values[method][key][
                            [i for i, cell in enumerate(cells) if cell[3] == verifier]
                        ].mean()
                    )
                    for key in metrics
                }
                for verifier in VERIFIERS
            },
            "by_deadline_factor": {
                str(factor): {
                    key: float(
                        values[method][key][
                            [i for i, cell in enumerate(cells) if cell[2] == factor]
                        ].mean()
                    )
                    for key in metrics
                }
                for factor in contract["deadline_factors"]
            },
        }
    return {
        "contract": contract,
        "unique_episodes": len(fingerprints),
        "methods": methods,
        "verification_counts": verification_counts,
        "paired_comparisons": comparisons,
        "cells": cell_rows,
        "cell_files": sorted(files, key=lambda x: x["cell_index"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/workflow_v1/conditional_benchmark"),
    )
    parser.add_argument("--episodes-per-cell", type=int, default=100)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--wait-aware", action="store_true")
    parser.add_argument(
        "--deadline-profile", choices=tuple(DEADLINE_PROFILES), default="stress"
    )
    args = parser.parse_args()
    if args.episodes_per_cell < 1 or args.workers < 1:
        raise ValueError("episodes and workers must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        raise FileExistsError("use an empty output folder to preserve existing results")
    root = Path(__file__).resolve().parents[1]
    paths = (
        Path(__file__),
        root / "scripts/run_workflow_prototype.py",
        root / "src/task_offloading/sim/workflow.py",
        root / "src/task_offloading/sim/cpu_allocation.py",
        root / "src/task_offloading/sim/core.py",
        root / "src/task_offloading/sim/config.py",
        root / "src/task_offloading/domain/models.py",
    )
    factors = DEADLINE_PROFILES[args.deadline_profile]
    cells = list(product((2, 8, 32), (4, 8, 16), factors, VERIFIERS))
    contract = {
        "status": "synthetic_conditional_workflow_development_benchmark",
        "cells": cells,
        "episodes_per_cell": args.episodes_per_cell,
        "methods": METHODS + WAIT_METHODS if args.wait_aware else METHODS,
        "wait_aware": args.wait_aware,
        "deadline_profile": args.deadline_profile,
        "deadline_factors": factors,
        "generation_seed_base": 202612260000,
        "cpu_load": 1.0,
        "cpu_slices": 2,
        "verifiers": {
            "all_pass": {
                "actual_pass_probability": 1.0,
                "false_positive_probability": 0.0,
            },
            "honest_mixed": {
                "actual_pass_probability": 0.75,
                "false_positive_probability": 0.0,
            },
            "false_approval": {
                "actual_pass_probability": 0.75,
                "false_positive_probability": 0.1,
            },
        },
        "data_origin": "synthetic; local transform, local verify, local/cloud analysis",
        "reference_contract": (
            "local raw and transformed; local/cloud after actual verification"
        ),
        "policy_information": (
            "observed verification only; EDF with fastest feasible stage preview"
        ),
        "wait_information": (
            "scheduled remote reservation releases; current observed permissions; "
            "no completion of projected verification stages or unseen arrivals"
        ),
        "workflow_deadline": (
            "atomic full-cloud deadline plus factor times local preparation duration"
        ),
        "primary_comparison": (
            "conditional_dynamic_wait_minus_conditional_dynamic joint workflow success"
            if args.wait_aware
            else "conditional_dynamic_minus_strict_dynamic joint workflow success"
        ),
        "bootstrap_seed": 20261226,
        "bootstrap_repetitions": 2000,
        "aggregation": (
            "equal cell and episode weights; paired stratified episode bootstrap"
        ),
        "network_reservation": "whole stage including round trip",
        "dispatch_waiting_idle_energy_included": False,
        "physical_failures": False,
        "policy_training": False,
        "human_test": False,
        "code_sha256": {
            str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(
                p.read_bytes()
            ).hexdigest()
            for p in paths
        },
    }
    (args.output / "contract.json").write_text(
        json.dumps(contract, indent=2) + "\n", encoding="utf-8"
    )
    started = time.perf_counter()
    files = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        pending = [
            executor.submit(
                run_cell,
                (i, cell, args.episodes_per_cell, str(args.output), args.wait_aware),
            )
            for i, cell in enumerate(cells)
        ]
        for future in as_completed(pending):
            files.append(future.result())
            if len(files) % 9 == 0:
                print(
                    f"Completed {len(files)}/81 cells, "
                    f"elapsed {time.perf_counter() - started:.1f}s",
                    flush=True,
                )
    summary = summarize(args.output, contract, files)
    summary["elapsed_seconds"] = time.perf_counter() - started
    (args.output / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "episodes": summary["unique_episodes"],
                "comparisons": summary["paired_comparisons"],
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
