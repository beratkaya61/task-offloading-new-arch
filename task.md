# Task Offloading New Architecture — Faz Bazlı Yol Haritası

Bu dosya günlük ilerleme listesidir. Bilimsel kurallar için `TODO_ANTIGRAVITY_TASK_OFFLOADING_UPGRADE.md`, denetim gerekçeleri için `phase_reports/PHASE_0_LEGACY_AUDIT_AND_LITERATURE_REVIEW.md` birlikte okunur.

## Çalışma kuralı

- Her işe başlamadan önce bu dosya ve bilimsel TODO kontrol edilir.
- Her faz sonunda ilgili testler çalıştırılır ve `phase_reports/` altında rapor yazılır.
- Test/kanıt tamamlanmadan kutu işaretlenmez.
- Eski depodan kod yalnız satır satır yeniden doğrulanarak taşınabilir; toplu kopyalama yapılmaz.
- Raw data, model checkpoint ve büyük deney çıktıları Git’e eklenmez.
- Kullanıcının her commit/push için açık talebi gerekir. 04.12.2026 tarihinde
  önceki genel commit/push onayı geri çekildi; otomatik commit/push yapılmaz.

## 25.12.2026 — Quadro'da nihai tez ve makale yol haritası

**Bundan sonraki etkin görev listesi:** [QUADRO_NIHAI_GOREV_LISTESI.md](docs/QUADRO_NIHAI_GOREV_LISTESI.md).
Önceki fazlar ve işaretler tarihsel ölçüm/protokollerine aittir. Yeni tez
hipotezi, dinamik CPU tahsisi ve aşamalı veri-durumuna bağlı yürütme
izinlerini birlikte uygulayıp ortak koşullarda sınamaktır. Nihai test ve
algoritmik üstünlük henüz tamamlanmadı.

- [x] 25 Aralık literatür güncellemesi, mevcut deney özeti ve ön sunum/makale
  taslağı oluşturuldu; makale PDF olarak derlendi.
- [x] Quadro'da çalışma sırası, her işin kabul ölçütü, yeni yöntem hipotezleri,
  bağımsız deney tasarımı, sunum içeriği ve yayın yol haritası kaydedildi.
- [x] Danışman görüşmesine hazırlık için birinci şahıs anlatım rehberi yazıldı.
- [ ] Quadro'da yeni liste üzerinden Q0 ortam/kayıt kontrolü ve Q1 yeni protokol
  ile başlanacak; sonraki işlerin ilerlemesi ayrıntılı listede takip edilecek.

Anlatım ve mevcut kanıtlar: [Benim ağzımdan tez anlatımı](docs/advisor_2026_12_25/BENIM_AGZIMDAN_TEZ_ANLATIMI.md),
[25 Aralık ayrıntılı durum notu](docs/advisor_2026_12_25/CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md).
Sunum ve makale nihai deney sonuçları geldikten sonra güncellenecek. Bu belge
işi yeni algoritma geliştirmesi veya yeni performans deneyi değildir.

## 04.12.2026 — Sade anlatımı koruyarak teknik ayrıntıları geri ekleme

- [x] Son sürümleri yeniden tarayıp planımızla örtüşen işleri ve tarihlerini
  rapora ekle; STEPS v1/v2 ile v3/v4 eklerini karşılaştır. Semantik alan/sektör
  ayrımı, uygulanmış framework katkısı ve artıyı sınayacak modelden bağımsız
  benchmark tablosunu ekle. Qwen çağrı yönlendirmesi ana katkı olarak kullanıcı
  tarafından reddedildi; koşullu/aşamalı mimari yalnız incelenecek öneridir.
  Bölüm 2.1–2.3, 8.1 ve Ek G.9–G.10 güncellendi. 14 Eylül `fdd27ea`
  sözleşmesi ve STEPS sürümleri kontrol edildi. Word/Markdown eşliği, tek
  gömülü şekil, iki Python dosyasında Ruff/strict mypy ve yeniden üretim
  kararlılığı doğrulandı. Sayısal deneyler, fizik/eğitim kodu ve mevcut
  etiketleme planı değişmedi; yeni benchmark/etiket/eğitim başlatılmadı.

- [x] Semantik eğitim kaybı ile mevcut PPO ödülünü açıkça ayır; yakın
  literatürün zaten yaptığı hata etkisi analizini yenilik diye sunma. Eğitim
  çeşitliliğini ve mevcut geliştirmedeki etkin hataları yeniden üretilebilir
  denetimle say; tek katkı iddiası ve dört kapanış adımını aynı raporda açıkla.
  Nihai test, kaynak tahsisi uygulaması ve katkı deneyi bu belge işiyle bitmiş
  sayılmaz; commit/push yapılmayacak.
  Yeniden üretilebilir denetim: 4.311 eğitim metni, 186 cihaz/konu grubu,
  176 etkin sözleşme, iki etkin izin deseni; üç sayısal sınır birlikte
  60 metin/18 grupta. Mevcut geliştirmede TF-IDF/E5/Qwen aynı tek etkin
  son tarih hatasına sahip. Bu sayımlar yeni performans/üstünlük kanıtı değil.

- [x] Yayınların train/geliştirme/test ve etiket türlerini karşılaştır;
  nihai veri kapsamını ve sınanabilir tek katkı adayını Ek G'de taslak olarak
  kaydet. 4.311/1.088/1.140 havuzuna önerilen insan kontrolü, iki etiketleyici
  ve ayrı hakem kapasitesi, 8.959 brüt inceleme hesabı açıklandı. Bunlar taslak;
  mevcut 960 kayıtlık plan ve sayısal sonuçlar değişmedi. Word/Markdown eşliği
  ve üretici kontrolleri geçti. Etiketleme paketi/eğitim başlatılmadı.

- [x] Bölüm 2 tablosuna dört çalışma için sentetik/gerçek/hibrit veri türünü,
  veriyi kimin ürettiğini ve mevcut veri kaynaklarını birincil yayınlardan
  doğrulayarak ekle. Yalnız Bölüm 2 değişti; teknik ekler aynen korundu.
  Word/Markdown metin eşliği doğrulandı. Commit/push yapılmadı.

- [x] Veri/etiket üretimi, kaynaklar, eğitim ayarları ve karşılaştırma
  kontrollerini aynı raporun teknik eklerinde geri getir.
- [x] Aynı güncel verinin ayrıntılı metriklerini, güven aralıklarını ve
  kontrollü deneylerini kayıtlı sonuçlardan üret; eski skorları karıştırma.
- [x] Dokuz çalışmanın literatür karşılaştırmasını, yöntem kaynaklarını ve
  yeniden üretme kanıtlarını ekle; Markdown/Word eşliğini doğrula.
- Ana raporun Bölüm 1–8'i önceki sürümle birebir korundu. Ek A–F, aynı
  güncel kayıtlara bağlandı; sayısal sonuçlar ve deney kodları değişmedi.
  Üretici Ruff/strict mypy kontrolünden geçti; yeniden üretim kararlılığı,
  Word metin eşliği ve tek gömülü şekil doğrulandı.
- Bu çalışma kullanıcı incelemesi içindir; commit veya push yapılmayacak.

## 04.12.2026 — Resmî tez kapsamı ve sade güncel rapor

- [x] Okula bildirilen başlığı kullanıcıdan doğrula ve yetkili kayıt olarak
  sakla. Dinamik kaynak tahsisinin mevcut eylem uzayında olmadığını açıkça kaydet;
  daraltılmış eski araştırma başlığını resmî başlığın yerine kullanma.
- [x] Qwen2.5 ve eski veri sürümü tablolarını ana danışman raporundan çıkar.
  Tek Expanded-v2'nin eğitim/geliştirme/test rolleriyle güncel sonuçlarını anlat.
- [x] 59 görevin 64 geliştirme − 5 dışlama olduğunu, 4.311 eğitimin tümünün
  insan etiketli olmadığını ve 960 kayıtlık ana etiketlemenin bitmediğini açıkla.
- [x] Üç modelin aynı etkin girdilerini cache özetleriyle tekrar doğrula;
  gerçek kapı zili örneği ve PPO/Greedy gecikme/enerji tablosunu rapora ekle.
- [x] Sade mimari ve güncel raporun Markdown/Word eşliği, tek şekli ve kanıt
  dosyaları doğrulandı. Üç üretim dosyası Ruff/strict mypy'dan geçti; araştırma
  sözleşmesi ve ortak offloading girdileri için 25 odak test geçti. Yeni
  performans deneyi yapılmadı; geçmiş sayısal sonuçlar değiştirilmedi.
- [ ] Resmî kapsamı tamamlamak için kaynak tahsisi değişkenlerini, kapasite
  kısıtlarını ve PPO/Greedy teşhis protokolünü uygula; sonra ana insan etiketlemesi
  ve aynı nihai veri üzerindeki ortak karşılaştırmayı tamamla.

## 04.12.2026 — Güncel mimari şemaları ve Markdown/Word eşliği

- [x] Uygulanan MaskablePPO/çıkarıcı ayrımını, etkin alanları, ortak fizik
  çekirdeğini ve insan referansının ölçümdeki yerini Türkçe şemayla açıkla.
- [x] Çıkarıcı eğitimi/PPO eğitimi/değerlendirme ayrımını ikinci şemada göster;
  danışman raporunun Bölüm 3'ünü güncelle, Word'ü Markdown'dan üret ve eşliği
  doğrula. İki şema PNG/SVG olarak `docs/advisor_assets/` altında, açıklama
  `docs/OFFLOADING_ARCHITECTURE.md` içindedir. Üç kaynak dosyasının Ruff/strict
  mypy kontrolü, Word metin eşliği ve yedi gömülü şekil kontrolü geçti.
  Bu işte yeni eğitim veya performans ölçümü yapılmadı.

## 02.12.2026 — Yeni Qwen ile ortak offloading ve danışman raporu

- [x] Eski offloading cache'lerinden ayrı, aynı 59 insan referansını ve güncel
  TF-IDF/frozen E5/fine-tuned E5/tam Qwen QLoRA tahminlerini kullanan bağlantıyı kur.
- [x] Eksik yerel fiziksel havuzu sabit SHA-256'lı UCI/BUPT/EUA kaynaklarından
  aynı yükleyiciyle yeniden üret; NEP aggregate profilini koru. Ham veri Git dışında.
- [x] Ortak karar dönüşümünü denetle: kalibre edilmemiş confidence özelliği sabit;
  sayısal eşikler 12 ondalıkla normalleştirilir. Ham etiketler değiştirilmez.
  Etkin alanlar ve kullanılmayan alanlar açık kaydedildi; üç öğrenen yöntemin
  etkin karar girdilerinin aynı olduğu bulundu.
- [x] Bilgi sızıntısı, fiziksel eşleştirme, cache bütünlüğü ve seed birleştirme
  kontrolleri: 17 odak test geçti. Kısa teknik uçtan uca deneme tamamlandı.
- [x] Beş PPO tohumu × üç karar koşulu × temiz/gürültülü önizleme: 30 politika
  eğitimi tamamlandı. Aynı tohum/koşul içinde bütün çıkarıcılar aynı ağırlıkları
  ve aynı 60 fiziksel değerlendirme bölümünü kullandı. `paired_20261202`
  sonuçları tamlık, fiziksel eşleştirme ve kaynak özetleriyle doğrulandı.
- [x] Eşleştirilmiş sonuçlar, Holm düzeltmesi, etkin alanlar ve canlı çıkarımın
  gecikme alt sınırı raporlandı. Danışmanın MD/DOCX raporuna hedef–durum–eksik
  ve dokuz çalışmanın veri/yöntem farkları eklendi. 321 test geçti; yeni kaynaklar
  Ruff ve strict mypy'dan geçti. Word metin eşliği ve yedi gömülü şekil doğrulandı.
  Kanıt: `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md`.

## 02.12.2026 — Pilot hakem kararı ve küçük model denemesi

- [x] Bağımsız A/B pilot teslimlerini doğrula ve özgün dosyaları koru: kişi başı
  40 görev; alan uyumu 303/320, tam görev uyumu 26/40. Ham uyum raporu değişmedi.
- [x] Ayrı insan hakemin ikinci teslimini kaynak dosyalara bağla: 17 alan farkı
  çözüldü. 40 kayıtlık semantik pilot referansı ayrı üretildi; gerekçelerin
  verilmediği ve doğallığın hakemle çözülmediği sınırlamaları korundu.
- [x] Pilot sonrası gizlilik/sayısal sınıf açıklamalarını kılavuza ekle.
- [x] Mevcut ana paketten küçük deneme hazırla: kişi başı 96 görev; 64 validation
  (32 cihazın hepsi), 32 train denetimi; 48 kalıp ve 48 doğal ifade. Test kaydı yok.
  İki kişiye aynı görevler farklı sırada gösterilir; tamamlananlar ana pakette
  yeniden kullanılacaktır. Bu, pilotun kappa kapısının geçtiği iddiası değildir.
- [x] Küçük paketin A/B teslimlerini kaydet ve doğrula: kişi başı 96 görev;
  768 alan kararının 761'i aynı, 89 görevde bütün alanlar aynı. Ham dosyalar korundu.
- [x] İki kişinin de doğal değil dediği 5 doğal validation ifadesini model
  değerlendirmesi için dışlama listesine al. Uygun validation metni 59 kaldı;
  32 cihazın tamamı ve 32 train denetimi korunuyor. Ham metinler silinmedi.
- [x] Yedi görevdeki yedi alan farkını ayrı hakemle çöz: 5 sektör, 1 güvenilirlik,
  1 enerji önceliği. Hakem 6 alanda A'yı, 1 alanda B'yi seçti. Özgün teslim
  `annotation/preflight/submissions/adjudicator_1.preflight.jsonl` içinde saklandı.
- [x] Kaynak özetlerine bağlı 96 kayıtlık küçük deneme referansını oluştur;
  değerlendirmeye uygun 59 validation ve 32 train denetimini ayrı rollerle bağla.
  32 denetim kaydındaki semantik hedefler inşa etiketleriyle aynı; bu sonuç
  4.311 eğitim kaydının tamamının insan doğrulaması olduğu anlamına gelmez.
- [x] Ortak model girdisi manifestini TF-IDF/E5 ve Qwen eğitim/ölçüm kodlarına bağla.
  Tek loader 4.311 train, 59 insan referanslı validation ve 32 cihazı checksum ve
  split denetimiyle bağlar. Qwen SFT ve inference prompt'u aynı; son eksik
  gradient-accumulation grubu da eğitime katılır. Smoke adaptörleri tabloya giremez.
- [x] Eğitim metinlerinin kesilmediğini doğrula: Qwen tam prompt+cevap en fazla
  315/320 token; E5 girişleri en fazla 111/128 token. Ortak loader/QLoRA kontrolleri
  için toplam 37 odak test, Ruff ve 11 kaynak dosyanın strict mypy kontrolü geçti.
- [x] Tam Qwen QLoRA eğitimini tamamla: 4.311 satır × 2 epoch, 8.622 örnek geçişi,
  1.078 optimizer güncellemesi; seed 20261202, rank 8, lr 2e-4. Süre yaklaşık
  116 dakika, tepe ayrılan GPU belleği 6,39 GiB. Tam adaptör ayrı dizinde saklandı;
  bütün modellerin eğitimi ve 59 görevlik insan referanslı ölçümü tamamlandı.
- [x] Dört yöntemi aynı 4.311 eğitim / 59 insan referanslı validation satırında
  karşılaştır: Macro-F1 TF-IDF %94,60; frozen E5 %87,62; fine-tuned E5 %96,06;
  Qwen QLoRA %94,82. Qwen'in TF-IDF'e belirgin üstünlüğü gösterilemedi. Tek seed,
  32 cihaz üzerinden bootstrap; bu sonuçlar nihai test değildir. Qwen prompt-only
  ayrı koşuldur. Kaydedilen tahminlerden puanlar doğrulandı.
- [x] İnsan/inşa etiketlerinin 4 alan farkını ve yöntemlerin ortak hatalarını
  sonradan incele; etiketleri değiştirme. Büyük etiketleme yerine önce hedefli
  kılavuz/veri incelemesi önerildi. Açıklamalı rapor:
  `phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md`; evde devam:
  `docs/HOME_PC_RESUME.md`.
- [ ] Ortak sınır durumları incelendikten sonra küçük bağımsız testin ve ancak
  gerekirse büyük etiketlemenin kapsamını belirle. Yeni form başlatılmadı.

## Faz 0 — Denetim ve araştırma

- [x] Eski `task.md` ve TODO denetlendi.
- [x] `11_09_2026__chat.md` talimat değil, geçmiş bağlam olarak ayrıştırıldı.
- [x] Eski kod, ortamlar, veri hattı, semantik katman ve sonuçlar incelendi.
- [x] Eski testler çalıştırıldı: 23/23 geçti; eksik LLM/GUI bağımlılıkları kaydedildi.
- [x] AgentVNE ve yakın dönem MEC/LLM/semantic/DRL literatürü tarandı.
- [x] Açık veri setleri amaç ve eksik alanlarıyla karşılaştırıldı.
- [x] Faz 0 raporu yazıldı.

## Faz 1 — Araştırma sözleşmesi

- [x] Tez başlığını ve tek ana araştırma sorusunu dondur.
- [x] Sistem sınırını yaz: tek/çok cihaz, edge sayısı, cloud, zaman modeli.
- [x] MDP/POMDP tanımını yaz: durum, eylem, geçiş, ödül, horizon.
- [x] Birim ve sembol tablosu oluştur.
- [x] Semantik JSON Schema ve bilinmeyen/abstention politikasını oluştur.
- [x] İnsan annotasyon kılavuzu ve anlaşmazlık çözümünü yaz.
- [x] H1–H4 hipotezlerini, ana metrikleri ve istatistik planını önceden kaydet.
- [x] Trace-driven-hybrid veri rolleri, model seçim kapısı ve testbed sınırını dondur.
- [x] Faz 1 testlerini/şema doğrulamasını çalıştır ve raporla: 16/16 geçti.

## Faz 2 — Deterministik simülasyon çekirdeği

- [x] Paketleme, minimal bağımlılıklar, lint/type/test araçlarını kur.
- [x] Birimli domain tiplerini oluştur.
- [x] Kanal, gecikme, kuyruk, enerji ve başarısızlık modellerini tek çekirdekte yaz.
- [x] Gymnasium adaptörü ile event adaptörünü aynı çekirdeğe bağla.
- [x] Seed/RNG sözleşmesini uygula.
- [x] Unit, property/invariant, oracle ve parity testlerini geçir: 34/34 Faz 2 testi geçti.
- [x] Faz 2 raporunu yaz.

## Faz 3 — Veri kökeni ve split sistemi

- [x] Veri manifest şeması: URL, sürüm, lisans, checksum, statü.
- [x] Her kolon için observed/measured/derived/matched/generated/labeled etiketi.
- [x] Train-only normalizer.
- [x] Kronolojik, cihaz/istasyon ve uygulama holdout split’leri.
- [x] Duplicate ve leakage testleri.
- [x] Sentetik ve trace-driven-hybrid benchmark’ları ayrı adlandır.
- [x] Faz 3 raporunu yaz.

## Faz 4 — Semantik benchmark

- [x] Pilot Round 1 A/B/C gönderimlerini doğrula, checksum ile dondur ve A/B
  anlaşmasını C'den bağımsız hesapla: 20 görev, 160 alan, 39 A/B anlaşmazlığı.
- [x] Round 1 bulgularıyla protokolü `1.1.0` yap; confidence, sayısal kanıt,
  latency sınıfı ve execution status kalite kapılarını ekle.
- [x] A/B için eski sırayı ve birbirini tekrar etmeyen kör Round 2 paket/formlarını
  üret; Round 1 cevaplarını gizli tut.
- [x] A/B Round 2 gönderimlerini topla ve kilitle; strict alan uyumu yüzde
  83,75'e çıktı, anlaşmazlık 39'dan 26'ya düştü.
- [x] Round 2 kalite kapısını yeniden ölç: 7 kappa kontrolü başarısız ve 2 sınıf
  metriğinde örnek yetersiz; ana 240 görev bloke edildi.
- [x] Pilot cevaplarını göstermeyen yeni örneklerle hedefli annotator kalibrasyonu
  planını ve materyalini hazırla. İnsan doğrulama turu protokol `1.3.0` ile
  **bilinçli olarak iptal edildi/yerine geçti**; B/C'den yeni görev istenmeyecek,
  ana 60 kayıt tek-insan referansı olarak sınırlı raporlanacak.
- [x] Protokol `1.2.0` hazırlığını tarihsel olarak koru; insan toplama başlamadan
  `1.3.0` iş yükü düzeltmesini yap: A 60 kör görevi etiketler; B/C'den yeni görev
  istenmez, mevcut A/B/C pilot kanıtı ayrı kullanılır ve ana 60 gold sayılmaz.
- [x] Pilot cevaplarını içermeyen 20 örnekli hedefli kalibrasyon materyalini hazırla
  ve checksum ile bağla; insanın materyali okuması ve odaklı doğrulama henüz açık.
- [x] Dengeli görev-niyet corpus’unu hazırla: 240 görev, 8 domain × 30, 4 origin ×
  60 ve 180/60 aile-sızıntısız split doğrulandı. Ana 60 A tarafından etiketlenip
  checksum ile kilitlendi; kalan 180 kayıt insan doğrulamalı gösterilmeden makine
  zayıf etiketi olarak sınırlandı.
- [x] A için 60 görevlik tek kör form üret. 180 geliştirme kaydını insan doğrulamalı
  göstermeden makine zayıf etiketi olarak ayır. B/C için yeni ana-corpus formu
  üretme; mevcut pilot etiketlerini tanımlı rolleriyle koru.
- [x] Ana 60 görev için A'nın protokol 1.3.0 teslimini doğrula ve
  `single_human_reference` olarak kilitle; ek insan anketi isteme ve gold iddiası
  yapma.
- [x] Mevcut etiketçi anlaşmasını hesapla: Round 1 A/B ve A/B/C tanısal çiftleri,
  Round 2 A/B kalite kapısı sonuçları ayrı artifact'larda mevcut.
- [x] Sabit profil, rule/keyword ve TF-IDF + lojistik regresyon baselines'larını
  180 makine-zayıf geliştirme etiketiyle eğitip 60 kilitli tek-insan referansında
  ölç; değerlendirme etiketlerini eğitim/ayar amacıyla kullanma.
- [x] Küçük encoder baseline'ını aynı split ve metrik sözleşmesiyle ölç:
  donuk ve ince ayarlı multilingual-E5-small, sızıntısı giderilmiş v3'te tamamlandı.
- **Opsiyonel GPU genişletmesi:** Quadro RTX 4000 üzerinde Qwen3-4B/8B
  zero/few-shot ölçülebilir; ana kanıtı ve faz kapanışını bloke etmez.
- [x] Üç yerel baseline için schema validity, exact match, F1, calibration,
  abstention, latency/cost ölç ve tahmin/config/kod SHA-256 bağlarını üret.
- [x] Küçük encoder ve Qwen2.5-1.5B few-shot baseline için aynı metrikleri
  tamamla; Qwen3-0.6B yerel smoke yalnız teknik/uygulanabilirlik kanıtıdır.
- [x] Qwen2.5 baseline model/prompt/parser/cache sürümünü dondur.
- [x] Önceden tanımlı kalite kararlarını v3/LLM sonuçlarıyla raporla ve Faz 4
  kapanış raporunu yaz: `phase_reports/PHASE_4_SEMANTIC_BENCHMARK.md`. Bağımsız
  188 paraphrase, kapanış sonrası Faz 7 sağlamlık genişletmesidir.

## Paralel gerçek veri edinimi

- [x] BUPT commit'ini sabitle, indir, SHA-256 ve ZIP bütünlüğünü doğrula.
- [x] BUPT için privacy-minimum safe-prefix ayrıştırıcısı ve veri profili üret.
- [x] NEP erişim talebini gönder: 2026-09-14.
- [x] NEP-large/full erişimini al, artifact kimliğini ve SHA-256'yı doğrula: 2026-09-18.
- [x] NEP-large/full için tam üye CRC taramasını tamamla.
- [x] NEP-large/full için tam satır-şema/range profilini tamamla: 685.506.639
  satır tarandı; kabul politikası v1.0.0 ile 592.724.139 satır kabul, 92.782.500
  satır onarılmadan deterministik ret.
- [x] UCI MEC 859 artifact'ını indirip checksum/şema doğrula.
- [x] EUA reposunu commit SHA ile sabitleyip checksum/şema doğrula.

## Faz 5 — Baselines ve oracle

- [x] Always-local/edge/cloud, random ve valid-random; v1'de 3.840 kararda ölçüldü.
- [x] Latency/energy/deadline-aware greedy; semantiksiz ve semantik koşulları ölçüldü.
- [x] Küçük exhaustive oracle ve parity doğrulaması simülasyon çekirdeğinde mevcut.
- [x] Baskın eylem/collapse ve oracle çeşitlilik testleri mevcut; semantiksiz PPO'nun
  `edge_0` çöküşü v1 raporunda açıkça gösterildi.
- [x] Nihai NEP-v2 üzerinde reward bileşeni ve sensitivity tablosunu tamamla.
- [x] NEP-v2 sonrası resmî Faz 5 kapanış raporunu yaz. v1 ara kanıtı
  `phase_reports/OFFLOADING_RESULTS_V1.md` içinde tamamdır.

## Faz 6 — PPO ve semantik ablation

- [x] PPO-MLP semantiksiz ana baseline; v1'de 5 tohumla tamamlandı.
- [x] PPO + rule semantiği; kanonik ve paraphrase koşulları tamamlandı.
- [x] PPO + küçük sınıflandırıcı semantiği; TF-IDF ve E5 koşulları tamamlandı.
- [x] PPO + LLM semantiği. Qwen2.5'in 188 bağımsız paraphrase tahmin cache'i
  NEP-v2 içinde aynı olaylarda greedy/PPO ile değerlendirildi; küçük Qwen
  TF-IDF/E5'i geçmedi ve bu negatif sonuç açıkça raporlandı.
- [x] PPO + tek-insan referansı semantiği; `oracle` değil erişilebilir semantik
  üst sınır olarak adlandırıldı.
- [x] Aynı episode seed'leriyle 5 eğitim tohumu; nihai ana koşullar için 10 tohum
  kaynak bütçesine bağlı genişletmedir.
- [x] Collapse ve karar overhead testleri; ayrıntılı reward sensitivity NEP-v2'de açık.
- [x] v1 için CI, paired bootstrap ve etki farkları üretildi.
- [x] Confidence calibration/fallback eşiklerini yalnız development/calibration
  verisinde dondur; ECE/Brier ve güvenlik–başarı trade-off'unu yeniden ölç.
- [x] Exact-preview ve `sigma=0.5` noisy-preview altında greedy–PPO karşılaştırmasını
  aynı bilgi/seed sözleşmesiyle tamamla.
- [x] Nihai sistem tablosuna p50/p99, queue wait, throughput/drop, total ve
  per-success energy, fairness, action entropy/collapse ve decision overhead ekle.
- [x] Holm düzeltmeli NEP-v2 sonuçlarıyla resmî Faz 6 kapanış raporunu yaz:
  `phase_reports/PHASE_6_PPO_SEMANTIC_ABLATION_NEP_V2.md`.

## Faz 7 — İz güdümlü genelleme

- [x] Bağımsız 188 paraphrase üzerinde constant/rule/TF-IDF/E5/Qwen2.5 ortak
  semantik tablosunu ve uçtan uca etkiyi üret. Fine-tuned E5'in independent
  checkpoint'i bulunmadığı için bu eksik hücre sınırlama olarak raporlandı.
- [x] Zaman/entity/application-proxy/domain-shift değerlendirmeleri: BUPT
  kronolojik split bütün koşullarda; EUA 80/20 disjoint entity split ve iki-domain
  holdout yeni 5-seed retraining ile tamamlandı. Application sonucu yalnız
  disjoint scenario/paraphrase-family proxy'sidir, deployed application-ID değildir.
- [x] Kaynak katmanı ablation’ları: frozen `v2_nep` checkpoint'leriyle NEP, UCI
  compute heterogeneity, BUPT workload variability ve EUA topology variability
  evaluation counterfactual'ları tamamlandı; retraining sensitivity değildir.
- [x] Synthetic ↔ trace-driven yön tutarlılığı: H1/H2 yönü NEP-v2 katmanında
  korundu (H6 desteklendi).
- [x] Gerçek/sentetik/trace-driven-hybrid terminoloji kontrolü danışman belgesi ve
  v1 raporunda tamamlandı; simülasyon testbed olarak sunulmuyor.
- [x] Faz 7 raporu: `phase_reports/PHASE_7_GENERALIZATION_RESULTS.md`; entity ve
  domain ayrıntı tabloları ayrı raporlarda verilmiştir.

## Faz 8 — Gerekçeli ileri mimari (koşullu; aktif backlog değil)

- Değişken topoloji gerçekten gerekirse adil GNN-PPO açılır.
- Gizli durum kanıtlanırsa recurrent PPO açılır.
- Bölünebilir görevler doğrulanırsa partial offloading ve overhead açılır.
- Resource allocation gerçekten eylem alanına girerse inner solver/hibrit eylem açılır.
- Hiçbiri mevcut makale/tez çekirdeğinin tamamlanma koşulu değildir; açılırsa her
  özellik için ayrı ablation ve Faz 8 raporu gerekir.

## Faz 9 — İsteğe bağlı küçük testbed/emulation (aktif backlog değil)

Bu faz çekirdek tez kabul koşulu değildir. Yapılmazsa sonuçlar sentetik ve trace-driven-hybrid simülasyon olarak sınırlandırılır.

- Yapılmasına karar verilirse donanım/ağ envanteri, ortak zamanlı telemetri,
  ölçülmüş service/queue/network/energy, sim-to-real/OOD, ham log/manifest ve Faz 9
  raporu birlikte üretilir.

## Faz 10 — Tez ve yeniden üretilebilirlik

- [x] Sonuç tabloları/figürleri dondur.
- [x] Config, code version, data checksum ve seed bağını doğrula.
- [x] Advisor belgesinde yazılmış threats to validity, negative results ve
  limitations bölümünü nihai makale/tez metnine taşı ve son v2 kanıtıyla dondur.
- [x] Reproducibility paketi ve çalıştırma rehberi.
- **Opsiyonel demo:** GUI yalnız danışman/yayın demosu istenirse bilimsel çekirdekten
  ayrı tamamlanır; tez sonuçlarını bloke etmez.
- [x] Nihai test matrisi ve Faz 10 raporu:
  `phase_reports/PHASE_10_REPRODUCIBILITY_AND_QUALITY.md`.

## Kalan işler

**Current-PC publication core tamamlandı:** Faz 4–7 kanıtları, danışman MD/DOCX,
sonuç/figür/config–code–data–seed dondurması, read-only publication verification ve
nihai kalite kapısı tamamlandı; publication core `03dee8e` commit'iyle version
control altında donduruldu. Quadro Qwen3-4B/8B, 10-seed
genişletmesi, GNN/recurrent/partial offloading ve testbed ana yolu bloke etmeyen
opsiyonel veya koşullu işlerdir.
