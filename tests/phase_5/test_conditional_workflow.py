"""Interleaving, shared capacity and observation/ground-truth isolation."""

from dataclasses import replace

import pytest

from task_offloading.domain import (
    DeviceSpec,
    DeviceState,
    ExecutionTier,
    ExogenousEvent,
    LinkMetrics,
    ServerSpec,
    ServerState,
    SystemState,
    TargetLink,
)
from task_offloading.semantic.workflow_contract import ContractStatus, WorkflowIntent
from task_offloading.sim.cpu_allocation import CpuAllocation, Reservation
from task_offloading.sim.workflow import (
    LOCAL,
    DataState,
    PermissionMode,
    Stage,
    StageKind,
    VerificationEvent,
    Workflow,
    WorkflowSimulator,
)

REMOTE = frozenset({ExecutionTier.CLOUD})


def physical() -> SystemState:
    return SystemState(
        0,
        tuple(
            DeviceState(DeviceSpec(f"d{i}", 1e9, 1e-28, 0.1, 0.1, 0.05), 100)
            for i in range(2)
        ),
        (
            ServerState(
                ServerSpec("cloud", ExecutionTier.CLOUD, 8e9, backhaul_rate_bps=1e9)
            ),
        ),
        (TargetLink("cloud", LinkMetrics(1e9, 1e9, 20, 10, 40)),),
    )


def chain() -> Workflow:
    return Workflow(
        "a",
        "d0",
        0,
        0.2,
        (
            Stage(StageKind.TRANSFORM, 50e6),
            Stage(StageKind.VERIFY, 10e6),
            Stage(
                StageKind.COMPUTE,
                400e6,
                base_tiers=LOCAL,
                verified_tiers=LOCAL | REMOTE,
            ),
        ),
    )


def test_cpu_capacity_release_and_cancel() -> None:
    cpu = CpuAllocation({"cloud": 8e9})
    assert cpu.rate_hz("cloud", 1) == 4e9
    cpu.reserve(Reservation("a", "cloud", 1, 0.1))
    cpu.reserve(Reservation("b", "cloud", 1, 0.2))
    assert cpu.available("cloud") == 0
    with pytest.raises(ValueError, match="insufficient"):
        cpu.reserve(Reservation("c", "cloud", 1, 0.3))
    cpu.release_completed(0.1)
    assert cpu.available("cloud") == 1
    cpu.cancel("b")
    assert cpu.available("cloud") == 2


def test_concurrent_workflows_share_capacity_and_scaled_compute() -> None:
    stage = Stage(StageKind.COMPUTE, 400e6, base_tiers=REMOTE, verified_tiers=REMOTE)
    a = Workflow("a", "d0", 0, 0.075, (stage,))
    b = Workflow("b", "d1", 0, 0.2, (stage,))
    sim = WorkflowSimulator(physical(), (a, b))
    one, two = [x for x in sim.actions() if x.workflow_id == "a"]
    assert sim.preview(one).compute_time_s == pytest.approx(0.1)
    assert sim.preview(two).compute_time_s == pytest.approx(0.05)
    sim.dispatch(one)
    assert len(sim.actions()) == 1
    sim.dispatch(sim.actions()[0])
    assert sim.cpu.available("cloud") == 0
    assert sim.actions() == ()
    sim.wait()
    assert sim.cpu.available("cloud") == 2
    assert sim.results()[0].deadline_missed
    assert sim.results()[1].success
    assert all(r.latency_s == pytest.approx(0.1) for r in sim.results())


@pytest.mark.parametrize(
    "actual,observed,mode,remote,violation",
    [
        (True, True, PermissionMode.CONDITIONAL, True, False),
        (False, False, PermissionMode.CONDITIONAL, False, False),
        (False, True, PermissionMode.CONDITIONAL, True, True),
        (True, True, PermissionMode.STRICT, False, False),
        (False, False, PermissionMode.LOOSE, True, True),
    ],
)
def test_condition_observed_only_at_completion(
    actual: bool,
    observed: bool,
    mode: PermissionMode,
    remote: bool,
    violation: bool,
) -> None:
    sim = WorkflowSimulator(
        physical(),
        (chain(),),
        mode=mode,
        verification={"a": VerificationEvent(actual, observed)},
    )
    sim.dispatch(sim.actions()[0])
    assert sim.progress["a"].observed_state is DataState.RAW
    sim.wait()
    assert sim.progress["a"].observed_state is DataState.TRANSFORMED
    sim.dispatch(sim.actions()[0])
    assert not sim.actions()
    assert sim.progress["a"].observed_state is DataState.TRANSFORMED
    sim.wait()
    options = [a for a in sim.actions() if a.target.tier is ExecutionTier.CLOUD]
    assert bool(options) == remote
    choice = options[-1] if options else sim.actions()[0]
    assert not sim.preview(choice).hard_constraint_violated
    sim.dispatch(choice)
    sim.wait()
    result = sim.results()[0]
    assert result.hard_violation == violation
    assert result.success == (remote and not violation)
    assert result.latency_s == pytest.approx(0.11 if remote else 0.46)


def test_wrong_belief_is_evaluated_against_reference() -> None:
    truth = chain()
    predicted = replace(
        truth,
        stages=(
            *truth.stages[:2],
            Stage(
                StageKind.COMPUTE,
                400e6,
                base_tiers=LOCAL | REMOTE,
                verified_tiers=LOCAL | REMOTE,
            ),
        ),
    )
    sim = WorkflowSimulator(
        physical(),
        (truth,),
        beliefs={"a": predicted},
        verification={"a": VerificationEvent(False, False)},
    )
    for _ in range(2):
        sim.dispatch(sim.actions()[0])
        sim.wait()
    remote = sim.actions()[-1]
    assert not sim.preview(remote).hard_constraint_violated
    sim.dispatch(remote)
    sim.wait()
    assert sim.results()[0].hard_violation


def test_unforeseen_failure_releases_reservation_and_is_not_previewed() -> None:
    stage = Stage(StageKind.COMPUTE, 400e6, base_tiers=REMOTE, verified_tiers=REMOTE)
    flow = Workflow("a", "d0", 0, 1, (stage,))
    sim = WorkflowSimulator(
        physical(),
        (flow,),
        failures={("a", 0): ExogenousEvent(0, failed_target_ids=frozenset({"cloud"}))},
    )
    action = sim.actions()[-1]
    assert sim.preview(action).completed
    sim.dispatch(action)
    assert sim.cpu.available("cloud") == 0
    sim.wait()
    assert sim.cpu.available("cloud") == 2
    assert not sim.results()[0].completed


def test_reject_invalid_dependency_and_count_rejection() -> None:
    with pytest.raises(ValueError, match="dependency"):
        replace(chain(), stages=chain().stages[1:])
    sim = WorkflowSimulator(physical(), (chain(),))
    sim.reject("a")
    assert not sim.results()[0].success


def test_contract_abstains_and_requires_observable_verification() -> None:
    text = "Only verified output may leave."
    intent = WorkflowIntent(
        ContractStatus.SUPPORTED,
        (StageKind.TRANSFORM, StageKind.VERIFY, StageKind.COMPUTE),
        LOCAL,
        LOCAL | REMOTE,
        True,
        0.2,
        evidence=(text,),
    )
    assert intent.compile(chain(), text).stages[-1].verified_tiers == LOCAL | REMOTE
    with pytest.raises(ValueError, match="needs review"):
        replace(intent, status=ContractStatus.CONFLICT).compile(chain(), text)
    with pytest.raises(ValueError, match="explicit verification"):
        replace(intent, verification_required=False).compile(chain(), text)
    with pytest.raises(ValueError, match="verbatim"):
        intent.compile(chain(), "unrelated")


@pytest.mark.parametrize("actual_pass", [False, True])
def test_deferred_preview_keeps_current_permissions_and_does_not_mutate_state(
    actual_pass: bool,
) -> None:
    blocking = Workflow(
        "b",
        "d1",
        0,
        1,
        (Stage(StageKind.COMPUTE, 2e9, base_tiers=REMOTE, verified_tiers=REMOTE),),
    )
    sim = WorkflowSimulator(
        physical(),
        (chain(), blocking),
        verification={"a": VerificationEvent(actual_pass, True)},
    )
    remote = next(a for a in sim.actions() if a.workflow_id == "b" and a.slices == 2)
    sim.dispatch(remote)
    # A future release cannot open permissions for an unfinished local stage.
    assert sim.preview_released_cpu("a") == ()
    for _ in range(2):
        sim.dispatch(next(a for a in sim.actions() if a.workflow_id == "a"))
        sim.wait()
    assert sim.now_s == pytest.approx(0.06)
    before = sim.physical
    observed = sim.progress["a"].observed_state
    previews = sim.preview_released_cpu("a")
    assert len(previews) == 2
    assert min(p.finish_s for p in previews) == pytest.approx(0.3)
    assert all(not p.outcome.hard_constraint_violated for p in previews)
    assert sim.physical == before
    assert sim.progress["a"].observed_state is observed
    assert sim.cpu.available("cloud") == 0
    assert set(sim.running) == {"b"}
