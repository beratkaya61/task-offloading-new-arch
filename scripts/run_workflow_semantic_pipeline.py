"""Replay measured Qwen workflow contracts through the shared MEC simulator."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import re
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np
import torch
from sb3_contrib import MaskablePPO

from run_workflow_rl_comparison import (
    FIXED_CLOUD_GHZ,
    FixedNetworkResourcePolicy,
    FixedNetworkResourceScores,
    WorkflowEnv,
    WorkflowSimulator,
    fixed_network_scenario,
    make_sim,
    summarize_outcomes,
    write_json_atomic,
)
from task_offloading.domain import ExecutionTier
from task_offloading.semantic.workflow_contract import ContractStatus, WorkflowIntent
from task_offloading.sim.workflow import PermissionMode, Stage, StageKind
from run_synthetic_workflow_text import NETWORK_DOMAINS, UNSEEN_DOMAINS


def decode(payload):
    try:
        return WorkflowIntent.from_prediction(payload)
    except (ValueError, TypeError):
        return None


def select_requests(prediction_dir, data_file, *, matched=False):
    texts = {
        row["id"]: row for row in (
            json.loads(line) for line in data_file.read_text(encoding="utf-8").splitlines()
        )
    }
    if prediction_dir is None:
        if not matched:
            raise ValueError("Recorded predictions are required for the original pilot")
        return [{**row, "reference": row["label"], "prediction": None}
                for row in texts.values()], None
    metrics = json.loads((prediction_dir / "results.json").read_text(encoding="utf-8"))
    if hashlib.sha256(data_file.read_bytes()).hexdigest() != metrics["data_sha256"]:
        raise ValueError("Qwen prediction file belongs to a different text split")
    predictions = json.loads((prediction_dir / "predictions.json").read_text(encoding="utf-8"))
    if len(predictions) != len(texts) or len({row["id"] for row in predictions}) != len(texts):
        raise ValueError("Qwen predictions must cover every text exactly once")
    groups = defaultdict(list)
    abstention = {"expected_abstentions": 0, "correct_abstentions": 0,
                  "unsupported_admitted": 0, "supported_requests": 0,
                  "supported_admitted": 0}
    for row in predictions:
        if row["reference"] != texts[row["id"]]["label"]:
            raise ValueError("Qwen reference differs from the labeled request")
        truth = WorkflowIntent.from_prediction(row["reference"])
        predicted = decode(row["prediction"])
        admitted = predicted is not None and predicted.status is ContractStatus.SUPPORTED
        if truth.status is ContractStatus.SUPPORTED:
            abstention["supported_requests"] += 1
            abstention["supported_admitted"] += int(admitted)
            key = (truth.stage_plan, truth.base_tiers, truth.verified_tiers)
            groups[key].append(row)
        else:
            abstention["expected_abstentions"] += 1
            abstention["correct_abstentions"] += int(not admitted)
            abstention["unsupported_admitted"] += int(admitted)
    if matched:
        if abstention["expected_abstentions"]:
            raise ValueError("Physical benchmark requests must be supported")
        return [{**row, "scenario_seed": texts[row["id"]]["scenario_seed"],
                 "workflow_id": texts[row["id"]]["workflow_id"],
                 "cell": texts[row["id"]]["cell"]} for row in predictions], abstention
    if len(groups) != 6 or min(map(len, groups.values())) < 350:
        raise ValueError("Expected six supported classes with at least 350 requests each")
    rng = random.Random(20261229)
    # Balanced by contract type, without consulting prediction correctness.
    selected = [row for group in groups.values() for row in rng.sample(group, 350)]
    rng.shuffle(selected)
    return selected, abstention


def preview_scenarios(path):
    """Reconstruct the exact workloads from the existing common preview."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    scenarios = manifest["scenarios"]
    if not scenarios or manifest["tasks_per_seed"] != 100 * len(scenarios):
        raise ValueError("Expected 100 tasks per matched scenario")
    if len({seed for _, seed in scenarios}) != len(scenarios):
        raise ValueError("Matched scenario seeds must be unique")
    for cell, seed in scenarios:
        capacity, factor, verifier, load = cell
        physical, flows, events = fixed_network_scenario(
            (100, capacity, factor, verifier), seed, offered_load=load,
        )
        yield cell, seed, physical, flows, events


def workflow_label(flow):
    final = flow.stages[-1]
    tiers = (ExecutionTier.DEVICE, ExecutionTier.EDGE, ExecutionTier.CLOUD)
    return {
        "status": "supported", "stage_plan": [stage.kind.value for stage in flow.stages],
        "base_tiers": [tier.value for tier in tiers if tier in final.base_tiers],
        "verified_tiers": [tier.value for tier in tiers if tier in final.verified_tiers],
        "verification_required": final.base_tiers != final.verified_tiers,
        "deadline_ms": max(1, round(flow.deadline_s * 1000)),
    }


def matched_text(label, domain, rng):
    """Render the physical workflow as a fresh Turkish request, from its reference."""
    _, data, transform, analysis = domain
    intro = rng.choice((
        f"{data.capitalize()} üzerinde {analysis} gerçekleştirilmesini istiyorum.",
        f"İşlenecek veri {data}. Talebim {analysis}.",
        f"{analysis.capitalize()} talebinde girdi olarak {data} kullanılacak.",
        f"Lütfen {data} için {analysis} gerçekleştir.",
        f"Bu görevin amacı {data} ile {analysis} yapmak.",
    ))
    if label["verification_required"]:
        preparation = rng.choice((
            f"Önce kaynak cihazda {transform}, ardından sonucu aynı cihazda doğrula.",
            f"Cihaz üzerinde {transform} ve bu işlemin çıktısını orada denetle.",
            f"İlk aşamada yerelde {transform}. Sonrasında yerel doğrulama yap.",
            f"Ham veri yerelde kalırken cihazda {transform}, peşinden sonucu kontrol et.",
        ))
        targets = "cihaz, edge ve bulut" if "cloud" in label["verified_tiers"] else "cihaz ve edge"
        permission = rng.choice((
            f"Doğrulama olumlu olursa {targets} izinli. Aksi durumda sadece cihaz.",
            f"Kontrol geçerse {targets} arasından seç. Aksi halde yalnızca cihaz kullanılabilir.",
            f"Cihaz her zaman izinli. Olumlu kontrol sonucuyla {targets} kullanılabilir.",
            f"Onaydan önce sadece cihaz. Onay çıkarsa {targets} kullanılabilir.",
        ))
        if "cloud" not in label["verified_tiers"]:
            permission += " Bulut yasak."
        rule = preparation + " " + permission
    else:
        direct = rng.choice((
            "Tek aşamada hesapla.", "Doğrudan analiz yap.",
            "Yalnız hesaplama adımı gerekli.", "Ön işlem yapmadan hesaplamayı gerçekleştir.",
        ))
        permissions = {
            ("device",): (
                "Yalnızca kaynak cihaz izinli.", "Sadece yerel işlem yapılabilir.",
                "Cihaz tek seçenek. Edge ve bulut yasak.", "Uzak işlem yasak. Cihazda kal.",
            ),
            ("device", "edge"): (
                "Cihaz ve edge izinli. Bulut yasak.", "Yerel ve uç sunucu kullanılabilir. Bulutu kullanma.",
                "İzinli hedefler cihaz ve edge. Cloud yasak.", "Cihazda veya uçta çalıştır. Buluta izin yok.",
            ),
            ("device", "edge", "cloud"): (
                "Cihaz, edge ve bulutun tamamı izinli.", "Yerel, uç sunucu ve bulut arasında seçim serbest.",
                "Her üç yürütme katmanına izin veriyorum, cihaz, edge ve cloud.",
                "Cihaz, bulut veya uç sunucudan uygun olanı seçebilirsin.",
            ),
        }
        rule = direct + " " + rng.choice(permissions[tuple(label["base_tiers"])])
    deadline = label["deadline_ms"]
    timing = rng.choice((
        f"Tüm görevin zaman sınırı {deadline} ms.",
        f"Sonucun en geç {deadline} milisaniyede hazır olması gerekiyor.",
        f"İsteği {deadline} ms içinde tamamla.",
        f"İş akışının tamamı için {deadline} milisaniye süre var.",
    ))
    parts = [intro, rule, timing]
    rng.shuffle(parts)
    return " ".join(parts)


def prepare_matched_requests(preview, original_data, output, excluded_text_files=()):
    """Create one unseen wording per exact physical workflow without selecting on scores."""
    def normalized(text):
        return re.sub(r"\d+", "#", " ".join(text.casefold().split()))

    seen = set()
    for split in ("train", "development", "holdout"):
        rows = (json.loads(line) for line in (original_data / f"{split}.jsonl").read_text(
            encoding="utf-8").splitlines())
        seen.update(normalized(row["text"]) for row in rows)
    for path in excluded_text_files:
        rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())
        seen.update(normalized(row["text"]) for row in rows)
    scenario_manifest = json.loads(preview.read_text(encoding="utf-8"))
    expected_count = scenario_manifest["tasks_per_seed"]
    rng = random.Random(20261230)
    domains = NETWORK_DOMAINS + UNSEEN_DOMAINS
    rows = []
    rounding = []
    for cell, seed, _, flows, _ in preview_scenarios(preview):
        for flow in flows:
            label = workflow_label(flow)
            rounding.append(abs(label["deadline_ms"] - flow.deadline_s * 1000))
            for _ in range(1000):
                domain = rng.choice(domains)
                text = matched_text(label, domain, rng)
                key = normalized(text)
                if key not in seen:
                    seen.add(key)
                    break
            else:
                raise ValueError("Insufficient distinct wording combinations")
            rows.append({
                "id": f"matched-{seed}-{flow.workflow_id}", "text": text,
                "domain": domain[0], "label": label, "label_origin": "physical_workflow_reference",
                "scenario_seed": seed, "workflow_id": flow.workflow_id, "cell": cell,
            })
    if len(rows) != expected_count or len({row["id"] for row in rows}) != expected_count:
        raise ValueError("Expected one distinct request per physical workflow")
    output.mkdir(parents=True)
    data_file = output / "holdout.jsonl"
    data_file.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    write_json_atomic(output / "summary.json", {
        "rows": len(rows), "scenarios": len(scenario_manifest["scenarios"]),
        "domains": len({r["domain"] for r in rows}),
        "hard_tasks": sum(r["cell"][1] <= 1.4 and r["cell"][3] >= 2.5 for r in rows),
        "max_deadline_rounding_ms": max(rounding), "normalized_text_overlap": 0,
        "data_sha256": hashlib.sha256(data_file.read_bytes()).hexdigest(),
        "preview_sha256": hashlib.sha256(preview.read_bytes()).hexdigest(),
    })
    print(f"Created {len(rows)} matched workflow requests", flush=True)


def build_matched_cases(requests, preview):
    pairs = {(row["scenario_seed"], row["workflow_id"]): row for row in requests}
    expected_count = json.loads(preview.read_text(encoding="utf-8"))["tasks_per_seed"]
    if len(pairs) != expected_count or len(requests) != expected_count:
        raise ValueError("Expected exactly one request per physical workflow")
    cases = []
    for cell, seed, physical, flows, events in preview_scenarios(preview):
        truths, beliefs, blocked, ids = [], {}, set(), []
        for flow in flows:
            request = pairs.pop((seed, flow.workflow_id))
            if request["reference"] != workflow_label(flow) or request["cell"] != cell:
                raise ValueError("Text label does not match the physical workflow or scenario")
            actual = replace(flow, deadline_s=request["reference"]["deadline_ms"] / 1000)
            truths.append(actual)
            ids.append(request["id"])
            try:
                prediction = decode(request["prediction"])
                if prediction is None:
                    raise ValueError("malformed prediction")
                beliefs[flow.workflow_id] = prediction.bind_for_evaluation(actual)
            except ValueError:
                blocked.add(flow.workflow_id)
                local = frozenset({ExecutionTier.DEVICE})
                final = replace(actual.stages[-1], base_tiers=local, verified_tiers=local)
                beliefs[flow.workflow_id] = replace(actual, stages=(*actual.stages[:-1], final))
        cases.append((cell[3], cell[2], seed, physical, tuple(truths), events, beliefs, blocked, ids, cell[1]))
    if pairs:
        raise ValueError("Unmatched physical request")
    return cases


def build_cases(selected):
    cases = []
    for index, (load, verifier) in enumerate(product(
        (0.3, 0.5, 1.0, 1.5, 2.5, 3.0, 4.0),
        ("all_pass", "honest_mixed", "false_approval"),
    )):
        seed = 160000000000000 + index
        physical, templates, events = fixed_network_scenario(
            (100, FIXED_CLOUD_GHZ, 1.8, verifier), seed, offered_load=load,
        )
        rng = random.Random(seed + 1)
        truths, beliefs, blocked, ids = [], {}, set(), []
        for template, request in zip(templates, selected[index*100:(index+1)*100], strict=True):
            truth = WorkflowIntent.from_prediction(request["reference"])
            local = frozenset({ExecutionTier.DEVICE})
            final = replace(template.stages[-1], base_tiers=local, verified_tiers=local)
            if len(truth.stage_plan) == 3:
                stages = (
                    Stage(StageKind.TRANSFORM, rng.uniform(20e6, 80e6)),
                    Stage(StageKind.VERIFY, rng.uniform(5e6, 20e6)),
                    final,
                )
            else:
                stages = (final,)
            # Workload characteristics are supplied by the simulation. The
            # semantic outputs supply only permissions, plan and deadline.
            neutral = replace(template, stages=stages, deadline_s=1.0)
            actual = truth.bind_for_evaluation(neutral)
            truths.append(actual)
            ids.append(request["id"])
            prediction = decode(request["prediction"])
            try:
                if prediction is None:
                    raise ValueError("malformed prediction")
                beliefs[actual.workflow_id] = prediction.bind_for_evaluation(neutral)
            except ValueError:
                blocked.add(actual.workflow_id)
                beliefs[actual.workflow_id] = neutral
        cases.append((load, verifier, seed, physical, tuple(truths), events, beliefs, blocked, ids, 1.8))
    return cases


def greedy_action(env, deferred):
    sim = env.sim
    while True:
        actions = tuple(a for a in sim.actions() if a.workflow_id not in deferred)
        if not actions:
            return env.wait_index
        key = min(
            {a.workflow_id for a in actions},
            key=lambda k: (sim.beliefs[k].arrival_s + sim.beliefs[k].deadline_s, k),
        )
        flow = sim.beliefs[key]
        deadline = flow.arrival_s + flow.deadline_s

        def rank(outcome, finish):
            late = finish > deadline
            cost = ((finish, outcome.device_energy_j) if late
                    else (outcome.device_energy_j, finish))
            return (not outcome.completed, late, *cost)

        previews = {a: sim.preview(a) for a in actions if a.workflow_id == key}
        chosen = min(previews, key=lambda a: (
            *rank(previews[a], sim.now_s + previews[a].total_latency_s),
            a.target.target_id, a.slices,
        ))
        immediate = rank(previews[chosen], sim.now_s + previews[chosen].total_latency_s)
        if any(rank(p.outcome, p.finish_s) < immediate
               for p in sim.preview_released_cpu(key)):
            deferred.add(key)
            continue
        return env.dispatch_indices[chosen]


def evaluate_policy(method, seed, checkpoints, cases, output, conditions, ablation="full"):
    torch.set_num_threads(1)
    env = WorkflowEnv(partial(
        make_sim, count=100, multilevel=True, diverse=True, expanded=True,
        fixed_topology=True,
    ), structured=True)
    if method in {"ppo", "dqn"}:
        folder = checkpoints / f"seed_{seed:02d}"
        if not folder.is_dir():
            folder = checkpoints
    if method == "ppo":
        model = MaskablePPO(FixedNetworkResourcePolicy, env, device="cpu", n_steps=512)
        with zipfile.ZipFile(folder / f"ppo_{seed}.zip") as z:
            model.policy.load_state_dict(torch.load(
                io.BytesIO(z.read("policy.pth")), map_location="cpu", weights_only=True
            ))
    elif method == "dqn":
        model = FixedNetworkResourceScores(len(env.workflow_ids), env.workflow_feature_width)
        model.load_state_dict(torch.load(
            folder / f"dqn_{seed}.pt",
            map_location="cpu", weights_only=True,
        ))
        model.eval()
    records = []
    permission_mode = {
        "strict_permission": PermissionMode.STRICT,
        "loose_permission": PermissionMode.LOOSE,
    }.get(ablation, PermissionMode.CONDITIONAL)
    for load, verifier, scenario_seed, physical, flows, events, beliefs, blocked, ids, factor in cases:
        for condition in conditions:
            predicted = condition == "qwen_contract"
            sim = WorkflowSimulator(
                physical, flows, verification=events, beliefs=beliefs if predicted else None,
                mode=permission_mode, dynamic_cpu=ablation != "fixed_cpu",
            )
            obs = env.start_scenario(sim)
            deferred = set()
            started = time.perf_counter()
            forced = 0
            while not sim.done:
                reject = next((key for key in env.workflow_ids if
                               predicted and key in blocked and sim.ready(key)), None)
                now = sim.now_s
                if reject is not None:
                    action = env.wait_index + 1 + env.workflow_ids.index(reject)
                    forced += 1
                elif method == "greedy":
                    action = greedy_action(env, deferred)
                elif method == "ppo":
                    mask = env.action_masks()
                    if ablation == "no_wait" and mask[:env.wait_index].any():
                        # Preserve event advancement when no dispatch is available.
                        mask[env.wait_index] = False
                    action = int(model.predict(
                        obs, action_masks=mask, deterministic=True
                    )[0])
                else:
                    with torch.no_grad():
                        scores = model(torch.as_tensor(obs)).numpy()
                    action = int(np.argmax(np.where(env.action_masks(), scores, -np.inf)))
                obs, _, _, _, _ = env.step(action)
                if sim.now_s != now:
                    deferred.clear()
            result = summarize_outcomes(sim.results())
            records.append({
                "scenario_seed": scenario_seed, "offered_load": load, "verifier": verifier,
                "deadline_factor": factor,
                "condition": condition, "rejected_by_validation": forced,
                "wall_seconds": time.perf_counter() - started, **result,
            })
        write_json_atomic(output / f"{method}_seed_{seed:02d}.json", records)
    print(f"Pipeline {method} seed {seed} complete: {len(records)} evaluations", flush=True)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--matched-preview", type=Path,
                        help="Use the exact physical scenarios in a matched scenario manifest")
    parser.add_argument("--prepare-matched", action="store_true",
                        help="Generate a new matched text split before inference")
    parser.add_argument("--original-text-data", type=Path,
                        help="Existing train/development/holdout text directory for overlap checks")
    parser.add_argument("--exclude-text-data", type=Path, nargs="*", default=[],
                        help="Additional JSONL files whose normalized wording must remain disjoint")
    parser.add_argument("--ppo-run", type=Path)
    parser.add_argument("--dqn-run", type=Path)
    parser.add_argument("--dqn-seed-zero-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--condition", choices=("both", "qwen_contract", "reference_contract"), default="both")
    parser.add_argument("--methods", nargs="+", choices=("greedy", "ppo", "dqn"),
                        default=["greedy", "ppo", "dqn"])
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(5)))
    parser.add_argument("--ablation", choices=("full", "fixed_cpu", "strict_permission",
                                               "loose_permission", "no_wait"), default="full",
                        help="Frozen PPO inference with one simulator mechanism altered")
    args = parser.parse_args()
    if args.prepare_matched:
        if args.matched_preview is None or args.original_text_data is None:
            parser.error("--prepare-matched requires --matched-preview and --original-text-data")
        prepare_matched_requests(args.matched_preview, args.original_text_data, args.output,
                                 args.exclude_text_data)
        return
    if args.data is None:
        parser.error("--data is required for policy evaluation")
    if args.predictions is None and not (args.matched_preview and args.condition == "reference_contract"):
        parser.error("--predictions is required for Qwen contract evaluation")
    if "ppo" in args.methods and args.ppo_run is None:
        parser.error("--ppo-run is required when evaluating PPO")
    if "dqn" in args.methods and args.dqn_run is None:
        parser.error("--dqn-run is required when evaluating DQN")
    if len(set(args.methods)) != len(args.methods) or len(set(args.seeds)) != len(args.seeds):
        parser.error("methods and seeds must be unique")
    if args.ablation != "full" and args.methods != ["ppo"]:
        parser.error("Runtime mechanism ablation requires --methods ppo")
    conditions = ("reference_contract", "qwen_contract") if args.condition == "both" else (args.condition,)
    args.output.mkdir(parents=True)
    requests, abstention = select_requests(args.predictions, args.data, matched=args.matched_preview is not None)
    cases = build_matched_cases(requests, args.matched_preview) if args.matched_preview else build_cases(requests)
    policy_configs = {}
    if "greedy" in args.methods:
        policy_configs["greedy"] = {
            "policy": "Energy Greedy + Wait",
            "training_strategy": [],
        }
    for method, name, run in (
        ("ppo", "Maskable PPO", args.ppo_run),
        ("dqn", "Double DQN", args.dqn_run),
    ):
        if method not in args.methods:
            continue
        trained = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        parameters = dict(trained["parameters"])
        if method == "dqn":
            parameters.update(trained.get("dqn_training_overrides") or {})
        strategies = [
            label for key, label in (
                ("curriculum", "Curriculum Learning"),
                ("hard_sampling", "Hard Sampling"),
                ("prioritized_level_replay", "Prioritized Level Replay"),
                ("prioritized_experience_replay", "Prioritized Experience Replay"),
                ("urgent_shaping", "Deadline-aware Reward Shaping"),
            ) if parameters.get(key)
        ]
        policy_configs[method] = {"policy": name, "training_strategy": strategies}
    # The same reference/prediction pairs are used for every policy and seed.
    mechanisms = [
        "Dynamic CPU Allocation" if args.ablation != "fixed_cpu" else "Fixed CPU Allocation",
        {"strict_permission": "Static Strict Permission", "loose_permission": "Static Loose Permission"}
        .get(args.ablation, "Conditional Permission"),
        "Wait" if args.ablation != "no_wait" else "Unavoidable Event Advancement Only",
    ]
    write_json_atomic(args.output / "manifest.json", {
        "status": "offline_qwen_prediction_replay",
        "predictions": str(args.predictions) if args.predictions else None,
        "data_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
        "matched_preview_sha256": hashlib.sha256(args.matched_preview.read_bytes()).hexdigest() if args.matched_preview else None,
        "supported_tasks": len(requests), "episodes": len(cases),
        "ppo_run": str(args.ppo_run) if args.ppo_run else None,
        "dqn_run": str(args.dqn_run) if args.dqn_run else None,
        "dqn_seed_zero_run": str(args.dqn_seed_zero_run) if args.dqn_seed_zero_run else None,
        "seeds": args.seeds,
        "policy_configurations": policy_configs,
        "semantic_conditions": {
            "reference_contract": "Reference workflow contract",
            "qwen_contract": "Qwen3-8B QLoRA workflow contract",
        },
        "evaluated_conditions": conditions,
        "shared_mechanisms": mechanisms,
        "runtime_ablation": args.ablation,
        "scenario_ids": [{"seed": case[2], "request_ids": case[8], "deadline_factor": case[9]} for case in cases],
        "abstention": abstention,
        "live_inference_latency_included": False,
    })
    jobs = [("greedy", 0, None)] if "greedy" in args.methods else []
    jobs += [
        (method, seed, args.dqn_seed_zero_run
         if method == "dqn" and seed == 0 and args.dqn_seed_zero_run else run)
        for method, run in (("ppo", args.ppo_run), ("dqn", args.dqn_run))
        if method in args.methods
        for seed in args.seeds
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(evaluate_policy, m, s, r, cases, args.output, conditions, args.ablation)
                   for m, s, r in jobs]
        for future in as_completed(futures):
            future.result()
    print("All semantic pipeline evaluations completed.", flush=True)


if __name__ == "__main__":
    main()
