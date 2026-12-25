# Quadro — nihai tez, benchmark, sunum ve yayın çalışma listesi

**Başlangıç:** 25 Aralık 2026. **Etkin çalışma listesi:** Bu dosya. Önceki fazlar `task.md` altında tarihsel kanıt olarak korunur.

**Resmî tez başlığı:** Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi.

## Nihai hedef ve seçilen araştırma hipotezi

Türkçe doğal dildeki görev ve politika gereksinimlerinden, yürütmenin aşamalarını, veri durumunu ve koşula bağlı izinlerini ifade eden bir sözleşme çıkaran, doğrulanmış çalışma zamanı durumuna göre geçerli eylemleri belirleyen, ortak CPU kapasitesi altında aşama, hedef ve kaynak miktarını seçen MEC framework'ü geliştireceğiz. Aynı fiziksel koşullarda doğru gereksinim, küçük modeller ve Qwen ile; güçlü sezgisel, optimizasyon ve öğrenen rakiplerle deneysel olarak kıyaslayacağız. Dinamik CPU tahsisi resmî kapsamdaki ilk somut kaynak tahsisi değişkenidir. Bant genişliği kapasitesinin fizik modeli içinde yer alması gerekir; miktarının ayrıca öğrenen eylem olarak seçilmesi, CPU prototipi ve deney ihtiyacıyla değerlendirilecek.

Özgünlük için dar araştırma sorumuz şudur. **Doğal dilden derlenen, doğrulanmış veri durumuna bağlı değişen yürütme izinleri, çok aşamalı MEC görevlerinde ortak kapasite altında hedef ve CPU seçimine bağlandığında gerçek gereksinimleri karşılayan iş akışı başarısını artırıyor mu?**

Bu hipotez henüz doğrulanmadı. Örneğin “Ham görüntü cihazda kalır. Kimlik kaldırma dönüşümünün sonucu doğrulanınca yalnız izinli çıktı buluta gidebilir. Tüm iş 500 ms içinde tamamlanmalıdır.” Bu istekte ön işlem, doğrulama ve analiz aşamaları, doğrulamanın başarısı/başarısızlığı, verinin hangi hedefe çıkabileceği ve ortak zaman bütçesi birbirine bağlıdır. Bir dönüşümün belirtilmiş olması veya algoritmanın adının anonimleştirme olması gerçek veri mahremiyetini garanti etmez. Simülasyonda doğrulama olayının tanımı, güvenilirliği, yanlış onay/başarısızlık varsayımı ve ölçüm sınırı açıkça yazılacak.

**Mevcut temel kanıt:** 4.311 otomatik etiketli eğitim ve 59 insan referanslı geliştirme metninde QLoRA/Qwen, TF-IDF ve eğitilmiş E5 etkin karar girdileri eşit. Referans semantik PPO, semantiksiz PPO'yu temiz/gürültülü koşullarda +9,79/+9,59 yüzde puan geçti. PPO–Greedy üstünlüğü desteklenmedi. Bu nedenle yeni eğitimin gerekçesi yeni karar probleminin ve sözleşmenin öğrenilebilirliğini sınamak olacaktır.

## Hızlı ilerleme sırası

### Deney ölçeği ve veri yeterliliği — 25.12.2026 kullanıcı kararı

Kullanıcı, bu ve sonraki çalışmalarda eğitim, ablation ve benchmarking için kapsamlı veri ve senaryo kullanılmasını istedi. Her adımın amacı ve sonucu önce anlaşılır biçimde açıklanacak. PowerPoint ve LaTeX güncellemesi kullanıcının sonraki açık talebine bağlıdır. İlerleme bu dosyada tutulur.

- Küçük elle hesaplanan örnekler fizik ve kod doğruluğunu kontrol eder. Performans, genelleme ve yöntem katkısı sonuçları kapsamlı deneyle değerlendirilecek. Mevcut iki işli CPU örneği ve 20 bölümlük PPO smoke bu kapsamlı deneyin kabulünü karşılamıyor. Önceki Q2–Q4 işaretleri ilk teknik uygulamayı gösterir.
- Her çalıştırma öncesi eğitim/geliştirme/test metinleri, benzersiz aileler, cihaz grupları, fiziksel bölümler, bölüm başına işler, eğitim tohumları ve tekrarların sayısı yazılacak. Aynı metni veya senaryoyu tekrarlamak bağımsız örnek sayısını artırmaz. Farklı yöntem ve ablation koşullarının sayısı veri miktarı yerine kullanılamaz.
- Veri azsa kapsam açığı açıkça belirtilecek ve uygun üretim yapılacak. Fiziksel senaryo üretimi kapasite, iş yükü, geliş yoğunluğu, deadline, bağlantı ve arızayı çeşitlendirecek. Metin üretimi koşul, olumsuzluk, aşama, izin ve sayısal sınır çeşitliliğini kapsayacak. Sentetik etiket, insan referansı ve gerçek iz kaynakları kendi köken bilgileriyle kaydedilecek. Bir aileden türeyen metinler aynı split'te kalacak.
- Literatür incelemesinde her yakın çalışmanın eğitim/değerlendirme hacmi, bağımsız örnek birimi, tekrarları ve veri kökeni çıkarılacak. Kendi deney ölçeğimiz bu bilgiler, hedef etki ve belirsizlik üzerinden gerekçelendirilecek. Başka yayının ham satır sayısını aşmak tek başına yeterlilik ölçütü oluşturmaz.

**Dinamik CPU için geniş deney başlangıcı.** Bu tasarım Q2'de 8.100 bölüm ve yöntem başına 113.400 işle çalıştırıldı; sonuç ve doğrulamalar Q2 uygulama kaydındadır. 2/8/32 iş, 4/8/16 GHz ortak kapasite, üç deadline sıkılığı ve üç geliş yoğunluğu seviyesi ile 81 koşul hücresi kullanıldı. İş sayısının her seviyesi 27 hücrede yer alır; toplam iş hesabı `27 × 100 × (2+8+32)` şeklindedir. İş yükü, ağ ve geliş örnekleri bölümler arasında değişir. Aynı bölümler bütün yöntemlerde eşleştirilir. Koşullu iş akışı için Q3'te ayrıca 8.100 bölüm üretildi. Exact arama küçük boyutta tutulacak; büyük boyutta uygulanabilen güçlü sezgiseller/optimizasyon kontrolleri ayrıca tamamlanacak. Bu hacimler sentetik geliştirme kanıtıdır; nihai deney yeterliliği pilot ve istatistik protokolüne bağlıdır.

**Öğrenme ve ablation ölçeği.** RL eğitimi en az beş bağımsız tohumla yürütülecek. Eğitim, politika seçimi ve değerlendirme için ayrılmış senaryo tohumları ve dağılım kayıtları kullanılacak. Eğitim bütçesi geliştirme öğrenme eğrileri ve yakın çalışmalardaki bütçelerle gerekçelendirilecek. Aynı değerlendirme bölümleri sabit/dinamik CPU ve ilgili ablation yöntemlerinde kullanılacak. Hücre başına başarı farkı, 95% güven aralığı ve ihlal oranı raporlanacak. Geliştirme pilotundan seçilen asgari anlamlı etkiye göre örneklem/güç hesabı yapılacak; yetersiz hassasiyette bölüm sayısı finalden önce artırılacak. Final örneklem ve durdurma kuralı test açılmadan sabitlenecek. İstenen sonuç çıkana kadar final veri artırma yapılmayacak.

**Yeni dil verisi ölçeği.** 48 metinlik paket kılavuz ve insan anlaşması pilotudur. Yeni koşullu çıkarıcıların eğitimi için başlangıç üretim hedefi 10.000 eğitim ve 2.000 geliştirme adayıdır. Bağımsız test için 1.000 aday hedeflenir. Bunlar kullanıcı talebine karşı önerilen planlama sayılarıdır; üretilmiş veya insan doğrulanmış veri sayısı değildir. Aile çeşitliliği, token uzunluğu, sınıf/koşul dengesi ve insan pilotu sonrası eğitim/geliştirme kapsamı kesinleştirilecek. Nihai insan test büyüklüğü hedef kritik hata hassasiyeti, grup bağımlılığı, güç hesabı ve iki etiketleyici/hakem kapasitesiyle belirlenecek. Test adayları model seçimine açılmayacak. Sentetik üretim insan etiketlemesinin yerine geçmez. Mevcut 4.311 eğitim ve 59 insan geliştirme kaydı tarihsel atomik deneyin kapsamıdır.

**Her deneyin kabul kaydı.** Planlanan ve gerçekleşen sayılar, üretilen veri manifesti/hash, benzersiz grup ve çakışma denetimi, koşul başına sonuçlar, güven aralıkları, eğitim eğrileri ve yeterlilik gerekçesi bulunacak. Bu kayıtlar olmadan geniş benchmark ve nihai hipotez kutuları kapatılmayacak.

| Sıra | Çıktı | Hesaplama | Öncelik / bağımlılık |
|---|---|---|---|
| Q0 | Makine/kanıt envanteri ve gerçek başlangıç | Quadro, kısa kontrol | İlk iş |
| Q1 | Dar yöntem tanımı ve yeni deney sözleşmesi | CPU | Q0, yakın literatür |
| Q2 | Paylaşılan CPU ve dinamik tahsis prototipi | CPU | Q1 |
| Q3 | Koşullu şema, veri durumu, maskeler, iş akışı | CPU | Q1–Q2 |
| Q4 | Güçlü rakipler ve küçük teknik deney | CPU | Q2–Q3 |
| Q5 | Veri/insan pilotu ve nihai test planı | CPU + etiketleyiciler, GPU yalnız ihtiyaç halinde | Q1–Q4; hazırlığı Q2 ile birlikte |
| Q6 | Çıkarıcı eğitimi ve semantik kıyas | CPU + Quadro | Şema/etiket protokolü sabit, Q4–Q5 |
| Q7 | RL geliştirme ve kontrollü benchmark | CPU (gerekirse GPU profili) | Q4, Q5; Q6'nın tahminleriyle bağlantı |
| Q8 | Bağımsız nihai deney, istatistik, literatür benchmark | CPU + Quadro | Q5–Q7, yöntemler donduruldu |
| Q9 | Danışman sunumu ve prova | CPU | Q8 kanıtları |
| Q10 | LaTeX makale, PDF, kaynakça ve tekrar üretme | CPU | Q8–Q9 |

GPU makinesinde bulunmak bütün işleri GPU'da çalıştırmak anlamına gelmez. 8 GB Quadro RTX 4000 ile önceki 4-bit Qwen3-8B QLoRA çalıştı (yaklaşık 116 dakika, 6,39 GiB tepe ayrılmış bellek). Yeni yapıdaki daha uzun girdiler ve çıktılar yeni bellek/uzunluk denetimi gerektirir. Büyük eğitim ve tam benchmark öncesinde küçük doğrulama yapılır. Her kontrol bittiğinde kanıt yolu ve gerçek sonuç bu listeye veya ilgili `phase_reports/` raporuna yazılır. Süre tahminleri makine, veri ve insan etiketleme kapasitesi görülünce netleştirilir.

## Q0 — Quadro'ya geçiş ve mevcut çalışmanın korunması

- [x] Bu depoyu Quadro'da aç. `git status --short`, `git log -5 --oneline` ile hangi sürümde olduğunu belirle. Ev bilgisayarındaki 25 Aralık belge paketini aktar; mevcut yerel çalışma üzerine körlemesine yazma. Çalışma kodu için evde son görülen taban `d6f5f05` idi. Commit veya push ancak kullanıcının açık istemiyle yapılır.
- [x] `nvidia-smi`, Python, CUDA'lı PyTorch, PEFT, bitsandbytes, transformers, CPU/RAM/disk ve mevcut `.venv` durumunu doğrula. Çalışan CUDA ortamına toplu CPU paket kurulumu yapma. GPU kullanımını küçük `torch.cuda` denemesiyle kontrol et.
- [x] Qwen taban snapshot `b968826d9c46dd6066d109eabc6255188de91218`, görev adaptörü `models/adapters/Qwen3-8B_semantic_expanded_v2_4bit_preflight_full_20261202/`, E5 snapshot `0e60b8d9d2166d80387f86e3b48ec9ced55f4d15` ve checkpoint'lerin gerçekten varlığını/hash bağını kontrol et. Model ağırlıklarını Git'e koyma. Eski 16 örneklik smoke adaptörünü tam eğitimle karıştırma.
- [x] Fiziksel kaynak arşivlerini, `artifacts/preflight_offloading/physical_pools.pkl` ve manifesti (varsa) kontrol et. Havuz yoksa kaydedilmiş UCI/BUPT/EUA/NEP kaynakları ve aynı üreticiyle restore et; hash/provenance denetimi yap. Eski tahmin ve sonuç CSV/JSON'larını düşük maliyetli yeniden üretme kontrolüyle doğrula.
- [x] Kayıtlı 2 Aralık semantik/offloading sonuçlarını ve 4 Aralık etkin sözleşme denetimini güncel proje koduna bağla. Tarihsel baseline'ları yeni deneyden ayrı tut. Yeni koşul için ayrı config, checkpoint ve çıktı dizini açacak tasarımı hazırla.

**Q0 gerçekleşen kontrol (25.12.2026).** Başlangıç `0139bd1`, temiz `main`. Quadro RTX 4000 8 GiB, sürücü 573.42, Xeon Silver 4214R/48 mantıksal işlemci, 95,71 GiB RAM ve 63,55 GiB boş disk. Python 3.12.0, torch 2.7.1+cu118, transformers 5.24.0, PEFT 0.22.0, bitsandbytes 0.50.2, sb3-contrib 2.9.2. CUDA tensör toplamı 2.0. Qwen/E5 snapshot config hash'leri kayıtla eşleşti, beş Qwen shard ve E5 ağırlığı mevcut. Tam Qwen adaptörünün altı dosya hash'i ve üç ham arşiv ile fizik havuzu SHA-256 değerleri eşleşti. 30 PPO ZIP bütünlük ve manifest sözleşmesi/timestep (151.552) kontrolünden geçti; bütün taban ağırlıklarının içerik hash'i yeniden hesaplanmadı. Altı modelin 59 referanstaki metrikleri ve cache bağlantısı yeniden hesaplanarak doğrulandı, 4 Aralık kaynak hash'lerinin 9'u eşleşti. 52 odak test geçti. Yeni prototip çıktıları `artifacts/workflow_v1/` altında; eski deneylerin dosyaları korunuyor.

**Kabul:** GPU ve eski artifact durumu raporlanmış, eğitim ortamı korunmuş, son kanıtlar okunabiliyor. Bu aşamada yeniden Qwen/PPO eğitimi gerekmiyor.

## Q1 — Bilimsel protokol, dar kapsam ve yakın öncüller

- [x] Yeni yöntem için tek problem tanımı ve değişkenleri yaz. Görev akışı, veri türü/durumu, aşama bağımlılığı, ortak deadline, izin koşulu, dönüşüm doğrulaması, güvenilirlik/kalite, kaynak kapasitesi ve optimizasyon hedefi. Hangi varsayım ölçülen, türetilen veya simüle edilen olarak kaydedilsin belirle.
- [ ] STEPS, UGQP, LeDRL, EdgeIntent, Deadline-Aware (10 Aralık), SecFaaS2Fog, bilgi akışında başarılı dönüşümle güvenlik bağlamı değişimi ve 2019 anonimleştirmeli hibrit cloud zamanlama patentini yöntem/denklem/durum/eylem/optimizasyon açısından karşılaştır. UGQP'nin tam metni ve Applied Soft Computing Ocak 2027 sayılı yakın çalışmanın tam yöntem ayrıntısını bulmaya çalış. Kaynak sürümü, erişilen bölüm ve açık kalan soruları kaydet. 25 Aralık aramaları mevcut notta kayıtlı; yeni protokol dondurulmadan taramayı yeniden güncelle.
- [x] CPU payı için ilk prototipte sabit kapasite birimleri kullan; ayrı adım seçimi, gerçek iş yükü, aktarım ve bekleme süreleri ile anlamı belirle. Görev bazlı enerji önceliği semantiğe dahil edilecekse bunun ödül veya kısıt karşılığını açıkça tanımla. Güvenilirlik ve doğruluk eşiklerini eski fizik ile tutarlı tut. Bölünebilirlik/partial offloading, GNN ve bant tahsisini ayrı hipotez olmadan otomatik genişletme.
- [ ] Ön kayıtlı RQ/H'leri ve birincil metrikleri tanımla; pilot verisinde minimum anlamlı fark ve ihlal toleransını belirleyip nihai testten önce kaydet. Güçlü rakibe üstünlük zorunlu bir beklenen sonuç gibi yazılmasın. Hipotez desteklenmezse etki/CI ve nedenini raporla.

**Hipotez taslağı (Q1'de dondurulacak):**

| H | Kıyas | Kanıtlanacak etki |
|---|---|---|
| H1 | Koşullu gerçek sözleşme vs semantiksiz/katı/gevşek statik sözleşme; aynı karar mekanizması | Kısıt uyumu ve iş akışı başarısı, statik katıda fırsat kaybı, gevşekte ihlal |
| H2 | Dinamik CPU ve sabit/eşit tahsis, aynı izin/karar bilgisi | Kapasite altında görev başarısı, gecikme ve enerji; kaynak kullanımında anlamlı fark |
| H3 | Durum ve koşulu bilen MaskablePPO vs aynı bilgi/eylemli Greedy ve küçük exact/DP | Yoğunluk ve bağımlılık arttığında öğrenenin ek değeri ve optimalite farkı |
| H4 | Qwen, TF-IDF, E5, kural ve insan referansı; aynı sözleşme ve dondurulmuş politika | Etkin alan/koşul hatası, gerçek iş akışı başarısı ve canlı yorumlama bedeli |
| H5 | Doğrulama başarısızlığı, izin belirsizliği, görülmemiş gruplar/yük ve gürültü | Gerçek ihlal ve görev başarısının shift ve hata altında davranışı |

**Kabul:** Uygulanacak problem, doğrudan ve yakın öncüller, başarı tanımı, baselines, ölçütler, bilgi erişimi ve test izolasyonu yazılı. Ön çalışma için hipotezler taslak, nihai test öncesi kilitli protokol olacak.

### Q1 - 25.12.2026


25.12.2026. Q1 geliştirme protokolü. Nihai hipotez, örneklem büyüklüğü ve etki eşiği insan pilotundan sonra, bağımsız test açılmadan önce kilitlenecektir.

#### Araştırma sorusu

Doğrulanmış veri durumuna bağlı yürütme izinleri, çok aşamalı MEC görevlerinde ortak kapasite altında hedef ve CPU seçimine bağlandığında gerçek gereksinimleri karşılayan iş akışı başarısını artırıyor mu?

#### İlk teknik deney kapsamı

- İş akışı `i`: geliş zamanı `a_i` (s), ortak süre sınırı `D_i` (s), kaynak cihaz, sıralı 1 veya 3 aşama. Üç aşama dönüşüm, doğrulama ve analizdir. Her aşamanın iş yükü `C_ik` (cycle), giriş/çıkış boyutu (bit), temel izinli hedefler ve doğrulanmış durumdaki izinleri bulunur. İlk sürümde paralel DAG, kısmi boşaltma ve yeniden deneme yoktur.
- Veri durumu akışa özeldir. Dönüşüm bitince `transformed`, doğrulama bitince gözlenen sonuç olumluysa `verified` olur. Gerçek doğrulama ile gözlenen onay ayrı olaydır. Olumsuz onay yerel çalışmaya devam edebilir. Başarılı onay fiziksel anonimleştirme garantisi olarak yorumlanmaz.
- Eylem `(i, j, q)` hazır akış, hedef ve CPU dilimi sayısıdır. Yerel cihazın hızı sabittir; uzak hedefin hızı `q F_j / K` (cycle/s), `K=2` eşit dilimdir. Birden çok akış farklı kaynak cihazlardan aynı hedefi kullanabilir. `sum(q) <= K` koşulu bütün AD dispatch ve completion olaylarında korunur. Sabit kontrol her uzak işte tek dilim kullanır. Dinamik kontrol 1 veya 2 seçer.
- İlk prototip her uzak aşamanın rezervasyonunu yükleme, hesaplama ve dönüş bitene kadar tutar. Bu konservatif rezervasyon modeli CPU'nun ağ aktarımıyla eşzamanlı yeniden atanmasını modellemez. Her aşamanın çıktısı kaynak cihaza döner, bağlantı hızı sabittir. Tek kaynak cihazda yalnız bir akış yürütülür. Eski atomik fizik çekirdeği seçilen hızla çağrılır; aktarım, enerji, kalite, arıza formülleri tektir. Bekleyen akışın planlama kuyruğu toplam süreye dahildir; dispatch öncesi cihaz idle enerjisi bu ilk prototipte hariçtir.
- Gözlem: zaman, hazır aşama, kalan ortak deadline, gözlenen izin durumu, mevcut CPU dilimleri ve fiziksel önizleme. Gelecek doğrulama veya arıza sonuçları politikaya verilmez. Bekle bir sonraki tamamlanma/geliş olayına ilerler. İşi reddetmek terminal başarısızlıktır. Fiziksel arıza tamamlanma olayında kapasiteyi serbest bırakır.
- Birincil metrik bütün iş akışlarının oranı `S_i`: tamamlanma, gerçek izne uygunluk, `finish_i - a_i <= D_i`, belirtilmişse birikimli başarı olasılığı ve minimum aşama kalite sınırı. İhlal, başarısızlık, ortak gecikme ve cihaz enerjisi ayrı raporlanır. Aşama olasılıklarının çarpımı bağımsızlık varsayımıdır. Gecikme ve enerji SI birimlerinde tutulur. Göreve özgü enerji önceliği ilk prototipte desteklenmez.

#### Kontrollü kıyaslar

| Hipotez | Ortak koşul / değişken | Birincil çıktı |
|---|---|---|
| H1 | Aynı akış ve fizik, koşullu / katı / gevşek izin | Ortak başarı ve gerçek izin ihlali |
| H2 | Aynı izin, sabit / dinamik CPU | Başarı, süre, enerji, doluluk |
| H3 | Aynı gözlem ve geçerli eylemler, Greedy / MaskablePPO / küçük exact | Başarı farkı, optimuma uzaklık |
| H4 | Aynı şema ve dondurulmuş politika, insan / kural / TF-IDF / E5 / Qwen | Etkin sözleşme hatası, canlı çıkarım zamanı |
| H5 | Eşleştirilmiş olaylar, yanlış onay / başarısız doğrulama / yük ve grup holdout | Gerçek ihlal, başarı, gecikme |

Geliştirme örnekleri elle tasarlanmış sentetik mekanizma kontrolleridir. Geleceği bilen exact arama ayrı oracle olarak belirtilir. PPO karşılaştırması en az beş bağımsız eğitim tohumu, ortak değerlendirme olayları ve eşleştirilmiş bölümler gerektirir. Her akış paydaya dahil edilir. Nihai deney için insan referanslı kapalı test, aile/grup izolasyonu, önceden seçilmiş minimum anlamlı başarı farkı ve ihlal toleransı, bölüm bootstrap güven aralığı ve Holm düzeltmesi gerekir. Bu değerler pilot verisi görülmeden keyfî olarak dondurulmaz.

#### Öncüller ve açık sorular (25.12.2026)

| Çalışma | Karar veya yöntem | Protokol açısından anlamı |
|---|---|---|
| [STEPS v2](https://arxiv.org/abs/2606.09537) | LLM sözleşmesi, potansiyel oyun, hedef ve CPU/bant tahsisi | Sözleşme ve tahsis birlikte mevcut. Doğrulanmış çıktı durumunda izin değişiminin ayrıntısı araştırılmalı. Erişilen kayıt v2, 15 Haziran. |
| [LeDRL v2](https://arxiv.org/abs/2605.05727v2) | Ağ/iş/yük prompt'ları, LLM strateji öncülü, attention/DRL, Jetson prototipi | LLM/DRL ortaklığı ve arıza duyarlı yerleşim öncülü. Girdi izolasyonu ve canlı maliyet ölçümü gerekli. |
| [EdgeIntent v2](https://arxiv.org/html/2609.22753v2) | Dört-sekiz alan, ortak doğrulayıcı ve admission/scheduler, 8.280 istek | Küçük model kıyası ve kontrol zamanı ölçümü doğrudan ilgili. |
| [Deadline-Aware](https://arxiv.org/html/2612.17007v1) | Qwen kontrol çıktısı, kontrol deadline'ı ve geç yanıtta fallback | Çıkarımın canlı süre bütçesine etkisi yakın öncül. |
| [SecFaaS2Fog](https://doi.org/10.3390/electronics12061332) | Deklaratif fonksiyon yerleşimi ve bilgi akışı güvenlik denetimi | Güvenli aşama yerleşimi mevcut. Gerçek veri doğrulamasıyla çevrimiçi tahsis bağlantısı ayrıca sınanmalı. |
| [PWHSA (2024)](https://doi.org/10.1016/j.jpdc.2024.104882) | Çok gizlilik seviyeli iş akışı için üç katmanda heuristic yerleşim ve kaynak kiralama, deadline/bant kısıtları | Güçlü workflow rakibi; privacy ve iş akışı beraberliği özgünlük için yetersiz. Yayıncı özeti, giriş ve DOI doğrulandı. |
| [UGQP](https://www.nature.com/articles/s41598-026-78117-w) | DAG, GNN, PPO ve risk/izin, Qwen3/vLLM prototipi | Yayıncı arama sonucu 28 Ekim kabul edilmiş sürümü ve routing yöntemini doğruladı. Tam metin doğrudan açılamadı. İzin durumunun geçişi ve CPU değişkeni belirsiz. |
| [Semantic-aware resource orchestration](https://www.sciencedirect.com/science/article/abs/pii/S1568494626021484) | Semantik çok kaynaklı giriş ve orkestrasyon, tıbbi görüntüleme üretim uygulaması | Yayıncı özeti erişildi; Ocak 2027 sayısı ve 116700 makale numarası doğrulandı. Tam yöntem DOI üzerinden açılamadı. Özgünlük kararı açık. |
| [IFC bağlam değişimi](https://tfjmp.org/publications/2016/ic2e.pdf), [2019 patent](https://patents.google.com/patent/US10242209B2/en) | Önceki taramada güvenlik bağlamı değişimi ve anonimleştirmeli görev zamanlama | Başarılı dönüşüm sonrası erişim izni fikrinin öncülleri. |

Literatür kayıtlarının ölçek ve skorları bu prototip skorlarıyla doğrudan kıyaslanamaz. Açık erişim soruları ve aynı ortamda uygulama kıyası Q8 öncesinde kapanmalıdır. Kaynaklar ilk deney için yöntemin sınırını belirler; bir yenilik garantisi sağlamaz.

## Q2 — Dinamik CPU tahsisini uygulama ve fiziksel doğrulama

- [x] Mevcut `src/task_offloading/sim/core.py`, `domain/models.py`, `env/`, `policies.py` ve testleri inceleyip hangi bileşenlerin yeniden kullanılacağını belirle. Eski atomik deneyin davranışını koruyacak ayrı deney modu veya açık sürümleme uygula. Ortak fizik çekirdeği kaynak/karar kontrolünü bütün yöntemler için sağlar.
- [x] CPU tahsis değişkenini (örneğin `f[i,j]`, görev/aşama i için sunucu j'deki işlem hızı) eyleme bağla. İşlem süresi iş yükü/ayrılmış hızla değişir. Birden çok görev aynı sunucunun kapasitesini paylaşır: her anda `sum_i f[i,j] <= F[j]`. Tahsis ayrılınca/iş bitince/arıza olunca kapasite geri bırakılır; yeniden deneme veya kısmi başarısızlık kaynak sızıntısı yaratmaz.
- [x] Eşzamanlı işler, kuyruk ve kapasite baskısı ekle. İlk prototip az sayıda CPU dilimi ile ayrık eylem alanında kalsın (örneğin hazır aşama, hedef, CPU miktarı; sayı/sınır geliştirme testinde belirlenir). Eylem maskesi fiziksel uygunluk, kapasite ve karar izinlerinden üretilsin; bekle/reddet seçeneklerinin gerçek maliyet ve sonuçları tanımlansın.
- [ ] Geçişler için küçük elle hesaplanabilir örnekler ve deterministik replay oluştur. Tahsis arttığında işlem süresinin uygun biçimde değiştiğini, kapasite korunumu, birden çok iş, tamamlanma, iptal/arıza ve hedef değişimi davranışını test et. Gecikme/enerji hesabı double-count yapmasın.
- [x] Sabit/eşit CPU tahsisi ve dinamik tahsis aynı fizik/eylem zemini ile karşılaştırılabilsin. Küçük CPU prototipini çalıştır ve örnek senaryo metrikleriyle teknik rapor üret.

**Kabul:** Kaynak tahsisi gerçekten fiziksel sonucu değiştirir, ortak kapasite her geçişte korunur ve önceki atomik deneylerin regresyon testleri geçer. En az iki eşzamanlı işin aynı CPU kapasitesi için yarıştığı senaryoda ölçülen sonuç gösterilir. Bu aşama için GPU gerekmez.

**Q2 uygulama kanıtı.** `src/task_offloading/sim/cpu_allocation.py`, `sim/workflow.py` ile mevcut atomik `transition` işlem hızını paya göre kullanıyor. Kapasite defteri, iki eşzamanlı iş, arıza sonrası bırakma ve reddetme kontrolü mevcut. 8 GHz sunucuda 400 Mcycle 4 GHz ile 100 ms, 8 GHz ile 50 ms. İki akışın 75/200 ms sınırlarında sabit tek dilim 1/2, dinamik dilim 2/2 başarı. İlk prototip yeniden deneme/preemption ve aktif iş iptali içermez; rezervasyon defterinde iptal kontrolü var. Aktarım boyunca CPU konservatif olarak ayrılmış kalır.

**Q2 geniş CPU geliştirme deneyi — 25.12.2026.** `scripts/run_workflow_prototype.py --cpu-benchmark --episodes-per-cell 100 --workers 4 --output artifacts/workflow_v1/cpu_benchmark_verified` ile 81 koşul ve 8.100 farklı sentetik bölüm üretildi. Koşullar 2/8/32 iş, 4/8/16 GHz, 0,9/1,8/4,0 deadline çarpanı ve 0,5/1/2 nominal CPU yüküdür. Yükler, gelişler, veri boyutları ve bağlantı hızları örneklenir. Her yöntemde aynı 113.400 görev, toplam beş yöntemde 567.000 görev değerlendirmesi bulunur. Bu toplam, 8.100 benzersiz bölümün beş yöntemle yeniden yürütülmesini ifade eder. Aşağıdaki ortalamalar 81 koşula ve her koşuldaki 100 bölüme eşit ağırlık verir.

| Görev sırası ve CPU kuralı | Ortalama bölüm başarısı (%) |
|---|---:|
| En yakın son tarih, sabit tek dilim | 34,44 |
| En yakın son tarih, uygun olduğunda iki dilimle en hızlı yürütme | 51,28 |
| En yakın son tarih, deadline'a yetecek en az dilimi seçme | 48,21 |
| Geliş sırası, sabit tek dilim | 33,46 |
| Geliş sırası, uygun olduğunda iki dilimle en hızlı yürütme | 49,03 |

Birincil eşleştirilmiş karşılaştırma en yakın son tarihte hızlı tahsis eksi sabit tahsistir. Fark +16,83 yüzde puan; koşul içinde eşleştirilmiş bölüm bootstrap (2.000 tekrar) %95 aralığı [16,43;17,23]. Bu sabit sentetik tasarımın bölüm örnekleme belirsizliğidir. Koşulların 72'sinde pozitif, 8'inde negatif, 1'inde eşit gözlenen fark var; bu sayım hücre başına anlamlılık kararı değildir. Negatif hücreler 2 iş ve 4,0 deadline çarpanındadır; farklar −0,5 ile −2,5 puan arasındadır. İş sayısı 2/8/32 olduğunda birincil fark +23,06/+16,33/+11,12 puan. Deadline'a yetecek en az dilimi seçen ek kontrolün sabit tahsise farkı +13,76 [13,37;14,13] puan. İkincil aralıklar tekil bootstrap aralıklarıdır; çoklu kıyas düzeltmesi veya nihai hipotez kabulü yapılmadı.

**Bu deneyin ölçüm sınırı.** Bir uzak sunucu, iki CPU dilimi, cihaz başına tek aşamalı bir iş, simüle edilmiş veri aktarımı ve sabit izinler kullanıldı. Hızlı tahsis kuralı her dispatch'te eldeki iki dilimi birlikte kullanır; sıra ve tahsis kurallarının ortak fizik üzerindeki etkisi ölçülür. Gerekene göre tek/iki dilim seçen ayrı kontrol de vardır. CPU ağ aktarımı boyunca rezerve kalır; utilization rezervasyon doluluğudur. Dispatch öncesi bekleme enerjisi hariçtir. Arıza kapalıdır; tamamlanan işlerde başarıyı deadline belirler. Bu çalışma CPU mekanizmasının sentetik geliştirme karşılaştırmasıdır. Koşullu izinler, yeni metin çıkarımı, PPO eğitimi, gerçek izlere uyarlama ve bağımsız insanlı nihai deney sonraki işlerde değerlendirilecek. 8.100 sayısı bu diğer kapsamların kabulünü kapatmaz.

Görev sayısıyla ağırlıklandırılan toplam başarı sabit EDF için %26,91, hızlı tahsisli EDF için %39,59'dur. Yukarıdaki eşit koşul ağırlıklı ortalama, 32 işli koşulların toplamı tek başına belirlemesini önler. İki özetin ağırlıklandırması açık kaydedilmiştir.

Sonuçlar, koşul başına girdiler, görev bazlı çıktılar, kaynak SHA-256 değerleri ve örnekleme ayarları aynı yerel deney klasöründedir. Doğrulama 81 dosyanın ve kaynak kodunun hash'lerini, 8.100 farklı senaryoyu, 40.500 yöntem/bölüm kaydını, 567.000 görev sonucunu ve tam paydayı kontrol etti. On beş seçilmiş yöntem/bölüm yeniden yürütüldü, görev bazlı sonuçlar birebir eşleşti. Deney tekrarında eşleştirilmiş istatistikler aynı çıktı. Kapasite sınırı ve son olayda kaynak bırakma her bölümün yürütülmesinde kontrol edildi. 45 fizik/iş akışı testi ve ilgili Ruff kontrolleri geçti; deney betiği Python 3.12 ile strict mypy denetiminden geçti. Yeni büyük çıktılar `artifacts/` altında yerel tutulur.

## Q3 — Koşullu semantik sözleşme ve yürütme durumu

- [x] Yeni sözleşmenin JSON/typed şemasını tasarla. Görev/akış kimliği, aşama ve bağımlılıklar, veri durumu, yürütme izni ve izin açan açık koşul, ortak zaman sınırı, varsa güvenilirlik/kalite/enerji, belirsiz alan ve evidence. İlk sürümde sonlu, doğrulanabilir koşul dili ve küçük 2–3 aşamalı işler; desteklenmeyen koşulu açık biçimde işaretleme.
- [x] Şemayı çalışma zamanı durumuna derleyen doğrulayıcıyı uygula. Örnek koşul `raw → transformation_completed → verified` ve başarısız doğrulama. Yalnız ilgili çıktı için gözlenmiş doğrulama izni açsın; yanlış/çelişkili/eksik koşul ve yetki genişlemesi denetimi olsun. Aşamalar arasındaki veri transferi de eylem uygunluğuna bağlansın.
- [x] MDP/ortam gözlemini aşama tamamlanma, hazır görev, ilgili veri/izin durumu, kalan süre ve ortak CPU/bağlantı durumuyla genişlet. Yeni eylem (aşama, hedef, CPU) fizik çekirdeğini çağırır. Belirsiz veya gözlenmemiş gelecekteki doğrulama sonucu politikaya verilmez.
- [x] Referans gereksinim ile tahminin etkisini ayır. Karar maskesi tahmin/gerçek çalışma durumu üzerinden, gerçek ihlal hesabı bağımsız referans ve olay üzerinden yapılır. Doğru sözleşme ile koşul/kapasite ihlali yapılamadığını küçük örneklerde test et; yanlış çıkarım veya yanlış doğrulama onayı altında gerçek ihlali ayrıca ölç. Başarısız veya süresi dolmuş akışı sonuçlardan çıkarma.
- [x] Statik katı izin, statik gevşek izin ve koşullu izin aynı görev dizisine uygulanabilsin. Gerçek ihtiyaç değişirse en sıkı izinli çözümün fırsat kaybettiğini ve gevşek çözümün ihlal üretebildiğini küçük senaryo ile göster. Bu örnek temsil gereksinimi kanıtı olarak raporlanır.

**Kabul:** Şema/derleyici çalışır, doğru ve başarısız doğrulamada maskeler beklenen eylemleri verir, son tarih bütün akış üzerinden ölçülür, hiçbir izin durumu gizli geleceği kullanmaz. Kayıtlı küçük örnek ve testler var. Bu aşamada Qwen yeniden eğitimi gerekmiyor.

**Q3 uygulama kanıtı.** `semantic/workflow_contract.py` sonlu typed sözleşme, evidence ve unknown/conflict/unsupported çekimserliği içerir; `sim/workflow.py` akışa özgü gözlenen ve gerçek veri durumunu ayırır; `env/workflow.py` sabit slotlu Gymnasium gözlem/maske ve ortak başarı ödülünü bağlar. Referans dışı izin tahmini ve yanlış onay gerçek ihlal oluşturabilir. Pilot sonrasında şema genişliği ve parser/model çıktı eşlemesi doğrulanacak.

**Q3 geniş koşullu iş akışı deneyi — 25.12.2026.** `scripts/run_conditional_workflow_benchmark.py --episodes-per-cell 100 --workers 8` çalıştırıldı. Kayıtlar `artifacts/workflow_v1/conditional_benchmark/` altında. 2/8/32 akış × 4/8/16 GHz × 0,9/1,8/4 deadline çarpanı × 3 doğrulayıcı durumu = 81 hücre. Her hücrede 100 bağımsız üretilmiş bölüm, toplam 8.100 yeni senaryo ve yöntem başına 113.400 üç aşamalı akış. Altı koşulda toplam 680.400 akış değerlendirmesi ve 2.041.200 aşama dispatch'i var. Aynı 113.400 akışın altı koşuldaki tekrarları toplam değerlendirme sayısına dahildir. Doğal dil modeli ve yeni PPO eğitimi bu deneyin kapsamında bulunmaz.

Her akışta dönüşüm ve doğrulama cihazda, analiz cihazda veya izin varsa bulutta çalışır. Aynı EDF ve fiziksel önizleme kullanılır. Statik katı bütün aşamalarda yereli zorunlu tutar; statik gevşek analizde gözlenen onaya bakmadan buluta izin verir; koşullu izin yalnız gözlenen olumlu doğrulamada bulutu açar. Gerçek ihlal, simülatörün ayrı tuttuğu gerçek doğrulama sonucuna göre ölçülür. Sabit CPU iş başına bir dilim, dinamik hızlı kural mevcut eylemler arasından en kısa aşama süresini veren hedef ve CPU miktarını seçer. Bulut doluyken kural uygun yerel işi hemen başlatır; gelecekteki olay için bilinçli bekleme planlamaz.

| İzin | CPU | Eşit koşul ağırlıklı başarı (%) | Gerçek izin ihlali (%) |
|---|---|---:|---:|
| Koşullu | sabit | 49,14 | 0,65 |
| Koşullu | dinamik hızlı | 44,50 | 0,54 |
| Katı | sabit | 19,78 | 0 |
| Katı | dinamik hızlı | 19,78 | 0 |
| Gevşek | sabit | 45,57 | 12,76 |
| Gevşek | dinamik hızlı | 41,18 | 9,76 |

Birincil karşılaştırma aynı dinamik hızlı kuralda koşullu eksi katıdır. Başarı farkı +24,71 puan, %95 eşleştirilmiş bölüm bootstrap aralığı [24,43;25,01]. Koşullu eksi gevşekte başarı +3,32 [3,14;3,51], gerçek ihlal −9,22 [−9,52;−8,93] puan. Koşullu dinamik eksi koşullu sabit başarı **−4,65 [−4,91;−4,37] puan**. Her hücre ve bölüm eşit ağırlıklıdır, 2.000 tekrar kullanıldı. Aralıklar tekil, ikincil kıyaslar keşifsel; nihai hipotez veya çoklu kıyaslı kabul kararı verilmedi. Görev sayısı ağırlıklı başarı koşullu sabitte %44,98, koşullu dinamikte %41,59'dur.

Doğrulayıcı durumları elle seçilmiş stres varsayımlarıdır. `all_pass` her işi onaylar. `honest_mixed` gerçek olumlu olasılığını %75 alıp gerçeği doğru bildirir. `false_approval` aynı gerçek olumlu olasılığında, gerçek olumsuz işlerin %10'una yanlış olumlu verir. Sonuçta durum başına 37.800 akış üretildi; doğru karışık durumda 9.554 gerçek olumsuz, hatalı durumda 9.531 gerçek olumsuz ve 961 yanlış onay vardı. Bunlar gerçek bir mahremiyet doğrulayıcısının ölçülmüş hata oranları değildir. Gerçek resim işleme veya anonimlik testi çalıştırılmadı.

Doğru karışık doğrulayıcıda koşullu dinamik %43,33 başarı ve sıfır ihlal, katı %19,88 başarı ve sıfır ihlal, gevşek %38,06 başarı ve %15,05 ihlal verdi. Yanlış onay durumunda koşullu dinamikte %1,61 ihlal oluştu. Koşullu izin, doğrulayıcının yanlış onayından kaynaklanan gerçek riski tamamen ortadan kaldırmıyor.

**Negatif CPU sonucunun teşhisi.** `[8,4,1.8,all_pass]`, seed `202615260000` bölümü yeniden yürütüldü. Sabit CPU'da 5/8, dinamik hızlıda 3/8 başarı. `job02` analize 236,92 ms'de hazır oldu. Sabit tahsiste bulutta bir dilimle 382,75 ms'de biterek 425,37 ms mutlak deadline'ı karşıladı. Dinamik hızlıda önceki iş bulutun iki dilimini 249,35 ms'ye kadar tuttuğu için `job02` yerelde hemen başlatıldı ve 521,06 ms'de biterek geç kaldı. Bu tek kayıt genel bir nedensellik iddiası değildir; mevcut kuralın bilinçli bekleme yapmamasına ait doğrulanmış hata örneğidir. Sonraki güçlü baseline, yakın tamamlanmayı bekleme ile hemen yerelde çalıştırmayı aynı bilgi altında kıyaslamalıdır. Bu baseline kurulmadan PPO'nun ek faydası kabul edilmeyecek.

Deney tek bulut, iki dilim, cihaz başına bir akış ve sabit nominal analiz CPU yükü 1,0 kullanır. İş yükü, geliş zamanı, aktarım boyutu ve ağ hızı sentetik örneklenir. CPU aktarım boyunca rezerve kalır; dispatch öncesi boşta bekleme enerjisi hariçtir. Fiziksel arıza kapalıdır. Bütün aşamalar ve başarısız/ihlal içeren akışlar paydaya dahildir. Bu kayıt geliştirme deneyi olarak korunur; referans metin ve bağımsız insan testi işleri açıktır.

Doğrulama 81 çıktı ve kaynak kod hash'ini, 8.100 farklı senaryoyu, 48.600 yöntem/bölüm kaydını, 680.400 akış sonucunu ve 2.041.200 dispatch'i kontrol etti. Doğru doğrulayıcıda koşullu izin güvenliği, katıda sıfır ihlal, bütün onaylar olumluysa koşullu/gevşek görev sonuçlarının eşitliği, katıda sabit/dinamik eşitliği bütün bölümlerde sınandı. İhlal içeren akışların gerçek doğrulaması olumsuzdu; koşullu ihlallerde gözlenen onay olumluydu. On sekiz yöntem/bölüm deterministik yeniden yürütmede aynı görev sonuçlarını verdi. Kaynak defterindeki kapasite korunumu ve serbest bırakma her çalıştırmada kontrol edildi. 45 fizik/iş akışı testi, Ruff ve yeni deney betiğinin Python 3.12 strict mypy kontrolü geçti.

**Beklemeyi değerlendiren kural ve esnek süre deneyi — 25.12.2026.** Kullanıcı sonuçların geliştirilmesini ve sentetik görev sürelerinin esnetilmesini istedi. `WorkflowSimulator.preview_released_cpu` hazır bir aşama için mevcut uzak CPU rezervasyonlarının planlanan bitişlerinde önizleme üretir. Projeksiyon, gerçek simülasyonu değiştirmez ve gelecekteki doğrulama aşamalarını tamamlamaz. Mevcut gözlenen izinler korunur. Yeni kural bekleyerek daha erken bitirebiliyorsa işi erteler, bu sırada diğer hazır işleri çalıştırabilir ve her yeni olayda kararını tekrar değerlendirir. Bu önizleme, fiziksel arızanın kapalı olduğu bu deneyde planlanan tamamlanma zamanlarının bilindiğini varsayar.

Deney betiğine `--wait-aware` ve `--deadline-profile stress|relaxed` eklendi. `stress` çarpanları 0,9/1,8/4,0; kullanıcı talebiyle seçilen `relaxed` çarpanları 1,8/3,0/5,0'dır. Aynı hücre ve bölüm sırası için iş yükleri, gelişler, bağlantılar, aşamalar ve doğrulama olayları korunur; esnek profilde yalnız deadline uzar. Bu ikinci profil, ilk sonuçlar görüldükten sonra oluşturulmuş geliştirme koşuludur. Nihai kapalı test olarak yorumlanmayacak.

İki tam çalıştırma tamamlandı. `artifacts/workflow_v1/conditional_wait_stress/` ve `conditional_wait_relaxed/` klasörlerinin her birinde 81 hücre, 8.100 bölüm ve yöntem başına aynı 113.400 akış bulunur. Önceki altı koşula bekleme özelliği olan altı koşul eklendi, profil başına 12 yöntem/koşul ve 1.360.800 akış değerlendirmesi oluştu. İki profil aynı temel iş yüklerini yeniden kullanır; bağımsız fiziksel örnek sayısı ikiyle çarpılmaz.

| Koşullu izinli karar yöntemi | Sıkı profil başarı (%) | Esnek profil başarı (%) |
|---|---:|---:|
| Önceki hızlı CPU kuralı | 44,50 | 69,06 |
| Beklemeyi değerlendiren hızlı CPU kuralı | 53,07 | 82,23 |
| Beklemeyi değerlendiren sabit CPU kuralı | 50,68 | 79,98 |

Başarılar koşul ve bölüm ortalamasıdır. Yeni hızlı kuralın eski hızlı kurala farkı aynı sıkı görevlerde +8,57 puan, %95 eşleştirilmiş bölüm bootstrap aralığı [8,29;8,86]. Esnek görevlerde aynı karşılaştırma +13,17 [12,84;13,51] puan. Beklemeli hızlı eksi beklemeli sabit CPU esnek profilde +2,25 [2,07;2,43] puan. Aralıklar 2.000 örnekleme tekrarıyla hesaplanmış tekil aralıklardır; geliştirme kıyasları ve sonradan yöntem seçimi nihai doğrulama yerine geçmez.

Esnek profilde beklemeli hızlı kural 1,8/3/5 süre seviyelerinde %66,81/%84,94/%94,93 başarı verdi. Genel %82,23'ün hem karar iyileştirmesinden hem esnetilmiş süre varsayımından geldiği dört hücreli eski/yeni kural × sıkı/esnek profil karşılaştırmasında görünür. Esnek profil tek başına algoritma üstünlüğü kanıtı olarak kullanılmayacak.

Doğru doğrulayıcı durumlarında yeni koşullu kuralın gözlenen gerçek izin ihlali sıfırdır. Yanlış onay durumunda daha fazla bulut kullanımı nedeniyle ihlal artar: beklemeli hızlıda %2,37, eski hızlıda %1,61. Üç doğrulama durumunun ortalaması %0,79 ve %0,54'tür. Bu yan etki başarı artışıyla birlikte raporlanacak. Mahremiyet doğrulayıcısının gerçek kalitesi bu sentetik deneyde ölçülmedi.

Yeni projeksiyon için iki regresyon testi eklendi; gelecek izinleri açmama, gerçek/gözlenen durum izolasyonu ve mevcut durum/rezervasyonları değiştirmeme sınandı. Toplam 47 fizik/iş akışı testi, ilgili Ruff ve iki değişen kaynakta Python 3.12 strict mypy kontrolü geçti. PPO/çıkarıcı eğitimi, yeni insan referansı ve bağımsız nihai benchmark sonraki işlerde açıktır. Sunum/makale güncellemesi kullanıcının açık istemine bağlıdır.

Devam oturumunda iki çalıştırmanın tamamlandığı doğrulandı. Profil başına 81 çıktı dosyası ve kaynak hash'leri, 8.100 senaryo, 97.200 yöntem/bölüm kaydı ve 1.360.800 akış sonucu kontrol edildi. Sıkı profilde eski altı yöntemin bütün görev sonuçları önceki deneyle eşleşti. Profiller arasında aynı bölümlerin iş yükü, aşama, geliş, ağ ve doğrulama kayıtları aynı kaldı; yalnız deadline'lar uzadı. Yanlış/gerçek onay ile ihlal tutarlılığı ve tam değerlendirme paydası sınandı. Beklemeli yöntemlerde seçilen 12 bölüm yeniden çalıştırılarak görev bazlı sonuçlar birebir doğrulandı.

**PPO için adil bilgi erişimi düzeltmesi — 25.12.2026.** İlk denetimde beklemeli kuralın `preview_released_cpu` ile gördüğü planlı CPU boşalma tahmininin PPO gözleminde bulunmadığı saptandı. Bu fark kapatılmadan yapılacak PPO kıyası adil olmayacaktı. `WorkflowEnv` gözlemine her hazır iş için aynı simülatör tahmininden en iyi beklemeli seçeneğin varlığı, bekleme süresi, bekleme sonrası bitiş zamanı, CPU dilimi, enerji ve fiziksel tamamlanma alanları eklendi. Tahmin mevcut gözlenen izin durumunu kullanır; gelecek doğrulama sonucunu veya gözlenmemiş gelişleri açmaz. İlk smoke koşusu yeni gözlemle 1.024 eğitim adımı ve 20 değerlendirme bölümü (40 iş) çalıştırdı; PPO 37/40, Greedy 38/40 başarı ve ikisinde de sıfır gerçek ihlal verdi. Bu yalnız arayüz/öğrenme hattı kontrolüdür, bilimsel PPO sonucu değildir. Çıktı `artifacts/workflow_v1/ppo_observation_smoke/prototype.json`; ilgili dosyada Ruff kontrolü geçti.

Sonraki PPO geliştirme deneyi beklemeli dinamik Greedy'yi birincil baseline olarak almalı, aynı sentetik bölüm ve aynı gözlenebilir bilgiyi kullanmalı; 2/8/32 iş yoğunluklarını, 4/8/16 GHz kapasiteyi, üç deadline düzeyini ve üç doğrulayıcı koşulunu kapsamalı. Önce PPO öğrenme eğrisi ve eylem dağılımı geliştirme koşullarında incelenecek; eğitim bütçesi/hiperparametre seçildikten sonra en az beş bağımsız PPO eğitim tohumu ile geniş, eşleştirilmiş değerlendirme yapılacak. Değerlendirme bölümleri eğitimdeki episode'larla aynı olmayacak. Önceden kullanılmış stres/esnek koşullar geliştirme verisidir; final bağımsız test diye adlandırılmayacak. PPO güçlü Greedy'yi geçemezse bu negatif sonuç da korunacak.

**Kalan iş için kaba süre planı — çalışma takvimi, sonuç garantisi değil.** Yeni PPO protokolü ve öğrenme eğrisi yaklaşık 1–2 aktif gün; çok seed'li PPO, adil benchmark ve hata/istatistik incelemesi 2–4 gün. İnsan pilotu ve yeni şemada etiketli train/dev/test üretimi etiketçi bulunabilirliğine bağlı olarak 1–3 hafta takvim süresi; çıkarıcıların eğitimi ve değerlendirmesi 3–6 aktif gün. Bunlardan sonra kilitli final deney ve bütünlük incelemesi 2–4 gün; kullanıcı istediğinde danışman sunumu ve LaTeX makalesini kanıta bağlama 2–4 gün. Çalışmalar kısmen paralel ilerleyebilir; bu nedenle toplam pratik tahmin yaklaşık 3–6 hafta takvim süresidir. İnsan etiketleme ve danışman geri bildirimi süreyi belirleyen ana dış bağımlılıklardır. Eski Qwen eğitiminin 116 dakikalık süresi yeni şemadaki veri/uzunluk ve ayarlar bilinmeden yeni eğitim süresi olarak kullanılamaz.

## Q4 — Güçlü rakipler ve ilk ortak teknik deney

- [x] En kısa tamamlanma süreli/enerji ve deadline farkındalıklı Greedy'nin koşulları, iş akışı bağımlılıkları ve CPU miktarlarını aynı bilgiyle gören sürümünü uygula. Sabit/eşit CPU, random/valid-random ve mümkünse sınırlı ufuklu lookahead kontrolleri.
- [ ] Küçük deterministik örnekte exhaustive/DP/MILP exact çözüm oluştur (aynı bilgiyle planlanan ve geleceği bilen oracle'ı ayrı adlandır). Karar kalitesi ve optimalite boşluğunu ölç. Ortak fizik fonksiyonu dışına farklı gerçek hesap yazma.
- [x] Q2–Q3 ile elle referans sözleşmelerde küçük teknik senaryolar üret. Basit tek aşama, doğrulama başarılı/başarısız, koşullu izin, bağımlı deadline, eşzamanlı iş ve yoğun CPU durumlarından başlayıp aynı seed ile tüm yöntemleri ölç.
- [x] Küçük PPO/MaskablePPO smoke eğitimiyle durum/eylem boyutları, rollout, maskeleme, ödül/fizik uyumu ve eylem dağılımını test et. İlk aşamada yeni mekanizmayı doğrula, sonuç zayıfsa nedenini incele; büyük eğitimden önce exact/Greedy kıyasıyla sorun yerini bul.
- [ ] Teknik kararı kanıtla. Basit işlerde ek mekanizma maliyeti, koşullu işte fırsat veya ihlal etkisi, kaynak tahsisi duyarlılığı ve kapasite korunumu tablosu. Bu küçük deney nihai insanlı ve çok seed'li makale sonucu olarak sunulmayacak.

**Kabul:** Bütün rakipler aynı senaryoları, durumu ve fizik hesaplarını kullanıyor, küçük exact çözüm kontrol edilebiliyor, prototype tabloları tekrar üretilebiliyor. Bu nokta, danışmana gösterilebilecek ilk çalışan yeni yöntem demosudur.

**Q4 gerçekleşen sentetik deney.** `scripts/run_workflow_prototype.py --ppo-smoke`; sonuç `artifacts/workflow_v1/prototype.json`, 4 senaryo × 3 izin modu × 2 CPU modu × 4 yöntem = 96 koşul. Exact exhaustive geleceği bilen kontroldür; aynı bilgili lookahead ve mekanizma işlem zamanı kıyası henüz açık. Deadline Greedy'den seçilmiş ölçümler:

| Senaryo | İzin / CPU | Başarılı | Kesin ihlal | Ort. süre (ms) | Cihaz enerjisi (mJ) |
|---|---|---:|---:|---:|---:|
| Olumlu doğrulama | koşullu / dinamik | 1/1 | 0/1 | 112,2 | 8,67 |
| Olumlu doğrulama | katı / dinamik | 0/1 | 0/1 | 460 | 46 |
| Olumsuz doğrulama | koşullu / dinamik | 0/1 | 0/1 | 460 | 46 |
| Olumsuz doğrulama | gevşek / dinamik | 0/1 | 1/1 | 112,2 | 8,67 |
| Yanlış olumlu onay | koşullu / dinamik | 0/1 | 1/1 | 112,2 | 8,67 |
| Ortak CPU | koşullu / sabit | 1/2 | 0/2 | 100 | 5 |
| Ortak CPU | koşullu / dinamik | 2/2 | 0/2 | 75 | 2,5 |

MaskablePPO CPU smoke 1.024 adım, seed 20261225, 20 sentetik bölüm/40 akış; 37 başarılı, 0 ihlal. Aynı 20 bölümde deadline Greedy 38 başarılı, 0 ihlal. PPO 140 karar: 42 local, 18 cloud tek dilim, 20 cloud iki dilim, 60 wait. Bu küçük deneme RL entegrasyonu kanıtıdır; final skor, genelleme ya da PPO üstünlüğü sonucu çıkarılmaz. Yeni çalışma çıktıları eski preflight'a girmez.

## Q5 — Veri kapsamı, gerçek insan referansı ve bağımsız benchmark

- [x] Expanded-v2'nin 6.539 metni ve geçmiş 59 insan geliştirme referansını koru. Mevcut 960 kayıtlık planın tamamlanmış kısmını (40 pilot, 96 preflight, 59 kullanılabilir development + 32 training audit) envanterle. Eski atomik metinler otomatik olarak yeni koşullu referans sayılmasın; uygun örnekler ayrı şema üzerinden yeniden doğrulansın.
- [ ] Yeni koşullu iş akışı metinleri için kontrollü ve doğal Türkçe örnek aileleri. Sekiz uygulama bağlamı, tek aşama kontrolü, açık/örtük koşul, olumsuzluk, veri durumu, birden çok aşama, doğrulama başarısızlığı, çelişki ve net sayısal deadline. Kural, template ve LLM üretiminin kaynak/protokolünü kaydet. Mümkünse bağımsız insan yazımı örnekleriyle doğal dil kapsamını güçlendir.
- [ ] Pilot için küçük temsil gücü olan örnekler kullan. Etkin izin desenlerini ve koşul kombinasyonlarını say, kritik hata/karar çeşitliliği yeterli mi kontrol et. Nihai örnek sayısını pilot alan dağılımı, insan kapasitesi ve hedef etki ile belirle; bütün havuzu körlemesine etiketlemeye başlama. Orijinal metinlerin doğal olup olmadığı/kılavuz, doğallık dışlaması ve çelişki kuralları önceden yazılsın.
- [ ] İki bağımsız insan ve ayrı hakem için kör annotation, evidence span, eksik/belirsiz alanda çekimserlik ve aşama/koşul ilişkisinin doğrulaması. Ham A/B cevaplarını ve hakem gerekçesini sakla. Alan bazlı anlaşma, exact record, uygun kappa/alpha ve gizli tekrar tutarlılığı hesapla. İnsan uyuşmazlığı kılavuza dönsün, ham kayıt değişmesin.
- [ ] Grup/aile/cihaz/ifade katmanında train-development-calibration-test ayrımı dondur. Önceden skorları görülmüş test koşulunu bağımsız final diye kullanma; yeni test tahminleri/etiketleri seçim aşamasında kapalı. Eğitim etiketleri otomatik ve düzeltilmiş insan etiketleri olarak provenance ile ayrı. Final test ve model seçimi yetkisi açısından leak denetimleri yaz.
- [ ] İnsanların iş yükünü, kaç kayıt × kaç etiketleyici × hakem farkları ve süre hesabıyla kesinleştir. Gerekli minimum insan referansı olmadan final iddiasında bulunma. Uygulama/tez kapsamı için etik/veri yayımlama şartlarını danışmanlarla görüşülecek maddelerde tut.

**Kabul:** Yeni şemanın temsil gücü ve annotation protokolü pilotta kontrol edilmiş, gerekli kapsam insanlı ve ayrılmış, split manifest/hash/overlap kayıtları hazır. Tam nihai değerlendirme insan referansları Q8'den önce kapanmış olacak. Veri hazırlığı Q2–Q4 ile aynı süreçte ilerleyebilir.

**Q5 kör pilot hazır.** `scripts/prepare_workflow_pilot.py` 8 bağlam × 6 kontrollü Türkçe örnek = 48 benzersiz metin üretir. Her formda 4 gizli tekrar ile 52 satır; A/B'ye farklı sıra ve anonim kayıt numarası. `artifacts/workflow_v1/pilot/annotator_a.csv` ve `annotator_b.csv` ayrı ayrı verilecek. `coordinator_manifest.json` yalnız koordinatör içindir. Paketler hash, 48 benzersiz ve dört tekrar, boş etiket kontrolünden geçti. 104 brüt insan incelemesi ve sonrasında hakemin fark çözümü gerekir. Metinler sentetik geliştirme pilotudur; bağımsız test veya insan yazımı değildir. Expanded-v2 envanteri 6.539 metin, 40 pilot, 96 preflight, 59 geçerli geliştirme ve 32 train denetimi olarak korunuyor.

**Pilot form kılavuzu.** `status` alanı supported, unknown (izin/koşul belirsiz), conflict (birbiriyle çelişen gereksinimler) veya unsupported (tek doğrulama/1–3 aşama kapsamına sığmayan) olabilir. `stage_plan` = compute veya transform_verify_compute; izin listeleri device, edge, cloud terimlerinin virgülle ayrılmış kümesi; koşul verification_success veya none; süre milisaniye. Bilinmeyen alanı unknown yaz, izin varsayma. İzin ve deadline kanıtını metinden birebir seç, doğal kullanım ve sorunları review_note alanı ile kaydet. A/B'nin cevapları bağımsız doldurulmalı. Hakem, uyuşmazlıklarda gerekçe ile ayrı çözüm üretecek. Kalıcı train/dev/test ayrımı ve final örnek sayısı pilot sonuçlarına bağlıdır.

## Q6 — Quadro üzerinde semantik model denemeleri

- [ ] Eski Qwen QLoRA adaptörünün yeni şemaya mevcut performansını ayrı geliştirme smoke örneklerinde ölç. Eski ağırlığın sekiz atomik alan öğrendiğini ve yeni şartnameyi kendiliğinden doğru çıkaramayabileceğini esas al.
- [ ] Yeni şemaya kural/örüntü, TF-IDF + LR veya uygun küçük yapılandırılmış sınıflandırıcı, frozen E5 ve fine-tuned E5 bağla. Yeni yapıda değişken uzunlukta aşama ve koşul ilişkilerini temsil etmek için yöntemlerin ortak desteklenen çıktı arayüzü kullanması gerekir. Bir model temsil edemiyorsa bunu açık deney sonucu olarak kaydet, farklı bilgi erişimiyle kıyaslama.
- [ ] Qwen3-8B 4-bit QLoRA'ya yeni train-dev şeması ver. Önce token uzunluğu/kesilme, VRAM ve 16–32 örnek smoke, sonra tam eğitim. Aday model/LoRA ayarı yalnız development ile seçilir. Qwen3-4B daha düşük maliyetli bir kontrol olarak değerlendirilebilir. Eğitim ayarları, tam süre, GPU belleği, revision, tohum ve veri hash tutulur. GPU kullanımı takibe alınır.
- [ ] Bütün öğrenen modeller aynı eğitim metinleri/etiket türü ve değerlendirme kayıtlarını kullanır. Eğitim bütçesi ve model boyutu farklılığını ayrıca raporla. Aynı şema doğrulayıcı/numerik parser; modelden gelen şartı gerçek dünyaya ilişkin garanti gibi yorumlama.
- [ ] Macro-F1, alan/koşul/aşama/izin doğruluğu, exact contract, kritik yasağın recall'u, belirsiz alanda abstention, raw format geçerliliği, etkin sözleşme hatası, kalibrasyon ve inference süresi/p95/VRAM ölç. Güveni ayrı development/calibration ile ayarla. Birden çok çıkarıcı seed'i veya maliyet elverdiğinde tekrarlar; kısıtları raporla. Yeni Qwen tahminlerini hash'li cache olarak dondur.

**Kabul:** Yeni koşullu şema için aynı train/dev ile karşılaştırılan çıkarıcılar ve gerçek insan referansına göre hata tablosu var. Qwen'ye yeniden eğitim kararının ölçülmüş gerekçesi, modelin tahminleri ve çalışma maliyeti kayıtlı. Bu aşama öğrenci bilgisayarındaki Quadro GPU'nun ana kullanım yeridir.

## Q7 — Öğrenen politika geliştirme ve adil benchmark

**Karşılaştırma kararı.** Kullanıcı isteğiyle beklemesiz Greedy, beklemeli Greedy, MaskablePPO ve maskeli Double DQN ortak sentetik geliştirme koşullarında karşılaştırılacak. DQN için geçerli eylem maskesi hem keşif hem karar hem de sonraki durumun hedef değer hesabında uygulanmalı; terminal durumda sonraki değer sıfır olmalı. Eğitim/değerlendirme olayları ayrılacak, öğrenen yöntemlerin her biri en az beş bağımsız eğitim tohumu ile aynı bölümlerde değerlendirilecek. İş sayısı, deadline ve doğrulayıcı alt grupları, başarı ve gerçek ihlal ile karar maliyeti ayrı gösterilecek. Eğitim verisi zor kaynak rekabeti ve bekleme kararlarını kapsayabilir; geliştirmede seçilen dağılım ve tüm değişiklikler kaydedilecek, final koşulları sonuçlara göre seçilmeyecektir. Küçük exact arama geleceği bilen üst sınır olarak ayrıca ele alınacak.

**İlk ortak PPO/DQN karşılaştırması.** `scripts/run_workflow_rl_comparison.py` ile iki işli sentetik geliştirme koşulları kullanıldı. Üç sunucu kapasitesi, üç esnek deadline seviyesi ve üç doğrulayıcı için 27 hücrenin her birinde 10 ayrı bölüm, toplam 270 bölüm ve 540 iş vardır. Aynı bölümler her yönteme ve beş PPO/DQN eğitim tohumuna uygulanmıştır; eğitim bölümleri farklı tohum alanındadır. Her politika 4.096 adım eğitilmiştir. Beklemesiz Greedy 418/540 (%77,41), beklemeli Greedy 484/540 (%89,63), PPO beş tohum ortalaması %81,78, Double DQN %67,33 iş başarısı verdi. Beş eğitim için sırasıyla PPO 430/478/464/418/418, DQN 395/356/387/309/371 başarılı iş verdi (her biri 540 iş). Gerçek izin ihlali oranı sırasıyla %0,56/%0,93/%0,70/%0,81. Öğrenenlerin 2.700 değerlendirme sonucu aynı 540 işin beş modelle tekrarından oluşur; 2.700 bağımsız iş değildir. Yanlış onay koşulu ihlal oluşturabilir. PPO ve DQN henüz güçlü beklemeli kurala ulaşmadı. Eğitim çok kısa, yalnız iki iş var, gerçek metin ve nihai kapalı test kullanılmadı; bu sonuç nihai model sıralaması değildir. PPO ve DQN'de terminal ödül başarı yanında gecikme/enerji ve ihlali de içerir, Greedy öncelikle deadline/bitirme süresini kullanır. Ödül uyumu ve öğrenme eğrileri ayrıca incelenmeli. Başlamamış işlerin deadline ve durum alanları politikadan gizlendi. Çıktılar `artifacts/workflow_v1/rl_comparison_dev_2jobs/`; 13 koşullu akış testi ve Ruff kontrolü geçti. Greedy işi erteleyip diğer hazır işleri seçer; öğrenenler diğer işleri seçip ardından bekleyebilir. Sonraki adım daha büyük eğitim ve 8/32 işli senaryolarda ölçümdür.

**Genişletilmiş ortak geliştirme karşılaştırması.** Aynı 27 koşulda hücre başına 100, toplam 2.700 ayrı sentetik bölüm ve 5.400 iş; beş PPO ve beş DQN eğitimi, eğitim başına 16.384 adım. Ortak işler üzerinde Greedy %88,44 başarı ve %0,76 ihlal, PPO beş model ortalaması %83,18 ve %0,73 ihlal, DQN %81,61 ve %0,76 ihlal verdi. PPO tohumları %84,78/87,04/87,04/77,19/79,87; DQN %81,46/84,96/74,46/84,50/82,69. Beş değerlendirme tekrarı aynı işlerde yapıldı, bağımsız iş sayısı 27.000 değildir. Süre faktörleri 1,8/3/5 için Greedy %82,67/87,72/94,94, PPO %73,12/83,21/93,21, DQN %70,53/82,24/92,07. Bu iki işli sentetik geliştirme verisidir; 8/32 iş, bağımsız final test, eğitim/ödül analizi ve uygun belirsizlik hesabı açıktır. Sonuçlar `artifacts/workflow_v1/rl_comparison_diverse_dev/results.json` ve model dosyalarındadır.

**Ödül değişikliği geliştirme deneyi.** Başarı/ihlal odaklı isteğe bağlı ödül eklendi: iş başına `success - 2 * hard_violation`. Önceki ödüldeki gecikme, enerji ve tamamlanmama ek cezaları bu seçenekte yoktur; eski seçenek korunur. Aynı beş tohum, 16.384 adım ve aynı 2.700 geliştirme bölümünde PPO başarısı %83,18'den %83,63'e, DQN %81,61'den %70,30'a değişti; Greedy %88,44. İhlaller PPO %0,73, DQN %0,65, Greedy %0,76. DQN tohumları %84,70/74,28/73,69/73,17/45,67 ile değişkendir. Bu nedenle basit ödül değişimi DQN'yi belirgin kötüleştirdi; her iki öğrenen de Greedy'ye ulaşmadı. Eğitim sonuçları ve ayar seçimi geliştirme niteliğindedir, bağımsız final test değildir. Çıktılar `artifacts/workflow_v1/rl_comparison_success_reward/`. İlgili 13 iş akışı testi ve Ruff geçti. Enerji ve gecikme yeni karşılaştırma betiğinde ayrı kaydedilmediğinden bu metriklerde iyileşme iddiası yoktur.

**Greedy ve DQN teşhisi.** Aynı 2.700 bölümde Greedy ve başarı odaklı ödülle eğitilmiş en iyi/en kötü DQN modelleri tekrar yürütüldü (`rl_comparison_success_reward/diagnosis.json`). Greedy 5.400 işi tamamladı; 4.776 başarı, 583 deadline aşımı ve 41 gerçek ihlal ölçüldü. 1.049 bilinçli erteleme kararı verdi; bu sayı iş veya bölüm sayısı değildir. Greedy, en yakın deadline'ı olan hazır işi seçer, mevcut geçerli hedeflerin fiziksel bitiş süresi önizlemesini değerlendirir, planlı bulut boşalmasından sonra daha iyi sonuç bekliyorsa erteleyebilir. Simülasyonda iki iş, tek bulut, bilinen işlem/aktarım süreleri, yerel ön işleme ve arızasız fizik kullanılır; seçilen süreler de esnetilmiş gelişim profilidir. Bu varsayımlar başarısını destekleyebilir; ayrı ablation olmadan sayısal nedensel katkı atfedilmez. Önizleme gelecekteki doğrulama sonucunu vermez; yanlış onay gerçek ihlal doğurabilir.

**Greedy literatür karşılaştırması.** [Dependent Task Graph Offloading, 2025](https://www.mdpi.com/2079-9292/14/16/3184) attention+PPO, anlık fayda Greedy, HEFT, round robin ve random karşılaştırır. 10 düğümlü grafikte ortalama birleşik fayda sırasıyla 0,505, 0,287, 0,279, 0,330, 0,309 raporlandı; bu skor bizim görev başarı yüzdemiz değildir. Makalede bir başka 18 düğümlü ağırlık koşulunda PPO 0,78 ve Greedy 0,40 raporlanır. [Edge-Level DQL, 2022](https://www.mdpi.com/2076-3417/12/20/10664) DQL-edge, DQL-local, REINFORCE, Greedy, random ve yerel yürütmeyi 25–100 cihaz gibi koşullarda kıyaslar; düşük yükte yöntemlerin yakın olduğu, yüksek yükte DQL-edge'in maliyet avantajı gösterdiği aktarılır. Buradaki Greedy iş yükünü geçmiş ortalamayla tahmin eder; bizim tam bilinen sentetik iş yükü/fizik önizlemeli bekleme kuralımızdan farklıdır. Makalelerin ortamı, metrikleri ve Greedy tanımları farklı olduğundan yüzdeler doğrudan sıralanamaz; mevcut iki işli geliştirme koşulundan 8/32 iş ve yük değişimine geçişin gerekçesidir, üstünlük garantisi değildir.

**Çok seviyeli 64 işli geliştirme koşusu.** Kullanıcı isteğiyle eski cihaz–bulut 8/32 iş koşuları tamamlanmadan durduruldu; bitmemiş sonuçlar nihai sonuç değildir. Sentetik üreticiye edge eklendi; cihaz, edge ve bulut arasında doğrulama sonrası izinli analiz, ayrı sunucu CPU rezervasyonları ve hedef bağlantıları kullanılıyor. Edge CPU kapasitesi bulutun yarısı, bağlantı hızı bulutun son bağlantısıyla aynı kabul edildi; bu fizik değerleri sentetik varsayımdır. İlk koşul 64 iş, 27 hücre, hücre başına 30 bölüm (810 sentetik bölüm; her yöntem için 51.840 iş), beş PPO/DQN tohumu ve tohum başına 32.768 eğitim adımıdır. Öğrenenlerde ödül başarılı iş başına +1, gerçek ihlal başına −2, tamamlanmama başına −1; ayrı başarı, ihlal, tamamlanma, deadline, gecikme ve enerji kaydedilir. Bu tek ödül ayarıdır; ödül ablation ve alternatif kapasite/ağ/yük koşulları ile bağımsız final henüz tamamlanmadı. Kaynak özetleri ve ayarlar `artifacts/workflow_v1/multilevel_64_dev/manifest.json`, sonuç koşusu devam ediyor. 64 işli kısa teknik çalışma tamamlandı, performans kanıtı olarak kullanılmaz. Çok seviyeli yürütme için ilgili 13 mevcut iş akışı testi ve Ruff geçti; deneyin sonuçları henüz alınmadı.

**64 işli öğrenme teşhisi ve ödül zamanlaması.** İlk üç eğitim tekrarı tamamlandığında aynı 810 bölümde Greedy %84,07, PPO ortalama %37,62 ve DQN %7,43 başarı verdi. PPO tohumları %40,54/35,62/36,69, DQN %4,15/13,49/4,66. Aynı 51.840 iş her modelde tekrar değerlendirilir. Eğitim kodunda bütün işlerin ödülünün bölüm sonunda verildiği görüldü; uzun karar zincirinde öğrenmeyi zorlaştırması olasıdır, tek neden olduğu kanıtlanmadı. `--per-workflow-reward` seçeneği her iş sonuçlandığında aynı iş katkısını verir. 20 eşleştirilmiş bölümde eylem maskesi ve toplam indirgenmemiş ödüller eşleşti; 0,99 gibi iskonto kullanıldığından iki eğitimin indirgenmiş amaçları aynı değildir. Aynı 64 işli geliştirme koşulları, beş tohum ve 32.768 adımla yeni deney `artifacts/workflow_v1/multilevel_64_per_workflow/` altında başlatıldı; henüz sonucu yoktur. Önceki koşunun kalan tekrarları sürüyor. Bu değişikliğin yararına veya üstünlüğe ilişkin henüz iddia yoktur.

**Deney takibi ve hız.** Gelecek çalıştırmalar sonuçları her koşul hücresinden sonra atomik kaydeder ve `progress.json` üretir. Gözlemdeki kullanılabilir eylem önizlemeleri tek listeleme üzerinden hesaplanır. 800 durumda eski ve yeni önizleme sonuçları eşleşti; yalnız önizleme hesaplarının toplamı 0,155 saniyeden 0,106 saniyeye indi. Bu uçtan uca çalışma süresi ölçümü değildir. Mevcut çalışan Python süreçleri eski kodu belleğe aldığı için bu iyileştirmeler onlara uygulanmaz; mevcut sonuç dosyaları korunur. İlk deneyin tamamlanan dört tohum ortalaması Greedy %84,07, PPO %35,73, DQN %7,71; görev başına ödül deneyinin ilk değerlendirmesi sürmektedir.

**Görev başına ödül için ön karşılaştırma.** İlk eğitim tohumu modelleri aynı 27 bölüm ve 1.728 işte ayrı tekrar yürütüldü. Bölüm sonu ödülü ile PPO 705/1.728 (%40,80), DQN 80/1.728 (%4,63); görev başına ödülle PPO 895/1.728 (%51,79), DQN 353/1.728 (%20,43). Aynı işlerde Greedy 1.448/1.728 (%83,80). Görev başına ödülle ihlal PPO 12/1.728 (%0,69), DQN 13/1.728 (%0,75); önceki ödülle her ikisi 3/1.728 (%0,17). PPO tamamlanan iş 1.296'dan 1.728'e, DQN 807'den 1.693'e çıktı. Yalnız tek eğitim tohumu ve görülen geliştirme verisi olduğu için ön sonuçtur; beş tohumlu tam karşılaştırma sürüyor. Ham sayılar ilgili `multilevel_64_dev/preliminary_subset.json` ve `multilevel_64_per_workflow/preliminary_subset.json` dosyalarında.

En iyi DQN 5.400 işte 33 ret ve 4.574 başarı, en kötü DQN 2.238 ret ve 2.466 başarı verdi. Reddedilen ve geç tamamlanan ihlalsiz işlerin başarı odaklı terminal ödülde ikisi de sıfır alabilir; bu, ret davranışını teşvik edebilecek bir açıklamadır ancak tek başına kanıtlanmış neden değildir. Önceki çok bileşenli ödülde tamamlanmama ayrıca cezalandırılıyordu. Greedy reddetmez; DQN geçerli olduğunda ret seçebilir, bu nedenle tercih ve amaç farkı ayrıca raporlanmalı. Sonraki kontrollü deneyde ret cezası, öğrenme eğrisi ve daha uzun eğitim aynı geliştirme bölümlerinde ölçülmeli; bağımsız final koşulları ayar seçimine açılmamalı.

- [ ] Ortak MDP gözlemi ve kapasite/izin maskesiyle PPO eğitim protokolünü sabitle. Duruma bağlı koşul + CPU miktarı olan eylem temsilini Greedy/exact ile aynılaştır. Ödül ile gerçek workflow success uyumunu denetle; enerji önceliği gibi alanı kullanacaksak etkileşim/ablation ayrı çalışsın.
- [ ] Açık veri tahsisi, kaynak rekabeti, workload değişimi, doğrulama başarı/başarısızlığı ve gecikme gürültüsünü geliştirme senaryosunda çalıştır. Sabit CPU/dinamik CPU, katı/gevşek/koşullu izin, durumlu maskesiz ceza PPO ve maskeli PPO ile bileşen etkilerini izole et. Fırsat kaybı ile gerçek ihlali birlikte raporla.
- [ ] Greedy'ye ek olarak küçük exact çözümü ve en az bir uygulanabilir yakın literatür/DRL yöntemini ortak problemde uyarlama. STEPS, LeDRL, UGQP gibi yöntemlerde gözlem/eylem farkı varsa aynı alt problemi seç ve uyarlama sınırını açık yaz. Kod erişimi veya tam eşleşme mümkün değilse bu durum ayrı belirtilir; yerel baseline yüzdelerini doğrudan yayın yüzdeleriyle sıralama.
- [ ] Kaynağa göre yalnız extractor çıktısı değiştiğinde aynı politika ağırlıklarıyla değerlendirme ve seçilen karşılaştırma için ayrı sistem-optimizasyonu koşulu gerekirse ayrı tanımla. Reference oracle yalnız açık kontrol olarak etiketlenir. Gelecek durum/gerçek semantik bilgi model gözlemine sızmaz.
- [ ] Geliştirme verisinde temel öğrenme eğrileri, eylem dağılımı, optimalite boşluğu, müdahale/sıfır geçerli eylem durumları, karar süresi, ödül ve min/max başarı analizlerini yap. PPO güçlü rakibi yakalayamıyorsa eylem/state/ödül/ufuk ve eğitim bütçesi değişkenlerini kontrollü incele. GNN veya daha büyük model yalnız belirlenmiş temsil ihtiyacı ve gerekçeyle.
- [ ] Eşleştirme manifesti, tohum, config, kaynak hash, model tahmin hash, checkpoint ve episode sonuçlarını ayrı koşul dizinine sabitle. Final test açılmadan modeller, amaç, metrikler, örnekleme ve istatistik protokolü dondurulur.

**Kabul:** Geliştirme koşullarında çalışan politika ve güçlü rakipler, aynı fizik ve bilgi erişimi, tam ablation ve ölçülebilir hata örnekleri. Test boyunca minimum 5 bağımsız PPO eğitim tohumu, pilot varyansı gerekçelendirirse 10 seed veya daha çok episode; çıkarıcı seed'leriyle fizik episode'larını birbirine karıştırma.

## Q8 — Nihai bağımsız deneyler ve bilimsel kapanış

- [ ] Q5'in kilitli insan testini ve Q7'nin dondurulan yöntemlerini doğrula. Aynı eğitim/development/test split'i, aynı fiziksel olaylar, kapasite, bilgi ve talep setiyle bütün yöntemler çalışsın. Test sonrasında ayar seçilip aynı testte yeniden kazanan ilan edilmesin.
- [ ] Birincil outcome **iş akışı joint success** (tüm gerekli aşamalar, gerçek koşullar, ortak deadline, kalite ve izin karşılanmış). İkincil metrikler gerçek kesin ihlal, reddetme/drop, deadline miss, güvenilirlik/doğruluk, latency mean/p95/p99, cihaz enerjisi/başarı, CPU kullanım/boş capacity, kaynak tahsis ihlali, çalışma zamanı karar maliyeti ve semantik hata etkisi. Aşama bazlı ve bütün akış bazlı sonuçlar birlikte.
- [ ] Çoklu koşullar. Tek aşama düşük yük; koşullu veri dönüşümü ve doğrulama başarısızlığı; çoklu iş/ortak kapasite rekabeti; son tarih sıkılığı; görülmemiş cihaz/iş akışı/ifade ve fiziksel kaynak holdout. Aynı görev grubunun yeniden kullanımını bağımsız metin gibi sayma. Açık hata/başarısızlık dahil bütün sonuçlar raporda kalır.
- [ ] Canlı maliyeti ayrı ve bütünleşik ölç. Cold/warm çıkarım, ilk istem / önceden çıkarılmış izin sözleşmesi / cache hit, yorumlama + bekleme + aktarım + fiziksel yürütme zaman çizelgesi. Qwen GPU/CPU küçük model farklı donanım koşulları, enerji iddiası varsa ölçülmüş değer. Böyle bir deney yoksa fizik gecikmesini canlı gecikme diye etiketleme. Testbed veya küçük çalışan örnek yapılabilirliğini değerlendir; simülasyon sınırını raporla.
- [ ] Sonuçları 95% CI, eşleştirilmiş etki büyüklüğü ve uygun çoklu kıyas düzeltmesiyle raporla. Örnek bağımlılığına göre dil grubu, fizik episode ve eğitim tohumlarını ayır; bootstrap/resampling birimini protokolde açık tanımla. Yalnız çıplak F1 veya ortalama başarıyla hipotez kararı verme.
- [ ] H1–H5 için desteklendi/desteklenmedi/kanıt yetersiz karar tablosu. Pozitif ve negatif sonuçlar. Literatür yöntem/veri/ölçüt tablosu ile ortak ortamda yeniden çalıştırılmış rakiplerin sayısal benchmark'ını ayrı açıkla. 25 Aralık sonrası literatürü yayın/tez kapanışında yeniden tara.
- [ ] Kalite kapısı. Repository testleri ve ilgili Ruff/mypy, deterministic replay, kapasite ve izin invariantları, split/provenance ve sonuç bütünlüğü, kayıtlı çıktıların yeniden üretimi. Önceki tarihsel kanıtları koru. Final yöntem açıklaması, kod/manifest ve rapor değerleri birebir doğrulansın.

**Kabul:** Kaynak tahsisi ve yeni koşullu mekanizma gerçek deneyde uygulanmış; bağımsız insan testinde tüm seçilen yöntemler sonuç üretmiş; çok-seed istatistik ve güçlü rakipler, katkının varlığını/yokluğunu açıklayan kanıtlar kaydedilmiş. Bilimsel kabul ölçütü sonuçların dürüst ve yeniden üretilebilir olmasıdır; yöntem üstünlüğü yalnız hipotez kanıtlandığında yazılır.

## Q9 — Tez danışmanı için nihai PowerPoint sunumu

Ön çalışma dosyası `docs/advisor_2026_12_25/Tez_Danisman_Sunumu_2026-12-25.pptx` (20 slayt). Aşağıdaki tüm soruları cevaplayacak şekilde **Q8 çıktılarından** güncellenecek. Yeni skorlar ölçülene kadar ön taslak ile mevcut sonuçlar ayrı tutulur.

- [ ] Başlık, tez amacımız ve IoT/MEC problemi. Herkesin anlayacağı akıllı kamera/sağlık örneği.
- [ ] Neden bu problem önemli? Kullanıcı gereksinimi, cihaz/edge/cloud, enerji, gecikme, veri güvenliği.
- [ ] Çalışma sürecimiz, geçmişte denediğimiz yöntemler, sızıntı nedeniyle geri çekilen veri, seçilen yöntemler ve neden değiştik.
- [ ] Veri kaynakları, veri seti üretimi, split, insan etiketleme, kaç insan referansı, gerçek/sentetik/hibrit ayrımı.
- [ ] Mevcut ve yeni framework diyagramları. Eğitim ve inference, semantik sözleşme, koşul durum makinesi, doğrulama, PPO/Greedy, CPU tahsisi, ortak fizik ve ölçüm. Aksiyon/gözlem/ödül kısa teknik slayt.
- [ ] Süreçte denediğimiz extraction ve DRL/baseline yöntemleri. Ortak koşullar ve adil benchmark.
- [ ] Güncel nihai sonuçları tablo/grafik olarak. Semantic F1, exact contract, inference, workflow success/ihlal, latency, enerji, CPU, ablation, holdout, CI ve Holm. Eski preflight değerleri tarihsel bağlamda ve yeni kesin sonuçlar kendi protokolünde.
- [ ] Literatür son durum ve benchmarking. Yakın yöntem/değerlendirme/deney ölçeği karşılaştırması, aynı ortamda uygulanmış rakiplere ait ölçüm, erişilememiş yakın çalışmalar veya karşılaştırma sınırı. Sunumdan önce yeni yayın taraması.
- [ ] Bizim katkımız, hipotez kararları, diğerlerinden ayrılan ölçülebilir mekanizma, desteklenmeyen sonuçlar ve katkı sınırları.
- [ ] Tamamlanmış ve kalan işler, çözülmemiş sorunlar. Ek katkı seçenekleri ve hangi koşulda anlamlı oldukları, canlı demo/gerçek deployment sınırı.
- [ ] Danışmandan alınacak görüşler. Tez kapsamı, deney yeterliliği, özgünlük/öncüller, etiketleme/etik, hedef yayın yeri ve savunma planı. Yöntem yönünü kendimiz belirledik, danışman görüşmesine kanıt ve açık karar maddeleriyle gidilecek.
- [ ] Sunumu kişi ağzından anlatma metni ve olası soru-cevap provası. Kaynak linkleri, birim ve yüzde puan ayrımı, anlaşılabilir görsel düzen, slaytlar görsel doğrulama ve son deney kayıtlarıyla eşleştirme. Son PPTX sürümü açılabilir ve düzenlenebilir olmalı.

**Kabul:** Kullanıcının ilk mesajındaki tüm sorulara slaytlarda açık cevap var, şekil ve tablolar final kanıtına bağlı, taslak/final farkı açık ve sunum kontrollü açılıyor.

## Q10 — Makale hazırlığı, LaTeX, PDF ve yayına hazırlık

Mevcut İngilizce çalışma taslağı `docs/advisor_2026_12_25/makale/main.tex`, `references.bib`, `figures/framework.pdf`, PDF `main.pdf`; 25 Aralık preflight değerlendirmesi. Bu taslak yeni koşullu yöntem uygulanmış gibi yorumlanmaz. Nihai makale aynı kanıt zincirinden güncellenir.

- [ ] Makalenin ana savunulabilir sonucu ve hedef yayın yerini belirle. Yöntem sonucu yeterliyse yöntem makalesi, sonuç veri/benchmark odaklıysa deneysel bulguları uygun biçimde konumlandır. Tek araştırma sorusu korunur; gereksiz iki ayrı çalışma zorunluluğu yaratılmaz.
- [ ] Başlığı/abstract/keywords'ü güncelle; introduction problemi, motivasyon ve katkı maddelerini açık ifade et. Related work'te güncel birincil kaynaklar, hangi yöntemle hangi veri ve deney koşulunda kıyas yapıldığı.
- [ ] Sistem modeli ve problem formülasyonu. Koşullu sözleşme şeması, iş akışı durumları, hedef–CPU tahsisi, kapasite kısıtları, güvenilirlik/ihlaller, MDP, ödül ve maske. Algoritma pseudocode, doğru birimler ve şekiller. Kullanılan tüm alanların karar karşılığı.
- [ ] Data/methodology. Veri üretimi, split ve annotation durumu, insan anlaşması ve provenance. Ortak deney protokolü, modeller/hiperparametreler/donanım, baselines, ablation ve istatistik.
- [ ] Results. Nihai extraction, effective contract, workflow/CPU/grup/holdout, canlı inference ve kaynak kıyas tabloları; CI, testler ve hipotez kararları. Discussion, yakın yöntemlerle hangi koşulda avantaj, negatif bulgular, geçerlilik tehditleri ve sınırlar.
- [ ] Conclusion, future work, reproducibility, veri/kod erişimi ve lisansları, yazar/kurum/katkı, etik/izin/mali destek ve çıkar çatışması alanlarını gerçek bilgilere göre doldur. Hedef derginin güncel LaTeX formatına dönüştür.
- [ ] Figürler, tablo, BibTeX ve kaynakça bağlantılarını final kaynak/deney dosyalarıyla doğrula. LaTeX derleme ve PDF görsel inceleme, referansların çözülmesi, dil denetimi. Overleaf uyumlu zip ve final PDF oluştur. İkinci danışmana makale paylaşımı için kullanıcıya hazırla; haricî gönderim ancak açık yetkiyle.

**Kabul:** `main.tex`, `.bib`, gerekli figürler ve derlenmiş PDF tam; sayısal sonuçlar deney çıktısıyla tutarlı; yayın biçimi ve iddia sınırı hazır. Makalenin kabulü dış değerlendirmeye bağlıdır.

## İlk çalışma oturumu — kopyalanabilir başlangıç isteği

> Bu depoda Quadro RTX 4000 8 GB makinesinde çalışmaya devam ediyoruz. Önce `task.md`, `docs/QUADRO_NIHAI_GOREV_LISTESI.md`, `TODO_ANTIGRAVITY_TASK_OFFLOADING_UPGRADE.md`, kayıtlı tez kapsamı ve 25 Aralık danışman notunu oku. Q0'ı gerçek makine/kanıt envanteriyle tamamla. Eski Qwen tahminlerini, adapter/checkpoint'leri ve fiziksel kaynakları doğrula. Sonra Q1 dar yöntem/protokolünü netleştirip Q2 ortak CPU tahsisi prototipine başla. Q2 ve Q3'ü küçük deterministik örnek ve testlerle doğrulamadan yeni büyük Qwen eğitimi başlatma. Geçmiş kanıtları koru, her tamamlanan işi işaretle, ilgili deney raporunu yaz ve Q8'e doğru ilerle. Nihai sunum ve LaTeX makale Q9–Q10 kapsamında üretilecek. Ben açıkça istemeden commit/push yapma.

## Kanıt ve kaynak dosyaları

- [Resmî tez kapsamı](../configs/registered_thesis_scope.v1.json), [eski bilimsel sözleşme](../TODO_ANTIGRAVITY_TASK_OFFLOADING_UPGRADE.md), [mevcut mimari](OFFLOADING_ARCHITECTURE.md), [iki makine devam notu](HOME_PC_RESUME.md).
- [Güncel semantik rapor](../phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md), [offloading rapor](../phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md), [katkı denetimi](../data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/contribution_readiness.20261204.json).
- [25 Aralık çalışma notu](advisor_2026_12_25/CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md), [birinci şahıs anlatım](advisor_2026_12_25/BENIM_AGZIMDAN_TEZ_ANLATIMI.md), [ön sunum](advisor_2026_12_25/Tez_Danisman_Sunumu_2026-12-25.pptx), [ön makale LaTeX](advisor_2026_12_25/makale/main.tex), [ön makale PDF](advisor_2026_12_25/makale/main.pdf).
- [STEPS](https://arxiv.org/abs/2606.09537), [LeDRL](https://arxiv.org/abs/2605.05727v2), [EdgeIntent](https://arxiv.org/html/2609.22753v2), [UGQP](https://doi.org/10.1038/s41598-026-78117-w), [Deadline-Aware LLM-Assisted Offloading](https://arxiv.org/html/2612.17007v1), [SecFaaS2Fog](https://doi.org/10.3390/electronics12061332), [IFC bağlam değişimi](https://tfjmp.org/publications/2016/ic2e.pdf), [2019 anonimleştirme zamanlama patenti](https://patents.google.com/patent/US10242209B2/en).

25 Aralık Quadro oturumunda Q0 denetimi, ilk CPU/koşullu akış prototipi, sentetik teknik deney ve kör pilot hazırlığı ilerletildi. Kapsamlı benchmark, yeni insan etiketlemesi ve bağımsız final deney açık. Kullanıcının isteğiyle önce mekanizma açıklaması tamamlanacak, sunum/makale güncellemesi sonraki açık talebe bağlı olacak.
