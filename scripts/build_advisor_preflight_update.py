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


def table(headers: list[str], rows: list[list[str]]) -> str:
    return "\n".join(
        ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
        + ["| " + " | ".join(row) + " |" for row in rows]
    )


def contribution_readiness() -> tuple[dict[str, Any], dict[str, str]]:
    path = BASE / "offloading/contribution_readiness.20261204.json"
    audit = load_json_object(path)
    for relative, digest in audit["source_sha256"].items():
        if sha256(ROOT / relative) != digest:
            raise ValueError("contribution readiness audit is stale: " + relative)
    for name, digest in audit["prediction_sha256"].items():
        if sha256(BASE / f"model_results/predictions/{name}.jsonl") != digest:
            raise ValueError("contribution readiness prediction has changed: " + name)
    training = audit["training"]
    permissions = training["effective_permissions"]
    all_bounds = training["numeric_bound_combinations"]["deadline+reliability+accuracy"]
    coverage = [
        [
            "Eğitim metni / cihaz-konu grubu",
            f"{training['rows']} / {training['subject_groups']}",
            "Aynı cihazın farklı cümleleri bağımsız örnek sayılmaz",
        ],
        [
            "Sektör sayısı",
            str(len(training["domain_row_counts"])),
            "Sektör dengesi karar gereksinimi çeşitliliğini tek başına sağlamaz",
        ],
        [
            "Farklı etkin gereksinim birleşimi",
            str(training["distinct_effective_contracts"]),
            "Sayı yalnız mevcut karar dönüşümüne göredir; bağımsız grup sayısı değildir",
        ],
        [
            "Etkin yürütme izni deseni",
            str(len(permissions)),
            "Yalnız bütün hedefler açık veya bulut kapalı desenleri görülüyor",
        ],
        [
            "Son tarih + güvenilirlik + doğruluk birlikte",
            f"{all_bounds['rows']} metin / {all_bounds['subject_groups']} grup",
            "Birleşik kısıtların desteği ayrıca izlenmeli",
        ],
    ]
    error_rows = []
    for name in TRIPLE:
        item = audit["existing_development"]["model_effective_errors"][name]
        fields = item["field_error_counts"]
        error_rows.append(
            [
                METHODS[name],
                str(fields["allowed_tiers"]),
                str(fields["max_latency_s"]),
                str(fields["min_success_probability"]),
                str(fields["min_accuracy"]),
                str(len(item["error_task_ids"])),
            ]
        )
    return audit, {
        "CONTRIBUTION_TRAIN_COVERAGE": table(["Ölçü", "Bulgu", "Anlamı"], coverage),
        "CONTRIBUTION_DEV_ERRORS": table(
            [
                "Model",
                "İzin hatası",
                "Son tarih hatası",
                "Güvenilirlik hatası",
                "Doğruluk hatası",
                "En az bir etkin hatalı metin / 59",
            ],
            error_rows,
        ),
    }


def appendix_tables(
    system: dict[str, Any], records: dict[str, Any], semantic: dict[str, Any]
) -> dict[str, str]:
    split = load_json_object(
        ROOT / "data/semantic_benchmark/expanded_v2/split_manifest.candidate.json"
    )
    result = {
        "APPENDIX_DATA_COUNTS": table(
            [
                "Bölüm",
                "Cihaz/konu grubu",
                "Senaryo ailesi",
                "Kalıp + paraphrase",
                "Doğal ifade",
                "Toplam metin",
            ],
            [
                [
                    label,
                    str(split["subject_group_counts"][key]),
                    str(split["family_counts"][key]),
                    str(
                        split["row_counts"][key]
                        - split["natural_views"]["added_by_split"][key]
                    ),
                    str(split["natural_views"]["added_by_split"][key]),
                    str(split["row_counts"][key]),
                ]
                for key, label in (
                    ("train", "Eğitim"),
                    ("validation", "Geliştirme"),
                    ("test", "Test"),
                )
            ],
        )
    }
    result["APPENDIX_SEMANTIC_CI"] = table(
        ["Yöntem", "Macro-F1", "%95 aralık", "Tam doğru görev oranı", "%95 aralık"],
        [
            [
                label,
                percent(
                    semantic["bootstrap_intervals"][name]["macro_f1_across_fields"][
                        "value"
                    ]
                ),
                " – ".join(
                    percent(value)
                    for value in semantic["bootstrap_intervals"][name][
                        "macro_f1_across_fields"
                    ]["ci95"]
                ),
                percent(
                    semantic["bootstrap_intervals"][name]["exact_record_accuracy"][
                        "value"
                    ]
                ),
                " – ".join(
                    percent(value)
                    for value in semantic["bootstrap_intervals"][name][
                        "exact_record_accuracy"
                    ]["ci95"]
                ),
            ]
            for name, label in METHODS.items()
        ],
    )
    for key, fields, labels in (
        (
            "APPENDIX_ACTIVE_FIELDS",
            ("execution_policy", "latency", "reliability", "accuracy"),
            ["İzin", "Gecikme", "Güvenilirlik", "Doğruluk"],
        ),
        (
            "APPENDIX_OTHER_FIELDS",
            ("domain", "privacy", "energy_priority", "divisibility"),
            ["Sektör", "Gizlilik", "Enerji önceliği", "Bölünebilirlik"],
        ),
    ):
        result[key] = table(
            ["Yöntem", *labels],
            [
                [
                    METHODS[name],
                    *[
                        percent(records[name]["metrics"]["fields"][field]["macro_f1"])
                        for field in fields
                    ],
                ]
                for name in ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora")
            ],
        )
    result["APPENDIX_CALIBRATION"] = table(
        ["Yöntem", "Çekimserlik F1", "Kritik gizlilik F1", "Brier", "ECE (10 aralık)"],
        [
            [
                METHODS[name],
                percent(records[name]["metrics"]["abstention"]["f1"]),
                percent(records[name]["metrics"]["critical_privacy"]["f1"]),
                f"{records[name]['metrics']['calibration']['brier']:.4f}".replace(
                    ".", ","
                ),
                f"{records[name]['metrics']['calibration']['ece_10_bin']:.4f}".replace(
                    ".", ","
                ),
            ]
            for name in ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora")
        ],
    )
    policy_rows = []
    for metric, label, rate in (
        ("success_rate", "Başarı (%)", True),
        ("hard_violation_rate", "Kesin ihlal (%)", True),
        ("deadline_miss_rate", "Son tarih ihlali (%)", True),
        ("reliability_violation_rate", "Güvenilirlik ihlali (%)", True),
        ("accuracy_violation_rate", "Doğruluk ihlali (%)", True),
        ("drop_rate", "Kayıp/drop (%)", True),
        ("latency_mean_ms", "Ortalama gecikme (ms)", False),
        ("latency_p95_ms", "p95 gecikme (ms)", False),
        ("latency_p99_ms", "p99 gecikme (ms)", False),
        ("queue_wait_mean_ms", "Kuyruk bekleme (ms)", False),
        ("device_energy_mean_mj", "Cihaz enerjisi (mJ/görev)", False),
        ("device_energy_per_success_mj", "Enerji/başarı (mJ)", False),
        ("action_max_share", "En yüksek eylem payı (%)", True),
    ):
        values = []
        for noise in ("0.0", "0.5"):
            for policy in ("greedy", "ppo_semantic"):
                value = system["regimes"][noise]["rows"][f"{policy}[reference]"][
                    metric
                ]["mean"]
                values.append(number(value * 100 if rate else value))
        policy_rows.append([label, *values])
    result["APPENDIX_POLICY_DETAIL"] = table(
        ["Metrik", "Greedy temiz", "PPO temiz", "Greedy gürültülü", "PPO gürültülü"],
        policy_rows,
    )
    detail = []
    sources = {"reference": "Doğru gereksinimler", **METHODS, "none": "Gereksinimsiz"}
    for noise, title in (("0.0", "Temiz önizleme"), ("0.5", "Gürültülü önizleme")):
        detail.append(f"**{title} — kısıt ve kayıp oranları (%)**")
        safety = []
        latency = []
        energy = []
        for name, label in sources.items():
            key = (
                "ppo_no_semantic[reference]"
                if name == "none"
                else f"ppo_semantic[{name}]"
            )
            row = system["regimes"][noise]["rows"][key]
            safety.append(
                [
                    label,
                    *[
                        number(100 * row[metric]["mean"])
                        for metric in (
                            "hard_violation_rate",
                            "deadline_miss_rate",
                            "reliability_violation_rate",
                            "accuracy_violation_rate",
                            "drop_rate",
                        )
                    ],
                ]
            )
            latency.append(
                [
                    label,
                    *[
                        number(row[metric]["mean"])
                        for metric in (
                            "latency_mean_ms",
                            "latency_p95_ms",
                            "latency_p99_ms",
                            "queue_wait_mean_ms",
                        )
                    ],
                ]
            )
            energy.append(
                [
                    label,
                    number(row["device_energy_mean_mj"]["mean"]),
                    number(row["device_energy_per_success_mj"]["mean"]),
                    percent(row["action_max_share"]["mean"]),
                ]
            )
        detail.append(
            table(
                [
                    "Kaynak",
                    "Kesin ihlal",
                    "Son tarih",
                    "Güvenilirlik",
                    "Doğruluk",
                    "Kayıp/drop",
                ],
                safety,
            )
        )
        detail.append(f"**{title} — gecikme (ms)**")
        detail.append(
            table(["Kaynak", "Ortalama", "p95", "p99", "Kuyruk bekleme"], latency)
        )
        detail.append(f"**{title} — cihaz enerjisi ve eylem dağılımı**")
        detail.append(
            table(
                ["Kaynak", "mJ/görev", "mJ/başarılı görev", "En yüksek eylem payı"],
                energy,
            )
        )
    result["APPENDIX_SYSTEM_DETAIL"] = "\n\n".join(detail)
    comparisons = []
    for noise, label in (("0.0", "Temiz"), ("0.5", "Gürültülü")):
        for left, right, description in (
            (
                "ppo_semantic[reference]",
                "ppo_no_semantic[reference]",
                "Referanslı − gereksinimsiz PPO",
            ),
            (
                "ppo_semantic[reference]",
                "greedy[reference]",
                "PPO − Greedy, doğru gereksinimler",
            ),
            (
                "ppo_semantic[qwen3_8b_qlora]",
                "ppo_semantic[tfidf]",
                "Qwen − TF-IDF, ortak PPO",
            ),
            (
                "ppo_semantic[reference]",
                "ppo_semantic_penalty[reference]",
                "Maskeli − ceza tabanlı PPO",
            ),
        ):
            item = contrast(system, noise, left, right)
            limits = " ; ".join(
                f"{100 * value:+.4f}".replace(".", ",") for value in item["ci95"]
            )
            p = (
                "0 (bootstrap)"
                if item["p_holm"] == 0
                else f"{item['p_holm']:.3f}".replace(".", ",")
            )
            comparisons.append(
                [label, description, number(100 * item["difference"]), f"[{limits}]", p]
            )
    result["APPENDIX_CONTRASTS"] = table(
        ["Önizleme", "Karşılaştırma", "Fark (puan)", "%95 aralık (puan)", "Holm p"],
        comparisons,
    )
    return result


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
    semantic_path = BASE / "model_results/comparison.preflight.v1.json"
    semantic_comparison = load_json_object(semantic_path)
    if semantic_comparison["data_contract"] != system["data_contract"]:
        raise ValueError("semantic intervals and offloading must use the same data")
    if any(semantic_comparison["methods"][name] != records[name] for name in METHODS):
        raise ValueError(
            "semantic summary differs from frozen individual method results"
        )
    replacements.update(appendix_tables(system, records, semantic_comparison))
    readiness, readiness_tables = contribution_readiness()
    if readiness["data_contract"] != system["data_contract"]:
        raise ValueError("contribution audit must use the frozen common data contract")
    replacements.update(readiness_tables)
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
            "technical_appendices_included": ["A", "B", "C", "D", "E", "F", "G"],
            "contribution_and_final_data_proposal": {
                "status": "draft_not_implemented_or_operationally_approved",
                "proposed_rows": {"train": 4311, "validation": 1088, "test": 1140},
                "training_primary_human_review_proposed": 4311,
                "training_secondary_audit_initial_proposed": 192,
                "validation_test_double_human_review_proposed": 2228,
                "gross_text_reviews_before_reuse_referee_and_repeats": 8959,
                "current_annotation_plan_changed": False,
                "human_capacity_user_confirmed": "two_existing_qualified_annotators_and_independent_referee",
                "training_primary_review_shared_between_annotators": True,
                "validation_and_test_independently_reviewed_by_both": True,
                "approximately_equal_workload_per_annotator_before_reuse": 4480,
                "new_annotation_packets_distributed": False,
                "method_candidate": "decision_cost_sensitive_semantic_learning_with_joint_destination_resource_allocation",
                "initial_method_candidate_not_frozen_as_final": True,
                "current_architecture_candidate": "model_agnostic_conditional_workflow_contract_state_with_joint_destination_cpu_allocation",
                "architecture_candidate_status": "proposal_not_selected_or_implemented",
                "qwen_invocation_routing_as_main_contribution": "rejected_by_user",
                "novelty_or_performance_proven": False,
                "new_training_started": False,
            },
            "contribution_readiness_audit": {
                "artifact": "data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/contribution_readiness.20261204.json",
                "sha256": sha256(
                    BASE / "offloading/contribution_readiness.20261204.json"
                ),
                "training_diversity_and_existing_development_only": True,
                "final_test_scored": False,
                "new_training_or_measurements": False,
                "novelty_or_superiority_proven": False,
                "semantic_training_loss_distinguished_from_ppo_reward": True,
                "literature_scope": "targeted_primary_source_review_not_exhaustive_novelty_proof",
                "primary_method_sources_checked_20261204": [
                    "https://arxiv.org/html/2606.09537",
                    "https://arxiv.org/html/2604.07148v2",
                    "https://arxiv.org/html/2605.05727v2",
                    "https://www.cais.usc.edu/wp-content/uploads/2018/11/aaai_diff_opt_final.pdf",
                    "https://www.mdpi.com/2076-3417/16/20/10086",
                ],
            },
            "literature_and_framework_report_update": {
                "date": "2026-12-04",
                "search_scope": "targeted_primary_sources_and_recent_versions_not_exhaustive",
                "local_chronology_anchor": {
                    "commit": "fdd27ea",
                    "date": "2026-09-14",
                    "path": "docs/RESEARCH_CONTRACT.md",
                    "interpretation": "first_repository_record_not_idea_or_university_registration_date",
                },
                "steps_version_comparison": {
                    "v1": "2026-06-08",
                    "v2": "2026-06-15",
                    "v3": "2026-10-29",
                    "v4": "2026-11-01",
                    "joint_destination_cpu_bandwidth_already_in_v1": True,
                    "separate_semantic_validation_and_error_propagation_appendix_present_in_v3_not_v2": True,
                    "source_versions": [
                        "https://arxiv.org/html/2606.09537v1",
                        "https://arxiv.org/html/2606.09537v2",
                        "https://arxiv.org/html/2606.09537v3",
                        "https://arxiv.org/html/2606.09537v4",
                    ],
                },
                "additional_primary_sources_checked": [
                    "https://arxiv.org/abs/2609.22753",
                    "https://arxiv.org/html/2609.22753v2",
                    "https://arxiv.org/html/2602.03478v2",
                    "https://arxiv.org/html/2607.26865",
                    "https://arxiv.org/html/2608.05439",
                    "https://arxiv.org/html/2609.01082",
                    "https://arxiv.org/html/2611.05392v1",
                    "https://arxiv.org/abs/2611.16414",
                    "https://arxiv.org/abs/2305.06584v3",
                    "https://arxiv.org/html/2602.16100",
                    "https://www.mdpi.com/2673-8732/6/4/108",
                    "https://www.mdpi.com/1999-5903/18/5/265",
                    "https://www.mdpi.com/2078-2489/17/11/1063",
                    "https://dsg.tuwien.ac.at/team/sd/papers/PerCom_2019_C_Tsigkanos_POET.pdf",
                    "https://cdn.aaai.org/ojs/11797/11797-13-15325-1-2-20201228.pdf",
                    "https://docs.wfcommons.org/en/stable/",
                ],
                "source_access_or_metadata_limits": [
                    "Nature s42256-026-01340-7: publisher-indexed PDF excerpt reports 2026-12-02; full text unavailable, not used to assert absence of a mechanism.",
                    "Applied Soft Computing S1568494626021484: indexed abstract and January 2027 issue; pre-cutoff online date and full method unverified.",
                    "CRO 2611.05392: submission date and identifier month inconsistent; exact day not used for novelty priority.",
                    "2602.16100: abstract-page body mismatches title; method facts taken from consistent full HTML, not that body.",
                ],
                "semantic_dimensions_compared_separately_from_application_domains": True,
                "implemented_contribution_distinguished_from_scientific_novelty": True,
                "benchmark_status": "proposed_protocol_not_built_or_scored",
                "model_agnostic_architecture_status": "proposal_not_implemented",
                "new_benchmark_labels_claimed_completed": False,
                "existing_dataset_or_experimental_code_changed": False,
                "publication_acceptance_or_global_first_claimed": False,
            },
            "masters_completion_scope_proposal": {
                "date": "2026-12-04",
                "university_department_user_confirmed": "Gazi University Computer Engineering",
                "article_requirement_user_confirmed": True,
                "official_publication_process_source": "https://fbe.gazi.edu.tr/view/page/292287/tez-savunma-sureci",
                "official_page_last_updated": "2026-07-20",
                "official_page_checked_on": "2026-12-04",
                "acceptance_publication_and_doi_conditions_reported": True,
                "scientific_sufficiency_or_article_acceptance_guaranteed": False,
                "bounded_architecture_and_benchmark_status": "proposal_not_implemented_or_completed",
            },
            "technical_appendix_sources_sha256": {
                path: sha256(ROOT / path)
                for path in (
                    "data/semantic_benchmark/expanded_v2/split_manifest.candidate.json",
                    "data/semantic_benchmark/expanded_v2/annotation/annotation_plan.v2.json",
                    "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results/comparison.preflight.v1.json",
                    "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results/runtime_environment.v1.json",
                    "data/semantic_benchmark/expanded_v2/annotation/preflight/model_results/input_token_audit.v1.json",
                    "configs/data_sources.v1.json",
                    "scripts/run_preflight_baselines.py",
                    "scripts/train_qwen_lora.py",
                    "src/task_offloading/semantic/baselines.py",
                    "src/task_offloading/semantic/encoder.py",
                    "src/task_offloading/semantic/finetune.py",
                    "src/task_offloading/semantic/evaluation.py",
                )
            },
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
