# Task Offloading — New Architecture

Bu depo, MEC/IoT ortamında LLM ile çıkarılan semantik görev gereksinimlerinin DRL tabanlı task offloading üzerindeki katkısını sıfırdan ve bilimsel olarak doğrulanabilir biçimde incelemek için kurulmaktadır.

> **Güncel durum — 30.12.2026:** Qwen3-8B QLoRA, Contract Validator, Conditional Permission, Dynamic CPU Allocation ve 50 Device / 5 Edge / 1 Cloud simülatörü uygulanmış durumda. 4.200 görevli deadline eşleştirilmiş Qwen + Validator development benchmark'ta PPO + CL + HS + PLR %75,70, Energy Greedy + Wait %70,38, DQN + CL + HS %74,57, DQN + CL + PER %74,63 görev başarısı verdi. PPO genel başarıda ön aday. Bağımsız nihai değerlendirme ve canlı inference maliyeti açık.
> Güncel anlatım, mimari ve sunum için aşağıdaki dosyaları kullanın. 4 Aralık raporu ve önceki makale taslağı önceki prototipin deneysel kanıtlarıdır.

Başlangıç belgeleri:

- [Ev bilgisayarında kaldığımız yerden devam](docs/HOME_PC_RESUME.md)
- [Güncel danışman anlatımı ve deney tabloları](docs/advisor_2026_12_25/BENIM_AGZIMDAN_TEZ_ANLATIMI.md)
- [Güncel PowerPoint sunumu](docs/advisor_2026_12_25/Tez_Danisman_Sunumu_2026-12-25.pptx)
- [Güncel framework mimarisi (PDF)](docs/advisor_assets/mec_semantik_mimari.pdf)
- [Aktif tez ve yayın görev listesi](docs/QUADRO_NIHAI_GOREV_LISTESI.md)
- [Faz 0 eski depo denetimi ve literatür taraması](phase_reports/PHASE_0_LEGACY_AUDIT_AND_LITERATURE_REVIEW.md)
- [Faz 1 araştırma sözleşmesi](docs/RESEARCH_CONTRACT.md)
- [İki insanlı semantik annotasyon protokolü](docs/ANNOTATION_PROTOCOL.md)
- [Faz 1 kanıt raporu](phase_reports/PHASE_1_RESEARCH_CONTRACT.md)
- [Faz 2 simülasyon çekirdeği sözleşmesi](docs/SIMULATION_CORE.md)
- [Faz 2 kanıt raporu](phase_reports/PHASE_2_DETERMINISTIC_SIMULATION_CORE.md)
- [Veri yönetişimi ve split sözleşmesi](docs/DATA_GOVERNANCE.md)
- [Veri erişim talebi takibi](docs/DATA_ACCESS_REQUESTS.md)
- [Faz 3 kanıt raporu](phase_reports/PHASE_3_DATA_PROVENANCE_AND_SPLITS.md)
- [Faz 3A BUPT edinim raporu](phase_reports/PHASE_3A_BUPT_ACQUISITION.md)
- [Hesaplama donanımı envanteri](docs/COMPUTE_INVENTORY.md)
- [Faz bazlı görev listesi](task.md)
- [Bilimsel ve mimari sözleşme](TODO_ANTIGRAVITY_TASK_OFFLOADING_UPGRADE.md)
- [Publication reproducibility rehberi](REPRODUCIBILITY.md)
- [Faz 7 generalization/source sonuçları](phase_reports/PHASE_7_GENERALIZATION_RESULTS.md)
- [4 Aralık tarihsel danışman durum belgesi](TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.md)

Tarihsel dar kapsamın durumu: Faz 0–7'nin çekirdek işleri tamamlandı. Leakage-free
semantic v3.2, development-only calibration, NEP-v2 exact/noisy/independent
offloading, 5-seed PPO, complete system metrics, Holm-corrected H1–H6,
EUA-entity/domain holdout ve dört source-layer counterfactual üretildi. Çalışma
gerçek testbed değil, provenance-preserving multi-source trace-driven-hybrid
simulation olarak sınırlandırılır. Faz 10'da publication/reproducibility paketi
ve final quality gate tamamlandı: 264 test, repository-wide Ruff ve strict mypy
kapıları geçti; frozen evidence read-only olarak doğrulanır. Quadro Qwen3-4B/8B
ve 10-seed extension ana yolu bloke etmeyen opsiyonel işlerdir.

Varsayılan publication verify training başlatmaz:

```powershell
./.venv/Scripts/python.exe scripts/reproduce_publication.py
```

Komut; frozen evidence SHA-256, metadata, finite values, 5 run/condition ve run
başına 3.840 decision sözleşmesini doğrular. Uzun training yalnız explicit
`--execute` ile başlar. Raw artifacts repo dışında
`D:\task_offloading_datasets` altında tutulur; Git'e source/checksum/profile ve
küçük türetilmiş kanıtlar girer.

## Faz 4 pilot etiketleme akışı

Pilot formlar ancak `tasks.v1.jsonl` içindeki 20 metnin tamamı gerçek bir insan
tarafından gözden geçirilip `human_text_review=approved` olduktan sonra üretilir.
Her annotator yalnız kendi kör ve çevrimdışı HTML formunu kullanır:

```powershell
.\.venv\Scripts\python.exe scripts\prepare_pilot_annotation.py --annotator annotator_a
.\.venv\Scripts\python.exe scripts\prepare_pilot_annotation.py --annotator annotator_b
.\.venv\Scripts\python.exe scripts\prepare_pilot_annotation.py --annotator annotator_c
```

`annotator_a` ve `annotator_b` birincil anlaşma çiftidir. İsteğe bağlı
`annotator_c`, yalnız kör pilot tanısı içindir; A/B kappa hesabına veya gold'a
otomatik çoğunluk oyu olarak katılmaz.

Formlar Git tarafından yok sayılan `artifacts/semantic_annotation/` dizinine
yazılır. Tamamlanan JSONL dosyası gold veya kilitli ham etiket sayılmadan önce
doğrulanır:

```powershell
.\.venv\Scripts\python.exe scripts\validate_pilot_submission.py --annotator annotator_a --submission <annotator_a.jsonl>
```

Doğrulama; 20 görevin eksiksizliğini, kör paket kimliğini, JSON şemasını,
abstention tutarlılığını ve evidence alıntılarının görünen metinde birebir
bulunmasını denetler. Form ağ isteği yapmaz ve LLM çıktısı göstermez.

Üç geçerli pilot gönderimi önce değiştirilmeden checksum ile dondurulur, sonra
birincil A/B anlaşması ile C'nin ayrı tanısal karşılaştırması hesaplanır:

```powershell
.\.venv\Scripts\python.exe scripts\lock_pilot_submissions.py `
  --annotator-a <annotator_a.jsonl> --annotator-b <annotator_b.jsonl> `
  --annotator-c <annotator_c.jsonl>

.\.venv\Scripts\python.exe scripts\analyze_pilot_agreement.py `
  --annotator-a data\semantic_benchmark\pilot\annotations\round_1\annotator_a.jsonl `
  --annotator-b data\semantic_benchmark\pilot\annotations\round_1\annotator_b.jsonl `
  --annotator-c data\semantic_benchmark\pilot\annotations\round_1\annotator_c.jsonl `
  --output data\semantic_benchmark\pilot\annotations\round_1\agreement.v1.json
```

C birincil A/B kappa hesabına veya otomatik çoğunluk kararına katılmaz. Round 1
ham dosyaları değiştirilemez girdidir; düzeltme ve uzlaştırma ayrı artifact'ta
yapılır.

Round 1 kalite kapısını geçmezse cevaplar değiştirilmez. Protokol amend edilip
yeni kör sıralı Round 2 hazırlanır:

```powershell
.\.venv\Scripts\python.exe scripts\build_pilot_round_2.py
.\.venv\Scripts\python.exe scripts\prepare_pilot_annotation.py --annotator annotator_a --round-id round_2
.\.venv\Scripts\python.exe scripts\prepare_pilot_annotation.py --annotator annotator_b --round-id round_2
```

Round 2 formları boş başlar; Round 1 cevapları veya anlaşmazlıkları gösterilmez.
Tamamlanan dosyalar `--expected-protocol-version 1.1.0` ile doğrulanır. Bu,
Round 2'nin tarihsel kabul kuralıdır; başarısız sonuç değiştirilmez. İkinci
annotatorın sürekli bulunamaması nedeniyle ana corpus başlamadan önce yayımlanan
`docs/ANNOTATION_PROTOCOL_AMENDMENT_1_3.md`, ana veri için 180 makine zayıf etiketi
ve 60 A referans etiketi tasarımını getirir. B/C'den yeni görev istenmez. Mevcut
Round 1 A/B/C ve Round 2 A/B etiketleri uyum ve hata analizi kanıtı olarak korunur;
ana 60 kayıt adjudicated gold değildir.

Round 2 gönderimleri geldikten sonra sunucu denetimiyle kilitlenir; A/B anlaşması
ve kalite kapısı ayrı, yeniden üretilebilir artifact'lar olarak oluşturulur:

```powershell
.\.venv\Scripts\python.exe scripts\lock_pilot_submissions.py `
  --annotator-a <annotator_a.protocol-1.1.0.jsonl> `
  --annotator-b <annotator_b.protocol-1.1.0.jsonl> `
  --output-dir data\semantic_benchmark\pilot\round_2\annotations `
  --round-id pilot_round_2 --protocol-version 1.1.0 `
  --packet-manifest data\semantic_benchmark\pilot\round_2\pilot_manifest.v1.json

.\.venv\Scripts\python.exe scripts\analyze_pilot_agreement.py `
  --annotator-a data\semantic_benchmark\pilot\round_2\annotations\annotator_a.jsonl `
  --annotator-b data\semantic_benchmark\pilot\round_2\annotations\annotator_b.jsonl `
  --output data\semantic_benchmark\pilot\round_2\annotations\agreement.v1.json

.\.venv\Scripts\python.exe scripts\evaluate_pilot_quality_gate.py
```

Ana corpus, kalibrasyon ve formlar yeniden üretilebilir:

```powershell
.\.venv\Scripts\python.exe scripts\build_targeted_calibration.py
.\.venv\Scripts\python.exe scripts\build_main_semantic_corpus.py
.\.venv\Scripts\python.exe scripts\prepare_main_annotation.py
```

Ana corpus şu anda 240 metin içerir; domain başına 30 ve origin başına 60 görev
vardır. Metinler insan okuması tamamlanana kadar `pending` kalır. Annotator A'nın
tek formu:

`artifacts/semantic_annotation/main/annotator_a.blind_evaluation.protocol-1.3.0.html`

60 görevlik A formu tamamlandı ve teslim
`7eecd3d8efd42b1606911729cbd96706cc9b4b55560fb78fabb8a1f37dae3b08`
SHA-256 ile `single_human_reference` olarak kilitlendi. A'nın 180 geliştirme
görevini doldurması gerekmez; bunlar açıkça makine zayıf etiketi olarak tutulur.
B veya C için yeni ana-corpus formu ve yeni insan anketi yoktur.

Form çıktıları geldiğinde önce yalnız okunan bir denetim yapılır:

```powershell
.\.venv\Scripts\python.exe scripts\validate_main_submission.py `
  <annotator_a.blind_evaluation.protocol-1.3.0.jsonl> `
  --annotator annotator_a --partition single_human_evaluation
```

Geçerli teslim ve değişmez bağları
`data/semantic_benchmark/main/annotations/submission_manifest.v1.json` içindedir.
Kilitleme yeniden doğrulanmak istenirse aynı dosyayla idempotent olarak çalışır:

```powershell
.\.venv\Scripts\python.exe scripts\lock_main_submission.py `
  <annotator_a.blind_evaluation.protocol-1.3.0.jsonl>
```

Kurulum ve bütün testler:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe
.\.venv\Scripts\python.exe -m pytest --cov=task_offloading --cov-branch --cov-report=term-missing -q
```
