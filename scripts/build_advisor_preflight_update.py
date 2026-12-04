"""Build the concise advisor report from one dataset and verified current results."""

# ruff: noqa: E501, RUF001 -- Turkish report labels are kept readable.

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from task_offloading.semantic import load_jsonl
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS
from task_offloading.semantic.evaluation import _field_exact
from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)
from task_offloading.semantic.offloading_preflight import (
    decision_requirements,
    decision_signature,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight"
METHODS = {
    "constant": "Sabit profil",
    "rule": "Kural",
    "tfidf": "TF-IDF",
    "e5_frozen": "Dondurulmuş E5",
    "e5_finetuned": "Eğitilmiş E5",
    "qwen3_8b_qlora": "Qwen3-8B QLoRA",
}
TRIPLE = ("tfidf", "e5_finetuned", "qwen3_8b_qlora")


def number(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def percent(value: float) -> str:
    return "%" + number(100 * value)


def contrast(
    system: dict[str, Any], noise: str, left: str, right: str
) -> dict[str, Any]:
    return next(
        item
        for item in system["regimes"][noise]["paired_contrasts"]
        if item["left"] == left
        and item["right"] == right
        and item["metric"] == "success_rate"
    )


def main() -> None:
    system_path = BASE / "offloading/comparison.paired_20261202.json"
    system = load_json_object(system_path)
    if system["status"] != "complete_development_offloading":
        raise ValueError(
            "only complete current development results can enter the report"
        )
    records: dict[str, Any] = {}
    predictions: dict[str, list[dict[str, Any]]] = {}
    ids: list[str] = []
    for name in METHODS:
        path = BASE / "model_results" / f"{name}.json"
        predicted = BASE / "model_results/predictions" / f"{name}.jsonl"
        frozen = system["bridge"]["sources"][name]
        if (
            sha256(path) != frozen["result_sha256"]
            or sha256(predicted) != frozen["predictions_sha256"]
        ):
            raise ValueError(
                f"{name}: predictions differ from the recorded offloading run"
            )
        records[name] = load_json_object(path)
        if records[name]["data_contract"] != system["data_contract"]:
            raise ValueError(f"{name}: data contract differs")
        predictions[name] = list(load_jsonl(predicted))
        current_ids = [row["task_id"] for row in predictions[name]]
        if ids and ids != current_ids:
            raise ValueError("methods must use the same ordered tasks")
        ids = current_ids
    if len(ids) != 59 or len(set(ids)) != 59:
        raise ValueError("the report describes exactly 59 unique development tasks")
    effective = {
        name: [
            decision_signature(decision_requirements(row["annotation"]))
            for row in predictions[name]
        ]
        for name in TRIPLE
    }
    if any(effective[name] != effective["tfidf"] for name in TRIPLE):
        raise ValueError("the recorded identical-input explanation no longer applies")
    scope_path = ROOT / "configs/registered_thesis_scope.v1.json"
    scope = load_json_object(scope_path)
    source = ROOT / "TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.md"
    template_path = ROOT / "docs/advisor_report_template.md"
    semantic = [
        "| Yöntem | Macro-F1 | Tam doğru görev | Ortalama çıkarım |",
        "|---|---:|---:|---:|",
    ]
    for name, label in METHODS.items():
        metrics = records[name]["metrics"]
        semantic.append(
            f"| {label} | {percent(metrics['macro_f1_across_fields'])} | "
            f"{round(metrics['exact_record_accuracy'] * len(ids))}/{len(ids)} | "
            f"{number(metrics['inference_latency_ms']['mean'])} ms |"
        )
    offloading = [
        "| Gereksinim kaynağı | Greedy temiz | PPO temiz | Greedy gürültülü | PPO gürültülü |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, label in {
        "reference": "Doğru gereksinimler",
        **METHODS,
        "none": "Gereksinimsiz",
    }.items():
        values = []
        for noise in ("0.0", "0.5"):
            for policy in ("greedy", "ppo_semantic"):
                key = f"{policy}[{name}]"
                if name == "none":
                    key = (
                        "greedy_no_semantic"
                        if policy == "greedy"
                        else "ppo_no_semantic[reference]"
                    )
                row = system["regimes"][noise]["rows"][key]
                values.append(percent(row["success_rate"]["mean"]))
        offloading.append("| " + " | ".join([label, *values]) + " |")
    example_index = next(
        index
        for index in range(len(ids))
        if predictions["qwen3_8b_qlora"][index]["annotation"]["domain"].get("value")
        != predictions["tfidf"][index]["annotation"]["domain"].get("value")
    )
    task = next(
        task
        for task in load_jsonl(
            ROOT / "data/semantic_benchmark/expanded_v2/candidates.tasks.jsonl"
        )
        if task["task_id"] == ids[example_index]
    )
    example = [
        "| Yöntem | Sektör etiketi | Son tarih | Etkin izinler |",
        "|---|---|---:|---|",
    ]
    domains = {"consumer": "tüketici", "other": "diğer"}
    example_payload: dict[str, Any] = {}
    for name in TRIPLE:
        a = predictions[name][example_index]["annotation"]
        signature = effective[name][example_index]
        domain = a["domain"].get("value")
        allowed = [
            label
            for tier, label in (
                ("device", "cihaz"),
                ("edge", "edge"),
                ("cloud", "cloud"),
            )
            if tier in signature[0]
        ]
        latency = (
            number(signature[1] * 1000) + " ms"
            if signature[1] is not None
            else "belirtilmemiş"
        )
        example.append(
            f"| {METHODS[name]} | {domains.get(domain, domain)} | {latency} | {', '.join(allowed)} |"
        )
        example_payload[name] = {"domain": domain, "decision_input": signature}
    policies = [
        "| Karar yöntemi | Başarı | Ortalama gecikme | Cihaz enerjisi/görev |",
        "|---|---:|---:|---:|",
    ]
    for name, label in (("greedy", "Greedy"), ("ppo_semantic", "PPO")):
        row = system["regimes"]["0.0"]["rows"][f"{name}[reference]"]
        policies.append(
            f"| {label} | {percent(row['success_rate']['mean'])} | {number(row['latency_mean_ms']['mean'])} ms | {number(row['device_energy_mean_mj']['mean'])} mJ |"
        )
    replacements = {
        "TITLE": scope["registered_title_tr"],
        "SEMANTIC_TABLE": "\n".join(semantic),
        "OFFLOADING_TABLE": "\n".join(offloading),
        "EXAMPLE_TEXT": task["task_text"],
        "EXAMPLE_TABLE": "\n".join(example),
        "POLICY_TABLE": "\n".join(policies),
        "UPLIFT": " / ".join(
            number(
                100
                * contrast(
                    system,
                    noise,
                    "ppo_semantic[reference]",
                    "ppo_no_semantic[reference]",
                )["difference"]
            )
            for noise in ("0.0", "0.5")
        ),
        "PPO_GREEDY_EFFECT": number(
            100
            * contrast(system, "0.0", "ppo_semantic[reference]", "greedy[reference]")[
                "difference"
            ]
        ),
    }
    report = template_path.read_text(encoding="utf-8")
    for key, value in replacements.items():
        report = report.replace("{{" + key + "}}", str(value))
    if "{{" in report or "Qwen2.5" in report:
        raise ValueError("unresolved template or retired model in the current report")
    source.write_bytes(report.encode("utf-8"))
    diagnostic_path = BASE / "offloading/advisor_diagnostic.20261204.json"
    diagnostic = {
        "data_contract": system["data_contract"],
        "prediction_hashes_checked_against_offloading_run": True,
        "equivalent_effective_inputs_on_all_59_tasks": list(TRIPLE),
        "semantic_field_differences_from_tfidf": {
            name: dict(
                Counter(
                    field
                    for left, right in zip(
                        predictions["tfidf"], predictions[name], strict=True
                    )
                    for field in ANNOTATION_FIELDS
                    if not _field_exact(left["annotation"], right["annotation"], field)
                )
            )
            for name in TRIPLE
        },
        "example": {
            "task_id": task["task_id"],
            "task_text": task["task_text"],
            "predictions": example_payload,
        },
        "ppo_vs_greedy_reference_clean": contrast(
            system, "0.0", "ppo_semantic[reference]", "greedy[reference]"
        ),
        "dynamic_resource_allocation_implemented": False,
        "new_training_or_measurements": False,
        "registered_thesis_scope_sha256": sha256(scope_path),
    }
    write_json_atomic(diagnostic_path, diagnostic)
    evidence_path = BASE / "offloading/advisor_evidence.v1.json"
    evidence = load_json_object(evidence_path)
    evidence.update(
        {
            "report_edition": "single_dataset_registered_thesis_scope",
            "advisor_markdown_sha256": sha256(source),
            "advisor_template_sha256": sha256(template_path),
            "advisor_generator_sha256": sha256(Path(__file__)),
            "diagnostic_sha256": sha256(diagnostic_path),
            "registered_thesis_scope_sha256": sha256(scope_path),
            "architecture_document_sha256": sha256(
                ROOT / "docs/OFFLOADING_ARCHITECTURE.md"
            ),
            "architecture_source_sha256": sha256(
                ROOT / "scripts/build_current_architecture.py"
            ),
        }
    )
    write_json_atomic(evidence_path, evidence)
    print(
        f"Built concise report: {len(report.split())} words; same 59-task data and model hashes verified."
    )


if __name__ == "__main__":
    main()
