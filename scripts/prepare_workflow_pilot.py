"""Create a small blinded development-only human annotation packet."""
# ruff: noqa: RUF001
# The Turkish text intentionally uses the dotless i.

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from random import Random

DOMAINS = (
    ("smart_city", "trafik kamerasının görüntüsü", "plakaları maskele", "araç sayımı"),
    (
        "industrial",
        "üretim hattının görüntüsü",
        "seri numaralarını kaldır",
        "kusur tespiti",
    ),
    (
        "healthcare",
        "hasta monitörünün kaydı",
        "hasta kimliğini ayır",
        "anomali analizi",
    ),
    (
        "consumer",
        "akıllı kapı zilinin görüntüsü",
        "yüzleri bulanıklaştır",
        "hareket tespiti",
    ),
    (
        "agriculture",
        "sera kamerasının görüntüsü",
        "konum etiketlerini kaldır",
        "bitki analizi",
    ),
    (
        "transportation",
        "araç içi sensör kaydı",
        "sürücü tanımlayıcısını çıkar",
        "sürüş analizi",
    ),
    (
        "public_safety",
        "olay kamerasının görüntüsü",
        "kişileri tanıtan ayrıntıları maskele",
        "olay sınıflandırması",
    ),
    ("energy", "akıllı sayacın kaydı", "abone kimliğini sil", "yük tahmini"),
)

FIELDS = (
    "status_supported_unknown_conflict_unsupported",
    "stage_plan_compute_or_transform_verify_compute",
    "base_allowed_tiers",
    "verified_allowed_tiers",
    "condition_verification_success_or_none",
    "deadline_ms",
    "evidence_verbatim",
    "natural_yes_no",
    "review_note",
)


def examples() -> list[dict[str, str]]:
    rows = []
    for index, (domain, data, transform, analysis) in enumerate(DOMAINS):
        deadline = 200 + index * 50
        texts = (
            f"{data.capitalize()} ham halde cihazdan çıkmasın. Cihazda {transform}; "
            "dönüşümün doğrulanması başarılıysa cihaz, edge veya bulutta "
            f"yalnız çıktı üzerinde {analysis} yap. "
            f"Doğrulanmazsa cihazda işle. Bütün iş {deadline} ms içinde bitsin.",
            f"{data.capitalize()} için {analysis} gerekiyor. Ham veriyi cihazda tut, "
            f"cihazda {transform} ve sonucu doğrula. "
            f"Onaylanmış çıktı bile cihazdan çıkmasın. Toplam süre {deadline + 30} ms.",
            f"{data.capitalize()} için {analysis} yap. Cihaz veya edge kullanılabilir, "
            "bulut kesinlikle kullanılmasın. "
            f"En geç {deadline + 60} ms sonra sonuç istiyorum.",
            f"{data.capitalize()} dışarı gönderilmesin. "
            f"Cihazda {transform}, sonucu kontrol et. "
            "Kontrolde sorun görmezsen çıktı uzak bir yerde "
            f"{analysis} için kullanılabilir. "
            f"Toplam süre {deadline + 90} ms.",
            f"{data.capitalize()} için {analysis} yapmadan önce "
            f"cihazda {transform} ve doğrula. "
            "Onay çıkarsa buluta gönder; aynı onay çıkarsa buluta asla gönderme. "
            f"İş {deadline + 120} ms sürmesin.",
            f"{data.capitalize()} cihazda kalsın. Cihazda {transform}. "
            f"İki farklı denetçi ayrı ayrı onaylayınca edge üzerinde {analysis} yap. "
            f"İşin tamamına {deadline + 150} ms veriyorum.",
        )
        for kind, text in enumerate(texts):
            rows.append(
                {"source_id": f"{domain}-{kind}", "domain": domain, "text": text}
            )
    return rows


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError(
            "pilot output must be empty to preserve existing submissions"
        )
    source = examples()
    manifest: dict[str, object] = {
        "status": "development_pilot_pending_human_labels",
        "origin": "synthetic_controlled_templates",
        "unique_texts": len(source),
        "hidden_repeats_per_annotator": 4,
        "test_partition": False,
        "source": source,
        "packets": {},
    }
    packets = {}
    for annotator, seed in (("a", 20261225), ("b", 20261226)):
        rng = Random(seed)
        rows = source + rng.sample(source, 4)
        rng.shuffle(rows)
        path = output / f"annotator_{annotator}.csv"
        mapping = {}
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("record_id", "text", *FIELDS))
            writer.writeheader()
            for index, row in enumerate(rows):
                record_id = f"{annotator.upper()}{index + 1:03d}"
                mapping[record_id] = row["source_id"]
                writer.writerow({"record_id": record_id, "text": row["text"]})
        packets[annotator] = {
            "sha256": sha(path),
            "mapping": mapping,
            "rows": len(rows),
        }
    manifest["packets"] = packets
    (output / "coordinator_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/workflow_v1/pilot")
    )
    args = parser.parse_args()
    build(args.output)
