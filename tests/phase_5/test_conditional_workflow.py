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
from task_offloading.env.workflow import WorkflowEnv
from task_offloading.semantic.permission_validator import validate_permissions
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


def test_permission_validator_checks_explicit_denials() -> None:
    prediction = {
        "status": "supported", "deadline_ms": 1000,
        "stage_plan": ["compute"], "base_tiers": ["device", "edge", "cloud"],
        "verified_tiers": ["device", "edge", "cloud"],
        "verification_required": False,
    }
    result = validate_permissions("Cihaz ve edge kullanılabilir. Bulut yasak.", prediction)
    assert result.prediction["base_tiers"] == ["device", "edge"]
    assert result.prediction["verified_tiers"] == ["device", "edge"]
    assert result.evidence == ("Bulut yasak",)
    assert prediction["base_tiers"] == ["device", "edge", "cloud"]


def test_permission_validator_preserves_conditional_permissions() -> None:
    prediction = {
        "status": "supported", "deadline_ms": 1000,
        "stage_plan": ["transform", "verify", "compute"],
        "base_tiers": ["device", "edge"],
        "verified_tiers": ["device", "edge", "cloud"],
        "verification_required": True,
    }
    result = validate_permissions(
        "Onaydan önce sadece cihaz. Olumlu onay çıkarsa edge ve bulut kullanılabilir.", prediction,
    )
    assert result.prediction["base_tiers"] == ["device"]
    assert result.prediction["verified_tiers"] == ["device", "edge", "cloud"]
    assert result.prediction["verification_required"] is True


def test_permission_validator_does_not_promote_an_abstention() -> None:
    prediction = {"status": "unknown", "deadline_ms": 1000}
    assert validate_permissions("Sadece cihaz kullanılabilir.", prediction).prediction == prediction


def test_permission_validator_corrects_explicit_direct_execution() -> None:
    prediction = {
        "status": "supported", "deadline_ms": 1000,
        "stage_plan": ["transform", "verify", "compute"],
        "base_tiers": ["device"], "verified_tiers": ["device", "cloud"],
        "verification_required": True,
    }
    result = validate_permissions("Tek aşama, sadece cihaz.", prediction)
    assert result.prediction["stage_plan"] == ["compute"]
    assert result.prediction["base_tiers"] == result.prediction["verified_tiers"] == ["device"]
    assert result.prediction["verification_required"] is False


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


def test_multiple_workflows_share_device_slots_and_battery() -> None:
    local = Stage(StageKind.COMPUTE, 100e6)
    remote = Stage(
        StageKind.COMPUTE,
        400e6,
        input_bits=1e6,
        base_tiers=REMOTE,
        verified_tiers=REMOTE,
    )
    flows = tuple(
        Workflow(key, "d0", 0, 2, (stage,))
        for key, stage in (("a", local), ("b", local), ("c", remote), ("d", remote))
    )
    sim = WorkflowSimulator(physical(), flows)
    sim.dispatch(sim.actions_for("a")[0])
    assert not sim.actions_for("b")
    sim.dispatch(sim.actions_for("c")[-1])
    assert not sim.actions_for("d")
    sim.wait()
    assert sim.actions_for("d")
    sim.dispatch(sim.actions_for("d")[-1])
    sim.wait()
    assert sim.actions_for("b")
    sim.dispatch(sim.actions_for("b")[0])
    while not sim.done:
        sim.wait()
    results = sim.results()
    assert all(row.success for row in results)
    assert 100 - sim.physical.device("d0").battery_j == pytest.approx(
        sum(row.energy_j for row in results)
    )


def test_source_link_changes_preview_without_affecting_other_device() -> None:
    state = physical()
    default_link = state.link("cloud")
    state = replace(
        state,
        source_links={"d0": {"cloud": replace(default_link, uplink_rate_bps=1e6)}},
    )
    stage = Stage(
        StageKind.COMPUTE,
        400e6,
        input_bits=1e6,
        base_tiers=REMOTE,
        verified_tiers=REMOTE,
    )
    sim = WorkflowSimulator(
        state,
        (Workflow("a", "d0", 0, 2, (stage,)), Workflow("b", "d1", 0, 2, (stage,))),
    )
    assert sim.preview(sim.actions_for("a")[-1]).upload_time_s == pytest.approx(1.0)
    assert sim.preview(sim.actions_for("b")[-1]).upload_time_s == pytest.approx(0.001)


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


def test_structured_prediction_preserves_evidence_gate_and_rejects_bad_schema() -> None:
    payload = {
        "status": "supported",
        "stage_plan": ["transform", "verify", "compute"],
        "base_tiers": ["device"],
        "verified_tiers": ["device", "cloud"],
        "verification_required": True,
        "deadline_ms": 200,
    }
    intent = WorkflowIntent.from_prediction(payload)
    compiled = intent.bind_for_evaluation(chain())
    assert compiled.deadline_s == 0.2
    assert compiled.stages[-1].verified_tiers == LOCAL | {ExecutionTier.CLOUD}
    with pytest.raises(ValueError, match="verbatim"):
        intent.compile(chain(), "Only verified output may leave.")
    with pytest.raises(ValueError, match="deadline_ms"):
        WorkflowIntent.from_prediction({**payload, "deadline_ms": True})
    with pytest.raises(ValueError, match="needs review"):
        WorkflowIntent.from_prediction(
            {"status": "unknown", "deadline_ms": 200}
        ).bind_for_evaluation(chain())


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


def test_dispatch_shaping_preserves_return_and_compute_decisions() -> None:
    independent = Workflow(
        "b",
        "d1",
        0,
        1.0,
        (
            Stage(
                StageKind.COMPUTE,
                100e6,
                base_tiers=LOCAL | REMOTE,
                verified_tiers=LOCAL | REMOTE,
            ),
        ),
    )

    def factory(seed: int) -> WorkflowSimulator:
        return WorkflowSimulator(
            physical(),
            (chain(), independent),
            verification={"a": VerificationEvent(False, True)},
        )

    gamma = 0.999
    options = dict(
        auto_prepare=True,
        per_workflow_reward=True,
        success_reward=True,
        incomplete_penalty=1.0,
    )
    plain = WorkflowEnv(factory, **options)
    shaped = WorkflowEnv(factory, **options, shaping_gamma=gamma)
    plain.reset(seed=1)
    shaped.reset(seed=1)
    returns = [0.0, 0.0]
    step = 0
    done = False
    dispatched = set()
    while not done:
        assert (plain.action_masks() == shaped.action_masks()).all()
        actions = shaped.sim.actions()
        if actions:
            # Both local and remote compute dispatch remain policy decisions.
            chosen = next(
                (
                    a
                    for a in actions
                    if a.workflow_id == "a" and a.target.tier is ExecutionTier.CLOUD
                ),
                actions[0],
            )
            index = shaped.dispatch_indices[chosen]
            dispatched.add(chosen.workflow_id)
        else:
            index = shaped.wait_index
        _, r0, done, _, info0 = plain.step(index)
        _, r1, other_done, _, info1 = shaped.step(index)
        assert done == other_done
        returns[0] += gamma**step * r0
        returns[1] += gamma**step * r1
        step += 1
    assert info0["workflow_results"] == info1["workflow_results"]
    assert info1["workflow_results"][0].hard_violation
    assert dispatched == {"a", "b"}
    assert returns[0] == pytest.approx(returns[1])
