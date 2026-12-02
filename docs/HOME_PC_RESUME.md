# Ev bilgisayarında devam — 02.12.2026

Güncel iş Expanded-v2 insan etiketleme denemesi ve aynı eğitim verisiyle model
karşılaştırmasıdır. Eski yayın çekirdeği tamamlandı; PPO deneylerini yeniden
başlatmak şu anki işin parçası değildir. İlerleme `task.md` içindedir.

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

Açıklamalı rapor: `phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md`.
Sonuçları okumak için GPU, model ağırlığı veya yeniden eğitim gerekmez.

## Son ölçümün kısa karşılığı

TF-IDF %94,60; frozen E5 %87,62; fine-tuned E5 %96,06; Qwen QLoRA %94,82
Macro-F1 aldı. Bütün alanları doğru görev sayıları sırasıyla 54, 41, 56 ve
51 / 59'dur. Qwen'in tam göreve özel eğitimi tamamlandı; belirgin üstünlük
kanıtı çıkmadı. Şimdi büyük etiketleme yerine ortak hataları ve insan/inşa
etiketi sınırlarını incelemek öneriliyor. Yeni büyük etiketleme başlatılmadı.

## Evde ilk adımlar

1. Commit GitHub'a gönderildikten sonra `git pull origin main` ile al. Bilgisayarda
   çalışan süreçler Git ile taşınmaz.
2. Yukarıdaki tabloyu, raporu ve `task.md` dosyasını oku.
3. Yeni büyük etiketleme açmadan önce kalan hataları ve bu küçük doğrulamanın
   sınırlarını değerlendir. Tamamlanan 96 görev korunur; aynı görevler için
   yeniden A/B etiketlemesi istenmez.

Mevcut Python ortamı çalışıyorsa paketleri yeniden kurma. Yeni ortam gerekiyorsa
`requirements-dev.txt` kullanılır. Quadro'da toplu paket kurulumu CUDA'lı torch'u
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
