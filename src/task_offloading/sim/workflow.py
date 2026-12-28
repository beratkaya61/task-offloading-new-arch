"""Event-driven chain workflows using the existing atomic physics transition."""

from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import dataclass, replace
from enum import StrEnum
from math import isfinite

from task_offloading.domain import (
    ActionTarget,
    ExecutionTier,
    ExogenousEvent,
    OffloadOutcome,
    SystemState,
    Task,
    TaskRequirements,
    TransitionResult,
)
from task_offloading.sim.config import PhysicsConfig
from task_offloading.sim.core import transition
from task_offloading.sim.cpu_allocation import CpuAllocation, Reservation

LOCAL = frozenset({ExecutionTier.DEVICE})
DEFAULT_CONFIG = PhysicsConfig(failure_detection_s=0.001)


class StageKind(StrEnum):
    COMPUTE = "compute"
    TRANSFORM = "transform"
    VERIFY = "verify"


class DataState(StrEnum):
    RAW = "raw"
    TRANSFORMED = "transformed"
    VERIFIED = "verified"


class PermissionMode(StrEnum):
    CONDITIONAL = "conditional"
    STRICT = "strict"
    LOOSE = "loose"


@dataclass(frozen=True, slots=True)
class Stage:
    kind: StageKind
    compute_cycles: float
    input_bits: float = 0
    output_bits: float = 0
    base_tiers: frozenset[ExecutionTier] = LOCAL
    verified_tiers: frozenset[ExecutionTier] = LOCAL

    def __post_init__(self) -> None:
        values = (self.compute_cycles, self.input_bits, self.output_bits)
        if any(not isfinite(value) or value < 0 for value in values):
            raise ValueError("stage work and data must be finite and nonnegative")
        if self.compute_cycles <= 0:
            raise ValueError("stage compute work must be positive")
        if not self.base_tiers or not self.base_tiers <= self.verified_tiers:
            raise ValueError("verification may only extend a nonempty base policy")
        if not self.verified_tiers <= frozenset(ExecutionTier):
            raise ValueError("unsupported execution tier")
        if self.kind in (StageKind.TRANSFORM, StageKind.VERIFY) and (
            self.base_tiers != LOCAL or self.verified_tiers != LOCAL
        ):
            raise ValueError("transformation and verification must stay local")

    def allowed(
        self, state: DataState, mode: PermissionMode
    ) -> frozenset[ExecutionTier]:
        if mode is PermissionMode.LOOSE or (
            mode is PermissionMode.CONDITIONAL and state is DataState.VERIFIED
        ):
            return self.verified_tiers
        return self.base_tiers


@dataclass(frozen=True, slots=True)
class Workflow:
    workflow_id: str
    source_device_id: str
    arrival_s: float
    deadline_s: float
    stages: tuple[Stage, ...]
    min_success_probability: float | None = None
    min_accuracy: float | None = None

    def __post_init__(self) -> None:
        if not self.workflow_id or not self.source_device_id:
            raise ValueError("workflow and source identifiers are required")
        if not isfinite(self.arrival_s) or self.arrival_s < 0:
            raise ValueError("invalid workflow arrival")
        TaskRequirements(
            max_latency_s=self.deadline_s,
            min_success_probability=self.min_success_probability,
            min_accuracy=self.min_accuracy,
        )
        kinds = tuple(stage.kind for stage in self.stages)
        if kinds not in (
            (StageKind.COMPUTE,),
            (StageKind.TRANSFORM, StageKind.VERIFY, StageKind.COMPUTE),
        ):
            raise ValueError("unsupported or contradictory stage dependency chain")
        if (
            len(kinds) == 1
            and self.stages[0].base_tiers != self.stages[0].verified_tiers
        ):
            raise ValueError("permission expansion requires an earlier verification")


@dataclass(frozen=True, slots=True)
class VerificationEvent:
    actual_pass: bool = True
    observed_pass: bool = True


@dataclass(frozen=True, slots=True)
class Dispatch:
    workflow_id: str
    target: ActionTarget
    slices: int


@dataclass(slots=True)
class WorkflowProgress:
    next_stage: int = 0
    observed_state: DataState = DataState.RAW
    actual_state: DataState = DataState.RAW
    finish_s: float | None = None
    completed: bool = False
    hard_violation: bool = False
    energy_j: float = 0
    success_probability: float = 1
    accuracy: float = 1


@dataclass(frozen=True, slots=True)
class RunningStage:
    action: Dispatch
    finish_s: float
    outcome: OffloadOutcome


@dataclass(frozen=True, slots=True)
class DeferredPreview:
    available_at_s: float
    action: Dispatch
    outcome: OffloadOutcome

    @property
    def finish_s(self) -> float:
        return self.available_at_s + self.outcome.total_latency_s


@dataclass(frozen=True, slots=True)
class WorkflowResult:
    workflow_id: str
    completed: bool
    success: bool
    hard_violation: bool
    latency_s: float
    energy_j: float
    deadline_missed: bool
    reliability_violated: bool
    accuracy_violated: bool


class WorkflowSimulator:
    """One event queue and reservation ledger for every scheduling policy.

    Each stage returns its output to the source. Remote CPU is reserved for
    the entire stage, including transfer, so no optimistic overlap is assumed.
    """

    def __init__(
        self,
        physical: SystemState,
        workflows: tuple[Workflow, ...],
        *,
        verification: dict[str, VerificationEvent] | None = None,
        failures: dict[tuple[str, int], ExogenousEvent] | None = None,
        beliefs: dict[str, Workflow] | None = None,
        mode: PermissionMode = PermissionMode.CONDITIONAL,
        dynamic_cpu: bool = True,
        config: PhysicsConfig = DEFAULT_CONFIG,
    ) -> None:
        if not workflows or len({w.workflow_id for w in workflows}) != len(workflows):
            raise ValueError("workflows must have unique identifiers")
        if any(w.arrival_s < physical.now_s for w in workflows):
            raise ValueError("workflow arrival precedes initial state")
        for workflow in workflows:
            physical.device(workflow.source_device_id)
        if any(s.available_at_s > physical.now_s for s in physical.servers) or any(
            d.available_at_s > physical.now_s for d in physical.devices
        ):
            raise ValueError("initial state must have no untracked reservations")
        self.physical = physical
        self.workflows = {w.workflow_id: w for w in workflows}
        self.beliefs = self.workflows | (beliefs or {})
        if self.beliefs.keys() != self.workflows.keys():
            raise ValueError("beliefs must refer to known workflows")
        for workflow_id, belief in self.beliefs.items():
            truth = self.workflows[workflow_id]
            if (
                belief.workflow_id != workflow_id
                or belief.source_device_id != truth.source_device_id
                or belief.arrival_s != truth.arrival_s
                or tuple(s.kind for s in belief.stages)
                != tuple(s.kind for s in truth.stages)
            ):
                raise ValueError("belief must match the physical workflow structure")
        self.progress = {w.workflow_id: WorkflowProgress() for w in workflows}
        self.cpu = CpuAllocation(
            {s.spec.server_id: s.spec.cpu_hz for s in physical.servers}
        )
        self.running: dict[str, RunningStage] = {}
        self.shared_sources = len({w.source_device_id for w in workflows}) < len(
            workflows
        )
        # Each device has one local execution slot and one outstanding remote
        # request slot, conservatively held until the remote response arrives.
        self.local_until: dict[str, float] = {}
        self.remote_until: dict[str, float] = {}
        self._verification = dict(verification or {})
        self._failures = dict(failures or {})
        self.mode = mode
        self.dynamic_cpu = dynamic_cpu
        self.config = replace(config, mask_semantic_permissions=True)

    @property
    def now_s(self) -> float:
        return self.physical.now_s

    @property
    def done(self) -> bool:
        return all(p.finish_s is not None for p in self.progress.values())

    def ready(self, workflow_id: str) -> bool:
        return (
            self.workflows[workflow_id].arrival_s <= self.now_s
            and self.progress[workflow_id].finish_s is None
            and workflow_id not in self.running
        )

    def actions(self) -> tuple[Dispatch, ...]:
        return tuple(action for key in self.beliefs for action in self.actions_for(key))

    def actions_for(self, workflow_id: str) -> tuple[Dispatch, ...]:
        if not self.ready(workflow_id):
            return ()
        result = []
        workflow = self.beliefs[workflow_id]
        progress = self.progress[workflow_id]
        stage = workflow.stages[progress.next_stage]
        allowed = stage.allowed(progress.observed_state, self.mode)
        if (
            ExecutionTier.DEVICE in allowed
            and self.local_until.get(workflow.source_device_id, 0.0) <= self.now_s
        ):
            result.append(
                Dispatch(workflow_id, ActionTarget(ExecutionTier.DEVICE, "local"), 1)
            )
        if self.remote_until.get(workflow.source_device_id, 0.0) > self.now_s:
            return tuple(result)
        for server in self.physical.servers:
            if not server.is_available or server.spec.tier not in allowed:
                continue
            server_id = server.spec.server_id
            upper = min(
                self.cpu.available(server_id),
                self.cpu.slices if self.dynamic_cpu else 1,
            )
            for slices in range(1, upper + 1):
                result.append(
                    Dispatch(
                        workflow_id,
                        ActionTarget(server.spec.tier, server_id),
                        slices,
                    )
                )
        return tuple(result)

    def _calculate(self, action: Dispatch, *, preview: bool) -> TransitionResult:
        workflow = self.workflows[action.workflow_id]
        progress = self.progress[action.workflow_id]
        stage = workflow.stages[progress.next_stage]
        believed_stage = self.beliefs[action.workflow_id].stages[progress.next_stage]
        believed = believed_stage.allowed(progress.observed_state, self.mode)
        # Policy previews use the observed contract only; independent truth
        # and exogenous failures are consulted exclusively during execution.
        actual = (
            believed
            if preview
            else stage.allowed(progress.actual_state, PermissionMode.CONDITIONAL)
        )
        task = Task(
            f"{workflow.workflow_id}:{progress.next_stage}",
            workflow.source_device_id,
            self.now_s,
            stage.input_bits,
            stage.output_bits,
            stage.compute_cycles,
            TaskRequirements(allowed_tiers=actual),
            TaskRequirements(allowed_tiers=believed),
        )
        state = self.physical
        if action.target.tier is not ExecutionTier.DEVICE:
            server_id = action.target.target_id
            rate = self.cpu.rate_hz(server_id, action.slices)
            state = replace(
                state,
                servers=tuple(
                    replace(
                        server,
                        spec=replace(server.spec, cpu_hz=rate),
                        available_at_s=self.now_s,
                    )
                    if server.spec.server_id == server_id
                    else server
                    for server in state.servers
                ),
            )
        event = (
            ExogenousEvent(0)
            if preview
            else self._failures.get(
                (workflow.workflow_id, progress.next_stage), ExogenousEvent(0)
            )
        )
        return transition(state, task, action.target, event, self.config)

    def preview(self, action: Dispatch) -> OffloadOutcome:
        if action not in self.actions_for(action.workflow_id):
            raise ValueError("dispatch is unavailable")
        return self._calculate(action, preview=True).outcome

    def preview_available(self) -> dict[Dispatch, OffloadOutcome]:
        """Compute previews after enumerating valid dispatches once."""
        return {
            action: self._calculate(action, preview=True).outcome
            for action in self.actions()
        }

    def preview_released_cpu(self, workflow_id: str) -> tuple[DeferredPreview, ...]:
        """Forecast a ready stage after scheduled remote reservations end.

        Observed permissions stay fixed. Projection never completes another
        stage or consults future verification results. These are optimistic
        capacity forecasts because other ready work may also use the server.
        """
        if not self.ready(workflow_id):
            raise ValueError("only ready stages can be deferred")
        progress = self.progress[workflow_id]
        stage = self.beliefs[workflow_id].stages[progress.next_stage]
        allowed = stage.allowed(progress.observed_state, self.mode)
        if allowed <= LOCAL and not self.shared_sources:
            return ()
        times = {
            running.finish_s
            for running in self.running.values()
            if running.action.target.tier is not ExecutionTier.DEVICE
            and running.finish_s > self.now_s
        }
        if self.shared_sources:
            source = self.workflows[workflow_id].source_device_id
            times.update(
                t
                for t in (
                    self.local_until.get(source, 0.0),
                    self.remote_until.get(source, 0.0),
                )
                if t > self.now_s
            )
        previews = []
        for release_s in sorted(times):
            projected = copy(self)
            projected.cpu = deepcopy(self.cpu)
            projected.cpu.release_completed(release_s)
            projected.physical = replace(self.physical, now_s=release_s)
            for action in projected.actions_for(workflow_id):
                if (
                    action.target.tier is not ExecutionTier.DEVICE
                    or self.shared_sources
                ):
                    previews.append(
                        DeferredPreview(release_s, action, projected.preview(action))
                    )
        return tuple(previews)

    def dispatch(self, action: Dispatch) -> None:
        if action not in self.actions_for(action.workflow_id):
            raise ValueError("dispatch is unavailable")
        result = self._calculate(action, preview=False)
        workflow = self.workflows[action.workflow_id]
        finish = self.now_s + result.outcome.total_latency_s
        if action.target.tier is ExecutionTier.DEVICE:
            self.local_until[workflow.source_device_id] = finish
        else:
            self.remote_until[workflow.source_device_id] = finish
        if action.target.tier is not ExecutionTier.DEVICE:
            self.cpu.reserve(
                Reservation(
                    action.workflow_id, action.target.target_id, action.slices, finish
                )
            )
        # Only the device battery persists from the atomic transition. Remote
        # queue availability is represented by the shared reservation ledger.
        device = result.next_state.device(workflow.source_device_id)
        self.physical = replace(
            self.physical,
            devices=tuple(
                replace(current, battery_j=device.battery_j)
                if current.spec.device_id == workflow.source_device_id
                else current
                for current in self.physical.devices
            ),
        )
        self.running[action.workflow_id] = RunningStage(action, finish, result.outcome)

    def next_event_s(self) -> float | None:
        times = [item.finish_s for item in self.running.values()]
        times.extend(
            w.arrival_s for w in self.workflows.values() if w.arrival_s > self.now_s
        )
        return min(times) if times else None

    def wait(self) -> None:
        next_event = self.next_event_s()
        if next_event is None:
            raise ValueError("no future event to wait for")
        self.physical = replace(self.physical, now_s=next_event)
        self.cpu.release_completed(self.now_s)
        for workflow_id, running in tuple(self.running.items()):
            if running.finish_s <= self.now_s:
                self._complete(workflow_id, running.outcome)
                del self.running[workflow_id]

    def _complete(self, workflow_id: str, outcome: OffloadOutcome) -> None:
        workflow = self.workflows[workflow_id]
        progress = self.progress[workflow_id]
        progress.hard_violation |= outcome.hard_constraint_violated
        progress.energy_j += outcome.device_energy_j
        progress.success_probability *= outcome.achieved_success_probability
        progress.accuracy = min(progress.accuracy, outcome.achieved_accuracy)
        if not outcome.completed:
            progress.finish_s = self.now_s
            return
        kind = workflow.stages[progress.next_stage].kind
        if kind is StageKind.TRANSFORM:
            progress.actual_state = progress.observed_state = DataState.TRANSFORMED
        elif kind is StageKind.VERIFY:
            event = self._verification.get(workflow_id, VerificationEvent())
            if event.actual_pass:
                progress.actual_state = DataState.VERIFIED
            if event.observed_pass:
                progress.observed_state = DataState.VERIFIED
        progress.next_stage += 1
        if progress.next_stage == len(workflow.stages):
            progress.finish_s = self.now_s
            progress.completed = True

    def reject(self, workflow_id: str) -> None:
        if not self.ready(workflow_id):
            raise ValueError("only ready workflows may be rejected")
        self.progress[workflow_id].finish_s = self.now_s

    def results(self) -> tuple[WorkflowResult, ...]:
        if not self.done:
            raise ValueError("results require all workflows to be terminal")
        rows = []
        for workflow_id, workflow in self.workflows.items():
            progress = self.progress[workflow_id]
            assert progress.finish_s is not None
            latency = progress.finish_s - workflow.arrival_s
            late = latency > workflow.deadline_s
            unreliable = (
                workflow.min_success_probability is not None
                and progress.success_probability < workflow.min_success_probability
            )
            inaccurate = (
                workflow.min_accuracy is not None
                and progress.accuracy < workflow.min_accuracy
            )
            success = progress.completed and not (
                late or unreliable or inaccurate or progress.hard_violation
            )
            rows.append(
                WorkflowResult(
                    workflow_id,
                    progress.completed,
                    success,
                    progress.hard_violation,
                    latency,
                    progress.energy_j,
                    late,
                    unreliable,
                    inaccurate,
                )
            )
        return tuple(rows)
