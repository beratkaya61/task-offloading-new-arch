# Ev bilgisayarında devam — 30.12.2026

## 30 Aralık devir durumu

**Son durum (16:08):** Bağımsız 12.600 görevli DRL benchmark, 4.200 görevli Qwen entegrasyon benchmark ve mimari runtime ablation tamamlandı. PPO + CL + HS + PLR genel başarıda %75,36 (Greedy %71,07, DQN + CL + PER %75,03), doğrulanmış Qwen ile %74,80 (Greedy %70,90). Qwen exact contract %94,02 → %99,52. Ablation'da Dynamic CPU +5,76, Conditional Permission (Strict'e göre) +12,43 ve Wait +3,75 yüzde puan genel başarı katkısı sağladı. Nihai özetler `artifacts/workflow_v1/final_independent_12600/drl_summary.json`, `integration_summary.json` ve `ablation/results_summary.json` altında. Ayrıntılı replay kayıtları ve ağırlıklar için bu dizini ve aşağıdaki eğitim dizinlerini ayrıca taşı. Qwen Inference Latency ve ölçeklenebilirlik deneylerinin devamı kullanıcı tarafından ertelendi. Sonraki işler istatistiksel/literatür değerlendirmesi ve kullanıcı onayından sonra danışman sunumu, anlatım ve LaTeX makale güncellemesidir.

Güncel öncelik `docs/QUADRO_NIHAI_GOREV_LISTESI.md` dosyasının başındaki kapanış sırasıdır. 50 device, 5 edge, 1 cloud topolojisindeki 4.200 görevli ortak development benchmark'ta Energy Greedy + Wait %70,40, PPO + CL + HS + PLR %75,80, DQN + CL + HS %74,40 başarı verdi. Ajan seçimi henüz nihai değildir.

Qwen v4 development 3.240 metinde tamamlandı. Contract Validator sonrası exact contract %80,68'den %89,54'e yükseldi. 6.480 metinli sentetik holdout tamamlandı; ham ve doğrulanmış exact contract %98,70, desteklenmeyen 75 istek yanlış kabul edildi. `scripts/run_workflow_semantic_pipeline.py` seçilebilir `--methods`, `--seeds`, `--ppo-run`, `--dqn-run` ile aynı contract ve simulator üzerinden farklı checkpoint'leri değerlendirebilir. Deadline eşleştirilmiş 4.200 metin oluşturuldu; aynı Qwen modeli %94,40, Qwen + Validator %99,60 exact contract sağladı. Dört policy ile referans/ham/doğrulanmış contract replay tamamlandı. Qwen + Validator ile PPO %75,70, Greedy %70,38, DQN + CL + HS %74,57 ve DQN + CL + PER %74,63 başarı verdi. Canlı inference gecikmesinin deadline etkisi ayrı ölçülür.

Makine değiştirilirse yerel `artifacts/workflow_v1/` altındaki şu dizinleri taşı. Mevcut deneyler ve model ağırlıkları Git dışında saklanır. Aktif süreçlerin tamamlanan checkpoint ve sonuçları çalışma bittikten sonra alınmalıdır.

- `synthetic_workflow_text_v4/`, `qwen_workflow_v4/adapter/`, `qwen_workflow_v4_development_eval/`, `qwen_workflow_v4_validated_dev/`, `qwen_workflow_v4_holdout_eval/`, `qwen_workflow_v4_validated_holdout/`.
- `synthetic_workflow_text_matched_4200/` ve `qwen_matched_4200_*` dizinleri (deadline eşleştirilmiş deney, sonuçlar tamamlandıkça).
- `hardware_network_100_dev/`, `hardware_network_100_hard_pilot/`, `hardware_network_100_hard_repeats/`, `hardware_network_100_plr/`, `hardware_network_100_plr_preview/`, `hardware_network_100_hard_preview/`.
- `hardware_network_100_deadline_per/` ve `hardware_network_100_deadline_per_preview/` (yeni PPO/DQN eğitimleri ve otomatik ön benchmark), `hardware_network_scale_transfer/` (200/400/800/1.600 görev), `qwen_drl_pipeline_dev/` ve `qwen_drl_pipeline_validated_dev/`.

PLR için 37.800 görevli tam benchmark duraklatıldı. HS tam benchmark, Deadline-aware PPO ve PER-DQN eğitimleri ve ortak ön benchmark tamamlandı. 200 görevli ölçek testi iki seed ile tamamlandı; 400/800/1.600 görevler sürüyor. Devam eden deneylerin kısmi sonuçları kendi kapsamıyla raporlanır.

Güncel deney 50 cihaz, 5 edge ve 1 bulut üzerinde bölüm başına 100 görev kullanıyor. İş yerindeki koşular yerel olarak sürüyor. Evde `git pull --ff-only` ile kodu güncelle. Ağırlıklar ve deney çıktıları `artifacts/` altında yerel olarak tutuluyor. Ayrı bir çıktı klasöründe tek CPU çalışanıyla aşama karşılaştırmasını yeniden üretmek için PowerShell'de aşağıdaki komutları kullan.

```powershell
$env:PYTHONPATH='src;scripts'
.\.venv\Scripts\python.exe scripts/run_workflow_rl_comparison.py --output artifacts/workflow_v1/home_network_stages --task-count 100 --multilevel --diverse --expanded-scenarios --fixed-topology --shared-policy --action-policy --resource-aware --curriculum --stage-comparison --steps 65536 --seeds 1 --workers 1 --episodes-per-cell 3 --success-reward --incomplete-penalty 1 --per-workflow-reward --gamma 0.999 --teacher-episodes 32 --capacity-teacher --teacher-epochs 3 --ppo-imitation-weight 0.1 --dqn-nstep 3 --select-checkpoint --dispatch-shaping --remote-cost 0.04 --avoidable-wait-penalty 0.02 --energy-weight 0.05 --late-remote-cost 0.15 --latency-weight 0.1 --energy-greedy
```

`--parallel-models` eklenirse PPO ve DQN aynı anda eğitilir. Aşama sonları 512 adımlık PPO güncellemelerine hizalanır. `stage_comparison_0.json` içinde aynı 42 doğrulama senaryosunda (4.200 görev) ölçülen başarı oranları yer alır. Greedy hem beklemeli hem enerjiye duyarlıdır. 378 senaryolu geliştirme karşılaştırması ayrıca çalışır.

Qwen v4 için önce `scripts/run_synthetic_workflow_text.py --output artifacts/workflow_v1/synthetic_workflow_text_v3`, ardından aynı betikle `--robust-reference artifacts/workflow_v1/synthetic_workflow_text_v3 --output artifacts/workflow_v1/synthetic_workflow_text_robust_holdout` ve son olarak `--network-reference artifacts/workflow_v1/synthetic_workflow_text_v3 --robust-test artifacts/workflow_v1/synthetic_workflow_text_robust_holdout --output artifacts/workflow_v1/synthetic_workflow_text_v4` kullan. Mevcut veri klasörlerini koru. QLoRA eğitimi iş yerinde ayrı bir süreçte çalışıyor.

## Tarihsel Quadro devir notu — 28.12.2026

- Taban `0139bd17ba0bb7817c42f3d7ba0c33f7d8545250` (`main`). Güncel kodlar yerel çalışma ağacında. Ev bilgisayarında 16 GB RAM ve GPU yok; CPU ile Greedy, MaskablePPO, Double DQN, fizik testleri, sentetik veri ve TF-IDF modelleri çalıştırılabilir. Beş paralel eğitim yerine başlangıçta tek worker tercih edilmeli. CUDA ortamı olduğu gibi kopyalanmamalı.
- Tez mimarisi: Türkçe istek → semantik iş akışı sözleşmesi → gözlenen doğrulama/izin maskesi → cihaz/edge/bulut, CPU dilimi ve bekleme kararı. Qwen metni yorumlar; PPO ve DQN karar verir; Greedy güçlü karşılaştırma yöntemidir. Yeni koşullu Qwen henüz karar hattına uçtan uca bağlanmadı. Dinamik CPU ve koşullu izin prototipleri uygulanmış durumda.
- Güncel çalışmaların odağı Q5–Q7. 64 görevli ilk tam karşılaştırma 810 ayrı sentetik senaryoda Greedy %84,07, PPO %36,37, Double DQN %8,93 verdi (beş eğitim). Görev başına ödülün ilk tam tekrarında %84,07/%52,85/%21,57. Greedy gösterimleriyle başlangıç eğitiminin tek tekrarı 270 senaryoda %84,11/%61,60/%27,97. Bunlar geliştirme sonuçları; kullanıcının kabul ettiği nihai sonuç değildir. Greedy zayıflatılmadan öğrenen yöntemlerin geliştirilmesi kararlaştırıldı.
- Yeni ortak görev ağı `scripts/run_workflow_rl_comparison.py`: görev başına ortak ağırlıklar, kaynak rekabeti bağlamı, otomatik zorunlu yerel hazırlık ve kaçınılmaz bekleme, gösterimlerle başlangıç, PPO/DQN ayrı eğitim. 64/128/256 görevde aynı ağırlık yapısı destekleniyor. Yeni çeşitli senaryo üreticisi farklı uygulama izinleri, cihaz hızları, edge/bulut ağ/CPU kapasitesi, üç nominal yük, ani gelişler ve izinli nominal yola göre süre bütçeleri içeriyor. 25.920 işte kaynak rekabeti yok sayıldığında iyimser başarı sınırı %89,27. Üstünlüğe ilişkin henüz sonuç yok.
- Son geçerli başlatılan geniş koşu `artifacts/workflow_v1/multilevel_shared_64_v2/`, 64 görev, 81 hücre x 5 bölüm, 5 eğitim tohumu x 65.536 adım, 128 gösterim bölümü/tohum. `seed_00` … `seed_04` altında manifestler, modeller ve her hücre sonunda kaydedilen sonuçlar; üst dizindeki sonuç dosyası tamamlanmış tohumları birleştirir. Önceki `multilevel_shared_64_dev` ve `multilevel_shared_smoke` koşuları veri üreticisi düzeltilirken durduruldu. Bunları geniş sonuçla birleştirme.
- Yeni semantik veri `artifacts/workflow_v1/synthetic_workflow_text_v3/`: 10.000 train, 2.000 development, 1.000 ayrılmış holdout; ayrı ifade şablonları ve sayı-normalize metin ayrımı kontrol edildi. Etiketler otomatik sentetik; insan doğrulaması kullanıcı tarafından şimdilik ertelendi. Kelime+karakter TF-IDF geliştirme doğruluğu %91,60 (altı sözleşme sınıfı); ayrılmış veri bu sürümün seçiminde ölçülmedi. Yeni Qwen3-8B QLoRA eğitim betiği `scripts/train_workflow_qwen.py`; 32 örnek teknik kontrol tamamlandı, 10.000 örnekli `artifacts/workflow_v1/qwen_workflow_v3/` eğitimi Quadro'da sürüyor. Bu betik LoRA ağırlıklarını eğitim sonunda kaydeder; çalışan süreç kesilirse henüz kaydedilmemiş eğitim taşınamaz. Eğitim sonucu, yeni adaptör ve tokenizer ayrıca aktarılmalı.
- Kullanıcı artık ara denemelerin yol haritasına tek tek eklenmesini istemiyor. Ulaşılan/uzlaşılan sonuçlar mevcut görev listesinde tutulacak. PowerPoint ve LaTeX, kullanıcı açıkça isteyince güncellenecek. Git commit/push ancak kullanıcının açık isteğiyle.

Evde başlangıç (CPU): `requirements-cpu-core.txt` ile ortamı kur, CPU PyTorch ve stable-baselines3/sb3-contrib paketlerini kur. `PYTHONPATH=src` ile `tests/phase_5/test_conditional_workflow.py` testlerini çalıştır. Mevcut `docs/QUADRO_NIHAI_GOREV_LISTESI.md` yol haritasını ve bu devir notunu oku. Yeni deneylerde kaynak hash'i/manifesti kontrol et; çalışan Quadro süreçlerinin son modellerini ve sonuçlarını almak için `artifacts/workflow_v1/` klasöründeki son dosyaları ayrıca taşı. Git model ağırlıklarını, yerel artifact verisini veya sohbetin uygulama içindeki tam geçmişini taşımaz. Bu not sohbetin teknik kararlarını özetler.

CPU geliştirme koşusunu yeniden başlatmak gerekiyorsa temiz bir çıktı dizini seç. Aşağıdaki komut beş eğitim içerir ve 16 GB ev bilgisayarında süre uzun olabilir; Quadro'dan alınan tamamlanmış modeller varsa yeniden eğitmeden değerlendirmek tercih edilir.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts/run_workflow_rl_comparison.py --output artifacts/workflow_v1/home_shared_64_dev --task-count 64 --multilevel --diverse --shared-policy --steps 65536 --seeds 5 --workers 1 --episodes-per-cell 5 --success-reward --incomplete-penalty 1 --per-workflow-reward --gamma 0.999 --teacher-episodes 128
```

`--from-run artifacts/workflow_v1/multilevel_shared_64_v2 --task-count 128` (veya 256), diğer ortak ortam seçenekleriyle tamamlanmış 64 görevli ağırlıkları yeni, farklı tohumlu daha büyük senaryolara uygular. Bu özellik teknik olarak doğrulandı; performans değerlendirmesi henüz tamamlanmadı.

**25 Aralık son teknik teşhis.** Yeni ortak ağla eğitilmiş ilk PPO modeli 81 koşul/5.184 işte %48,51, aynı örneklerde Greedy %58,41 başarı verdi. 27 eşleştirilmiş koşulda (1.728 iş) PPO'nun 5.991 kararından 4.263'ü beklemeydi; 2.159 bekleme anında en az bir yasal ve süreye uyan dispatch vardı. Bu beklemelerin tamamı hatalı sayılmaz. 1.267 uzak dispatch'in tamamı iki CPU dilimi kullandı, 89'unda yerel seçenek de süreye uyuyordu. 897 dispatch başladığında seçilen hedefin tahmini bitişi geçti; yalnız 32'sinde aynı iş için anlık uygun alternatif, ikisinde uygun bekleme tahmini vardı. Bu nedenle süre kaybını ve ortak kaynak israfını hedefleyen yeni seçenek eklendi.

Yerel kaynak bağımsız ve arızasız olduğunda süreye uyan işleri yerelde, hiçbir izinli planlı seçeneğin süreye uymadığı işleri de uzak CPU harcamadan yerelde yürütme kuralı uygulandı. Bu ortak başarı öncelikli hibrit deneydir; enerji/gecikme ödünleri ayrıca ölçülecek. Ön 27 koşulda orijinal Greedy %60,01, aynı bilgiyle yerel ayrımı kullanan Greedy %75,23, CPU rezervasyon maliyetini de kullanan kural %74,25. Bu iki kural yeni PPO/DQN için karma gösterim öğretmeni ve ayrı referans olarak kullanılıyor. Zamanında bitebilecek iş varken isteğe bağlı beklemeye 0,02 ceza eklendi. Tüm sonuçlar geliştirme niteliğinde; değişikliklerin ayrı katkıları ve öğrenenlerin üstünlüğü henüz kanıtlanmadı.

Yeni koşu `artifacts/workflow_v1/multilevel_shared_success_aware/` aynı 405 bölüm/25.920 işte beş bağımsız tohumla başlatıldı. Ayarları `--success-aware --capacity-teacher --avoidable-wait-penalty 0.02` ve önceki 64 işli ortak eğitim ayarlarıdır. Eski ortak ağ koşusu ve Qwen arka planda sürüyor. Yerel tamamlanma takibi yalnız gerçek bitiş sonuçlarını, model arşivini ve devir notunu commit eder. Mevcut Git commitlerine ait ilk tam sohbet dökümü `docs/SOHBET_GECMISI_2026-12-25.txt` dosyasındadır.

## Tarihsel devir — 04.12.2026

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

**Tamamlandı: multilevel_shared_64_v2.** 405 ortak senaryo, 25920 ayrı sentetik iş, beş PPO/DQN eğitim tekrarı. greedy_wait: başarı %60.49, ihlal %0.25, tamamlanma %100.00; ppo: başarı %51.94, ihlal %0.25, tamamlanma %100.00, tohum başarıları [50.29, 63.27, 46.92, 40.23, 59.02]; dqn: başarı %61.98, ihlal %0.23, tamamlanma %100.00, tohum başarıları [63.74, 62.91, 59.88, 59.61, 63.76]. Geliştirme karşılaştırmasıdır. Aktarım: `artifacts/multilevel_shared_64_v2_transfer.zip`, SHA-256 `3333be4891a7d3b1643278b34aec7a0eed3c58957af2b085255d79ff896c08da`.

**Tamamlandı: multilevel_shared_success_aware.** 405 ortak senaryo, 25920 ayrı sentetik iş, beş PPO/DQN eğitim tekrarı. greedy_wait: başarı %60.49, ihlal %0.25, tamamlanma %100.00; ppo: başarı %72.02, ihlal %0.17, tamamlanma %100.00, tohum başarıları [72.11, 72.96, 72.55, 72.79, 69.71]; dqn: başarı %68.47, ihlal %0.15, tamamlanma %99.99, tohum başarıları [69.21, 69.05, 68.29, 67.83, 67.95]; greedy_success_aware: başarı %75.18, ihlal %0.18, tamamlanma %100.00; capacity_aware_rule: başarı %73.82, ihlal %0.18, tamamlanma %100.00. Geliştirme karşılaştırmasıdır. Aktarım: `artifacts/multilevel_shared_success_aware_transfer.zip`, SHA-256 `36585a7990aa035bc2ab3784fb4d8999bdfe2c6e85682685276d5fe199c5b5c5`.

**Tamamlandı: qwen_workflow_v3.** Qwen3-8B QLoRA: 10000 örnek adımı, 1250 optimizer güncellemesi, 7869.2 saniye; eğitim veri SHA-256 b9df53ca4f5dc9672e795a64688252c2302a01fe3b216bc5a80e61730f2ebbdb. Yeni şema doğruluğu henüz ölçülmedi. Aktarım: `artifacts/qwen_workflow_v3_transfer.zip`, SHA-256 `ae43971c6d059c8f5a8cabca543704da8e96c99bdbac9d1a74f30144a89fd4cb`.

**Tamamlandı: multilevel_64_per_workflow.** 810 ortak senaryo, 51840 ayrı sentetik iş, beş PPO/DQN eğitim tekrarı. greedy_wait: başarı %84.07, ihlal %0.78, tamamlanma %100.00; ppo: başarı %37.35, ihlal %0.51, tamamlanma %100.00, tohum başarıları [52.85, 6.53, 44.57, 27.9, 54.91]; dqn: başarı %22.66, ihlal %0.47, tamamlanma %99.03, tohum başarıları [21.57, 30.51, 13.03, 17.32, 30.85]. Geliştirme karşılaştırmasıdır. Aktarım: `artifacts/multilevel_64_per_workflow_transfer.zip`, SHA-256 `c48a9b55c26547e14da833d38547512ef9c7d00aabd35e068efaa2cdc4ebb588`.
