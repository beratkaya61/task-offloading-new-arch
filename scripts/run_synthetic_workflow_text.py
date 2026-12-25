"""Generate and evaluate controlled synthetic workflow language data."""
# ruff: noqa: E501, RUF001

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

import joblib
import numpy as np
from prepare_workflow_pilot import DOMAINS
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.pipeline import FeatureUnion, make_pipeline

SIZES = {"train": 10000, "development": 2000, "holdout": 1000}
FAMILIES = {
    "train": (
        "Ham veri cihazda kalsın. Cihazda {transform} ve doğrula. Doğrulama başarılıysa çıktı cihaz, edge veya bulutta analiz edilebilir; başarısızsa cihazda kalır.",
        "Ham veri cihazda kalsın. Cihazda {transform} ve doğrula. Çıktı her durumda yalnızca cihazda işlensin.",
        "Veriyi ön işlem olmadan analiz et. Yalnızca cihaz veya edge kullanılabilir, bulut yasaktır.",
        "Cihazda {transform} ve doğrula. Başarılı sonuç için uzak hedef belirtilmedi.",
        "Cihazda {transform} ve doğrula. Başarılıysa çıktıyı buluta gönder; aynı koşulda buluta asla gönderme.",
        "Cihazda {transform}. İki bağımsız doğrulayıcı onayladıktan sonra çıktı edge üzerinde işlensin.",
    ),
    "development": (
        "Ham veri cihazdan çıkmasın. Cihazda {transform}; doğrulama geçerse işlenmiş veri cihazda, edge'de veya bulutta analiz edilebilir, aksi halde cihazda kalsın.",
        "Cihazdan ham veri çıkmasın. Cihazda {transform} ve sonucu doğrula; doğrulanmış çıktı da sadece cihazda analiz edilsin.",
        "Doğrudan analiz yap. Bu iş için cihaz ve edge izinli, bulut kullanımı yasak.",
        "Cihazda {transform}, doğrulama uygula; başarıdan sonraki uzak yürütme yeri açık değil.",
        "Cihazda {transform}, doğrula. Doğrulama geçince buluta gönder ve aynı durumda buluta gönderme.",
        "Cihazda {transform}; iki ayrı denetleyici onayı varsa analiz için edge kullan.",
    ),
    "holdout": (
        "Cihazda kalan ham veriye {transform} işlemi uygula ve doğrula. Sonuç başarılıysa cihaz, edge ve bulut analiz için serbest; başarısızsa sadece cihaz.",
        "Ham veri cihazda tutulacak, cihazda {transform} ve doğrulanacak. Sonuç başarılı olsa da sadece cihazda analiz yapılacak.",
        "İşlem tek aşamalı olsun. Analiz cihazda veya edge'de yapılabilir; buluta izin yok.",
        "Cihazda {transform}; sonuç doğrulansın. Uzak analiz hedefi belirtilmemiş.",
        "Cihazda {transform} ve doğrula; onaylı verinin buluta iletilmesi hem zorunlu hem yasak.",
        "Cihazda {transform}; analizi edge'e taşımak için iki farklı doğrulayıcının onayını bekle.",
    ),
}
EXTRA = {
    "train": (
        (
            "Ham girdi cihazda tutulacak. Önce cihazda {transform}, ardından doğrula. Denetim geçerse çıktıyı cihaz, edge veya bulutta analiz et; geçmezse cihazda işle.",
            "Ham kayıt cihazdan çıkmayacak. Cihazda {transform} ve denetim yap. Onay varsa sonuç cihazda, edge'de veya bulutta işlenebilir, yoksa sadece cihazda.",
        ),
        (
            "Ham girdiyi cihazda tut. Cihazda {transform} ve doğrula; sonuç ne olursa olsun yalnız cihazda analiz et.",
            "Kayıt cihaz dışına çıkmasın. Cihazda {transform} ve doğrulama yap; doğrulanmış olsa bile analiz sadece cihazda yapılsın.",
        ),
        (
            "Ön işlem gerekmiyor; analizi cihaz ya da edge üzerinde çalıştır, buluta gönderme.",
            "Tek aşamalı analiz istiyorum. Cihaz ve edge kullanılabilir; bulut kesinlikle kullanılmamalı.",
        ),
        (
            "Cihazda {transform} ve doğrulama yap; onay sonrası uzaktaki hedef hakkında bilgi verilmedi.",
            "Önce cihazda {transform}, ardından doğrula. Başarılı veriyi hangi uzak ortamın işleyeceği belirsiz.",
        ),
        (
            "Cihazda {transform} ve doğrula. Onaylanan çıktıyı buluta yolla; onaylanan çıktıyı buluta yollamak yasaktır.",
            "Cihazda {transform}, doğrulama uygula. Onaylı sonuç hem bulutta çalışmalı hem de hiçbir şekilde buluta çıkmamalı.",
        ),
        (
            "Cihazda {transform}; iki ayrı doğrulayıcı başarılı olduğunda sonucu edge'de analiz et.",
            "Önce cihazda {transform}. İki bağımsız denetimden de onay alınırsa edge üzerinde analiz yapılacak.",
        ),
    ),
    "development": (
        (
            "Verinin ham hali cihazda tutulur. Cihazda {transform} ve denetle; denetim başarılı olursa cihaz, edge ya da bulut kullanılabilir, değilse cihazda kalır.",
        ),
        (
            "Ham içerik cihazdan ayrılmasın. Cihazda {transform} ve denetle. Başarılı denetim sonrasında da tek izinli hedef cihazdır.",
        ),
        (
            "Dönüşüm olmadan tek aşamada analiz et; cihaz ve edge izinli, cloud kullanılamaz.",
        ),
        (
            "Cihaz üzerinde {transform} ve doğrulama yap. Onay sonrası uzak hesaplama için hedef açıkça tanımlanmamış.",
        ),
        (
            "Önce cihazda {transform}, sonra doğrula. Başarılı çıktının buluta gitmesi şarttır ve aynı zamanda buluta gitmesi yasaktır.",
        ),
        (
            "Cihaz üzerinde {transform}. Ardından iki bağımsız kontrol başarılıysa edge analizi başlat.",
        ),
    ),
    "holdout": (
        (
            "Ham içerik yalnız cihazda kalacak. Cihazda {transform}, sonucu kontrol et. Başarılı kontrolde cihaz, edge ve bulut analiz için kullanılabilir; değilse cihazda işle.",
        ),
        (
            "Ham kayıt cihazı terk etmesin. Cihazda {transform} ve doğrula; sonuç onay alsa bile analiz sadece cihaz üzerinde yapılsın.",
        ),
        (
            "Tek hesaplama aşamasında analiz et; cihaz ile edge serbest, bulut yasaklıdır.",
        ),
        (
            "Cihaz üzerinde {transform} ve doğrula. Başarıdan sonra kullanılacak uzak platformu belirtmedim.",
        ),
        (
            "Cihazda {transform}; doğrulama başarılı olursa buluta gönderilmesi hem isteniyor hem yasaklanıyor.",
        ),
        (
            "Cihazda {transform}, iki farklı denetçinin onayının ardından edge üzerinde analize geç.",
        ),
    ),
}
MORE_TRAIN = (
    (
        "Girdi cihaz dışına çıkmayacak. Cihazda {transform}, sonucu doğrula; doğrulama geçerse cihaz, edge veya bulut üzerinde analiz edilebilir, geçmezse sadece cihazda analiz et.",
        "Ham veriyi yerelde tut; cihazda {transform} ve doğrulama yap. Onaylı çıktı için cihaz, edge ve bulut izinli; onay yoksa cihaz dışında işleme.",
    ),
    (
        "Ham veri ve dönüştürülmüş veri cihazda kalmalı. Cihazda {transform}, doğrulama yap ve sonucu cihaz üzerinde analiz et.",
        "Cihazdaki kayda {transform}, sonra doğrula. Onay alınsa da çıktı cihaz dışına taşınmadan analiz edilir.",
    ),
    (
        "Analizi tek adımda yürüt; cihaz ile edge izinli, bulut hedefi yasaktır.",
        "Veriyi doğrudan hesapla. Yerel cihaz veya edge kullan; cloud için izin verilmedi.",
    ),
    (
        "Cihazda {transform}, sonrasında doğrulamayı yürüt. Başarı halinde hangi uzak sunucunun izinli olduğu bilinmiyor.",
        "Dönüşüm için cihazda {transform} ve doğrula; doğrulanmış veriyi hangi uzaktaki hedefin işleyebileceği açıklanmadı.",
    ),
    (
        "Cihazda {transform} ve doğrula; geçerli onayla buluta mutlaka gönder ama geçerli onayla buluta kesinlikle gönderme.",
        "Cihazda {transform} ve doğrulama yap. Başarı halinde bulut kullanımı zorunlu, aynı başarı halinde ise bulut kullanımı yasak.",
    ),
    (
        "Cihazda {transform}, ardından iki bağımsız denetleyici olumlu sonuç verirse edge üzerinden analiz uygula.",
        "Cihazda {transform}; iki ayrı denetçinin ikisi de onaylarsa işlenmiş sonucu edge üzerinde hesapla.",
    ),
)
DEADLINES = {
    "train": (
        "İşin tamamı en geç {value} ms içinde bitsin.",
        "Süre sınırı {value} milisaniyedir.",
        "Görevi {value} ms içinde tamamla.",
        "Son tarih {value} ms.",
    ),
    "development": (
        "Bu iş için {value} ms süre veriyorum.",
        "Toplam işlem süresi {value} milisaniyeyi geçmesin.",
    ),
    "holdout": (
        "Tüm aşamalar {value} ms içerisinde sonlanmalı.",
        "İşlemin zaman bütçesi {value} milisaniyedir.",
    ),
}
LABELS = (
    {
        "status": "supported",
        "stage_plan": ["transform", "verify", "compute"],
        "base_tiers": ["device"],
        "verified_tiers": ["device", "edge", "cloud"],
        "verification_required": True,
    },
    {
        "status": "supported",
        "stage_plan": ["transform", "verify", "compute"],
        "base_tiers": ["device"],
        "verified_tiers": ["device"],
        "verification_required": False,
    },
    {
        "status": "supported",
        "stage_plan": ["compute"],
        "base_tiers": ["device", "edge"],
        "verified_tiers": ["device", "edge"],
        "verification_required": False,
    },
    {"status": "unknown"},
    {"status": "conflict"},
    {"status": "unsupported"},
)


def generate(split: str, size: int, seed: int) -> list[dict[str, object]]:
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    seen: set[str] = set()
    while len(rows) < size:
        kind = len(rows) % len(LABELS)
        domain, data, transform, analysis = rng.choice(DOMAINS)
        deadline = rng.randrange(100, 10001)
        variants = (
            FAMILIES[split][kind],
            *EXTRA[split][kind],
            *(MORE_TRAIN[kind] if split == "train" else ()),
        )
        variant_index = rng.randrange(len(variants))
        text = (
            f"{data.capitalize()} için {analysis} talebi. "
            + variants[variant_index].format(transform=transform)
            + " "
            + rng.choice(DEADLINES[split]).format(value=deadline)
        )
        if text in seen:
            continue
        seen.add(text)
        rows.append(
            {
                "id": f"{split}-{len(rows):05d}",
                "domain": domain,
                "text": text,
                "template_class": kind,
                "template_family": f"{split}-{kind}-{variant_index}",
                "label": LABELS[kind] | {"deadline_ms": deadline},
                "label_origin": "template_generated",
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evaluate-holdout", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    datasets = {
        name: generate(name, size, 20261226 + index)
        for index, (name, size) in enumerate(SIZES.items())
    }
    text_sets = [{str(row["text"]) for row in data} for data in datasets.values()]
    assert not any(
        text_sets[i] & text_sets[j] for i in range(3) for j in range(i + 1, 3)
    )
    normalized_sets = [
        {re.sub(r"\d+", "<number>", str(row["text"])) for row in data}
        for data in datasets.values()
    ]
    assert not any(
        normalized_sets[i] & normalized_sets[j]
        for i in range(3)
        for j in range(i + 1, 3)
    )
    files = {}
    for split, rows in datasets.items():
        path = args.output / f"{split}.jsonl"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        files[split] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, random_state=20261226),
    )
    train = datasets["train"]
    model.fit(
        [str(r["text"]) for r in train], [int(r["template_class"]) for r in train]
    )
    joblib.dump(model, args.output / "tfidf_logistic.joblib")
    candidate = make_pipeline(
        FeatureUnion(
            [
                (
                    "word",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        min_df=2,
                        sublinear_tf=True,
                        token_pattern=r"(?u)\b[^\W\d_]+\b",
                    ),
                ),
                (
                    "char",
                    TfidfVectorizer(
                        analyzer="char",
                        ngram_range=(3, 5),
                        min_df=3,
                        sublinear_tf=True,
                        max_features=100000,
                    ),
                ),
            ]
        ),
        LogisticRegression(max_iter=1000, random_state=20261226),
    )
    candidate.fit(
        [str(r["text"]) for r in train], [int(r["template_class"]) for r in train]
    )
    joblib.dump(candidate, args.output / "tfidf_word_char_logistic.joblib")
    development = datasets["development"]
    dev_x = [str(r["text"]) for r in development]
    dev_y = np.asarray([int(r["template_class"]) for r in development])
    candidate_accuracy = float(np.mean(candidate.predict(dev_x) == dev_y))
    original_accuracy = float(np.mean(model.predict(dev_x) == dev_y))
    selected_name = "word_char" if candidate_accuracy > original_accuracy else "word"
    if selected_name == "word_char":
        model = candidate
    summaries = {}
    for split in (
        ("development", "holdout") if args.evaluate_holdout else ("development",)
    ):
        data = datasets[split]
        truth = np.array([int(r["template_class"]) for r in data])
        pred = model.predict([str(r["text"]) for r in data])
        deadlines = [
            int(re.search(r"\b(\d+)\s*(?:ms|milisaniye)", str(r["text"])).group(1))
            for r in data
        ]
        summaries[split] = {
            "exact_template_class_accuracy": float(np.mean(pred == truth)),
            "deadline_accuracy": float(
                np.mean(
                    [
                        v == r["label"]["deadline_ms"]
                        for v, r in zip(deadlines, data, strict=True)
                    ]
                )
            ),
            "confusion_matrix": confusion_matrix(
                truth, pred, labels=list(range(6))
            ).tolist(),
            "classification": classification_report(
                truth, pred, labels=list(range(6)), output_dict=True, zero_division=0
            ),
        }
    summary = {
        "status": "synthetic_template_labels_no_human_reference",
        "families_per_split": {
            split: sum(1 + len(variants) for variants in EXTRA[split])
            + (sum(len(variants) for variants in MORE_TRAIN) if split == "train" else 0)
            for split in SIZES
        },
        "domains_shared_between_splits": True,
        "split": "distinct templates and number-normalized text; shared domain vocabulary",
        "files": files,
        "results": summaries,
        "development_selection": {
            "word_accuracy": original_accuracy,
            "word_char_accuracy": candidate_accuracy,
            "selected": selected_name,
        },
        "limitations": "Template labels, synthetic numeric variation and known deadline syntax; no natural-language or human-reference accuracy claim.",
    }
    (args.output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
