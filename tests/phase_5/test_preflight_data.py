from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import torch

from task_offloading.semantic.llm_lora import accumulation_divisor
from task_offloading.semantic.preflight_data import load_preflight_data

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / (
    "data/semantic_benchmark/expanded_v2/annotation/preflight/"
    "model_input_manifest.v1.json"
)


def test_common_training_and_human_validation_are_disjoint_and_repeatable() -> None:
    shared = load_preflight_data(ROOT)
    assert len(shared.train_tasks) == len(shared.train_labels) == 4311
    assert len(shared.validation_tasks) == len(shared.validation_labels) == 59
    assert len(set(shared.validation_groups)) == 32
    assert not {r["task_id"] for r in shared.train_tasks} & {
        r["task_id"] for r in shared.validation_tasks
    }
    assert all(
        set(task) == {"task_id", "language", "task_text", "user_policy_text"}
        for task in shared.train_tasks + shared.validation_tasks
    )
    assert shared.metadata == load_preflight_data(ROOT).metadata


@pytest.mark.parametrize("problem", ["count", "leak", "checksum"])
def test_common_contract_rejects_changed_or_leaking_inputs(
    tmp_path: Path,
    problem: str,
) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if problem == "count":
        manifest["training_tasks"]["rows"] -= 1
    elif problem == "leak":
        manifest["training_audit_aliases"].append(manifest["validation_aliases"][0])
    else:
        manifest["human_reference"]["sha256"] = "0" * 64
    path = tmp_path / "changed_manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        load_preflight_data(ROOT, path)


def test_partial_gradient_group_matches_full_batch_reference() -> None:
    torch.manual_seed(3)
    accumulated = torch.nn.Linear(1, 1, bias=False)
    reference = copy.deepcopy(accumulated)
    opt_a = torch.optim.SGD(accumulated.parameters(), lr=0.01)
    opt_b = torch.optim.SGD(reference.parameters(), lr=0.01)
    x = torch.arange(1.0, 8.0).reshape(-1, 1)
    y = x * 0.4
    opt_a.zero_grad()
    for i in range(len(x)):
        loss = (accumulated(x[i : i + 1]) - y[i : i + 1]).square().mean()
        (loss / accumulation_divisor(i, len(x), 4)).backward()
        if (i + 1) % 4 == 0 or i + 1 == len(x):
            opt_a.step()
            opt_a.zero_grad()
    for start in range(0, len(x), 4):
        opt_b.zero_grad()
        loss = (reference(x[start : start + 4]) - y[start : start + 4]).square().mean()
        loss.backward()
        opt_b.step()
    torch.testing.assert_close(accumulated.weight, reference.weight)
