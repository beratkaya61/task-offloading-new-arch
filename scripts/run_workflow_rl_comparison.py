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
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np
import torch
from run_conditional_workflow_benchmark import evaluate_method, scenario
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


class SharedWorkflowScores(nn.Module):
    """Shared task encoder with pooled information about competing tasks."""

    def __init__(self, count: int, job_width: int) -> None:
        super().__init__()
        self.count = count
        self.job_width = job_width
        self.job_encoder = nn.Sequential(
            nn.Linear(job_width + 30 + 10, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh()
        )
        self.context_encoder = nn.Sequential(nn.Linear(11 + 64 * 2 + 2, 64), nn.Tanh())
        self.dispatch_head = nn.Sequential(
            nn.Linear(128, 64), nn.Tanh(), nn.Linear(64, 6)
        )
        self.wait_head = nn.Linear(64, 1)

    def encode(self, obs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        if obs.ndim == 1:
            obs = obs.unsqueeze(0)
        stop = 1 + self.count * self.job_width
        jobs = obs[:, 1:stop].reshape(-1, self.count, self.job_width)
        system = torch.cat((obs[:, :1], obs[:, stop : stop + 10]), dim=1)
        previews = obs[:, stop + 10 :].reshape(-1, self.count, 5, 6)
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
        context = self.context_encoder(
            torch.cat(
                (
                    torch.sign(system) * torch.log1p(system.abs()),
                    pooled,
                    urgent,
                    torch.log1p(counts),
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


def make_sim(
    seed: int, *, count: int = 2, multilevel: bool = False, diverse: bool = False
) -> WorkflowSimulator:
    rng = random.Random(seed)
    capacity, factor, verifier, load = (
        rng.choice(DIVERSE_CELLS) if diverse else (*rng.choice(CELLS), 1.0)
    )
    physical, flows, events = scenario(
        (count, capacity, factor, verifier),
        seed + 300000000000,
        multilevel=multilevel,
        offered_load=load,
        diverse=diverse,
    )
    return WorkflowSimulator(physical, flows, verification=events)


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
    model: MaskablePPO, examples: tuple[np.ndarray, np.ndarray, np.ndarray], seed: int
) -> None:
    observations, actions, masks = examples
    rng = np.random.default_rng(seed)
    model.policy.set_training_mode(True)
    for _ in range(3):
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


def train_dqn(
    env: WorkflowEnv,
    seed: int,
    steps: int,
    gamma: float = 0.99,
    examples: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
    shared: bool = False,
) -> nn.Module:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    n_obs = env.observation_space.shape[0]
    n_act = int(env.action_space.n)

    def network() -> nn.Module:
        if shared:
            return SharedWorkflowScores(
                len(env.workflow_ids), env.workflow_feature_width
            )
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
        for _ in range(3):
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
    replay: deque = deque(maxlen=20000 if shared else 50000)
    obs, _ = env.reset(seed=seed)
    for step in range(steps):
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
        new_obs, reward, done, _, _ = env.step(action)
        next_mask = np.zeros(n_act, dtype=bool) if done else env.action_masks()
        replay.append((obs, action, reward, new_obs, done, next_mask))
        obs = new_obs
        if done:
            obs, _ = env.reset()
        if len(replay) >= 128 and step % 4 == 0:
            batch = random.sample(replay, 64)
            x, a, r, y, terminal, masks = zip(*batch, strict=True)
            x_t = torch.as_tensor(np.array(x))
            y_t = torch.as_tensor(np.array(y))
            mask_t = torch.as_tensor(np.array(masks))
            done_t = torch.as_tensor(terminal, dtype=torch.bool)
            with torch.no_grad():
                scores = online(y_t).masked_fill(~mask_t, -torch.inf)
                indices = scores.argmax(dim=1)
                future = target(y_t).gather(1, indices[:, None]).squeeze(1)
                future[done_t] = 0
                expected = torch.as_tensor(r, dtype=torch.float32) + gamma * future
            predicted = online(x_t).gather(1, torch.as_tensor(a)[:, None]).squeeze(1)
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
    return online


class TrainingProgress(BaseCallback):
    def _on_step(self) -> bool:
        if self.num_timesteps % 4096 == 0:
            print(f"PPO training {self.num_timesteps}", flush=True)
        return True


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
        return json.loads((folder / "results.json").read_text(encoding="utf-8"))

    rows = []
    with ThreadPoolExecutor(max_workers=min(args.workers, args.seeds)) as executor:
        pending = {
            executor.submit(run_seed, index): index
            for index in range(args.seed_offset, args.seed_offset + args.seeds)
        }
        for future in as_completed(pending):
            rows.extend(future.result())
            rows.sort(key=lambda row: (row["training_seed"], row["scenario_seed"]))
            temporary = args.output / "results.tmp"
            temporary.write_text(json.dumps(rows), encoding="utf-8")
            temporary.replace(args.output / "results.json")
            print(f"collected completed seed {pending[future]}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--steps", type=int, default=4096)
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--episodes-per-cell", type=int, default=10)
    p.add_argument("--success-reward", action="store_true")
    p.add_argument(
        "--task-count", type=int, choices=(2, 8, 32, 64, 128, 256), default=2
    )
    p.add_argument("--multilevel", action="store_true")
    p.add_argument("--incomplete-penalty", type=float, default=0.0)
    p.add_argument("--per-workflow-reward", action="store_true")
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--teacher-episodes", type=int, default=0)
    p.add_argument("--shared-policy", action="store_true")
    p.add_argument("--diverse", action="store_true")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--seed-offset", type=int, default=0)
    p.add_argument("--from-run", type=Path)
    p.add_argument("--success-aware", action="store_true")
    p.add_argument("--capacity-teacher", action="store_true")
    p.add_argument("--avoidable-wait-penalty", type=float, default=0.0)
    args = p.parse_args()
    if args.incomplete_penalty < 0:
        p.error("incomplete penalty must be nonnegative")
    if not 0 < args.gamma <= 1:
        p.error("gamma must be in (0, 1]")
    if args.teacher_episodes < 0:
        p.error("teacher episodes must be nonnegative")
    if (args.shared_policy or args.diverse) and not args.multilevel:
        p.error("shared and diverse experiments require --multilevel")
    if args.from_run is not None and not args.shared_policy:
        p.error("checkpoint transfer requires the size-independent shared policy")
    if args.success_aware and not (args.shared_policy and args.diverse):
        p.error(
            "success-aware dispatch requires the shared diverse no-failure simulator"
        )
    if args.capacity_teacher and not args.success_aware:
        p.error("capacity-aware teacher requires success-aware dispatch")
    if args.avoidable_wait_penalty < 0:
        p.error("wait penalty must be nonnegative")
    if (
        min(args.steps, args.seeds, args.episodes_per_cell, args.workers) < 1
        or args.seed_offset < 0
    ):
        p.error("training budget, episodes, seeds and workers must be positive")
    cells = DIVERSE_CELLS if args.diverse else CELLS
    args.output.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    sources = (
        Path(__file__),
        root / "scripts/run_conditional_workflow_benchmark.py",
        root / "scripts/run_workflow_prototype.py",
        root / "src/task_offloading/env/workflow.py",
        root / "src/task_offloading/sim/workflow.py",
        root / "src/task_offloading/sim/core.py",
        root / "src/task_offloading/sim/cpu_allocation.py",
    )
    manifest = {
        "status": "synthetic_development",
        "parameters": {
            k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()
        },
        "cells": cells,
        "training_seed_formula": "300000000000 + gym-generated seed",
        "evaluation_seed_formula": (
            f"{500000000000 + args.task_count * 100000000}"
            " + cell_index*100000 + episode"
            if args.from_run is not None
            else "400000000000 + cell_index*100000 + episode"
        ),
        "source_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sources
        },
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    if args.workers > 1:
        run_parallel_seeds(args)
        return
    torch.set_num_threads(1)
    start = time.perf_counter()
    results = []
    for model_seed in range(args.seed_offset, args.seed_offset + args.seeds):
        factory = partial(
            make_sim,
            count=args.task_count,
            multilevel=args.multilevel,
            diverse=args.diverse,
        )
        env = WorkflowEnv(
            factory,
            success_reward=args.success_reward,
            incomplete_penalty=args.incomplete_penalty,
            per_workflow_reward=args.per_workflow_reward,
            structured=args.shared_policy,
            auto_prepare=args.shared_policy,
            success_aware=args.success_aware,
            avoidable_wait_penalty=args.avoidable_wait_penalty,
        )
        ppo = MaskablePPO(
            SharedWorkflowPolicy if args.shared_policy else "MlpPolicy",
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
            dqn = SharedWorkflowScores(
                len(env.workflow_ids), env.workflow_feature_width
            )
            dqn.load_state_dict(
                torch.load(dqn_path, map_location="cpu", weights_only=True)
            )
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
            if args.teacher_episodes:
                examples = teacher_examples(
                    env,
                    args.teacher_episodes,
                    900000 + model_seed * 10000,
                    capacity_teacher=args.capacity_teacher,
                )
                fit_teacher_ppo(ppo, examples, 1100 + model_seed)
                print(
                    f"teacher seed {model_seed}: {len(examples[1])} decisions",
                    flush=True,
                )
            ppo.learn(total_timesteps=args.steps, callback=TrainingProgress())
            ppo.save(args.output / f"ppo_{model_seed}")
            dqn = train_dqn(
                WorkflowEnv(
                    factory,
                    success_reward=args.success_reward,
                    incomplete_penalty=args.incomplete_penalty,
                    per_workflow_reward=args.per_workflow_reward,
                    structured=args.shared_policy,
                    auto_prepare=args.shared_policy,
                    success_aware=args.success_aware,
                    avoidable_wait_penalty=args.avoidable_wait_penalty,
                ),
                2100 + model_seed,
                args.steps,
                args.gamma,
                examples,
                args.shared_policy,
            )
            torch.save(dqn.state_dict(), args.output / f"dqn_{model_seed}.pt")
        dqn.eval()
        for cell_index, cell in enumerate(cells):
            capacity, factor, verifier = cell[:3]
            load = cell[3] if args.diverse else 1.0
            for episode in range(args.episodes_per_cell):
                seed_base = (
                    500000000000 + args.task_count * 100000000
                    if args.from_run is not None
                    else 400000000000
                )
                seed = seed_base + cell_index * 100000 + episode
                physical, flows, events = scenario(
                    (args.task_count, capacity, factor, verifier),
                    seed,
                    multilevel=args.multilevel,
                    offered_load=load,
                    diverse=args.diverse,
                )
                row = {
                    "training_seed": model_seed,
                    "cell": list(cell),
                    "scenario_seed": seed,
                }
                if model_seed == 0:
                    for wait in (True,) if args.shared_policy else (False, True):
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
                    obs = env.start_scenario(
                        WorkflowSimulator(physical, flows, verification=events)
                    )
                    done = False
                    while not done:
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
                        obs, _, done, _, info = env.step(action)
                    outcomes = info["workflow_results"]
                    row[method] = summarize_outcomes(outcomes)
                results.append(row)
            temporary = args.output / "results.tmp"
            temporary.write_text(json.dumps(results), encoding="utf-8")
            temporary.replace(args.output / "results.json")
            progress = {
                "seed_index": model_seed,
                "completed_cells_in_seed": cell_index + 1,
                "total_cells": len(cells),
                "total_training_seeds": args.seeds,
                "recorded_episodes": len(results),
            }
            temporary = args.output / "progress.tmp"
            temporary.write_text(json.dumps(progress), encoding="utf-8")
            temporary.replace(args.output / "progress.json")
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
