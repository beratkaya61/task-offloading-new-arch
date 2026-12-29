"""Paired synthetic development comparison of masked PPO, Double DQN and rules."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import subprocess
import sys
import time
import zipfile
from collections import deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import replace
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np
import torch
import gymnasium as gym
from run_conditional_workflow_benchmark import (
    FIXED_ARRIVAL_REFERENCE_GHZ,
    FIXED_BACKHAUL_MBPS,
    FIXED_CLOUD_GHZ,
    FIXED_CLOUD_ONE_WAY_MS,
    FIXED_DEADLINE_CLOUD_GHZ,
    FIXED_DEADLINE_DEVICE_GHZ,
    FIXED_DEADLINE_EDGE_GHZ,
    FIXED_DEVICE_COUNT,
    FIXED_DEVICE_GHZ,
    FIXED_EDGE_GHZ,
    FIXED_LIMITED_ENERGY_J,
    FIXED_LIMITED_ENERGY_PROBABILITY,
    FIXED_NEAR_RATE_MBPS,
    FIXED_NORMAL_ENERGY_J,
    FIXED_OTHER_RATE_MBPS,
    FIXED_RX_POWER_W,
    FIXED_TASK_CPU_POWER_W,
    FIXED_TX_POWER_W,
    FIXED_WAIT_POWER_W,
    evaluate_method,
    fixed_network_scenario,
    scenario,
)
from sb3_contrib import MaskablePPO
from sb3_contrib.common.maskable.policies import MaskableActorCriticPolicy
from stable_baselines3.common.callbacks import BaseCallback
from torch import nn

from task_offloading.env.workflow import WorkflowEnv
from task_offloading.sim.workflow import PermissionMode, WorkflowSimulator

CELLS = list(
    product((4, 8, 16), (1.8, 3.0, 5.0), ("all_pass", "honest_mixed", "false_approval"))
)
DIVERSE_CELLS = list(
    product(
        (4, 8, 16),
        (1.15, 1.8, 3.0),
        ("all_pass", "honest_mixed", "false_approval"),
        (0.5, 1.5, 3.0),
    )
)
EXPANDED_CELLS = list(
    product(
        (4, 8, 16),
        (1.0, 1.15, 1.4, 1.8, 2.5, 3.0),
        ("all_pass", "honest_mixed", "false_approval"),
        (0.3, 0.5, 1.0, 1.5, 2.5, 3.0, 4.0),
    )
)
HARD_CELLS = [cell for cell in EXPANDED_CELLS if cell[1] <= 1.4 and cell[3] >= 2.5]
HARD_EPISODES_PER_CELL = 40
FIXED_TOPOLOGY_CELLS = [cell for cell in EXPANDED_CELLS if cell[0] == 4]
FIXED_TOPOLOGY_CELLS = [(FIXED_CLOUD_GHZ, *cell[1:]) for cell in FIXED_TOPOLOGY_CELLS]


def hard_training_scenario(
    cell_index: int, episode: int, count: int
) -> WorkflowSimulator:
    capacity, factor, verifier, load = HARD_CELLS[cell_index]
    physical, flows, events = scenario(
        (count, capacity, factor, verifier),
        310000000000 + cell_index * 100000 + episode,
        multilevel=True,
        offered_load=load,
        diverse=True,
        expanded=True,
    )
    return WorkflowSimulator(physical, flows, verification=events)


class SharedWorkflowScores(nn.Module):
    """Shared task encoder with pooled information about competing tasks."""

    resource_aware = False
    remote_nodes = 2

    def __init__(self, count: int, job_width: int) -> None:
        super().__init__()
        self.count = count
        self.job_width = job_width
        self.option_count = 1 + 2 * self.remote_nodes
        self.system_width = 5 * self.remote_nodes
        self.job_encoder = nn.Sequential(
            nn.Linear(job_width + 8 * self.option_count, 64),
            nn.Tanh(),
            nn.Linear(64, 64),
            nn.Tanh(),
        )
        self.context_encoder = nn.Sequential(
            nn.Linear(
                1 + self.system_width + 64 * 2 + 2 + (8 if self.resource_aware else 0),
                64,
            ),
            nn.Tanh(),
        )
        self.dispatch_head = nn.Sequential(
            nn.Linear(128, 64), nn.Tanh(), nn.Linear(64, 6)
        )
        self.wait_head = nn.Linear(64, 1)

    def encode(self, obs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        if obs.ndim == 1:
            obs = obs.unsqueeze(0)
        stop = 1 + self.count * self.job_width
        jobs = obs[:, 1:stop].reshape(-1, self.count, self.job_width)
        system = torch.cat((obs[:, :1], obs[:, stop : stop + self.system_width]), dim=1)
        previews = obs[:, stop + self.system_width :].reshape(
            -1, self.count, self.option_count, 6
        )
        deadline = jobs[:, :, -5].clamp_min(0.01).unsqueeze(-1)
        slack = jobs[:, :, 4:5]
        duration = previews[..., 1]
        margins = ((slack - duration) / deadline).clamp(-5, 5)
        margins = margins * previews[..., 0]
        duration_ratio = (duration / deadline).clamp(0, 5)
        inputs = torch.cat((jobs, previews.flatten(2), margins, duration_ratio), dim=-1)
        embedded = self.job_encoder(torch.sign(inputs) * torch.log1p(inputs.abs()))
        active = (jobs[..., 0] + jobs[..., 1]).clamp(0, 1).unsqueeze(-1)
        ready = jobs[..., 0:1]
        pooled = (embedded * active).sum(dim=1) / active.sum(dim=1).clamp_min(1)
        urgent = (embedded * ready).sum(dim=1) / ready.sum(dim=1).clamp_min(1)
        counts = torch.cat((active.sum(dim=1), ready.sum(dim=1)), dim=-1)
        resource_features = []
        if self.resource_aware:
            feasible = (
                (previews[..., 0] > 0.5)
                & (previews[..., 5] > 0.5)
                & (duration <= slack)
                & (ready > 0.5)
            )
            local = feasible[..., 0]
            edge = feasible[..., 1:-2].any(dim=-1)
            cloud = feasible[..., -2:].any(dim=-1)
            remote_only = (~local) & (edge | cloud)
            urgent_remote = remote_only & (
                slack.squeeze(-1) / deadline.squeeze(-1) < 0.5
            )
            ready_jobs = ready.squeeze(-1) > 0.5
            resource_features = [
                torch.log1p(
                    torch.stack(
                        [
                            local.sum(1),
                            edge.sum(1),
                            cloud.sum(1),
                            remote_only.sum(1),
                            (remote_only & edge & ~cloud).sum(1),
                            (remote_only & cloud & ~edge).sum(1),
                            urgent_remote.sum(1),
                            (ready_jobs & ~(local | edge | cloud)).sum(1),
                        ],
                        dim=-1,
                    ).float()
                )
            ]
        context = self.context_encoder(
            torch.cat(
                (
                    torch.sign(system) * torch.log1p(system.abs()),
                    pooled,
                    urgent,
                    torch.log1p(counts),
                    *resource_features,
                ),
                dim=-1,
            )
        )
        return embedded, context

    def score(self, embedded: torch.Tensor, context: torch.Tensor) -> torch.Tensor:
        task_scores = self.dispatch_head(
            torch.cat(
                (embedded, context.unsqueeze(1).expand(-1, self.count, -1)), dim=-1
            )
        )
        return torch.cat(
            (
                task_scores[..., :5].flatten(1),
                self.wait_head(context),
                task_scores[..., 5],
            ),
            dim=1,
        )

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        scores = self.score(*self.encode(obs))
        return scores.squeeze(0) if obs.ndim == 1 else scores


class SharedWorkflowExtractor(SharedWorkflowScores):
    def __init__(self, count: int, job_width: int) -> None:
        super().__init__(count, job_width)
        self.critic = nn.Linear(64, 1)

    def forward(self, obs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        embedded, context = self.encode(obs)
        return self.score(embedded, context), self.critic(context)

    def forward_actor(self, obs: torch.Tensor) -> torch.Tensor:
        return self.score(*self.encode(obs))

    def forward_critic(self, obs: torch.Tensor) -> torch.Tensor:
        return self.critic(self.encode(obs)[1])


class SharedWorkflowPolicy(MaskableActorCriticPolicy):
    def _build(self, lr_schedule) -> None:
        count = (int(self.action_space.n) - 1) // 6
        width = (self.features_dim - 11) // count - 30
        if self.features_dim != 11 + count * (width + 30) or width != 28:
            raise ValueError(
                "shared policy requires structured device-edge-cloud observations"
            )
        self.mlp_extractor = SharedWorkflowExtractor(count, width)
        self.action_net = nn.Identity()
        self.value_net = nn.Identity()
        self.optimizer = self.optimizer_class(
            self.parameters(), lr=lr_schedule(1), **self.optimizer_kwargs
        )


class ActionWorkflowScores(SharedWorkflowScores):
    """Score each legal task/target/share option using shared learned weights."""

    def __init__(self, count: int, job_width: int) -> None:
        super().__init__(count, job_width)
        del self.dispatch_head
        self.job_context = nn.Linear(128, 48)
        self.option_encoder = nn.Linear(18 + (5 if self.remote_nodes > 2 else 0), 48)
        self.option_score = nn.Sequential(nn.Tanh(), nn.Linear(48, 1))
        self.reject_head = nn.Sequential(nn.Tanh(), nn.Linear(48, 1))
        # Each slot identifies its target and requested fraction of server CPU.
        self.register_buffer(
            "option_types",
            torch.tensor(
                [[1.0, 0.0, 0.0, 0.0]]
                + [
                    [0.0, 1.0, 0.0, fraction]
                    for _ in range(self.remote_nodes - 1)
                    for fraction in (0.5, 1.0)
                ]
                + [[0.0, 0.0, 1.0, fraction] for fraction in (0.5, 1.0)]
            ),
            persistent=False,
        )

    def action_logits(
        self, obs: torch.Tensor, embedded: torch.Tensor, context: torch.Tensor
    ) -> torch.Tensor:
        if obs.ndim == 1:
            obs = obs.unsqueeze(0)
        stop = 1 + self.count * self.job_width
        jobs = obs[:, 1:stop].reshape(-1, self.count, self.job_width)
        previews = obs[:, stop + self.system_width :].reshape(
            -1, self.count, self.option_count, 6
        )
        deadline = jobs[..., -5:].select(-1, 0).clamp_min(0.01).unsqueeze(-1)
        slack = jobs[..., 4:5]
        duration = previews[..., 1]
        feasible = (
            (previews[..., 0] > 0.5) & (previews[..., 5] > 0.5) & (duration <= slack)
        )
        types = self.option_types.view(1, 1, self.option_count, 4).expand(
            jobs.shape[0], self.count, -1, -1
        )
        occupancy = (duration / deadline * types[..., 3]).clamp(0, 5)
        local_feasible = feasible[..., :1].expand(-1, -1, self.option_count)
        local_duration = jobs[..., -8:-7].expand(-1, -1, self.option_count)
        forecast_feasible = (
            (jobs[..., 12:13] > 0.5)
            & (jobs[..., 14:15] <= slack)
            & (jobs[..., 17:18] > 0.5)
        ).expand(-1, -1, self.option_count)
        target_features = []
        if self.remote_nodes > 2:
            remote = (
                obs[:, stop : stop + self.system_width]
                .reshape(-1, self.remote_nodes, 5)
                .repeat_interleave(2, dim=1)
            )
            local = torch.zeros_like(remote[:, :1])
            target_features = [
                torch.cat((local, remote), dim=1)
                .unsqueeze(1)
                .expand(-1, self.count, -1, -1)
            ]
        options = torch.cat(
            (
                previews,
                types,
                torch.stack(
                    (
                        ((slack - duration) / deadline).clamp(-5, 5),
                        (duration / deadline).clamp(0, 5),
                        occupancy,
                        feasible.float(),
                        local_feasible.float(),
                        (local_duration / deadline).clamp(0, 5),
                        forecast_feasible.float(),
                        (slack / deadline)
                        .expand(-1, -1, self.option_count)
                        .clamp(-5, 5),
                    ),
                    dim=-1,
                ),
                *target_features,
            ),
            dim=-1,
        )
        task = self.job_context(
            torch.cat(
                (embedded, context.unsqueeze(1).expand(-1, self.count, -1)), dim=-1
            )
        )
        logits = self.option_score(
            task.unsqueeze(2)
            + self.option_encoder(torch.sign(options) * torch.log1p(options.abs()))
        ).squeeze(-1)
        return torch.cat(
            (
                logits.flatten(1),
                self.wait_head(context),
                self.reject_head(task).squeeze(-1),
            ),
            dim=1,
        )

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        logits = self.action_logits(obs, *self.encode(obs))
        return logits.squeeze(0) if obs.ndim == 1 else logits


class ActionWorkflowExtractor(ActionWorkflowScores):
    def __init__(self, count: int, job_width: int) -> None:
        super().__init__(count, job_width)
        self.critic = nn.Sequential(nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 1))

    def forward(self, obs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        embedded, context = self.encode(obs)
        return self.action_logits(obs, embedded, context), self.critic(context)

    def forward_actor(self, obs: torch.Tensor) -> torch.Tensor:
        return self.action_logits(obs, *self.encode(obs))

    def forward_critic(self, obs: torch.Tensor) -> torch.Tensor:
        return self.critic(self.encode(obs)[1])


class ActionWorkflowPolicy(SharedWorkflowPolicy):
    extractor_class = ActionWorkflowExtractor

    def _build(self, lr_schedule) -> None:
        remote_nodes = self.extractor_class.remote_nodes
        option_count = 1 + 2 * remote_nodes
        system_width = 1 + 5 * remote_nodes
        count = (int(self.action_space.n) - 1) // (option_count + 1)
        width = (self.features_dim - system_width) // count - 6 * option_count
        if self.features_dim != system_width + count * (
            width + 6 * option_count
        ) or width != 26 + remote_nodes + (2 if remote_nodes > 2 else 0):
            raise ValueError(
                "action policy requires structured device-edge-cloud observations"
            )
        self.mlp_extractor = self.extractor_class(count, width)
        self.action_net = nn.Identity()
        self.value_net = nn.Identity()
        self.optimizer = self.optimizer_class(
            self.parameters(), lr=lr_schedule(1), **self.optimizer_kwargs
        )


class ResourceActionWorkflowScores(ActionWorkflowScores):
    resource_aware = True


class ResourceActionWorkflowExtractor(ActionWorkflowExtractor):
    resource_aware = True


class ResourceActionWorkflowPolicy(ActionWorkflowPolicy):
    extractor_class = ResourceActionWorkflowExtractor


class FixedNetworkResourceScores(ResourceActionWorkflowScores):
    remote_nodes = len(FIXED_EDGE_GHZ) + 1


class FixedNetworkResourceExtractor(ResourceActionWorkflowExtractor):
    remote_nodes = len(FIXED_EDGE_GHZ) + 1


class FixedNetworkResourcePolicy(ActionWorkflowPolicy):
    extractor_class = FixedNetworkResourceExtractor


def make_sim(
    seed: int,
    *,
    count: int = 2,
    multilevel: bool = False,
    diverse: bool = False,
    expanded: bool = False,
    curriculum_level: int = 2,
    hard_sampling: float = 0.0,
    fixed_topology: bool = False,
) -> WorkflowSimulator:
    rng = random.Random(seed)
    if (
        hard_sampling
        and not fixed_topology
        and curriculum_level == 2
        and rng.random() < hard_sampling
    ):
        return hard_training_scenario(
            rng.randrange(len(HARD_CELLS)), rng.randrange(HARD_EPISODES_PER_CELL), count
        )
    capacity, factor, verifier, load = (
        rng.choice(FIXED_TOPOLOGY_CELLS)
        if fixed_topology
        else rng.choice(DIVERSE_CELLS)
        if diverse
        else (*rng.choice(CELLS), 1.0)
    )
    if expanded:
        load = rng.choice((0.3, 0.5, 1.0, 1.5, 2.5, 3.0, 4.0))
        factor = rng.choice((1.0, 1.15, 1.4, 1.8, 2.5, 3.0))
        if curriculum_level == 0:
            load = rng.choice((0.3, 0.5, 1.0, 1.5))
            factor = rng.choice((1.8, 2.5, 3.0))
        elif curriculum_level == 1:
            load = rng.choice((0.5, 1.0, 1.5, 2.5, 3.0))
            factor = rng.choice((1.15, 1.4, 1.8, 2.5, 3.0))
    if fixed_topology:
        if hard_sampling and curriculum_level == 2 and rng.random() < hard_sampling:
            factor = rng.choice((1.0, 1.15, 1.4))
            load = rng.choice((2.5, 3.0, 4.0))
        physical, flows, events = fixed_network_scenario(
            (count, capacity, factor, verifier),
            80000000000000 + count * 10000000000 + seed,
            offered_load=load,
        )
        return WorkflowSimulator(physical, flows, verification=events)
    physical, flows, events = scenario(
        (count, capacity, factor, verifier),
        seed + 300000000000,
        multilevel=multilevel,
        offered_load=load,
        diverse=diverse,
        expanded=expanded,
    )
    return WorkflowSimulator(physical, flows, verification=events)


class PrioritizedLevelReplay:
    """Replay observed training scenarios using learning error and staleness."""

    replay_probability = 0.5
    staleness_weight = 0.1

    def __init__(self) -> None:
        self.scores: dict[int, float] = {}
        self.last_sampled: dict[int, int] = {}
        self.draws = 0
        self.replayed = 0
        self.updates = 0

    def sample(self, fresh_seed: int, rng: np.random.Generator) -> int:
        self.draws += 1
        seed = fresh_seed
        if self.scores and rng.random() < self.replay_probability:
            levels = sorted(self.scores, key=self.scores.__getitem__, reverse=True)
            ranks = 1.0 / np.arange(1, len(levels) + 1)
            ages = np.asarray(
                [self.draws - self.last_sampled[level] for level in levels],
                dtype=float,
            )
            probabilities = (
                (1 - self.staleness_weight) * ranks / ranks.sum()
                + self.staleness_weight * ages / ages.sum()
            )
            seed = int(rng.choice(levels, p=probabilities))
            self.replayed += 1
        self.last_sampled[seed] = self.draws
        return seed

    def update(self, levels, errors) -> None:
        by_level: dict[int, list[float]] = {}
        for level, error in zip(levels, errors, strict=True):
            if level is not None:
                by_level.setdefault(level, []).append(abs(float(error)))
        for level, values in by_level.items():
            score = float(np.mean(values))
            self.scores[level] = 0.5 * (
                self.scores.get(level, score) + score
            )
        self.updates += len(by_level)

    def summary(self) -> dict:
        return {
            "unique_levels": len(self.last_sampled),
            "scored_levels": len(self.scores),
            "draws": self.draws,
            "replayed": self.replayed,
            "score_updates": self.updates,
        }


class LevelReplayWorkflowEnv(WorkflowEnv):
    """Enable level replay only in the full-diversity curriculum stage."""

    def __init__(self, factory, **options):
        super().__init__(factory, **options)
        self.level_replay = PrioritizedLevelReplay()
        self.training_level: int | None = None

    def reset(self, *, seed=None, options=None):
        gym.Env.reset(self, seed=seed)
        scenario_seed = int(self.np_random.integers(0, 2**31))
        self.training_level = None
        if self.factory.keywords.get("curriculum_level", 2) == 2:
            scenario_seed = self.level_replay.sample(scenario_seed, self.np_random)
            self.training_level = scenario_seed
        return self.start_scenario(self.factory(scenario_seed)), {}

    def step(self, action):
        result = super().step(action)
        result[-1]["training_level"] = self.training_level
        return result


class PrioritizedTransitionReplay:
    """Proportional replay with importance-sampling correction for Double DQN."""

    def __init__(self, capacity: int, seed: int, alpha: float = 0.6):
        self.capacity = capacity
        self.alpha = alpha
        self.items: list[tuple] = []
        self.priorities = np.zeros(capacity, dtype=np.float64)
        self.position = 0
        self.max_priority = 1.0
        self.rng = np.random.default_rng(seed)
        self.samples = 0

    def __len__(self):
        return len(self.items)

    def append(self, transition):
        if len(self.items) < self.capacity:
            self.items.append(transition)
        else:
            self.items[self.position] = transition
        self.priorities[self.position] = self.max_priority
        self.position = (self.position + 1) % self.capacity

    def sample(self, count: int, beta: float):
        weights = self.priorities[:len(self)] ** self.alpha
        probabilities = weights / weights.sum()
        indices = self.rng.choice(len(self), size=count, p=probabilities)
        correction = (len(self) * probabilities[indices]) ** (-beta)
        correction /= (len(self) * probabilities.min()) ** (-beta)
        self.samples += count
        return [self.items[i] for i in indices], indices, correction.astype(np.float32)

    def update(self, indices, errors):
        priorities = np.abs(np.asarray(errors, dtype=np.float64)) + 1e-6
        self.priorities[indices] = priorities
        self.max_priority = max(self.max_priority, float(priorities.max()))


def teacher_action(env: WorkflowEnv, deferred: set[str]) -> int:
    """Choose exactly the wait-aware EDF heuristic's next environment action."""
    sim = env.sim
    while True:
        actions = tuple(a for a in sim.actions() if a.workflow_id not in deferred)
        if not actions:
            if sim.next_event_s() is None:
                raise RuntimeError("teacher stalled")
            deferred.clear()
            return env.wait_index
        flow_id = min(
            {a.workflow_id for a in actions},
            key=lambda key: (
                sim.beliefs[key].arrival_s + sim.beliefs[key].deadline_s,
                key,
            ),
        )
        flow = sim.beliefs[flow_id]
        deadline = flow.arrival_s + flow.deadline_s
        previews = {a: sim.preview(a) for a in actions if a.workflow_id == flow_id}
        chosen = min(
            previews,
            key=lambda a: (
                not previews[a].completed,
                sim.now_s + previews[a].total_latency_s > deadline,
                previews[a].total_latency_s,
                previews[a].device_energy_j,
                a.target.target_id,
                a.slices,
            ),
        )
        immediate = previews[chosen]
        finish = sim.now_s + immediate.total_latency_s
        rank = (
            not immediate.completed,
            finish > deadline,
            finish,
            immediate.device_energy_j,
        )
        if any(
            (
                not p.outcome.completed,
                p.finish_s > deadline,
                p.finish_s,
                p.outcome.device_energy_j,
            )
            < rank
            for p in sim.preview_released_cpu(flow_id)
        ):
            deferred.add(flow_id)
            continue
        return env.dispatch_indices[chosen]


def capacity_aware_action(env: WorkflowEnv, deferred: set[str]) -> int:
    """Prefer independent successful work and save shared CPU for feasible jobs."""
    sim = env.sim
    feasible = []
    delayed = False
    local_fallback = []
    previews = sim.preview_available()
    for action, outcome in previews.items():
        flow = sim.beliefs[action.workflow_id]
        slack = flow.arrival_s + flow.deadline_s - sim.now_s
        if action.target.target_id == "local":
            if outcome.completed and outcome.total_latency_s <= slack:
                return env.dispatch_indices[action]
            local_fallback.append(action)
        elif outcome.completed and outcome.total_latency_s <= slack:
            feasible.append((action, outcome, slack))
    if feasible:
        # CPU share times reservation duration approximates opportunity cost.
        # Select an urgent job and the cheapest share that still meets its deadline.
        choices = {}
        for action, outcome, slack in feasible:
            rank = (
                action.slices * outcome.total_latency_s,
                outcome.total_latency_s,
                action.target.target_id,
                action.slices,
            )
            previous = choices.get(action.workflow_id)
            if previous is None or rank < previous[0]:
                choices[action.workflow_id] = (
                    rank,
                    action,
                    slack,
                    outcome.total_latency_s,
                )
        _, action, _, _ = min(
            choices.values(),
            key=lambda item: (item[2] - item[3], item[0], item[1].workflow_id),
        )
        return env.dispatch_indices[action]
    for key in {action.workflow_id for action in previews}:
        flow = sim.beliefs[key]
        deadline = flow.arrival_s + flow.deadline_s
        if any(
            forecast.outcome.completed and forecast.finish_s <= deadline
            for forecast in sim.preview_released_cpu(key)
        ):
            delayed = True
            break
    if delayed and sim.next_event_s() is not None:
        return env.wait_index
    if local_fallback:
        action = min(
            local_fallback,
            key=lambda a: (
                sim.beliefs[a.workflow_id].arrival_s
                + sim.beliefs[a.workflow_id].deadline_s,
                a.workflow_id,
            ),
        )
        return env.dispatch_indices[action]
    return teacher_action(env, deferred)


def teacher_examples(
    env: WorkflowEnv, episodes: int, seed: int, *, capacity_teacher: bool = False
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    observations, actions, masks = [], [], []
    for episode in range(episodes):
        obs, _ = env.reset(seed=seed + episode)
        done = False
        deferred: set[str] = set()
        while not done:
            mask = env.action_masks()
            action = (
                capacity_aware_action(env, deferred)
                if capacity_teacher and episode % 2
                else teacher_action(env, deferred)
            )
            if not mask[action]:
                raise AssertionError("teacher selected an invalid action")
            observations.append(obs)
            actions.append(action)
            masks.append(mask)
            now = env.sim.now_s
            obs, _, done, _, _ = env.step(action)
            if env.sim.now_s != now:
                deferred.clear()
    return np.asarray(observations), np.asarray(actions), np.asarray(masks)


def summarize_outcomes(outcomes) -> dict:
    return {
        "tasks": len(outcomes),
        "successes": sum(row.success for row in outcomes),
        "hard_violations": sum(row.hard_violation for row in outcomes),
        "completed": sum(row.completed for row in outcomes),
        "deadline_misses": sum(row.deadline_missed for row in outcomes),
        "mean_latency_ms": 1000
        * sum(row.latency_s for row in outcomes)
        / len(outcomes),
        "mean_device_energy_mj": 1000
        * sum(row.energy_j for row in outcomes)
        / len(outcomes),
    }


def evaluate_rule(env, physical, flows, events, *, capacity: bool) -> dict:
    env.start_scenario(WorkflowSimulator(physical, flows, verification=events))
    deferred: set[str] = set()
    done = False
    while not done:
        now = env.sim.now_s
        action = (
            capacity_aware_action(env, deferred)
            if capacity
            else teacher_action(env, deferred)
        )
        _, _, done, _, info = env.step(action)
        if env.sim.now_s != now:
            deferred.clear()
    return summarize_outcomes(info["workflow_results"])


def fit_teacher_ppo(
    model: MaskablePPO,
    examples: tuple[np.ndarray, np.ndarray, np.ndarray],
    seed: int,
    epochs: int = 3,
) -> None:
    observations, actions, masks = examples
    rng = np.random.default_rng(seed)
    model.policy.set_training_mode(True)
    for _ in range(epochs):
        for batch in np.array_split(
            rng.permutation(len(actions)), max(1, (len(actions) + 127) // 128)
        ):
            x = torch.as_tensor(observations[batch])
            a = torch.as_tensor(actions[batch])
            mask = torch.as_tensor(masks[batch])
            distribution = model.policy.get_distribution(x, action_masks=mask)
            loss = -distribution.log_prob(a).mean()
            model.policy.optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.policy.parameters(), 0.5)
            model.policy.optimizer.step()


class DemonstrationPPO(MaskablePPO):
    """PPO with a small supervised update on training-only demonstrations."""

    demonstrations = None
    imitation_weight = 0.0

    def _excluded_save_params(self):
        return [*super()._excluded_save_params(), "demonstrations", "demonstration_rng"]

    def train(self) -> None:
        super().train()
        if self.demonstrations is None or not self.imitation_weight:
            return
        observations, actions, masks = self.demonstrations
        batch = self.demonstration_rng.integers(len(actions), size=128)
        distribution = self.policy.get_distribution(
            torch.as_tensor(observations[batch]),
            action_masks=torch.as_tensor(masks[batch]),
        )
        loss = (
            -self.imitation_weight
            * distribution.log_prob(torch.as_tensor(actions[batch])).mean()
        )
        self.policy.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy.parameters(), 0.5)
        self.policy.optimizer.step()


def validation_score(env: WorkflowEnv, predict) -> tuple[float, int, float]:
    """Use the same training-disjoint tasks for validation and the Greedy reference."""
    count = len(env.workflow_ids)
    successes = violations = tasks = incomplete = 0
    energy = latency = 0.0
    expanded = bool(env.factory.keywords.get("expanded", False))
    fixed_topology = bool(env.factory.keywords.get("fixed_topology", False))
    cells = (
        FIXED_TOPOLOGY_CELLS
        if fixed_topology
        else EXPANDED_CELLS
        if expanded
        else DIVERSE_CELLS
    )
    # Sample across the full load/deadline grid, with balanced capacity and verifier.
    for index, (capacity, factor, verifier, load) in enumerate(cells):
        if fixed_topology:
            if (index // 7) % 3 != ((index // 21) + index % 7) % 3:
                continue
        elif expanded:
            factor_index = (index // 21) % 6
            load_index = index % 7
            if (
                index // 126 != (factor_index + load_index) % 3
                or (index // 7) % 3 != (factor_index + 2 * load_index) % 3
            ):
                continue
        elif index % 3 != (index // 3) % 3:
            continue
        if fixed_topology:
            physical, flows, events = fixed_network_scenario(
                (count, capacity, factor, verifier),
                100000000000000
                + count * 10000000000
                + index * 100000
                + (index // 3) % 2,
                offered_load=load,
            )
        else:
            physical, flows, events = scenario(
                (count, capacity, factor, verifier),
                700000000000 + index * 100000 + (index // 3) % 2,
                multilevel=True,
                diverse=True,
                expanded=expanded,
                offered_load=load,
            )
        if predict is None:
            result = evaluate_method(
                physical,
                flows,
                events,
                PermissionMode.CONDITIONAL,
                dynamic=True,
                wait_aware=True,
                energy_aware=True,
            )
        else:
            obs = env.start_scenario(
                WorkflowSimulator(physical, flows, verification=events)
            )
            done = False
            while not done:
                obs, _, done, _, info = env.step(predict(obs, env.action_masks()))
            result = summarize_outcomes(info["workflow_results"])
        successes += result["successes"]
        violations += result["hard_violations"]
        tasks += result["tasks"]
        incomplete += result["tasks"] - result["completed"]
        energy += result["mean_device_energy_mj"] * result["tasks"] / 1000
        latency += result["mean_latency_ms"] * result["tasks"] / 1000
    utility = (
        successes
        - 2 * violations
        - env.incomplete_penalty * incomplete
        - env.energy_weight * energy / 0.05
        - env.latency_weight * latency / 0.5
    )
    return utility / tasks, -violations, successes / tasks


def train_dqn(
    env: WorkflowEnv,
    seed: int,
    steps: int,
    gamma: float = 0.99,
    examples: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
    shared: bool = False,
    action_policy: bool = False,
    teacher_epochs: int = 3,
    nstep: int = 1,
    validation_env: WorkflowEnv | None = None,
    checkpoint_history: list | None = None,
    resource_aware: bool = False,
    curriculum: bool = False,
    stage_ends: tuple[int, ...] = (),
    stage_output: Path | None = None,
    prioritized_experience_replay: bool = False,
    replay_statistics: dict | None = None,
) -> nn.Module:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    n_obs = env.observation_space.shape[0]
    n_act = int(env.action_space.n)

    def network() -> nn.Module:
        if shared:
            return (
                FixedNetworkResourceScores
                if len(env.targets) > 3
                else ResourceActionWorkflowScores
                if resource_aware
                else ActionWorkflowScores
                if action_policy
                else SharedWorkflowScores
            )(len(env.workflow_ids), env.workflow_feature_width)
        return nn.Sequential(
            nn.Linear(n_obs, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, n_act),
        )

    online, target = network(), network()
    optimizer = torch.optim.Adam(online.parameters(), lr=0.0003)
    if examples is not None:
        observations, actions, demo_masks = examples
        rng = np.random.default_rng(seed)
        for _ in range(teacher_epochs):
            for batch in np.array_split(
                rng.permutation(len(actions)), max(1, (len(actions) + 127) // 128)
            ):
                logits = online(torch.as_tensor(observations[batch])).masked_fill(
                    ~torch.as_tensor(demo_masks[batch]), -1e9
                )
                loss = nn.functional.cross_entropy(
                    logits, torch.as_tensor(actions[batch])
                )
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
    target.load_state_dict(online.state_dict())
    capacity = 20000 if shared else 50000
    replay = (
        PrioritizedTransitionReplay(capacity, seed + 100000)
        if prioritized_experience_replay else deque(maxlen=capacity)
    )
    pending: deque = deque()
    best_state = None
    best_score = None
    if curriculum:
        env.factory.keywords["curriculum_level"] = 0
    obs, _ = env.reset(seed=seed)
    for step in range(steps):
        if curriculum:
            env.factory.keywords["curriculum_level"] = curriculum_stage(
                step, steps, stage_ends
            )
        mask = env.action_masks()
        start_epsilon = 0.2 if shared and examples is not None else 1.0
        epsilon = max(
            0.05, start_epsilon - (start_epsilon - 0.05) * step / max(1, steps * 0.8)
        )
        if random.random() < epsilon:
            action = int(np.random.choice(np.flatnonzero(mask)))
        else:
            with torch.no_grad():
                values = online(torch.as_tensor(obs)).numpy()
            action = int(np.argmax(np.where(mask, values, -np.inf)))
        new_obs, reward, done, _, info = env.step(action)
        next_mask = np.zeros(n_act, dtype=bool) if done else env.action_masks()
        pending.append((obs, action, reward, new_obs, done, next_mask,
                        info.get("training_level")))
        while len(pending) >= nstep or (done and pending):
            window = list(pending)[:nstep]
            x0, a0 = window[0][:2]
            discounted = sum(gamma**i * item[2] for i, item in enumerate(window))
            y0, terminal0, mask0 = window[-1][3:6]
            replay.append(
                (x0, a0, discounted, y0, terminal0, mask0,
                 gamma ** len(window), window[0][6])
            )
            pending.popleft()
        obs = new_obs
        if done:
            obs, _ = env.reset()
        if len(replay) >= 128 and step % 4 == 0:
            if prioritized_experience_replay:
                beta = 0.4 + 0.6 * step / max(1, steps - 1)
                batch, indices, correction = replay.sample(64, beta)
            else:
                batch = random.sample(replay, 64)
            x, a, r, y, terminal, masks, discounts, levels = zip(*batch, strict=True)
            x_t = torch.as_tensor(np.array(x))
            y_t = torch.as_tensor(np.array(y))
            mask_t = torch.as_tensor(np.array(masks))
            done_t = torch.as_tensor(terminal, dtype=torch.bool)
            with torch.no_grad():
                scores = online(y_t).masked_fill(~mask_t, -torch.inf)
                indices = scores.argmax(dim=1)
                future = target(y_t).gather(1, indices[:, None]).squeeze(1)
                future[done_t] = 0
                expected = (
                    torch.as_tensor(r, dtype=torch.float32)
                    + torch.as_tensor(discounts, dtype=torch.float32) * future
                )
            predicted = online(x_t).gather(1, torch.as_tensor(a)[:, None]).squeeze(1)
            if isinstance(env, LevelReplayWorkflowEnv):
                env.level_replay.update(
                    levels, (predicted.detach() - expected).abs().numpy()
                )
            if prioritized_experience_replay:
                replay.update(indices, (predicted.detach() - expected).numpy())
                errors = nn.functional.smooth_l1_loss(predicted, expected, reduction="none")
                loss = (errors * torch.as_tensor(correction)).mean()
            else:
                loss = nn.functional.smooth_l1_loss(predicted, expected)
            if shared and examples is not None:
                demonstrations = rng.integers(len(actions), size=32)
                logits = online(
                    torch.as_tensor(observations[demonstrations])
                ).masked_fill(~torch.as_tensor(demo_masks[demonstrations]), -1e9)
                loss = loss + 0.1 * nn.functional.cross_entropy(
                    logits, torch.as_tensor(actions[demonstrations])
                )
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(online.parameters(), 10)
            optimizer.step()
        if step % 500 == 0:
            target.load_state_dict(online.state_dict())
        if (step + 1) % 4096 == 0:
            print(f"DQN training {step + 1}/{steps}", flush=True)
        if validation_env is not None and step + 1 in {steps // 2, steps, *stage_ends}:

            def predict(observation, mask):
                with torch.no_grad():
                    values = online(torch.as_tensor(observation)).numpy()
                return int(np.argmax(np.where(mask, values, -np.inf)))

            score = validation_score(validation_env, predict)
            if checkpoint_history is not None:
                checkpoint_history.append(
                    {
                        "method": "dqn",
                        "steps": step + 1,
                        "success_rate": score[2],
                        "violations": -score[1],
                    }
                )
            print(f"DQN development {step + 1}: {score[2]:.4f}", flush=True)
            if stage_output is not None and step + 1 in stage_ends:
                record_stage(stage_output, stage_ends, step + 1, "dqn", score[2])
                if step + 1 not in {steps // 2, steps}:
                    continue
            if best_score is None or score[:2] > best_score:
                best_score = score[:2]
                best_state = {
                    key: value.detach().clone()
                    for key, value in online.state_dict().items()
                }
    if best_state is not None:
        online.load_state_dict(best_state)
    if prioritized_experience_replay and replay_statistics is not None:
        replay_statistics.update(samples=replay.samples, max_priority=replay.max_priority)
    return online


def curriculum_stage(step: int, total: int, stage_ends: tuple[int, ...] = ()) -> int:
    if stage_ends:
        return int(step >= stage_ends[0]) + int(step >= stage_ends[1])
    return 0 if step < total * 0.2 else 1 if step < total * 0.4 else 2


class TrainingProgress(BaseCallback):
    def __init__(self, factory=None, steps: int = 1, stage_ends: tuple[int, ...] = (),
                 level_replay: PrioritizedLevelReplay | None = None):
        super().__init__()
        self.factory = factory
        self.steps = steps
        self.stage_ends = stage_ends
        self.level_replay = level_replay
        self.rollout_levels: list[int | None] = []

    def _on_rollout_start(self) -> None:
        self.rollout_levels.clear()

    def _on_step(self) -> bool:
        if self.level_replay is not None:
            self.rollout_levels.extend(
                info.get("training_level") for info in self.locals["infos"]
            )
        if self.factory is not None:
            self.factory.keywords["curriculum_level"] = curriculum_stage(
                self.num_timesteps, self.steps, self.stage_ends
            )
        if self.num_timesteps % 4096 == 0:
            print(f"PPO training {self.num_timesteps}", flush=True)
        return True

    def _on_rollout_end(self) -> None:
        if self.level_replay is not None:
            self.level_replay.update(
                self.rollout_levels, self.model.rollout_buffer.advantages.ravel()
            )


def write_json_atomic(path: Path, value) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value), encoding="utf-8")
    for attempt in range(20):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.1 * (attempt + 1))


def comparison_steps(steps: int) -> tuple[int, int, int]:
    """Round curriculum transitions up to the first complete PPO rollout."""
    return tuple(((steps * n + 2559) // 2560) * 512 for n in (1, 2, 5))


def record_stage(
    path: Path, ends: tuple[int, ...], step: int, method: str, rate: float
):
    from filelock import FileLock

    # Parallel learners may report a stage in either order.
    with FileLock(str(path) + ".lock", timeout=30):
        rows = (
            json.loads(path.read_text(encoding="utf-8"))
            if path.exists()
            else [
                {
                    "stage": i,
                    "steps": end,
                    "greedy_energy_wait": rate,
                    "ppo": None,
                    "dqn": None,
                }
                for i, end in enumerate(ends, 1)
            ]
        )
        if method != "greedy_energy_wait":
            rows[ends.index(step)][method] = rate
        write_json_atomic(path, rows)
        print(f"{path.stem} | Steps | Greedy (wait + energy) | PPO | DQN", flush=True)
        for row in rows:
            values = [
                f"{row[key]:.2%}" if row[key] is not None else "-"
                for key in ("greedy_energy_wait", "ppo", "dqn")
            ]
            print(row["stage"], row["steps"], *values, sep=" | ", flush=True)


def fit_dqn_seed(args, model_seed, factory, env_options, examples):
    torch.set_num_threads(1)
    history = []
    if args.dqn_curriculum_per:
        # PER is evaluated against the original CL agent with its original
        # training distribution and reward. PPO retains its own configuration.
        factory = partial(factory.func, **{
            **factory.keywords, "hard_sampling": 0.0, "curriculum_level": 2,
        })
        env_options = {**env_options, "urgent_shaping": 0.0}
        examples = teacher_examples(
            WorkflowEnv(factory, **env_options), args.teacher_episodes,
            900000 + model_seed * 10000, capacity_teacher=args.capacity_teacher,
        ) if args.teacher_episodes else None
    validation_env = (
        WorkflowEnv(factory, **env_options) if args.select_checkpoint else None
    )
    print(f"DQN seed {model_seed} started", flush=True)
    use_level_replay = args.prioritized_level_replay and not args.dqn_curriculum_per
    env_class = LevelReplayWorkflowEnv if use_level_replay else WorkflowEnv
    training_env = env_class(factory, **env_options)
    replay_statistics = {}
    dqn = train_dqn(
        training_env,
        2100 + model_seed,
        args.steps,
        args.gamma,
        examples,
        args.shared_policy,
        args.action_policy,
        args.teacher_epochs,
        args.dqn_nstep,
        validation_env,
        history,
        args.resource_aware,
        args.curriculum,
        comparison_steps(args.steps) if args.stage_comparison else (),
        args.output / f"stage_comparison_{model_seed}.json"
        if args.stage_comparison
        else None,
        args.dqn_curriculum_per,
        replay_statistics,
    )
    torch.save(dqn.state_dict(), args.output / f"dqn_{model_seed}.pt")
    if use_level_replay:
        write_json_atomic(
            args.output / f"plr_dqn_{model_seed}.json",
            training_env.level_replay.summary(),
        )
    if args.dqn_curriculum_per:
        write_json_atomic(args.output / f"per_dqn_{model_seed}.json", replay_statistics)
    return dqn, history


def run_parallel_seeds(args: argparse.Namespace) -> None:
    """Train independent seeds concurrently and collect their completed records."""

    def run_seed(index: int) -> list[dict]:
        folder = args.output / f"seed_{index:02d}"
        command = [
            sys.executable,
            str(Path(__file__).resolve()),
            *sys.argv[1:],
            "--workers",
            "1",
            "--seeds",
            "1",
            "--seed-offset",
            str(index),
            "--output",
            str(folder),
        ]
        subprocess.run(command, check=True)
        if args.train_only:
            return []
        return json.loads((folder / "results.json").read_text(encoding="utf-8"))

    rows = []
    with ThreadPoolExecutor(max_workers=min(args.workers, args.seeds)) as executor:
        pending = {
            executor.submit(run_seed, index): index
            for index in range(args.seed_offset, args.seed_offset + args.seeds)
        }
        for future in as_completed(pending):
            rows.extend(future.result())
            if args.train_only:
                print(f"completed training seed {pending[future]}", flush=True)
                continue
            rows.sort(key=lambda row: (row["training_seed"], row["scenario_seed"]))
            write_json_atomic(args.output / "results.json", rows)
            print(f"collected completed seed {pending[future]}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--steps", type=int, default=4096)
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--episodes-per-cell", type=int, default=10)
    p.add_argument("--success-reward", action="store_true")
    p.add_argument(
        "--task-count",
        type=int,
        choices=(2, 8, 32, 64, 100, 128, 200, 256, 400, 512, 800, 1024, 1600),
        default=2,
    )
    p.add_argument("--multilevel", action="store_true")
    p.add_argument("--incomplete-penalty", type=float, default=0.0)
    p.add_argument("--per-workflow-reward", action="store_true")
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--teacher-episodes", type=int, default=0)
    p.add_argument("--shared-policy", action="store_true")
    p.add_argument("--diverse", action="store_true")
    p.add_argument("--expanded-scenarios", action="store_true")
    p.add_argument("--fixed-topology", action="store_true")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument(
        "--parallel-models",
        action="store_true",
        help="Train PPO and DQN in separate CPU processes per seed.",
    )
    p.add_argument("--seed-offset", type=int, default=0)
    p.add_argument("--from-run", type=Path)
    p.add_argument("--development-replay", action="store_true")
    p.add_argument("--resume-evaluation", action="store_true")
    p.add_argument("--evaluation-capacity-scale", type=float, default=1.0)
    p.add_argument("--success-aware", action="store_true")
    p.add_argument("--capacity-teacher", action="store_true")
    p.add_argument("--avoidable-wait-penalty", type=float, default=0.0)
    p.add_argument("--action-policy", action="store_true")
    p.add_argument("--resource-aware", action="store_true")
    p.add_argument("--curriculum", action="store_true")
    p.add_argument("--stage-comparison", action="store_true")
    p.add_argument("--hard-sampling", type=float, default=0.0)
    p.add_argument("--prioritized-level-replay", action="store_true")
    p.add_argument("--dqn-curriculum-per", action="store_true",
                   help="Train DQN with CL and prioritized transition replay.")
    p.add_argument("--train-only", action="store_true")
    p.add_argument("--urgent-shaping", type=float, default=0.0)
    p.add_argument("--dispatch-shaping", action="store_true")
    p.add_argument("--remote-cost", type=float, default=0.0)
    p.add_argument("--energy-weight", type=float, default=0.0)
    p.add_argument("--late-remote-cost", type=float, default=0.0)
    p.add_argument("--latency-weight", type=float, default=0.0)
    p.add_argument("--energy-greedy", action="store_true")
    p.add_argument("--greedy-reference", type=Path,
                   help="Reuse Energy Greedy + Wait on an identical recorded scenario bank.")
    p.add_argument("--teacher-epochs", type=int, default=3)
    p.add_argument("--ppo-imitation-weight", type=float, default=0.0)
    p.add_argument("--dqn-nstep", type=int, default=1)
    p.add_argument("--select-checkpoint", action="store_true")
    args = p.parse_args()
    if args.incomplete_penalty < 0:
        p.error("incomplete penalty must be nonnegative")
    if not 0 < args.gamma <= 1:
        p.error("gamma must be in (0, 1]")
    if args.teacher_episodes < 0:
        p.error("teacher episodes must be nonnegative")
    if (args.shared_policy or args.diverse) and not args.multilevel:
        p.error("shared and diverse experiments require --multilevel")
    if args.expanded_scenarios and not args.diverse:
        p.error("expanded scenarios require --diverse")
    if args.fixed_topology and not (
        args.expanded_scenarios
        and args.resource_aware
        and args.action_policy
        and args.shared_policy
        and not args.success_aware
    ):
        p.error(
            "fixed topology requires the expanded resource-aware action policy "
            "without automatic compute dispatch"
        )
    if args.curriculum and not args.expanded_scenarios:
        p.error("curriculum requires expanded scenarios")
    if not 0 <= args.hard_sampling <= 1 or (
        args.hard_sampling and not args.expanded_scenarios
    ):
        p.error("hard sampling requires expanded scenarios and a fraction in [0, 1]")
    if args.prioritized_level_replay and not (
        args.fixed_topology and args.curriculum and args.from_run is None
    ):
        p.error("prioritized level replay requires fixed-topology curriculum training")
    if args.dqn_curriculum_per and not (
        args.fixed_topology and args.curriculum and args.from_run is None
    ):
        p.error("DQN curriculum PER requires fixed-topology curriculum training")
    if args.train_only and args.from_run is not None:
        p.error("train-only requires a new training run")
    if args.greedy_reference is not None and not (
        args.fixed_topology and args.energy_greedy and not args.success_aware
    ):
        p.error("Greedy reference requires the fixed-topology energy-aware baseline")
    if args.urgent_shaping < 0 or (args.urgent_shaping and not args.dispatch_shaping):
        p.error("urgent shaping requires dispatch shaping and a nonnegative weight")
    if args.from_run is not None and not args.shared_policy:
        p.error("checkpoint transfer requires the size-independent shared policy")
    if args.development_replay and args.from_run is None:
        p.error("development replay requires saved checkpoints")
    if args.resume_evaluation and (
        args.from_run is None or args.seeds != 1 or args.workers != 1
    ):
        p.error("resuming requires saved checkpoints and a single seed/worker")
    if args.evaluation_capacity_scale <= 0 or (
        args.evaluation_capacity_scale != 1 and not args.development_replay
    ):
        p.error("capacity sensitivity requires development replay and a positive scale")
    if args.success_aware and not (args.shared_policy and args.diverse):
        p.error(
            "success-aware dispatch requires the shared diverse no-failure simulator"
        )
    if args.capacity_teacher and not (args.shared_policy and args.diverse):
        p.error("capacity-aware teacher requires shared diverse observations")
    if args.action_policy and not args.shared_policy:
        p.error("action policy requires --shared-policy")
    if args.resource_aware and not args.action_policy:
        p.error("resource awareness requires --action-policy")
    if args.dispatch_shaping and not args.per_workflow_reward:
        p.error("dispatch shaping requires --per-workflow-reward")
    if args.select_checkpoint and not (args.shared_policy and args.diverse):
        p.error("checkpoint selection requires shared diverse observations")
    if (
        args.remote_cost < 0
        or args.energy_weight < 0
        or args.late_remote_cost < 0
        or args.latency_weight < 0
        or args.ppo_imitation_weight < 0
        or min(args.teacher_epochs, args.dqn_nstep) < 1
    ):
        p.error("invalid reward or learning parameter")
    if args.avoidable_wait_penalty < 0:
        p.error("wait penalty must be nonnegative")
    if (
        min(args.steps, args.seeds, args.episodes_per_cell, args.workers) < 1
        or args.seed_offset < 0
    ):
        p.error("training budget, episodes, seeds and workers must be positive")
    if args.stage_comparison and (
        not (
            args.fixed_topology
            and args.select_checkpoint
            and args.energy_greedy
        )
        or args.from_run is not None
        or args.steps < 4096
        or args.steps % 1024
    ):
        p.error(
            "stage comparison requires fixed topology, checkpoint "
            "selection, energy Greedy and training in multiples of 1024 steps "
            "(at least 4096)"
        )
    cells = (
        FIXED_TOPOLOGY_CELLS
        if args.fixed_topology
        else EXPANDED_CELLS
        if args.expanded_scenarios
        else DIVERSE_CELLS
        if args.diverse
        else CELLS
    )
    independent = args.from_run is not None and not args.development_replay
    if args.fixed_topology:
        size_offset = args.task_count * 10000000000
        training_base = 80000000000000 + size_offset
        validation_base = 100000000000000 + size_offset
        evaluation_base = (
            140000000000000 if independent else 120000000000000
        ) + size_offset
    else:
        training_base = 300000000000
        validation_base = 700000000000
        evaluation_base = (
            500000000000 + args.task_count * 100000000 if independent else 400000000000
        )
    args.output.mkdir(parents=True, exist_ok=args.resume_evaluation)
    root = Path(__file__).resolve().parents[1]
    sources = (
        Path(__file__),
        root / "scripts/run_conditional_workflow_benchmark.py",
        root / "scripts/run_workflow_prototype.py",
        root / "src/task_offloading/env/workflow.py",
        root / "src/task_offloading/sim/workflow.py",
        root / "src/task_offloading/sim/core.py",
        root / "src/task_offloading/sim/cpu_allocation.py",
        root / "src/task_offloading/domain/models.py",
    )
    manifest = {
        "status": "synthetic_development",
        "parameters": {
            k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()
        },
        "cells": cells,
        "training_seed_formula": f"{training_base} + gym-generated seed",
        "fixed_topology": {
            "profile": "hardware_informed_v1",
            "devices": FIXED_DEVICE_COUNT,
            "device_ghz": FIXED_DEVICE_GHZ,
            "edge_ghz": FIXED_EDGE_GHZ,
            "cloud_ghz": FIXED_CLOUD_GHZ,
            "hardware_references": {
                "device": "Raspberry Pi 4B, 4 cores, 1.8 GHz, 4 GB; one workload core",
                "edge": "Jetson Orin Nano Super, 6 cores, 1.7 GHz, 8 GB",
                "cloud": "EC2 c7i.4xlarge, 8 physical cores, 16 vCPU, 32 GiB",
            },
            "arrival_reference_ghz": FIXED_ARRIVAL_REFERENCE_GHZ,
            "deadline_reference_ghz": {
                "device": FIXED_DEADLINE_DEVICE_GHZ,
                "edge": FIXED_DEADLINE_EDGE_GHZ,
                "cloud": FIXED_DEADLINE_CLOUD_GHZ,
            },
            "link_assumptions_mbps": {
                "near": FIXED_NEAR_RATE_MBPS,
                "other": FIXED_OTHER_RATE_MBPS,
                "cloud_backhaul": FIXED_BACKHAUL_MBPS,
            },
            "cloud_one_way_ms": FIXED_CLOUD_ONE_WAY_MS,
            "task_energy_assumptions_w": {
                "cpu": FIXED_TASK_CPU_POWER_W,
                "tx": FIXED_TX_POWER_W,
                "rx": FIXED_RX_POWER_W,
                "wait": FIXED_WAIT_POWER_W,
            },
            "episode_energy_allowances_j": {
                "normal": FIXED_NORMAL_ENERGY_J,
                "limited": FIXED_LIMITED_ENERGY_J,
                "limited_probability": FIXED_LIMITED_ENERGY_PROBABILITY,
            },
            "remote_cpu_slices": 2,
            "one_remote_request_per_device": True,
            "device_specific_links": True,
        }
        if args.fixed_topology
        else None,
        "hard_training_bank": {
            "cells": HARD_CELLS,
            "episodes_per_cell": HARD_EPISODES_PER_CELL,
            "seed_formula": "310000000000 + cell_index*100000 + episode",
        }
        if args.hard_sampling and not args.fixed_topology
        else None,
        "checkpoint_validation_seed_formula": (
            f"{validation_base} + cell_index*100000 + (cell_index//3)%2"
        )
        if args.select_checkpoint
        else None,
        "evaluation_seed_formula": f"{evaluation_base} + cell_index*100000 + episode",
        "dqn_training_overrides": {
            "curriculum": True, "hard_sampling": 0.0,
            "prioritized_level_replay": False, "urgent_shaping": 0.0,
            "prioritized_experience_replay": True,
        } if args.dqn_curriculum_per else None,
        "source_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sources
        },
    }
    greedy_reference = {}
    if args.greedy_reference is not None:
        previous = json.loads(
            (args.greedy_reference / "manifest.json").read_text(encoding="utf-8")
        )
        current = json.loads(json.dumps(manifest))
        if (
            any(previous[key] != current[key] for key in (
                "cells", "fixed_topology", "evaluation_seed_formula"
            ))
            or any(previous["parameters"][key] != current["parameters"][key] for key in (
                "task_count", "episodes_per_cell", "evaluation_capacity_scale"
            ))
            or not previous["parameters"]["energy_greedy"]
            or any(
                previous["source_sha256"].get(name) != digest
                for name, digest in current["source_sha256"].items()
                if not name.endswith("run_workflow_rl_comparison.py")
            )
        ):
            raise ValueError("Greedy reference differs in scenario or simulator configuration")
        previous_rows = json.loads(
            (args.greedy_reference / "results.json").read_text(encoding="utf-8")
        )
        greedy_reference = {
            (tuple(row["cell"]), row["scenario_seed"]): row["greedy_energy"]
            for row in previous_rows if row["training_seed"] == 0 and "greedy_energy" in row
        }
        if set(greedy_reference) != {
            (cell, evaluation_base + i * 100000 + episode)
            for i, cell in enumerate(cells)
            for episode in range(args.episodes_per_cell)
        }:
            raise ValueError("Greedy reference does not cover every evaluation scenario")
    if args.resume_evaluation:
        original = json.loads(
            (args.output / "manifest.json").read_text(encoding="utf-8")
        )
        for key, value in original["parameters"].items():
            if (
                key != "resume_evaluation"
                and key in manifest["parameters"]
                and manifest["parameters"][key] != value
            ):
                raise ValueError(f"resume parameter changed: {key}")
        if original["cells"] != json.loads(json.dumps(cells)):
            raise ValueError("resume cells changed")
        original.setdefault("resume_source_sha256", []).append(
            manifest["source_sha256"]
        )
        write_json_atomic(args.output / "manifest.json", original)
    else:
        (args.output / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
    if args.workers > 1:
        run_parallel_seeds(args)
        return
    torch.set_num_threads(1)
    start = time.perf_counter()
    results = (
        json.loads((args.output / "results.json").read_text(encoding="utf-8"))
        if args.resume_evaluation
        else []
    )
    if args.resume_evaluation and (
        len(results) % args.episodes_per_cell
        or len(results) > len(cells) * args.episodes_per_cell
        or any(
            row["training_seed"] != args.seed_offset
            or row["cell"] != list(cells[index // args.episodes_per_cell])
            for index, row in enumerate(results)
        )
    ):
        raise ValueError("invalid resume result prefix")
    completed_cells = len(results) // args.episodes_per_cell
    for model_seed in range(args.seed_offset, args.seed_offset + args.seeds):
        factory = partial(
            make_sim,
            count=args.task_count,
            multilevel=args.multilevel,
            diverse=args.diverse,
            expanded=args.expanded_scenarios,
            hard_sampling=args.hard_sampling,
            fixed_topology=args.fixed_topology,
        )
        env_options = dict(
            success_reward=args.success_reward,
            incomplete_penalty=args.incomplete_penalty,
            per_workflow_reward=args.per_workflow_reward,
            structured=args.shared_policy,
            auto_prepare=args.shared_policy and not args.fixed_topology,
            success_aware=args.success_aware,
            avoidable_wait_penalty=args.avoidable_wait_penalty,
            shaping_gamma=args.gamma if args.dispatch_shaping else None,
            remote_cost=args.remote_cost,
            energy_weight=args.energy_weight,
            late_remote_cost=args.late_remote_cost,
            latency_weight=args.latency_weight,
            urgent_shaping=args.urgent_shaping,
        )
        env_class = LevelReplayWorkflowEnv if args.prioritized_level_replay else WorkflowEnv
        env = env_class(
            factory,
            **env_options,
        )
        ppo_class = DemonstrationPPO if args.ppo_imitation_weight else MaskablePPO
        policy_class = (
            FixedNetworkResourcePolicy
            if args.fixed_topology
            else ResourceActionWorkflowPolicy
            if args.resource_aware
            else ActionWorkflowPolicy
            if args.action_policy
            else SharedWorkflowPolicy
            if args.shared_policy
            else "MlpPolicy"
        )
        ppo = ppo_class(
            policy_class,
            env,
            device="cpu",
            seed=1100 + model_seed,
            n_steps=512 if args.shared_policy else 128,
            batch_size=64,
            n_epochs=4,
            gamma=args.gamma,
            verbose=0,
        )
        if args.from_run is not None:
            checkpoint_folder = args.from_run / f"seed_{model_seed:02d}"
            if not checkpoint_folder.is_dir():
                checkpoint_folder = args.from_run
            ppo_path = checkpoint_folder / f"ppo_{model_seed}.zip"
            dqn_path = checkpoint_folder / f"dqn_{model_seed}.pt"
            with zipfile.ZipFile(ppo_path) as saved:
                ppo.policy.load_state_dict(
                    torch.load(
                        io.BytesIO(saved.read("policy.pth")),
                        map_location="cpu",
                        weights_only=True,
                    )
                )
            dqn = (
                FixedNetworkResourceScores
                if args.fixed_topology
                else ResourceActionWorkflowScores
                if args.resource_aware
                else ActionWorkflowScores
                if args.action_policy
                else SharedWorkflowScores
            )(len(env.workflow_ids), env.workflow_feature_width)
            dqn.load_state_dict(
                torch.load(dqn_path, map_location="cpu", weights_only=True)
            )
            if args.resume_evaluation:
                previous_hashes = json.loads(
                    (args.output / f"checkpoint_hashes_{model_seed}.json").read_text(
                        encoding="utf-8"
                    )
                )
                if any(
                    hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest
                    for path, digest in previous_hashes.items()
                ):
                    raise ValueError("resume checkpoint changed")
            (args.output / f"checkpoint_hashes_{model_seed}.json").write_text(
                json.dumps(
                    {
                        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in (ppo_path, dqn_path)
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        else:
            examples = None
            history = []
            validation_env = (
                WorkflowEnv(factory, **env_options) if args.select_checkpoint else None
            )
            stage_ends = comparison_steps(args.steps) if args.stage_comparison else ()
            stage_output = args.output / f"stage_comparison_{model_seed}.json"
            if stage_ends:
                reference = validation_score(validation_env, None)
                record_stage(
                    stage_output, stage_ends, 0, "greedy_energy_wait", reference[2]
                )
            if args.teacher_episodes:
                examples = teacher_examples(
                        WorkflowEnv(factory, **env_options)
                        if args.prioritized_level_replay else env,
                    args.teacher_episodes,
                    900000 + model_seed * 10000,
                    capacity_teacher=args.capacity_teacher,
                )
            with ProcessPoolExecutor(max_workers=1) as pool:
                dqn_future = None
                if args.parallel_models:
                    # Isolate random generators and mutable curriculum state.
                    dqn_future = pool.submit(
                        fit_dqn_seed,
                        args,
                        model_seed,
                        partial(factory.func, **factory.keywords),
                        env_options,
                        examples,
                    )
                if examples is not None:
                    fit_teacher_ppo(
                        ppo, examples, 1100 + model_seed, args.teacher_epochs
                    )
                    if isinstance(ppo, DemonstrationPPO):
                        ppo.demonstrations = examples
                        ppo.demonstration_rng = np.random.default_rng(1100 + model_seed)
                        ppo.imitation_weight = args.ppo_imitation_weight
                    print(
                        f"teacher seed {model_seed}: {len(examples[1])} decisions",
                        flush=True,
                    )
                if args.curriculum:
                    factory.keywords["curriculum_level"] = 0
                callback = TrainingProgress(
                    factory if args.curriculum else None, args.steps, stage_ends,
                    env.level_replay if args.prioritized_level_replay else None,
                )
                if validation_env is None:
                    ppo.learn(total_timesteps=args.steps, callback=callback)
                else:
                    best_score = None
                    best_state = None
                    for boundary in sorted({args.steps // 2, args.steps, *stage_ends}):
                        ppo.learn(
                            total_timesteps=boundary - ppo.num_timesteps,
                            reset_num_timesteps=False,
                            callback=callback,
                        )
                        score = validation_score(
                            validation_env,
                            lambda obs, mask, model=ppo: int(
                                model.predict(
                                    obs, action_masks=mask, deterministic=True
                                )[0]
                            ),
                        )
                        history.append(
                            {
                                "method": "ppo",
                                "steps": ppo.num_timesteps,
                                "success_rate": score[2],
                                "violations": -score[1],
                            }
                        )
                        print(
                            f"PPO development {ppo.num_timesteps}: {score[2]:.4f}",
                            flush=True,
                        )
                        if ppo.num_timesteps in stage_ends:
                            record_stage(
                                stage_output,
                                stage_ends,
                                ppo.num_timesteps,
                                "ppo",
                                score[2],
                            )
                            if boundary not in {args.steps // 2, args.steps}:
                                continue
                        if best_score is None or score[:2] > best_score:
                            best_score = score[:2]
                            best_state = {
                                key: value.detach().clone()
                                for key, value in ppo.policy.state_dict().items()
                            }
                    ppo.policy.load_state_dict(best_state)
                ppo.save(args.output / f"ppo_{model_seed}")
                if args.prioritized_level_replay:
                    write_json_atomic(
                        args.output / f"plr_ppo_{model_seed}.json",
                        env.level_replay.summary(),
                    )
                if dqn_future is None:
                    dqn, dqn_history = fit_dqn_seed(
                        args, model_seed, factory, env_options, examples
                    )
                else:
                    dqn, dqn_history = dqn_future.result()
                history.extend(dqn_history)
            if history:
                (args.output / f"checkpoint_history_{model_seed}.json").write_text(
                    json.dumps(history, indent=2), encoding="utf-8"
                )
        if args.train_only:
            continue
        dqn.eval()
        for cell_index, cell in enumerate(cells):
            if args.resume_evaluation and cell_index < completed_cells:
                continue
            capacity, factor, verifier = cell[:3]
            load = cell[3] if args.diverse else 1.0
            for episode in range(args.episodes_per_cell):
                seed = evaluation_base + cell_index * 100000 + episode
                if args.fixed_topology:
                    physical, flows, events = fixed_network_scenario(
                        (args.task_count, capacity, factor, verifier),
                        seed,
                        offered_load=load,
                    )
                else:
                    physical, flows, events = scenario(
                        (args.task_count, capacity, factor, verifier),
                        seed,
                        multilevel=args.multilevel,
                        offered_load=load,
                        diverse=args.diverse,
                        expanded=args.expanded_scenarios,
                    )
                if args.evaluation_capacity_scale != 1:
                    physical = replace(
                        physical,
                        servers=tuple(
                            replace(
                                server,
                                spec=replace(
                                    server.spec,
                                    cpu_hz=server.spec.cpu_hz
                                    * args.evaluation_capacity_scale,
                                ),
                            )
                            for server in physical.servers
                        ),
                    )
                row = {
                    "training_seed": model_seed,
                    "cell": list(cell),
                    "scenario_seed": seed,
                }
                if model_seed == 0:
                    if greedy_reference:
                        row["greedy_energy"] = greedy_reference[(cell, seed)]
                    for wait in (
                        () if greedy_reference else (True,) if args.shared_policy
                        else (False, True)
                    ):
                        result = evaluate_method(
                            physical,
                            flows,
                            events,
                            PermissionMode.CONDITIONAL,
                            True,
                            wait,
                        )
                        row["greedy_wait" if wait else "greedy"] = {
                            k: result[k]
                            for k in (
                                "successes",
                                "hard_violations",
                                "tasks",
                                "completed",
                                "deadline_misses",
                                "mean_latency_ms",
                                "mean_device_energy_mj",
                                "wall_seconds",
                            )
                        }
                    if args.energy_greedy and not greedy_reference:
                        result = evaluate_method(
                            physical,
                            flows,
                            events,
                            PermissionMode.CONDITIONAL,
                            True,
                            True,
                            energy_aware=True,
                        )
                        row["greedy_energy"] = {
                            k: result[k]
                            for k in (
                                "successes",
                                "hard_violations",
                                "tasks",
                                "completed",
                                "deadline_misses",
                                "mean_latency_ms",
                                "mean_device_energy_mj",
                                "wall_seconds",
                            )
                        }
                    if args.success_aware:
                        row["greedy_success_aware"] = evaluate_rule(
                            env, physical, flows, events, capacity=False
                        )
                        row["capacity_aware_rule"] = evaluate_rule(
                            env, physical, flows, events, capacity=True
                        )
                for method in ("ppo", "dqn"):
                    evaluation_started = time.perf_counter()
                    decision_seconds = 0.0
                    decision_count = 0
                    obs = env.start_scenario(
                        WorkflowSimulator(physical, flows, verification=events)
                    )
                    done = False
                    while not done:
                        decision_started = time.perf_counter()
                        mask = env.action_masks()
                        if method == "ppo":
                            action, _ = ppo.predict(
                                obs, action_masks=mask, deterministic=True
                            )
                            action = int(action)
                        else:
                            with torch.no_grad():
                                values = dqn(torch.as_tensor(obs)).numpy()
                            action = int(np.argmax(np.where(mask, values, -np.inf)))
                        decision_seconds += time.perf_counter() - decision_started
                        decision_count += 1
                        obs, _, done, _, info = env.step(action)
                    outcomes = info["workflow_results"]
                    row[method] = summarize_outcomes(outcomes)
                    row[method].update(
                        wall_seconds=time.perf_counter() - evaluation_started,
                        decision_count=decision_count,
                        mean_inference_ms=1000
                        * decision_seconds
                        / max(decision_count, 1),
                    )
                results.append(row)
            write_json_atomic(args.output / "results.json", results)
            progress = {
                "seed_index": model_seed,
                "completed_cells_in_seed": cell_index + 1,
                "total_cells": len(cells),
                "total_training_seeds": args.seeds,
                "recorded_episodes": len(results),
            }
            write_json_atomic(args.output / "progress.json", progress)
            status = f"seed {model_seed}"
            print(f"{status}, cell {cell_index + 1}/{len(cells)}", flush=True)
        elapsed = time.perf_counter() - start
        print(
            f"completed seed {model_seed} in {elapsed:.1f}s",
            flush=True,
        )
    print(f"finished in {time.perf_counter() - start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
