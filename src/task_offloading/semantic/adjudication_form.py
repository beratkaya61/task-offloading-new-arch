# ruff: noqa: RUF001
"""Offline, source-bound review of human pilot disagreements."""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from importlib import resources
from typing import Any

from task_offloading.semantic.agreement import disagreement_rows

FIELD_NAMES = {
    "domain": "Görevin sektörü",
    "latency": "Gecikme",
    "privacy": "Veri gizliliği",
    "execution_policy": "Çalışma yeri",
    "reliability": "İsteğin başarıyla tamamlanması",
    "accuracy": "Sonucun doğruluğu",
    "energy_priority": "Enerji önceliği",
    "divisibility": "Görevin bölünebilirliği",
}
VALUE_NAMES = {
    "explicit": "Açıkça belirtilmiş",
    "not_stated": "Belirtilmemiş",
    "ambiguous": "Belirsiz / çelişkili",
    "partial": "Kısmen belirtilmiş",
    "healthcare": "Sağlık",
    "industrial": "Endüstri",
    "transportation": "Ulaşım",
    "public_safety": "Kamu güvenliği",
    "smart_city": "Akıllı şehir",
    "agriculture": "Tarım",
    "consumer": "Tüketici uygulaması",
    "other": "Diğer",
    "standard": "Standart",
    "high": "Yüksek",
    "mission_critical": "Görev-kritik",
    "critical": "Kritik",
    "restricted": "Kısıtlı",
    "sensitive": "Hassas",
    "public": "Kamuya açık",
    "internal": "Kurum içi",
    "divisible": "Bölünebilir",
    "indivisible": "Bölünemez",
    "relaxed": "Düşük beklenti",
    "allowed": "İzinli",
    "forbidden": "Yasak",
    "unknown": "Bilinmiyor",
}


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _answer(record: Mapping[str, Any]) -> str:
    status = str(record["status"])
    parts = [f"<strong>{_escape(VALUE_NAMES.get(status, status))}</strong>"]
    keys = (
        ("value", "Seçim"),
        ("data_class", "Veri sınıfı"),
        ("tier", "Sınıf"),
        ("class", "Sınıf"),
        ("min_success_probability", "Asgari başarı olasılığı"),
        ("min_score", "Asgari skor"),
        ("max_ms", "En fazla gecikme (ms)"),
        ("metric", "Ölçüt"),
        ("device", "Cihaz"),
        ("edge", "Edge"),
        ("cloud", "Bulut"),
    )
    for key, label in keys:
        value = record.get(key)
        if value is not None:
            shown = VALUE_NAMES.get(str(value), str(value))
            parts.append(f"<div>{label}: {_escape(shown)}</div>")
    evidence = record.get("evidence", [])
    if evidence:
        shown_evidence = _escape(" / ".join(str(value) for value in evidence))
        parts.append(f'<p class="evidence">Gösterilen kanıt: {shown_evidence}</p>')
    return "".join(parts)


def render_pilot_adjudication_form(
    corpus: Sequence[Mapping[str, Any]],
    annotator_a: Sequence[Mapping[str, Any]],
    annotator_b: Sequence[Mapping[str, Any]],
    *,
    source_sha256: Mapping[str, str],
    session: str = "pilot",
) -> str:
    """Show source-bound A/B differences for the pilot or small follow-up."""

    if session not in {"pilot", "preflight"}:
        raise ValueError("unsupported adjudication session")
    if set(source_sha256) != {"annotator_a", "annotator_b"} or any(
        re.fullmatch(r"[a-f0-9]{64}", digest) is None
        for digest in source_sha256.values()
    ):
        raise ValueError("two original submission SHA-256 values are required")
    tasks = {str(task["task_id"]): task for task in corpus}
    if len(tasks) != len(corpus):
        raise ValueError("duplicate corpus task ids")
    differences = disagreement_rows(annotator_a, annotator_b)
    if not differences:
        raise ValueError("no pilot disagreements to adjudicate")
    if {str(row["task_id"]) for row in annotator_a} != set(tasks):
        raise ValueError("corpus and submission task ids differ")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    items: list[dict[str, Any]] = []
    for index, row in enumerate(differences):
        task = tasks[row["task_id"]]
        item = {
            **row,
            "index": index,
            "task_text": task["task_text"],
            "user_policy_text": task.get("user_policy_text"),
            "task_content_sha256": task["task_content_sha256"],
        }
        grouped[row["task_id"]].append(item)
        items.append(item)
    payload = {
        "form_version": "1.0.0",
        "protocol_version": "2.0.0",
        "session": session,
        "source_sha256": dict(source_sha256),
        "items": items,
    }
    serialized = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, allow_nan=False
    )
    fingerprint = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    payload["form_sha256"] = fingerprint
    cards: list[str] = []
    for task_id, entries in grouped.items():
        task = tasks[task_id]
        rows: list[str] = []
        for entry in entries:
            index = entry["index"]
            field_name = FIELD_NAMES[entry["field"]]
            rows.append(
                f'<tr><th scope="row">{field_name}</th>'
                f'<td id="answer-a-{index}">{_answer(entry["left"])}</td>'
                f'<td id="answer-b-{index}">{_answer(entry["right"])}</td></tr>'
                '<tr><td colspan="3" class="decision">'
                f'<label for="decision-{index}"><b>Hakemin kararı:</b></label> '
                f'<select id="decision-{index}" data-index="{index}">'
                '<option value="">Karar seçin</option>'
                '<option value="annotator_a">A’nın cevabı doğru</option>'
                '<option value="annotator_b">B’nin cevabı doğru</option>'
                '<option value="neither">İki cevap da uygun değil</option>'
                '<option value="unresolved">Karar veremiyorum</option></select>'
                f'<label class="note-label" for="note-{index}">'
                "Kısa gerekçe / not (isteğe bağlı)</label>"
                f'<textarea id="note-{index}" rows="2"></textarea></td></tr>'
            )
        policy = task.get("user_policy_text")
        policy_html = (
            f"<p><b>Ayrı kullanıcı politikası:</b> {_escape(policy)}</p>"
            if policy
            else ""
        )
        cards.append(
            f"<article><h2>{_escape(task_id)}</h2>"
            f'<p class="task">{_escape(task["task_text"])}</p>{policy_html}'
            "<table><thead><tr><th>Alan</th><th>Etiketleyici A</th>"
            "<th>Etiketleyici B</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table></article>"
        )
    template = (
        resources.files("task_offloading.semantic")
        .joinpath("pilot_adjudication_form.html")
        .read_text(encoding="utf-8")
    )
    if session == "preflight":
        template = template.replace(
            "Pilot hakem karar formu", "Küçük deneme hakem karar formu"
        )
    for marker in ("__ADJUDICATION_PAYLOAD__", "__ADJUDICATION_CARDS__"):
        if template.count(marker) != 1:
            raise RuntimeError("invalid adjudication template marker")
    return template.replace("__ADJUDICATION_CARDS__", "".join(cards)).replace(
        "__ADJUDICATION_PAYLOAD__",
        json.dumps(payload, ensure_ascii=False, allow_nan=False).replace(
            "<", "\\u003c"
        ),
    )
