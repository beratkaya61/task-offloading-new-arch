# Ev bilgisayarında devam — 04.12.2026

## Bu oturumun son durumu ve evde başlangıç

**Ev bilgisayarı:** Windows, 16 GB RAM, GPU yok. İlk iş rapor/kod incelemesi ve
küçük fizik/karar prototipidir. Bunun için Qwen ağırlıklarını taşımak gerekmez.
PPO'nun mevcut küçük politika eğitimi CPU'dadır; Qwen LoRA kodu CUDA ister.

**Aktarım durumu:** Bu oturumdaki değişiklikler henüz commit/push edilmedi.
Taban commit `3555e4c68261b4495495ea9fb829c82525cfbf4c`, dal `main`.
Kullanıcının her commit/push için açık isteği gerekir. Bu dosya aktarımın
GitHub'a yapılmış olduğunu veya ev bilgisayarının güncellendiğini göstermez.

### Devralınacak kararlar

- Resmî tez başlığı görev boşaltma ve dinamik kaynak tahsisini içeriyor.
  Mevcut MaskablePPO yalnız hedef seçiyor; CPU/bant genişliği tahsisi yok.
- Kullanıcı Gazi Üniversitesi Bilgisayar Mühendisliği yüksek lisansında;
  makale şartı olduğunu belirtti. Tek, sınırları belirli bir araştırma sorusu
  ve aynı deneylerden çıkarılacak makale hedeflenmeli.
- Çalışan altyapı, 4.311 makine etiketli eğitim metni ve 59 insan referanslı
  geliştirme metnindeki sonuçlar korunuyor. Bunlar nihai bağımsız test değil.
- LLM'nin küçük modellere ve PPO'nun güçlü Greedy'ye üstünlüğü kanıtlanmadı.
  Gereksinim bilgisinin faydası ile LLM'ye özgü fayda birbirine yazılmayacak.
- Qwen'e ne zaman başvurulacağını optimize etmek ana katkı olarak reddedildi.
  Daha büyük model veya GNN eklemek de kendiliğinden yenilik sayılmayacak.
- Yeni **koşullu/aşamalı, modelden bağımsız mimari** yalnız öneridir.
  Örnek: ham veri çıkamaz; tanımlı dönüşüm doğrulanınca izinli çıktı çıkabilir.
  Henüz yeni şema, fizik, eğitim veya etiketleme uygulanmadı.
- İnsan kapasitesi iki bağımsız nitelikli etiketleyici ve ayrı hakemdir.
  Mevcut 960 kayıtlık plan değişmedi; geniş kapsam sayıları öneridir.

### Önce okunacak yerler

1. `task.md` ve `TODO_ANTIGRAVITY_TASK_OFFLOADING_UPGRADE.md`.
2. Danışman raporunda Bölüm **2.1**: planla örtüşen yayınlar ve sürüm tarihleri;
   **2.2**: semantik alanlar; **2.3**: mevcut katkı;
   **8.1**: önerilen benchmark; **8.2**: tez/makale için dar tamamlama önerisi.
3. Aynı raporda **Ek G.10**: yeni mimari adayı ve öncül çalışmalarla sınırı.
4. `docs/OFFLOADING_ARCHITECTURE.md`: bugün uygulanmış mimari.

### Dosyalar iki makine arasında nasıl taşınır?

**GitHub yolu:** Kullanıcı açıkça commit/push istediğinde güncel değişiklikler
gönderilir. Evde yeni klon veya temiz çalışma kopyasında `git pull --ff-only`
ile alınır. Çalışan süreç, sanal ortam ve model ağırlıkları Git ile taşınmaz.

**Commit olmadan yerel aktarım:** Bu oturum için hazırlanan
`artifacts/home_resume_20261204.patch` dosyası ve `.sha256` dosyası USB vb.
yerel yolla taşınabilir. Patch, değişen belgeleri, Word ikilisini ve yeni küçük
dosyaları içerir. ZIP veya model arşivi değildir. Yeni/temiz klonda:

```powershell
git clone https://github.com/beratkaya61/task-offloading-new-arch.git
Set-Location task-offloading-new-arch
git switch -c home-resume-20261204 3555e4c68261b4495495ea9fb829c82525cfbf4c
git apply --check 'C:\aktarim\home_resume_20261204.patch'
git apply 'C:\aktarim\home_resume_20261204.patch'
git status --short
```

`C:\aktarim` örnek yoldur; taşınan dosyanın gerçek yolu kullanılır. Evdeki
değişiklikler varsa önce `git status` incelenir; mevcut işler silinmez veya
üstlerine yazılmaz. Patch SHA-256'sı `Get-FileHash` ile yanındaki kayıtla
karşılaştırılır. Patch uygulamak commit veya push yapmaz. GitHub'a daha sonra
gönderilmiş bir sürüm alınıyorsa aynı patch ikinci kez uygulanmaz.

### Windows / 16 GB için küçük başlangıç ortamı

Mevcut çalışan ortam varsa önce onu incele. Yeni ortamda, depo kökünden:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu-core.txt
$env:PYTHONPATH='src'
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -m pytest -q tests/phase_2
```

Bu başlangıç listesi fizik testleri ve küçük veri denetimleri içindir.
PPO için CPU PyTorch/SB3; E5 veya LLM için kendi paket/model gereksinimleri iş
başladığında ayrıca kurulur. Bütün testleri veya uzun eğitimi otomatik başlatma.
Bu makinedeki CUDA'lı `.venv` ev bilgisayarına kopyalanmaz.

### Git dışında gerçekten gerekli olanlar

Rapor okumak ve küçük elle tanımlı prototip/testler için depo yeterlidir.
Mevcut trace-driven deneyleri tekrar kullanmak istenirse yalnız şu iki yerel
dosya ayrıca taşınabilir; büyük ham arşivleri veya tüm modelleri taşımak gerekmez:

- `artifacts/preflight_offloading/physical_pools.pkl` — yaklaşık 13,4 MB.
- `artifacts/preflight_offloading/physical_pools.manifest.json`.

Pool'un SHA-256'sı manifestteki `pool_sha256` ile kontrol edilir. Dosya
iş yeri makinesinden üretilmiş güvenilir yerel önbellektir; Git'e eklenmez.
Qwen/E5'nin mevcut küçük tahmin ve sonuç dosyaları depodadır. Yeni şemada yeni
tahmin gerektiğinde GPU makinesinde üretilip küçük JSON çıktıları aktarılır.

### Evde yeni Codex oturumuna yapıştırılacak başlangıç metni

> Bu depoda kaldığımız yerden devam et. Önce docs/HOME_PC_RESUME.md, task.md,
> bilimsel TODO ve danışman raporunun 2.1–2.3, 8.1–8.2, Ek G.10 bölümlerini oku.
> Windows ve 16 GB RAM kullanıyorum, GPU yok. Koşullu/aşamalı mimari henüz
> öneri; bunu uygulanmış veya özgünlüğü kanıtlanmış sayma. Qwen çağrı seçimi
> ana katkı olarak reddedildi. Önce tek tez/makale iddiasını ve küçük CPU
> prototipinin kabul ölçütlerini netleştir. Geçmiş ölçümleri koru; yeni büyük
> etiketleme, LLM eğitimi veya tam benchmark başlatma. Ben açıkça istemeden
> commit/push yapma. Önce devraldığın durumu ve ilk teknik adımı açıkla.

## Önceki denemelerin ayrıntıları ve isteğe bağlı yeniden üretim

**Önce güncel danışman raporunu oku.** Rapor artık yalnız Expanded-v2 üzerindeki
güncel yöntemleri ve resmî tez başlığını esas alır. Ana insan etiketlemesi ve
dinamik kaynak tahsisi bitmedi; PPO/LLM üstünlüğü gösterilmedi. Aşağıda tamamlandı
denilen eğitim ve küçük karşılaştırmalar, tezin final deneyleri değildir.
Resmî başlık `configs/registered_thesis_scope.v1.json` içinde; somut kalan işler
ana raporun Bölüm 8'indedir. Öncelik büyük etiketlemeden önce kaynak tahsisi
kapsamı ve PPO–Greedy teşhisidir. Yeni eğitim veya etiketleme başlatılmadı.

Güncel tur tamamlandı: Expanded-v2 insan referanslı model karşılaştırması ve
tam eğitilmiş Qwen'in diğer çıkarıcılarla aynı offloading deneyine bağlanması.
Yeni 30 PPO eğitimi ve karşılaştırmalar bitti; sonuçları okumak için yeniden
deney başlatmak gerekmez. İlerleme `task.md` içindedir.

Danışmana verilecek güncel belge depo kökündeki
`TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.docx` dosyasıdır. Aynı adlı `.md`
dosyası bunun kaynağıdır. Hedef/durum Bölüm 1, yakın literatür karşılaştırması
Bölüm 2, kalan işler Bölüm 8 içindedir. Literatür yöntemleri
doğrudan yeniden uygulanmış gibi sunulmaz.

**04.12.2026 mimari açıklaması:** Güncel karar ve eğitim/değerlendirme şemaları
raporun Bölüm 4'ündedir; ayrı açıklama `docs/OFFLOADING_ARCHITECTURE.md`
dosyasıdır. Ana karar modeli `MaskablePPO + MultiInputPolicy`, Qwen ise gereksinim
çıkarıcısıdır. Bu belge güncellemesi yeni eğitim/ölçüm içermez. Word açılmıyorsa
aynı adlı Markdown dosyasını önizleme ile oku; metin eşliği tekrar doğrulanır.
Şekiller `python scripts/build_current_architecture.py` ile yeniden üretilir.

## Yapılanlar

- A/B pilotunda kişi başı 40 görev tamamlandı. Ayrı üçüncü hakemin düzeltilmiş
  kararı 17 alan farkını çözdü. Ham teslimler
  `data/semantic_benchmark/expanded_v2/annotation/submissions/` altındadır.
- Sonraki küçük denemede kişi başı 96 görev tamamlandı: 64 değerlendirme metni ve
  eğitim verisinden 32 denetim örneği. Bu, 96 yeni eğitim örneği anlamına gelmez.
  768 alan kararının 761'i aynıydı; kalan 7 farkı ayrı hakem çözdü.
- İki kişinin de doğal bulmadığı 5 değerlendirme metni dışlandı. Model ölçümü
  için 59 metin / 32 cihaz kaldı. Bu son bağımsız test değildir.
- Dört öğrenen yöntemin ortak eğitimi 4.311 metindir. Etiketler veri seti
  oluşturulurken üretildi; 32 örnek insan tarafından denetlendi. Eğitim setinin
  tamamı insan etiketli diye sunulmaz.
- Eski eğitimsiz Qwen 0/4/8-shot sonuçları ayrı koşuldur. Bu karşılaştırmada
  Qwen3-8B göreve özel QLoRA eğitimi alır.

## Sonuçların ve teslimlerin yeri

Kök: `data/semantic_benchmark/expanded_v2/annotation/preflight/`.

| İçerik | Alt yol |
|---|---|
| Özgün A/B ve hakem teslimleri | `submissions/` |
| Birleştirilmiş 96 kayıt | `adjudication/preflight_reference.v1.jsonl` |
| Ortak veri sözleşmesi | `model_input_manifest.v1.json` |
| Sonuç tablosu | `model_results/comparison.preflight.v1.csv` |
| Ayrıntılar ve belirsizlik aralıkları | `model_results/comparison.preflight.v1.json` |
| Hata örnekleri | `model_results/error_analysis.preflight.v1.json` |
| İnsan / inşa etiketi farkları | `model_results/reference_construction_audit.preflight.v1.json` |
| Eski 1.924 / yeni 4.311 eğitim verisi ek denemesi | `model_results/data_ablation/results.v1.json` |
| Sürümler ve giriş uzunlukları | `model_results/runtime_environment.v1.json`, `input_token_audit.v1.json` |
| Yeni ortak offloading tablosu | `offloading/comparison.paired_20261202.csv` |
| Offloading belirsizlikleri ve denetimler | `offloading/comparison.paired_20261202.json` |
| Etiket hatalarının karar girdisine etkisi | `offloading/projection_audit.paired_20261202.json` |
| Güncel danışman raporunun kanıt özetleri | `offloading/advisor_evidence.v1.json` |

Açıklamalı rapor: `phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md`.
Yeni sistem raporu: `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md`.
Sonuçları okumak için GPU, model ağırlığı veya yeniden eğitim gerekmez.

## Son ölçümün kısa karşılığı

TF-IDF %94,60; frozen E5 %87,62; fine-tuned E5 %96,06; Qwen QLoRA %94,82
Macro-F1 aldı. Bütün alanları doğru görev sayıları sırasıyla 54, 41, 56 ve
51 / 59'dur. Qwen'in tam göreve özel eğitimi tamamlandı; belirgin üstünlük
kanıtı çıkmadı.

Offloading'de TF-IDF, fine-tuned E5 ve Qwen bu 59 metinde aynı etkin karar
girdilerini üretir; aynı PPO ile başarıları temiz/gürültülü önizlemede
%91,10 / %90,88'dir. Referans gereksinimlerle PPO, semantiksiz PPO'dan
9,79 / 9,59 yüzde puan daha başarılıdır. Aynı referansla PPO'nun greedy'ye
küçük farkı Holm düzeltmesinden sonra anlamlı değildir. Beş PPO eğitim tohumu
kullanıldı; çıkarıcılar birer kez eğitildi. Bu nihai bağımsız test değildir.

Mevcut kararlar execution policy, latency, reliability ve accuracy kullanır;
domain, görev bazlı enerji önceliği ve divisibility karara bağlı değildir.
Ana sonuçlar kayıtlı tahminlerledir. Her istekte senkron Qwen çalıştırılırsa
kayıtlı çıkarım süresi son tarihi olan 19 metnin 19'unda tek başına süreyi
aşar; bu yeni bir canlı sistem deneyi değildir. Şimdi bağımsız test kapsamı,
etkin gereksinim hataları ve canlı/cache kullanım biçimi belirlenmelidir.
Yeni büyük etiketleme başlatılmadı.

## Evde ilk adımlar

1. Commit GitHub'a gönderildikten sonra `git pull origin main` ile al. Bilgisayarda
   çalışan süreçler Git ile taşınmaz.
2. Önce danışman raporunun Bölüm 1–8'ini, sonra teknik sistem raporunu ve
   `task.md` dosyasını oku. Önceki NEP-v2 sonuçları tarihsel, ayrı veri sürümüdür.
3. Yeni büyük etiketleme açmadan önce kalan hataları ve bu küçük doğrulamanın
   sınırlarını değerlendir. Tamamlanan 96 görev korunur; aynı görevler için
   yeniden A/B etiketlemesi istenmez.

Mevcut Python ortamı çalışıyorsa paketleri yeniden kurma. Evde küçük başlangıç
için yukarıdaki `requirements-cpu-core.txt` kullanılır. `requirements-dev.txt`
tam deney yığınıdır; ilgili çalışma gerektiğinde kurulur. Quadro'da toplu paket kurulumu CUDA'lı torch'u
CPU sürümüyle değiştirebildiğinden çalışan ortam korunur.

## CPU ile tabloyu yeniden üretme ve veri denetimi

Koordinatöre özel körleme anahtarı Git'e konmaz. Hazırlama komutu anahtarı ve yerel
HTML formlarını sabit seçimlerden yeniden üretir; yeni etiketleme başlatmaz,
insan teslimlerini değiştirmez ve ZIP üretmez.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts\prepare_expansion_v2_annotation.py
.\.venv\Scripts\python.exe scripts\summarize_preflight_models.py
.\.venv\Scripts\python.exe -m pytest -q tests/phase_5/test_preflight_data.py tests/phase_5/test_pilot_adjudication_form.py tests/phase_5/test_pilot_followup.py
```

Anahtar SHA-256:
`d18edf4b2d67ad9485b753562c676b16b6cc91904e13c4522ccb1a3f244d5761`.
Anahtar ve inşa etiketleri etiketleyicilere verilmez. Sonuçları yalnız okumak
isteyenin anahtarı üretmesi de gerekmez.

## Tam offloading deneyini yeniden üretmek gerekirse

Bu adımlar yalnız sonuçları okumak için gerekli değildir. GPU veya yeni Qwen
eğitimi gerekmez: Git'teki sabit model tahminleri kullanılır. Ham fiziksel
kaynaklar sabit SHA-256 özetleriyle edinilir veya yerel pool taşınır. Aşağıdaki
tekrar komutu beş tohumu sırayla çalıştırır; ilk başlangıç adımı değildir.
Yerel checkpoint'ler ve yaklaşık 20 MB ayrıntılı bölüm sonuçları Git'e
konmaz; küçük karşılaştırma tabloları ve denetimler depoda tutulur.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts\prepare_expansion_v2_annotation.py
.\.venv\Scripts\python.exe scripts\restore_preflight_physical_pools.py --download-missing
.\.venv\Scripts\python.exe scripts\run_preflight_offloading.py --tag home_repeat_20261204 --seeds 5 --resume
```

Deney komutu aynı sözleşmeli mevcut checkpoint'lerden devam eder. Farklı deney
ayarlarında yeni `--tag` kullanılır; özet komutuna da aynı etiket verilir.
16 GB makinede varsayılan beş paralel işçi yerine bu sıralı yol tercih edilir.
Önceki karşılaştırmayı korumak için yeniden üretimi ayrı bir checkout'ta yap.
Word dosyası mevcut `scripts/build_advisor_report.py` ile üretilir; `pandoc`
PATH üzerinde olmalıdır. Bu makinede `pypandoc` paketinin `files/pandoc.exe`
dosyası kullanıldı. Build, güncel tek şemayı ve metin eşliğini denetler;
`--verify-only` metin eşliğini yeniden kontrol eder.
Tamamlanan turda 321 test geçti; yeni kaynakların Ruff ve strict mypy denetimleri
de geçti. Ayrıntılı deney/source sözleşmesi karşılaştırma JSON'undadır.

## Git dışında kalanlar ve Qwen'i yeniden çalıştırma

Model ağırlıkları, loglar, sanal ortam ve HTML çıktıları Git dışında kalır.
Git'teki tahminler ve ölçümler sonuçları incelemeye yeterlidir.

- Taban model cache'i: `models/huggingface/`.
- Yeni tam adaptör: `models/adapters/Qwen3-8B_semantic_expanded_v2_4bit_preflight_full_20261202/`.
- Eski `models/adapters/Qwen3-8B_semantic_expanded_v2_4bit/` yalnız 16 örneklik
  teknik denemedir; yeni adaptörün yerine kullanılamaz.
- Tam adaptör dosyalarının boyutları, SHA-256 özetleri ve eğitim sayıları
  `model_results/qwen3_8b_qlora.json` içindedir. Başka GPU'lu bilgisayarda aynı
  eğitilmiş modeli kullanmak gerekirse adaptör dizini ayrıca taşınır. Adaptör
  taban modelin yerini tutmaz. Evde GPU yoksa Qwen komutları çalıştırılmaz.

Eğitim sözleşmesi: `QWEN_INPUT_MANIFEST` ortak manifest yolu, `QWEN_EPOCHS=2`,
`QWEN_TRAIN_LIMIT=0`, `QWEN_MAX_STEPS=0`, `QWEN_MAX_LENGTH=320`,
`QWEN_LOAD_MODE=auto`, `QWEN_GRAD_ACCUM=8`, `QWEN_LR=2e-4`,
`QWEN_SEED=20261202`, `QWEN_OPTIMIZER=paged_adamw_8bit`, `QWEN_KBIT_PREP=light`.
CPU thread sınırları `OMP_NUM_THREADS=8`, `MKL_NUM_THREADS=8` idi.
Tekrar üretimde `QWEN_RUN_TAG` için farklı ad seçilir; betik
`scripts/train_qwen_lora.py` dosyasıdır. Ölçüm:
`scripts/evaluate_qwen_preflight.py --adapter <adaptör-dizini>`.
Ölçüm betiği sabit `model_results/` dizinine yazar; tekrar çalıştırmadan önce
sonuçları koruyan ayrı bir çalışma kopyası kullanılır. Evde devam etmek için
tekrar eğitim gerekmez.

Qwen taban modelinin bu koşudaki tek yerel snapshot sürümü
`b968826d9c46dd6066d109eabc6255188de91218`, E5 sürümü
`0e60b8d9d2166d80387f86e3b48ec9ced55f4d15` idi. Qwen eğitim metadatasında
`model_revision` alanı boş döndüğü için sürüm bilgisi, çevrimdışı önbellek
referansından ayrıca kaydedildi; yöntem `runtime_environment.v1.json` içinde
açıkça belirtilir. Başka GPU'lu makinede tekrar üretirken aynı taban sürümü
kullanılır.
