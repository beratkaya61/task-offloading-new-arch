"""Masked Gymnasium adapter for the separate workflow simulator."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import gymnasium as gym
import numpy as np
from numpy.typing import NDArray

from task_offloading.domain import ActionTarget, ExecutionTier
from task_offloading.sim.workflow import (
    DataState,
    Dispatch,
    StageKind,
    WorkflowSimulator,
)

Observation = NDArray[np.float32]
Factory = Callable[[int], WorkflowSimulator]


class WorkflowEnv(gym.Env[Observation, np.int64]):
    """Fixed action slots over a scenario family; mask is recomputed per event."""

    def __init__(
        self,
        factory: Factory,
        *,
        success_reward: bool = False,
        incomplete_penalty: float = 0.0,
        per_workflow_reward: bool = False,
        structured: bool = False,
        auto_prepare: bool = False,
        success_aware: bool = False,
        avoidable_wait_penalty: float = 0.0,
        shaping_gamma: float | None = None,
        remote_cost: float = 0.0,
        energy_weight: float = 0.0,
        late_remote_cost: float = 0.0,
        latency_weight: float = 0.0,
        urgent_shaping: float = 0.0,
    ) -> None:
        super().__init__()
        self.factory = factory
        self.success_reward = success_reward
        self.incomplete_penalty = incomplete_penalty
        self.per_workflow_reward = per_workflow_reward
        self.structured = structured
        self.auto_prepare = auto_prepare
        self.success_aware = success_aware
        if avoidable_wait_penalty < 0:
            raise ValueError("wait penalty must be nonnegative")
        self.avoidable_wait_penalty = avoidable_wait_penalty
        if shaping_gamma is not None and (
            not per_workflow_reward or not 0 < shaping_gamma <= 1
        ):
            raise ValueError(
                "dispatch shaping requires per-workflow rewards and valid gamma"
            )
        if remote_cost < 0:
            raise ValueError("remote resource cost must be nonnegative")
        self.shaping_gamma = shaping_gamma
        self.remote_cost = remote_cost
        if energy_weight < 0:
            raise ValueError("energy weight must be nonnegative")
        self.energy_weight = energy_weight
        if late_remote_cost < 0:
            raise ValueError("late remote cost must be nonnegative")
        self.late_remote_cost = late_remote_cost
        if latency_weight < 0:
            raise ValueError("latency weight must be nonnegative")
        self.latency_weight = latency_weight
        if urgent_shaping < 0 or (urgent_shaping and shaping_gamma is None):
            raise ValueError(
                "urgent shaping requires dispatch shaping and a nonnegative weight"
            )
        self.urgent_shaping = urgent_shaping
        self._running_potential: dict[str, float] = {}
        if success_aware and not auto_prepare:
            raise ValueError("success-aware dispatch requires the event adapter")
        self.sim = factory(0)
        self.workflow_ids = tuple(self.sim.workflows)
        self.targets = (
            ActionTarget(ExecutionTier.DEVICE, "local"),
            *(
                ActionTarget(s.spec.tier, s.spec.server_id)
                for s in self.sim.physical.servers
            ),
        )
        self.dispatches = tuple(
            Dispatch(workflow_id, target, slices)
            for workflow_id in self.workflow_ids
            for target in self.targets
            for slices in range(
                1,
                (1 if target.tier is ExecutionTier.DEVICE else self.sim.cpu.slices) + 1,
            )
        )
        self.wait_index = len(self.dispatches)
        self.dispatch_indices = {action: i for i, action in enumerate(self.dispatches)}
        self.workflow_feature_width = 9 + len(DataState) + 6 + len(self.targets) - 1
        if self.structured:
            self.workflow_feature_width += 8
            if len(self.targets) > 3:
                self.workflow_feature_width += 2
        self.action_space = gym.spaces.Discrete(
            self.wait_index + 1 + len(self.workflow_ids)
        )
        self.observation_space = gym.spaces.Box(
            -np.inf, np.inf, shape=self._observe().shape, dtype=np.float32
        )

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[Observation, dict[str, Any]]:
        super().reset(seed=seed)
        return self.start_scenario(
            self.factory(int(self.np_random.integers(0, 2**31)))
        ), {}

    def start_scenario(self, sim: WorkflowSimulator) -> Observation:
        self.sim = sim
        self._running_potential.clear()
        current_targets = (
            ActionTarget(ExecutionTier.DEVICE, "local"),
            *(
                ActionTarget(s.spec.tier, s.spec.server_id)
                for s in self.sim.physical.servers
            ),
        )
        if (
            tuple(self.sim.workflows) != self.workflow_ids
            or current_targets != self.targets
        ):
            raise ValueError("scenario family changed fixed action slots")
        if self.auto_prepare:
            self._advance_to_choice()
        if self.sim.done:
            raise ValueError("scenario terminated before a policy decision")
        return self._observe()

    def _advance_to_choice(self, *, screen_compute: bool = False) -> None:
        """Run mandatory independent local preparation and unavoidable waits."""
        sim = self.sim
        while not sim.done:
            ready = [key for key in self.workflow_ids if sim.ready(key)]
            for key in ready:
                stage = sim.beliefs[key].stages[sim.progress[key].next_stage]
                if stage.kind is not StageKind.COMPUTE:
                    actions = sim.actions_for(key)
                    if (
                        len(actions) != 1
                        or actions[0].target.tier is not ExecutionTier.DEVICE
                    ):
                        raise ValueError(
                            "automatic preparation needs a unique local action"
                        )
                    sim.dispatch(actions[0])
                elif screen_compute and self.success_aware:
                    self._dispatch_independent_local(key)
            if any(sim.ready(key) for key in ready):
                return
            if sim.next_event_s() is None:
                raise RuntimeError("workflow scheduler stalled")
            sim.wait()

    def _dispatch_independent_local(self, key: str) -> None:
        """Save shared CPU for jobs that can benefit from it in deterministic runs.

        This rule prioritizes joint completion success over energy or latency.
        It is intended for the one-workflow-per-device, no-failure scenarios.
        """
        sim = self.sim
        workflow = sim.beliefs[key]
        if (
            workflow.min_accuracy is not None
            or workflow.min_success_probability is not None
        ):
            return
        actions = sim.actions_for(key)
        local = next(
            (
                action
                for action in actions
                if action.target.tier is ExecutionTier.DEVICE
            ),
            None,
        )
        if local is None:
            return
        deadline = workflow.arrival_s + workflow.deadline_s
        outcome = sim.preview(local)
        if not outcome.completed:
            return
        if sim.now_s + outcome.total_latency_s <= deadline:
            sim.dispatch(local)
            return
        for action in actions:
            if action == local:
                continue
            preview = sim.preview(action)
            if preview.completed and sim.now_s + preview.total_latency_s <= deadline:
                return
        if any(
            forecast.outcome.completed and forecast.finish_s <= deadline
            for forecast in sim.preview_released_cpu(key)
        ):
            return
        # Even the earliest currently schedulable remote alternative is late.
        # Complete locally so a doomed task does not consume shared CPU.
        sim.dispatch(local)

    def action_masks(self) -> NDArray[np.bool_]:
        mask = np.zeros(self.action_space.n, dtype=np.bool_)
        for action in self.sim.actions():
            mask[self.dispatch_indices[action]] = True
        mask[self.wait_index] = self.sim.next_event_s() is not None
        mask[self.wait_index + 1 :] = [self.sim.ready(key) for key in self.workflow_ids]
        return mask

    def _observe(self) -> Observation:
        sim = self.sim
        values = [sim.now_s]
        for workflow_id in self.workflow_ids:
            workflow = sim.beliefs[workflow_id]
            progress = sim.progress[workflow_id]
            if workflow.arrival_s > sim.now_s:
                values.extend((0.0,) * self.workflow_feature_width)
                continue
            device = sim.physical.device(workflow.source_device_id)
            values.extend(
                (
                    float(sim.ready(workflow_id)),
                    float(workflow_id in sim.running),
                    float(progress.finish_s is not None),
                    progress.next_stage / 3,
                    workflow.arrival_s + workflow.deadline_s - sim.now_s,
                    device.battery_j / 100,
                    device.spec.cpu_hz / 1e9,
                    workflow.min_success_probability or 0.0,
                    workflow.min_accuracy or 0.0,
                )
            )
            values.extend(
                float(progress.observed_state is state) for state in DataState
            )
            # Expose the same optimistic, scheduled-release forecast available
            # to the wait-aware heuristic. This forecast uses observed
            # permissions only and never completes a future verification.
            forecasts = (
                sim.preview_released_cpu(workflow_id) if sim.ready(workflow_id) else ()
            )
            if forecasts:
                deadline = workflow.arrival_s + workflow.deadline_s
                best = min(
                    forecasts,
                    key=lambda forecast: (
                        not forecast.outcome.completed,
                        forecast.finish_s > deadline,
                        forecast.finish_s,
                        forecast.outcome.device_energy_j,
                    ),
                )
                values.extend(
                    (
                        1.0,
                        best.available_at_s - sim.now_s,
                        best.finish_s - sim.now_s,
                        float(best.action.slices),
                        best.outcome.device_energy_j,
                        float(best.outcome.completed),
                    )
                )
                values.extend(
                    float(best.action.target == target) for target in self.targets[1:]
                )
            else:
                values.extend((0.0,) * (6 + len(self.targets) - 1))
            if self.structured:
                if len(self.targets) > 3:
                    values.extend(
                        (
                            max(
                                0.0,
                                sim.local_until.get(workflow.source_device_id, 0.0)
                                - sim.now_s,
                            ),
                            max(
                                0.0,
                                sim.remote_until.get(workflow.source_device_id, 0.0)
                                - sim.now_s,
                            ),
                        )
                    )
                final = workflow.stages[-1]
                running = sim.running.get(workflow_id)
                values.extend(
                    (
                        final.compute_cycles / device.spec.cpu_hz,
                        final.input_bits / 1e6,
                        final.output_bits / 1e6,
                        workflow.deadline_s,
                        max(0.0, running.finish_s - sim.now_s) if running else 0.0,
                        float(ExecutionTier.DEVICE in final.base_tiers),
                        float(ExecutionTier.EDGE in final.verified_tiers),
                        float(ExecutionTier.CLOUD in final.verified_tiers),
                    )
                )
        for target in self.targets[1:]:
            server = sim.physical.server(target.target_id)
            link = sim.physical.link(target.target_id)
            values.extend(
                (
                    sim.cpu.available(target.target_id) / sim.cpu.slices,
                    server.spec.cpu_hz / 1e9,
                    float(server.is_available),
                    link.uplink_rate_bps / 1e9,
                    link.downlink_rate_bps / 1e9,
                )
            )
        previews = np.zeros((len(self.dispatches), 6), dtype=np.float32)
        for action, preview in sim.preview_available().items():
            previews[self.dispatch_indices[action]] = (
                1,
                preview.total_latency_s,
                preview.device_energy_j,
                preview.achieved_success_probability,
                preview.achieved_accuracy,
                float(preview.completed),
            )
        return np.concatenate((np.asarray(values, dtype=np.float32), previews.ravel()))

    def step(
        self, action: int | np.int64
    ) -> tuple[Observation, float, bool, bool, dict[str, Any]]:
        action = int(action)
        mask = self.action_masks()
        if not 0 <= action < len(mask) or not mask[action]:
            raise ValueError("invalid masked workflow action")
        finished_before = {
            key
            for key, progress in self.sim.progress.items()
            if progress.finish_s is not None
        }
        wait_cost = 0.0
        resource_cost = 0.0
        potential_before = sum(self._running_potential.values())
        if action < self.wait_index:
            dispatch = self.dispatches[action]
            if (
                self.shaping_gamma is not None
                or self.remote_cost
                or self.late_remote_cost
            ):
                workflow = self.sim.beliefs[dispatch.workflow_id]
                progress = self.sim.progress[dispatch.workflow_id]
                outcome = self.sim.preview(dispatch)
                finish = self.sim.now_s + outcome.total_latency_s
                if (
                    self.shaping_gamma is not None
                    and progress.next_stage == len(workflow.stages) - 1
                ):
                    # Only observable previews are used for shaping. The real
                    # outcome is still scored at the simulator completion event.
                    self._running_potential[dispatch.workflow_id] = float(
                        outcome.completed
                        and finish <= workflow.arrival_s + workflow.deadline_s
                        and (
                            workflow.min_success_probability is None
                            or progress.success_probability
                            * outcome.achieved_success_probability
                            >= workflow.min_success_probability
                        )
                        and (
                            workflow.min_accuracy is None
                            or min(progress.accuracy, outcome.achieved_accuracy)
                            >= workflow.min_accuracy
                        )
                    )
                    if self.urgent_shaping:
                        margin = (
                            workflow.arrival_s + workflow.deadline_s - finish
                        ) / workflow.deadline_s
                        urgency = 1.0 - min(1.0, max(0.0, margin))
                        self._running_potential[dispatch.workflow_id] *= (
                            1.0 + self.urgent_shaping * urgency
                        )
                if (
                    self.remote_cost
                    and dispatch.target.tier is not ExecutionTier.DEVICE
                ):
                    resource_cost = self.remote_cost * min(
                        2.0,
                        dispatch.slices
                        / self.sim.cpu.slices
                        * outcome.total_latency_s
                        / workflow.deadline_s,
                    )
                if dispatch.target.tier is not ExecutionTier.DEVICE and (
                    not outcome.completed
                    or finish > workflow.arrival_s + workflow.deadline_s
                ):
                    resource_cost += self.late_remote_cost
            self.sim.dispatch(dispatch)
        elif action == self.wait_index:
            if self.avoidable_wait_penalty and any(
                outcome.completed
                and self.sim.now_s + outcome.total_latency_s
                <= self.sim.beliefs[candidate.workflow_id].arrival_s
                + self.sim.beliefs[candidate.workflow_id].deadline_s
                for candidate, outcome in self.sim.preview_available().items()
            ):
                wait_cost = self.avoidable_wait_penalty
            self.sim.wait()
        else:
            self.sim.reject(self.workflow_ids[action - self.wait_index - 1])
        if self.auto_prepare:
            self._advance_to_choice(screen_compute=True)
        shaping = 0.0
        if self.shaping_gamma is not None:
            self._running_potential = {
                key: value
                for key, value in self._running_potential.items()
                if key in self.sim.running
            }
            shaping = (
                self.shaping_gamma * sum(self._running_potential.values())
                - potential_before
            )
        reward = 0.0
        info: dict[str, Any] = {}
        if self.per_workflow_reward:
            for key, progress in self.sim.progress.items():
                if progress.finish_s is None or key in finished_before:
                    continue
                workflow = self.sim.workflows[key]
                success = progress.completed and not (
                    progress.hard_violation
                    or progress.finish_s - workflow.arrival_s > workflow.deadline_s
                    or (
                        workflow.min_success_probability is not None
                        and progress.success_probability
                        < workflow.min_success_probability
                    )
                    or (
                        workflow.min_accuracy is not None
                        and progress.accuracy < workflow.min_accuracy
                    )
                )
                reward += (
                    float(success)
                    - 2 * float(progress.hard_violation)
                    - self.incomplete_penalty * float(not progress.completed)
                    - self.energy_weight * progress.energy_j / 0.05
                    - self.latency_weight
                    * (progress.finish_s - workflow.arrival_s)
                    / 0.5
                    - (
                        0.0
                        if self.success_reward
                        else float(not progress.completed)
                        + (progress.finish_s - workflow.arrival_s) / 2
                        + progress.energy_j
                    )
                )
        if self.sim.done:
            results = self.sim.results()
            # Terminal reward follows the joint success objective, with a
            # separate hard-violation penalty and physical costs.
            terminal_reward = sum(
                float(row.success)
                - 2 * float(row.hard_violation)
                - self.incomplete_penalty * float(not row.completed)
                - self.energy_weight * row.energy_j / 0.05
                - self.latency_weight * row.latency_s / 0.5
                - (
                    0.0
                    if self.success_reward
                    else float(not row.completed) + row.latency_s / 2 + row.energy_j
                )
                for row in results
            )
            if not self.per_workflow_reward:
                reward = terminal_reward
            info["workflow_results"] = results
        return (
            self._observe(),
            reward + shaping - wait_cost - resource_cost,
            self.sim.done,
            False,
            info,
        )
