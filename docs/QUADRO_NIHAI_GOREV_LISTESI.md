# Quadro — nihai tez, benchmark, sunum ve yayın çalışma listesi

**Başlangıç:** 25 Aralık 2026. **Etkin çalışma listesi:** Bu dosya. Önceki fazlar `task.md` altında tarihsel kanıt olarak korunur.

**Resmî tez başlığı:** Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi.

## Nihai hedef ve seçilen araştırma hipotezi

Türkçe doğal dildeki görev ve politika gereksinimlerinden, yürütmenin aşamalarını, veri durumunu ve koşula bağlı izinlerini ifade eden bir sözleşme çıkaran, doğrulanmış çalışma zamanı durumuna göre geçerli eylemleri belirleyen, ortak CPU kapasitesi altında aşama, hedef ve kaynak miktarını seçen MEC framework'ü geliştireceğiz. Aynı fiziksel koşullarda doğru gereksinim, küçük modeller ve Qwen ile; güçlü sezgisel, optimizasyon ve öğrenen rakiplerle deneysel olarak kıyaslayacağız. Dinamik CPU tahsisi resmî kapsamdaki ilk somut kaynak tahsisi değişkenidir. Bant genişliği kapasitesinin fizik modeli içinde yer alması gerekir; miktarının ayrıca öğrenen eylem olarak seçilmesi, CPU prototipi ve deney ihtiyacıyla değerlendirilecek.

Özgünlük için dar araştırma sorumuz şudur. **Doğal dilden derlenen, doğrulanmış veri durumuna bağlı değişen yürütme izinleri, çok aşamalı MEC görevlerinde ortak kapasite altında hedef ve CPU seçimine bağlandığında gerçek gereksinimleri karşılayan iş akışı başarısını artırıyor mu?**

Bu hipotez henüz doğrulanmadı. Örneğin “Ham görüntü cihazda kalır. Kimlik kaldırma dönüşümünün sonucu doğrulanınca yalnız izinli çıktı buluta gidebilir. Tüm iş 500 ms içinde tamamlanmalıdır.” Bu istekte ön işlem, doğrulama ve analiz aşamaları, doğrulamanın başarısı/başarısızlığı, verinin hangi hedefe çıkabileceği ve ortak zaman bütçesi birbirine bağlıdır. Bir dönüşümün belirtilmiş olması veya algoritmanın adının anonimleştirme olması gerçek veri mahremiyetini garanti etmez. Simülasyonda doğrulama olayının tanımı, güvenilirliği, yanlış onay/başarısızlık varsayımı ve ölçüm sınırı açıkça yazılacak.

**Mevcut temel kanıt:** 4.311 otomatik etiketli eğitim ve 59 insan referanslı geliştirme metninde QLoRA/Qwen, TF-IDF ve eğitilmiş E5 etkin karar girdileri eşit. Referans semantik PPO, semantiksiz PPO'yu temiz/gürültülü koşullarda +9,79/+9,59 yüzde puan geçti. PPO–Greedy üstünlüğü desteklenmedi. Bu nedenle yeni eğitimin gerekçesi yeni karar probleminin ve sözleşmenin öğrenilebilirliğini sınamak olacaktır.

## Hızlı ilerleme sırası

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

- [ ] Bu depoyu Quadro'da aç. `git status --short`, `git log -5 --oneline` ile hangi sürümde olduğunu belirle. Ev bilgisayarındaki 25 Aralık belge paketini aktar; mevcut yerel çalışma üzerine körlemesine yazma. Çalışma kodu için evde son görülen taban `d6f5f05` idi. Commit veya push ancak kullanıcının açık istemiyle yapılır.
- [ ] `nvidia-smi`, Python, CUDA'lı PyTorch, PEFT, bitsandbytes, transformers, CPU/RAM/disk ve mevcut `.venv` durumunu doğrula. Çalışan CUDA ortamına toplu CPU paket kurulumu yapma. GPU kullanımını küçük `torch.cuda` denemesiyle kontrol et.
- [ ] Qwen taban snapshot `b968826d9c46dd6066d109eabc6255188de91218`, görev adaptörü `models/adapters/Qwen3-8B_semantic_expanded_v2_4bit_preflight_full_20261202/`, E5 snapshot `0e60b8d9d2166d80387f86e3b48ec9ced55f4d15` ve checkpoint'lerin gerçekten varlığını/hash bağını kontrol et. Model ağırlıklarını Git'e koyma. Eski 16 örneklik smoke adaptörünü tam eğitimle karıştırma.
- [ ] Fiziksel kaynak arşivlerini, `artifacts/preflight_offloading/physical_pools.pkl` ve manifesti (varsa) kontrol et. Havuz yoksa kaydedilmiş UCI/BUPT/EUA/NEP kaynakları ve aynı üreticiyle restore et; hash/provenance denetimi yap. Eski tahmin ve sonuç CSV/JSON'larını düşük maliyetli yeniden üretme kontrolüyle doğrula.
- [ ] Kayıtlı 2 Aralık semantik/offloading sonuçlarını ve 4 Aralık etkin sözleşme denetimini güncel proje koduna bağla. Tarihsel baseline'ları yeni deneyden ayrı tut. Yeni koşul için ayrı config, checkpoint ve çıktı dizini açacak tasarımı hazırla.

**Kabul:** GPU ve eski artifact durumu raporlanmış, eğitim ortamı korunmuş, son kanıtlar okunabiliyor. Bu aşamada yeniden Qwen/PPO eğitimi gerekmiyor.

## Q1 — Bilimsel protokol, dar kapsam ve yakın öncüller

- [ ] Yeni yöntem için tek problem tanımı ve değişkenleri yaz. Görev akışı, veri türü/durumu, aşama bağımlılığı, ortak deadline, izin koşulu, dönüşüm doğrulaması, güvenilirlik/kalite, kaynak kapasitesi ve optimizasyon hedefi. Hangi varsayım ölçülen, türetilen veya simüle edilen olarak kaydedilsin belirle.
- [ ] STEPS, UGQP, LeDRL, EdgeIntent, Deadline-Aware (10 Aralık), SecFaaS2Fog, bilgi akışında başarılı dönüşümle güvenlik bağlamı değişimi ve 2019 anonimleştirmeli hibrit cloud zamanlama patentini yöntem/denklem/durum/eylem/optimizasyon açısından karşılaştır. UGQP'nin tam metni ve Applied Soft Computing Ocak 2027 sayılı yakın çalışmanın tam yöntem ayrıntısını bulmaya çalış. Kaynak sürümü, erişilen bölüm ve açık kalan soruları kaydet. 25 Aralık aramaları mevcut notta kayıtlı; yeni protokol dondurulmadan taramayı yeniden güncelle.
- [ ] CPU payı için ilk prototipte sabit kapasite birimleri kullan; ayrı adım seçimi, gerçek iş yükü, aktarım ve bekleme süreleri ile anlamı belirle. Görev bazlı enerji önceliği semantiğe dahil edilecekse bunun ödül veya kısıt karşılığını açıkça tanımla. Güvenilirlik ve doğruluk eşiklerini eski fizik ile tutarlı tut. Bölünebilirlik/partial offloading, GNN ve bant tahsisini ayrı hipotez olmadan otomatik genişletme.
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

## Q2 — Dinamik CPU tahsisini uygulama ve fiziksel doğrulama

- [ ] Mevcut `src/task_offloading/sim/core.py`, `domain/models.py`, `env/`, `policies.py` ve testleri inceleyip hangi bileşenlerin yeniden kullanılacağını belirle. Eski atomik deneyin davranışını koruyacak ayrı deney modu veya açık sürümleme uygula. Ortak fizik çekirdeği kaynak/karar kontrolünü bütün yöntemler için sağlar.
- [ ] CPU tahsis değişkenini (örneğin `f[i,j]`, görev/aşama i için sunucu j'deki işlem hızı) eyleme bağla. İşlem süresi iş yükü/ayrılmış hızla değişir. Birden çok görev aynı sunucunun kapasitesini paylaşır: her anda `sum_i f[i,j] <= F[j]`. Tahsis ayrılınca/iş bitince/arıza olunca kapasite geri bırakılır; yeniden deneme veya kısmi başarısızlık kaynak sızıntısı yaratmaz.
- [ ] Eşzamanlı işler, kuyruk ve kapasite baskısı ekle. İlk prototip az sayıda CPU dilimi ile ayrık eylem alanında kalsın (örneğin hazır aşama, hedef, CPU miktarı; sayı/sınır geliştirme testinde belirlenir). Eylem maskesi fiziksel uygunluk, kapasite ve karar izinlerinden üretilsin; bekle/reddet seçeneklerinin gerçek maliyet ve sonuçları tanımlansın.
- [ ] Geçişler için küçük elle hesaplanabilir örnekler ve deterministik replay oluştur. Tahsis arttığında işlem süresinin uygun biçimde değiştiğini, kapasite korunumu, birden çok iş, tamamlanma, iptal/arıza ve hedef değişimi davranışını test et. Gecikme/enerji hesabı double-count yapmasın.
- [ ] Sabit/eşit CPU tahsisi ve dinamik tahsis aynı fizik/eylem zemini ile karşılaştırılabilsin. Küçük CPU prototipini çalıştır ve örnek senaryo metrikleriyle teknik rapor üret.

**Kabul:** Kaynak tahsisi gerçekten fiziksel sonucu değiştirir, ortak kapasite her geçişte korunur ve önceki atomik deneylerin regresyon testleri geçer. En az iki eşzamanlı işin aynı CPU kapasitesi için yarıştığı senaryoda ölçülen sonuç gösterilir. Bu aşama için GPU gerekmez.

## Q3 — Koşullu semantik sözleşme ve yürütme durumu

- [ ] Yeni sözleşmenin JSON/typed şemasını tasarla. Görev/akış kimliği, aşama ve bağımlılıklar, veri durumu, yürütme izni ve izin açan açık koşul, ortak zaman sınırı, varsa güvenilirlik/kalite/enerji, belirsiz alan ve evidence. İlk sürümde sonlu, doğrulanabilir koşul dili ve küçük 2–3 aşamalı işler; desteklenmeyen koşulu açık biçimde işaretleme.
- [ ] Şemayı çalışma zamanı durumuna derleyen doğrulayıcıyı uygula. Örnek koşul `raw → transformation_completed → verified` ve başarısız doğrulama. Yalnız ilgili çıktı için gözlenmiş doğrulama izni açsın; yanlış/çelişkili/eksik koşul ve yetki genişlemesi denetimi olsun. Aşamalar arasındaki veri transferi de eylem uygunluğuna bağlansın.
- [ ] MDP/ortam gözlemini aşama tamamlanma, hazır görev, ilgili veri/izin durumu, kalan süre ve ortak CPU/bağlantı durumuyla genişlet. Yeni eylem (aşama, hedef, CPU) fizik çekirdeğini çağırır. Belirsiz veya gözlenmemiş gelecekteki doğrulama sonucu politikaya verilmez.
- [ ] Referans gereksinim ile tahminin etkisini ayır. Karar maskesi tahmin/gerçek çalışma durumu üzerinden, gerçek ihlal hesabı bağımsız referans ve olay üzerinden yapılır. Doğru sözleşme ile koşul/kapasite ihlali yapılamadığını küçük örneklerde test et; yanlış çıkarım veya yanlış doğrulama onayı altında gerçek ihlali ayrıca ölç. Başarısız veya süresi dolmuş akışı sonuçlardan çıkarma.
- [ ] Statik katı izin, statik gevşek izin ve koşullu izin aynı görev dizisine uygulanabilsin. Gerçek ihtiyaç değişirse en sıkı izinli çözümün fırsat kaybettiğini ve gevşek çözümün ihlal üretebildiğini küçük senaryo ile göster. Bu örnek temsil gereksinimi kanıtı olarak raporlanır.

**Kabul:** Şema/derleyici çalışır, doğru ve başarısız doğrulamada maskeler beklenen eylemleri verir, son tarih bütün akış üzerinden ölçülür, hiçbir izin durumu gizli geleceği kullanmaz. Kayıtlı küçük örnek ve testler var. Bu aşamada Qwen yeniden eğitimi gerekmiyor.

## Q4 — Güçlü rakipler ve ilk ortak teknik deney

- [ ] En kısa tamamlanma süreli/enerji ve deadline farkındalıklı Greedy'nin koşulları, iş akışı bağımlılıkları ve CPU miktarlarını aynı bilgiyle gören sürümünü uygula. Sabit/eşit CPU, random/valid-random ve mümkünse sınırlı ufuklu lookahead kontrolleri.
- [ ] Küçük deterministik örnekte exhaustive/DP/MILP exact çözüm oluştur (aynı bilgiyle planlanan ve geleceği bilen oracle'ı ayrı adlandır). Karar kalitesi ve optimalite boşluğunu ölç. Ortak fizik fonksiyonu dışına farklı gerçek hesap yazma.
- [ ] Q2–Q3 ile elle referans sözleşmelerde küçük teknik senaryolar üret. Basit tek aşama, doğrulama başarılı/başarısız, koşullu izin, bağımlı deadline, eşzamanlı iş ve yoğun CPU durumlarından başlayıp aynı seed ile tüm yöntemleri ölç.
- [ ] Küçük PPO/MaskablePPO smoke eğitimiyle durum/eylem boyutları, rollout, maskeleme, ödül/fizik uyumu ve eylem dağılımını test et. İlk aşamada yeni mekanizmayı doğrula, sonuç zayıfsa nedenini incele; büyük eğitimden önce exact/Greedy kıyasıyla sorun yerini bul.
- [ ] Teknik kararı kanıtla. Basit işlerde ek mekanizma maliyeti, koşullu işte fırsat veya ihlal etkisi, kaynak tahsisi duyarlılığı ve kapasite korunumu tablosu. Bu küçük deney nihai insanlı ve çok seed'li makale sonucu olarak sunulmayacak.

**Kabul:** Bütün rakipler aynı senaryoları, durumu ve fizik hesaplarını kullanıyor, küçük exact çözüm kontrol edilebiliyor, prototype tabloları tekrar üretilebiliyor. Bu nokta, danışmana gösterilebilecek ilk çalışan yeni yöntem demosudur.

## Q5 — Veri kapsamı, gerçek insan referansı ve bağımsız benchmark

- [ ] Expanded-v2'nin 6.539 metni ve geçmiş 59 insan geliştirme referansını koru. Mevcut 960 kayıtlık planın tamamlanmış kısmını (40 pilot, 96 preflight, 59 kullanılabilir development + 32 training audit) envanterle. Eski atomik metinler otomatik olarak yeni koşullu referans sayılmasın; uygun örnekler ayrı şema üzerinden yeniden doğrulansın.
- [ ] Yeni koşullu iş akışı metinleri için kontrollü ve doğal Türkçe örnek aileleri. Sekiz uygulama bağlamı, tek aşama kontrolü, açık/örtük koşul, olumsuzluk, veri durumu, birden çok aşama, doğrulama başarısızlığı, çelişki ve net sayısal deadline. Kural, template ve LLM üretiminin kaynak/protokolünü kaydet. Mümkünse bağımsız insan yazımı örnekleriyle doğal dil kapsamını güçlendir.
- [ ] Pilot için küçük temsil gücü olan örnekler kullan. Etkin izin desenlerini ve koşul kombinasyonlarını say, kritik hata/karar çeşitliliği yeterli mi kontrol et. Nihai örnek sayısını pilot alan dağılımı, insan kapasitesi ve hedef etki ile belirle; bütün havuzu körlemesine etiketlemeye başlama. Orijinal metinlerin doğal olup olmadığı/kılavuz, doğallık dışlaması ve çelişki kuralları önceden yazılsın.
- [ ] İki bağımsız insan ve ayrı hakem için kör annotation, evidence span, eksik/belirsiz alanda çekimserlik ve aşama/koşul ilişkisinin doğrulaması. Ham A/B cevaplarını ve hakem gerekçesini sakla. Alan bazlı anlaşma, exact record, uygun kappa/alpha ve gizli tekrar tutarlılığı hesapla. İnsan uyuşmazlığı kılavuza dönsün, ham kayıt değişmesin.
- [ ] Grup/aile/cihaz/ifade katmanında train-development-calibration-test ayrımı dondur. Önceden skorları görülmüş test koşulunu bağımsız final diye kullanma; yeni test tahminleri/etiketleri seçim aşamasında kapalı. Eğitim etiketleri otomatik ve düzeltilmiş insan etiketleri olarak provenance ile ayrı. Final test ve model seçimi yetkisi açısından leak denetimleri yaz.
- [ ] İnsanların iş yükünü, kaç kayıt × kaç etiketleyici × hakem farkları ve süre hesabıyla kesinleştir. Gerekli minimum insan referansı olmadan final iddiasında bulunma. Uygulama/tez kapsamı için etik/veri yayımlama şartlarını danışmanlarla görüşülecek maddelerde tut.

**Kabul:** Yeni şemanın temsil gücü ve annotation protokolü pilotta kontrol edilmiş, gerekli kapsam insanlı ve ayrılmış, split manifest/hash/overlap kayıtları hazır. Tam nihai değerlendirme insan referansları Q8'den önce kapanmış olacak. Veri hazırlığı Q2–Q4 ile aynı süreçte ilerleyebilir.

## Q6 — Quadro üzerinde semantik model denemeleri

- [ ] Eski Qwen QLoRA adaptörünün yeni şemaya mevcut performansını ayrı geliştirme smoke örneklerinde ölç. Eski ağırlığın sekiz atomik alan öğrendiğini ve yeni şartnameyi kendiliğinden doğru çıkaramayabileceğini esas al.
- [ ] Yeni şemaya kural/örüntü, TF-IDF + LR veya uygun küçük yapılandırılmış sınıflandırıcı, frozen E5 ve fine-tuned E5 bağla. Yeni yapıda değişken uzunlukta aşama ve koşul ilişkilerini temsil etmek için yöntemlerin ortak desteklenen çıktı arayüzü kullanması gerekir. Bir model temsil edemiyorsa bunu açık deney sonucu olarak kaydet, farklı bilgi erişimiyle kıyaslama.
- [ ] Qwen3-8B 4-bit QLoRA'ya yeni train-dev şeması ver. Önce token uzunluğu/kesilme, VRAM ve 16–32 örnek smoke, sonra tam eğitim. Aday model/LoRA ayarı yalnız development ile seçilir. Qwen3-4B daha düşük maliyetli bir kontrol olarak değerlendirilebilir. Eğitim ayarları, tam süre, GPU belleği, revision, tohum ve veri hash tutulur. GPU kullanımı takibe alınır.
- [ ] Bütün öğrenen modeller aynı eğitim metinleri/etiket türü ve değerlendirme kayıtlarını kullanır. Eğitim bütçesi ve model boyutu farklılığını ayrıca raporla. Aynı şema doğrulayıcı/numerik parser; modelden gelen şartı gerçek dünyaya ilişkin garanti gibi yorumlama.
- [ ] Macro-F1, alan/koşul/aşama/izin doğruluğu, exact contract, kritik yasağın recall'u, belirsiz alanda abstention, raw format geçerliliği, etkin sözleşme hatası, kalibrasyon ve inference süresi/p95/VRAM ölç. Güveni ayrı development/calibration ile ayarla. Birden çok çıkarıcı seed'i veya maliyet elverdiğinde tekrarlar; kısıtları raporla. Yeni Qwen tahminlerini hash'li cache olarak dondur.

**Kabul:** Yeni koşullu şema için aynı train/dev ile karşılaştırılan çıkarıcılar ve gerçek insan referansına göre hata tablosu var. Qwen'ye yeniden eğitim kararının ölçülmüş gerekçesi, modelin tahminleri ve çalışma maliyeti kayıtlı. Bu aşama öğrenci bilgisayarındaki Quadro GPU'nun ana kullanım yeridir.

## Q7 — Öğrenen politika geliştirme ve adil benchmark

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

25 Aralık oturumunda bu liste hazırlanmıştır. Quadro'ya geçilmediği için yeni prototip, etiketleme, eğitim, benchmark veya final deney tamamlanmış olarak işaretlenmemiştir.
