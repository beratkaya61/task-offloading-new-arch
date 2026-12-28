"""Generate and evaluate controlled synthetic workflow language data."""
# ruff: noqa: E501, RUF001

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from itertools import permutations, product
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

# Additional test-only phrases, ordered by the existing six contract classes.
ROBUST_FAMILIES = (
    (
        "Kaydı dışarı aktarmak için acele etme; yerelde {transform} ve doğrula. Onay gelmeden yalnız cihaz, onaydan sonra cihaz, uç sunucu veya bulut analiz yapabilir.",
        "Analiz konumu denetim sonucuna bağlıdır: cihaz üzerinde {transform} ve doğrula; olumluysa üç katman da, olumsuzsa yalnız cihaz kullanılabilir.",
        "Ham kaydın cihazdan ayrılması yasak. {transform} işini burada gerçekleştir, doğrula; başarılı kontrol işlenmiş veriye edge ve bulut izni de verir.",
        "Bulut ve uç sunucu yalnız doğrulanmış çıktıyı işleyebilir. Önce cihazda {transform}, ardından doğrula; cihazda analiz her durumda mümkün.",
        "Başlangıç izni yerel cihazla sınırlı. Cihazda {transform}, doğrulama olumluysa izin kümesini cihaz, edge ve buluta genişlet.",
        "Yerel analiz her zaman serbest; uzak analiz için önce cihazda {transform} ve olumlu doğrulama şart, onaylanırsa hem uç hem bulut serbest.",
    ),
    (
        "Onay alınsa bile dışarıya aktarım yapma. Cihazda {transform}, doğrula ve analiz et.",
        "Analiz konumu değişmeyecek: cihazda {transform}, kontrol ve hesaplama yap; doğrulama uzak sunucu izni vermez.",
        "Uç ve bulut kapalı kalsın. Kayda cihaz üzerinde {transform}, doğrulama ve analiz uygula, onay sonucu bu kuralı değiştirmesin.",
        "Cihazdan ayrılmadan şu sırayı uygula: {transform}, doğrulama, analiz. Olumlu denetim de yalnız yerel hesaplamaya izin verir.",
        "İşlenmiş kayıt da ham kayıt gibi yerelde kalmalı; cihazda {transform}, ardından doğrula ve yalnız burada analiz et.",
        "Doğrulamanın sonucundan bağımsız olarak yalnız cihazı kullan; önce {transform}, sonra kontrol, en son analiz.",
    ),
    (
        "Dönüştürme ya da doğrulama gerekmez; doğrudan cihazda veya uç sunucuda analiz yap, bulut kullanılmasın.",
        "Hesaplama için yerel cihaz ile uç katman arasında seçim yapabilirsin; işlem tek aşamalı, bulut yasak.",
        "Bulut seçeneğini kapat. Ön hazırlık istemiyorum; analiz doğrudan edge ya da cihazda yürütülsün.",
        "Sadece analiz aşaması var. İzin verdiğim hedefler cihaz ve uç sunucu; bulut bu listeye dahil değil.",
        "Yerelde veya uçta çalıştırılabilir bir analiz istiyorum; veri dönüşümü yok, bulut kullanma.",
        "Ön işlem ve denetim aşaması olmadan hesapla; uzak seçenek olarak yalnız edge, yerel seçenek olarak cihaz mümkün.",
    ),
    (
        "Cihazda {transform}, sonra doğrula. Onay alınırsa hangi uzak katmana izin verileceğini daha sonra bildireceğim.",
        "Yerel hazırlık ve kontrol gerekiyor: cihazda {transform} ve doğrula; başarılı çıktı için izinli uzak hedef henüz belli değil.",
        "Cihazda {transform} ve denetim uygula. Denetim geçtikten sonraki uzak analiz yetkisini şimdilik boş bırakıyorum.",
        "İlk iki adım cihazda {transform} ve doğrulama. Başarı durumunda hangi sunucunun kullanılabileceğini belirtmedim.",
        "Kontrol öncesinde dönüşüm cihazda olsun: {transform}; doğruladıktan sonra uzak hedef seçim izni belirsiz.",
        "Önce cihaz üzerinde {transform} ve doğrula; olumlu denetim sonrasındaki uzak analiz adresi için bilgi eksik.",
    ),
    (
        "Cihazda {transform} ve doğrula. Onay gelirse bulut kullanmak mecburi; fakat aynı onay durumunda bulut kullanımı yasak.",
        "Başarılı doğrulama sonrası iki kural da geçerli: buluta gönder ve buluta göndermeyi reddet. Önce cihazda {transform} ve doğrula.",
        "Cihazda {transform}, doğrulama yap. Onay şartı gerçekleştiğinde bulut analizi hem yapılmalı hem engellenmeli.",
        "Doğrulama olumlu olursa bulut zorunlu ve bulut kesinlikle yasak. Bu karardan önce cihazda {transform} ve doğrula.",
        "Yerelde {transform} ve doğrula; onaylı çıktıyı buluta aktarmak zorunlu, aynı çıktı için buluta aktarım kesinlikle yasak.",
        "Cihazda {transform} ve kontrol yap; geçen kontrolde bulut analizini zorunlu kılıyorum, ancak geçen kontrolde bulutu yasaklıyorum.",
    ),
    (
        "Cihazda {transform}; birbirinden bağımsız iki doğrulayıcının ikisi de olumluysa edge'de analiz et.",
        "Uç analizi iki ayrı doğrulayıcıdan onay alınmasına bağlı. Önce cihazda {transform} işlemini uygula.",
        "Tek doğrulama yeterli değil; cihazda {transform}, ardından iki bağımsız kontrol de başarılıysa edge'e taşı.",
        "Cihazda {transform}; uç sunucuda hesaplamayı başlatmak için iki farklı denetleyiciden aynı anda olumlu karar bekle.",
        "Önce cihaz üzerinde {transform}. Edge'e geçiş için ayrı ayrı iki doğrulayıcının olumlu sonucu zorunlu.",
        "İşlenmiş veriyi edge'de analiz etmek için iki ayrı onay şart, cihazda {transform} ile başla.",
    ),
)


def generate_robust_holdout(size: int, reference: Path, output: Path) -> None:
    """Generate balanced, number-normalized unique test-only compositions."""
    normalize = lambda text: re.sub(r"\d+", "<number>", text.casefold())  # noqa: E731
    seen = {
        normalize(json.loads(line)["text"])
        for split in SIZES
        for line in (reference / f"{split}.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    }
    rng = random.Random(20261228)
    rows = []
    for index in range(size):
        kind = index % len(LABELS)
        for _ in range(10000):
            domain, data, transform, analysis = rng.choice(DOMAINS)
            variant = rng.randrange(len(ROBUST_FAMILIES[kind]))
            instruction = ROBUST_FAMILIES[kind][variant].format(transform=transform)
            intro = rng.choice(
                (
                    f"{data.capitalize()} üzerinde {analysis} gerekiyor.",
                    f"İstenen analiz: {analysis}. Girdi: {data}.",
                    f"{analysis.capitalize()} için {data} kullanılıyor.",
                )
            )
            deadline = rng.randrange(100, 10001)
            timing = rng.choice(
                (
                    f"Süre bütçesi: {deadline} ms.",
                    f"En geç {deadline} milisaniye sonra bitir.",
                    f"Toplam süre {deadline} ms ile sınırlı.",
                    f"{deadline} milisaniyelik üst sınır var.",
                )
            )
            text = " ".join(
                rng.choice(
                    (
                        (intro, instruction, timing),
                        (timing, intro, instruction),
                        (intro, timing, instruction),
                    )
                )
            )
            key = normalize(text)
            if key not in seen:
                seen.add(key)
                break
        else:
            raise ValueError("Requested too many distinct compositions")
        assert int(re.search(r"(\d+)\s*(?:ms|milisaniye)", text)[1]) == deadline
        rows.append(
            {
                "id": f"robust-{index:05d}",
                "domain": domain,
                "text": text,
                "template_class": kind,
                "template_family": f"robust-{kind}-{variant}",
                "label": LABELS[kind] | {"deadline_ms": deadline},
                "label_origin": "template_generated",
            }
        )
    output.mkdir(parents=True, exist_ok=False)
    path = output / "holdout.jsonl"
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    print(
        f"Generated {len(rows)} mutually distinct normalized test examples: {hashlib.sha256(path.read_bytes()).hexdigest()}"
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


NETWORK_LABELS = (
    *LABELS,
    LABELS[0] | {"verified_tiers": ["device", "edge"]},
    LABELS[2] | {"base_tiers": ["device"], "verified_tiers": ["device"]},
    LABELS[2]
    | {
        "base_tiers": ["device", "edge", "cloud"],
        "verified_tiers": ["device", "edge", "cloud"],
    },
)

NETWORK_DOMAINS = (
    *DOMAINS,
    ("retail", "kasa kamerasının kaydı", "müşteri yüzlerini gizle", "kuyruk ölçümü"),
    ("logistics", "depo tarayıcısının çıktısı", "adresleri sil", "paket sayımı"),
    (
        "education",
        "derslik kamerasının kaydı",
        "öğrenci yüzlerini gizle",
        "doluluk tahmini",
    ),
    ("water", "su sayacının ölçümü", "abonelik kodunu kaldır", "kaçak tespiti"),
)
UNSEEN_DOMAINS = (
    ("wildlife", "orman kamerasının görüntüsü", "GPS bilgisini ayıkla", "tür tespiti"),
    (
        "maritime",
        "liman kamerasının görüntüsü",
        "tekne adlarını gizle",
        "rıhtım doluluk analizi",
    ),
    (
        "sports",
        "stadyum kamerasının kaydı",
        "seyirci yüzlerini maskele",
        "kalabalık analizi",
    ),
    ("mining", "maden sensörünün kaydı", "personel kodunu sil", "gaz seviyesi tahmini"),
)

# Each column supplies a complete wording family. Keep the columns disjoint
# across training, model selection and the independent synthetic test.
PREPARATION = (
    "Ham girdi burada kalacak. Bu cihazda {transform}, sonra yapılan işlemi doğrula.",
    "Önce kendi cihazımda {transform}. Kontrolü de burada tamamla.",
    "Yerelde {transform} ve sonucu denetle. Ham kaydı paylaşma.",
    "Dışarıya ham veri çıkarmadan cihazda {transform}, peşinden doğrulama yap.",
    "Kaynak cihazda {transform}. Yine aynı cihazda dönüşümün başarısını kontrol et.",
    "İşin başında cihaz üzerinde {transform} ve çıkan sonucu doğrula.",
    "Kayıt ilk iki adımda yerel kalacak. Önce {transform}, arkasından sonucu denetle.",
    "Cihazın üzerinde {transform} ve bu değişikliğin doğru yapıldığını sınamayı unutma.",
    "Ham içerik burada kalacak. Bu cihazda önce {transform} ve elde ettiğin çıktıyı kontrol et.",
    "İlk olarak {transform}, hemen sonrasında doğrulama yap. İkisi de kaynak cihazda yürüsün.",
    "Yerel hazırlığın sırası şöyle olsun. Cihazda {transform}, ortaya çıkan sonucu aynı yerde denetle.",
)
DIRECT = (
    "Doğrudan analiz istiyorum.",
    "Hazırlığı atla, tek adımda hesapla.",
    "Dönüşüm ve denetim istemiyorum.",
    "Yalnız hesaplama adımını çalıştır.",
    "Veriyi olduğu haliyle analiz et.",
    "Ön işlem yapmadan sonuca git.",
    "Tek aşamada hesaplama yeterli.",
    "Girdi üzerinde doğrudan işlem yap.",
    "Hazırlık adımlarına ihtiyaç yok, analizle başla.",
    "Bu istekte hesaplama dışında bir aşama bulunmuyor.",
    "Veriyi dönüştürmeden ve kontrol etmeden işle.",
)
RULES = (
    (
        "Onay çıkarsa uç sunucu ve bulut da serbest, aksi halde sadece cihaz.",
        "Cihaz her durumda izinli. Edge ile cloud ancak kontrolden geçen çıktıyı alabilir.",
        "Kontrol geçerse cihazın yanı sıra bulut ve edge kullanılabilir. Geçmezse cihazda kal.",
        "Yerel çalışmak serbest. Hem uçta hem bulutta analiz için olumlu sonuç şart ve yeterli.",
        "Onay öncesi sadece burada, onay sonrası burada veya iki uzak katmandan birinde çalıştır. İkisi de izinli.",
        "Cihazda işlem hep mümkün. Denetimi geçen veriye uç sunucu ve bulut kapılarını da aç.",
        "Çıktı onaylanırsa bulut, uç ve yerel seçeneklerinden birini seç. Aksi durumda yerelde kal.",
        "Uç sunucuyla bulutun yetkisi olumlu kontrole bağlı. Cihazın yetkisi sürekli.",
        "Kontrolün geçmesi yerel seçeneğe iki hedef ekler, bunlar bulut ve uç sunucudur. Geçmezse yalnız yerel.",
        "Yerelde analiz koşulsuz mümkün. Sonuç temiz çıkarsa edge ile bulut da devreye girebilir.",
        "Onay yokken cihazla sınırlısın. Onayla birlikte aynı iş için bulutu da uç katmanı da seçebilirsin.",
    ),
    (
        "Onay çıksa bile yalnızca cihazda hesapla.",
        "Olumlu sonuç uzak erişimi açmıyor. Her durumda sadece cihaz izinli.",
        "Kontrol geçse de geçmese de analiz cihazdan ayrılmayacak.",
        "Yerel çalışmak zorunlu. Başarılı denetim bile bu yasağı kaldırmaz.",
        "Onay öncesi ve sonrası tek hedef cihazın kendisi.",
        "Cihazda işlem yap. Denetimi geçen veriye de uzak katmanları kapalı tut.",
        "Çıktı onaylansa dahi bulut ve uç yasak, yerelde kal.",
        "Uç sunucuyla bulutun yetkisi yok. Cihaz tek seçenek, kontrol sonucu bunu değiştirmez.",
        "Kontrolün geçmesi yeni hedef eklemez. Hesaplama her koşulda kaynak cihazda.",
        "Sonuç temiz çıksa dahi burada hesapla. Dışarı aktarma izni vermiyorum.",
        "Onay geldiğinde bile cihazla sınırlısın. Hiçbir uzak katmanı kullanma.",
    ),
    (
        "Uç sunucu ya da cihaz olabilir, bulut olamaz.",
        "Bulutu devre dışı tut. Yerel ve edge arasında seç.",
        "İki izinli yer var, cihaz ile uç katman. Başka hedef yok.",
        "Cloud yasak. Edge ve kaynak cihaz serbest.",
        "Yalnız burada ya da uçta çalıştırabilirsin.",
        "Cihaz ve uç sunucu arasından uygun olanı seç, buluta taşıma.",
        "Buluta izin vermiyorum. Uç sunucuyu da cihazı da seçebilirsin.",
        "Yerel işlem veya edge işlemi uygun, üçüncü bir seçenek istemiyorum.",
        "Analizi ister bu cihaz ister uçtaki sunucu üstlensin. Bulutu hariç tut.",
        "Uzakta yalnız uç sunucuya yetki verdim, cihaz da kullanılabilir.",
        "Cihazla uç katmana izin var. Bulutun bu işte yetkisi bulunmuyor.",
    ),
    (
        "Onay çıkarsa hangi uzak hedefin serbest olduğunu sonra söyleyeceğim.",
        "Olumlu sonuç için uzak erişim kuralını henüz kararlaştırmadım.",
        "Kontrol geçerse dışarı aktarıma izin verip vermeyeceğim açık değil.",
        "Başarılı denetimden sonra hangi katmanlara yetki verileceği eksik.",
        "Onay sonrası izin listesini daha sonra paylaşacağım.",
        "Denetimi geçen verinin nerelerde işlenebileceğini henüz seçmedim.",
        "Çıktı onaylandığında uzak işlem izni konusunda benden bilgi bekle.",
        "Hangi sunucuya izin verildiği olumlu kontrol için bile belirsiz.",
        "Kontrolün geçmesi durumunda hedefleri belirleyecek kuralı henüz yazmadım.",
        "Sonuç temiz çıkarsa uzak katmanlara erişim konusunu ayrıca netleştireceğiz.",
        "Onay geldiğinde hangi işlem yerlerinin serbest olacağına karar verilmedi.",
    ),
    (
        "Onay çıkarsa buluta aktarım hem şart hem yasak.",
        "Olumlu sonuç buluta gitmeli. Aynı olumlu sonucu buluta yollama.",
        "Kontrol geçerse bulut tek zorunlu hedef ve aynı anda yasaklı hedef.",
        "Başarılı denetim bulut kullanımını gerektiriyor ve aynı durumda buna izin vermiyor.",
        "Onay sonrasında buluta mecburen gönder, onay sonrasında buluta asla gönderme.",
        "Denetimi geçen veriye bulut zorunluluğu ve bulut yasağı birlikte uygulanır.",
        "Çıktı onaylandığında bulut kullanmak şart. Onaylanmış çıktı bulutta işlenemez.",
        "Olumlu kontrolde bulut için iki talimat var, mutlaka kullan ve kesinlikle kullanma.",
        "Kontrolün geçmesi halinde bulut hem tek seçenek hem de yasaklı.",
        "Sonuç temiz çıkarsa bulutta çalışması gerekiyor ama temiz sonuç buluta gidemez.",
        "Onay geldiğinde buluttan başka hedef seçme. Onay geldiğinde bulutu da seçme.",
    ),
    (
        "Uçta hesaplama için iki bağımsız doğrulayıcının onayını birlikte iste.",
        "Edge için tek kontrol yetmez, farklı iki denetçi de onay vermeli.",
        "İki ayrı kurumun doğrulaması olumlu çıkarsa uçta hesapla.",
        "Uç sunucuya ancak iki bağımsız kontrolden birden geçilirse aktar.",
        "Edge üzerinde çalışmak için birbirinden ayrı iki doğrulama sonucu da olumlu olmalı.",
        "İki doğrulayıcıdan da ayrı ayrı izin çıkınca uçta analiz et.",
        "Uç katmana geçiş, iki bağımsız makamın ortak olumlu kararını gerektiriyor.",
        "İki farklı doğrulayıcı da kabul etmeden edge üzerinde başlama.",
        "Bir doğrulayıcının onayı tek başına yetmez. İkinci bağımsız doğrulayıcı da onaylarsa uçta hesapla.",
        "Uç sunucuya geçebilmek için iki ayrı kontrol servisinden birer olumlu yanıt gerekiyor.",
        "Uçta işlem için iki ayrı doğrulayıcının kararını bekle, ikisi de kabul etmeli.",
    ),
    (
        "Onay çıkarsa uç sunucu da serbest, aksi halde sadece cihaz. Bulut her zaman yasak.",
        "Cihaz her durumda izinli. Edge yalnız kontrolden geçen çıktıyı alabilir, bulut kapalı.",
        "Kontrol geçerse cihazın yanı sıra sadece edge kullanılabilir. Geçmezse cihazda kal.",
        "Yerel çalışmak serbest. Uçta analiz için olumlu sonuç şart ve yeterli. Bulutu kullanma.",
        "Onay öncesi sadece burada, onay sonrası burada veya uçta çalıştır. Buluta izin yok.",
        "Cihazda işlem hep mümkün. Denetimi geçen veriye yalnız uç sunucuyu ekle.",
        "Çıktı onaylanırsa uç ve yerel seçeneklerinden birini seç. Aksi durumda yerelde kal. Bulut yasak.",
        "Uç sunucunun yetkisi olumlu kontrole bağlı. Cihazın yetkisi sürekli. Bulut yasak.",
        "Kontrolün geçmesi yerel seçeneğe tek hedef ekler, o da uç sunucudur. Geçmezse yalnız yerel.",
        "Yerelde analiz koşulsuz mümkün. Sonuç temiz çıkarsa sadece edge de devreye girebilir. Bulutu kapat.",
        "Onay yokken cihazla sınırlısın. Onayla birlikte aynı iş için uç katmanı da seçebilirsin. Buluta izin verme.",
    ),
    (
        "Tek izinli hedef bu cihaz.",
        "Bulut ve edge kapalı, yerelde kal.",
        "İş cihazın dışına çıkmasın.",
        "Hesaplamayı sadece kaynak cihaz yapabilir.",
        "Yalnız burada çalıştırabilirsin.",
        "Sunucuların tamamını dışarıda bırak, cihazda işle.",
        "Analizi yerel cihazla sınırla.",
        "Uzak işlem yasak, işi cihaz yürütsün.",
        "Analizi bu cihaz tek başına üstlensin.",
        "İşlem yeri olarak sadece yereli seçtim.",
        "Cihaz dışındaki hiçbir hesaplama noktasına izin vermiyorum.",
    ),
    (
        "Uç sunucu, bulut ya da cihaz olabilir.",
        "Bulut dahil yerel ve edge seçenekleri serbest.",
        "Üç izinli yer var, cihaz, uç katman ve bulut.",
        "Cloud, edge ve kaynak cihaz serbest.",
        "Burada, uçta ya da bulutta çalıştırabilirsin.",
        "Cihaz, uç sunucu ve bulut arasından uygun olanı seç.",
        "Buluta da izin veriyorum. Uç sunucuyu da cihazı da seçebilirsin.",
        "Yerel işlem, edge işlemi veya bulut işlemi uygun.",
        "Analizi ister bu cihaz ister uçtaki sunucu ister bulut üstlensin.",
        "Uzakta uç sunucuya ve buluta yetki verdim, cihaz da kullanılabilir.",
        "Cihazla uç katmana ve buluta izin var. Üçü de yetkili.",
    ),
)


def generate_network_data(reference: Path, robust: Path, output: Path) -> None:
    """Keep the original training rows and add matched, split-specific requests."""

    def key(text: str) -> str:
        return re.sub(r"\d+", "#", " ".join(text.casefold().split()))

    def read(path: Path) -> list[dict]:
        return [
            json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
        ]

    old = read(reference / "train.jsonl")
    seen = {key(row["text"]) for row in old}
    for path in (
        reference / "development.jsonl",
        reference / "holdout.jsonl",
        robust / "holdout.jsonl",
    ):
        other = {key(row["text"]) for row in read(path)}
        if seen & other:
            raise ValueError(f"existing splits overlap at {path}")
        seen.update(other)
    if any(len(rules) != len(PREPARATION) for rules in (*RULES, DIRECT)):
        raise ValueError("missing wording family")
    rng = random.Random(20261229)
    datasets = {}
    for split, columns, repeats in (
        ("train", range(6), 42),
        ("development", range(6, 8), 15),
        ("holdout", range(8, 11), 15),
    ):
        domains = NETWORK_DOMAINS + (UNSEEN_DOMAINS if split == "holdout" else ())
        rows = []
        for column, (domain, data, transform, analysis) in product(columns, domains):
            contexts = list(product(range(3), range(4), range(3), range(6)))
            for intro, time_format, detail, order in rng.sample(contexts, repeats):
                deadline = rng.randint(100, 10000)
                title = (
                    f"{data.capitalize()} için {analysis} yap.",
                    f"İstenen işlem {analysis}. Kullanılacak girdi {data}.",
                    f"{analysis.capitalize()} gerekiyor. Elimdeki veri {data}.",
                )[intro]
                timing = (
                    f"Sınır {deadline} ms.",
                    f"En fazla {deadline} milisaniye sürebilir.",
                    f"{deadline} ms içinde sonuç bekliyorum.",
                    f"Süreyi {deadline} milisaniye ile sınırla.",
                )[time_format]
                context = (
                    "",
                    " Bu talep 17 numaralı cihazdan geldi.",
                    " Girdi boyutu 850 KB.",
                )[detail]
                group = f"network-{split}-{len(rows) // len(NETWORK_LABELS):05d}"
                for kind, label in enumerate(NETWORK_LABELS):
                    prefix = (
                        DIRECT[column]
                        if kind in (2, 7, 8)
                        else PREPARATION[column].format(transform=transform)
                    )
                    parts = (
                        title + context,
                        prefix + " " + RULES[kind][column],
                        timing,
                    )
                    text = " ".join(
                        parts[i] for i in tuple(permutations(range(3)))[order]
                    )
                    if key(text) in seen:
                        raise ValueError(f"duplicate normalized request in {group}")
                    seen.add(key(text))
                    rows.append(
                        {
                            "id": f"{group}-{kind}",
                            "domain": domain,
                            "text": text,
                            "template_class": kind,
                            "template_family": f"network-{kind}-{column}",
                            "label": label | {"deadline_ms": deadline},
                            "label_origin": "template_generated",
                        }
                    )
        if split == "train":
            rows.extend(old)
        rng.shuffle(rows)
        datasets[split] = rows
    output.mkdir(parents=True, exist_ok=False)
    summary = {}
    for split, rows in datasets.items():
        path = output / f"{split}.jsonl"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        summary[split] = {
            "rows": len(rows),
            "families": len({row["template_family"] for row in rows}),
            "domains": len({row["domain"] for row in rows}),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(summary)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evaluate-holdout", action="store_true")
    parser.add_argument("--robust-reference", type=Path)
    parser.add_argument("--robust-size", type=int, default=3000)
    parser.add_argument("--network-reference", type=Path)
    parser.add_argument("--robust-test", type=Path)
    args = parser.parse_args()
    if args.network_reference:
        if not args.robust_test or args.robust_reference:
            parser.error(
                "network generation requires --robust-test and a separate --network-reference"
            )
        generate_network_data(args.network_reference, args.robust_test, args.output)
        return
    if args.robust_reference:
        generate_robust_holdout(args.robust_size, args.robust_reference, args.output)
        return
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
