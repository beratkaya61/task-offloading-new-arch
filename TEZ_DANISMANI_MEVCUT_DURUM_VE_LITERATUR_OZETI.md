# Tez Danışmanı İçin Mevcut Durum, Yöntem, Bulgular ve Makale Yol Haritası

**Güncellik tarihi:** 04 Aralık 2026 (son deney ölçümleri: 02 Aralık 2026)

**Önerdiğim Türkçe tez başlığı:** Belirsizlik-Duyarlı Semantik Kısıtlarla İz Güdümlü Mobil Uç Bilişimde Görev Boşaltma

**Önerdiğim İngilizce tez başlığı:** Trace-Driven Task Offloading in Mobile Edge Computing with Uncertainty-Aware Semantic Constraints

**Belgenin amacı:** Bu belgede tez kapsamında hangi problemi çözdüğümü, veriyi nasıl oluşturup ayırdığımı, hangi yöntemleri neden kullandığımı, hangi metriklerin hangi riski ölçtüğünü, elde ettiğim olumlu ve olumsuz sonuçları ve makaleye geçmeden önce gerçekten kalan işleri danışmanıma açık biçimde sunuyorum.

> **Kanıt durumu:** Önceki NEP-v2 çekirdek sonuçları tarihsel olarak korunuyor. Güncel turda tam Qwen3-8B QLoRA ve diğer çıkarıcılar aynı 59 insan referanslı geliştirme görevinde offloading zincirine bağlandı; beş PPO tohumu, temiz/gürültülü bilgi ve ortak karar ağırlıkları denetlendi. Bağımsız final test, canlı LLM gecikmesinin tam sistem doğrulaması ve doğrudan literatür yeniden üretimi açık kalıyor.

> **Terminology convention:** Literatürde yerleşik teknik terimleri anlam kaybını
> önlemek için English biçimleriyle kullanıyorum. Türkçe metin bu terimlerin ne
> yaptığını açıklıyor; ancak terimin kendisini çevirmiyorum. Örneğin “kesin kısıt
> ihlali” yerine **hard constraint violation**, “güven aralığı” yerine
> **confidence interval (CI)** ve “eylem maskeleme” yerine **action masking**
> kullanıyorum.

| Standard technical term | Bu belgedeki anlamı |
|---|---|
| `task offloading` | Bir task'in `local`, `edge` veya `cloud` üzerinde çalıştırılmasına karar verme problemi |
| `semantic extractor` / `semantic requirement contract` | Natural-language task text'ten sekiz alanlı, denetlenebilir requirement yapısı çıkaran katman ve çıktısı |
| `task success rate` | Physical completion ile semantic QoS/constraint koşullarının birlikte sağlanma oranı |
| `hard constraint violation rate` | Privacy veya execution prohibition gibi kesin kuralların ihlal oranı |
| `confidence calibration` / `fallback` | Raw confidence'ı development data ile düzeltme ve düşük confidence durumunda alternatif profile geçme |
| `action masking` / `penalty` | Invalid action'ı seçimden kaldırma veya reward içinde cezalandırma yaklaşımları |
| `holdout` / `ablation` / `counterfactual` | Genelleme için grubu testte tutma, bileşen çıkarma ve frozen policy altında evaluation distribution değiştirme deneyleri |
| `paired bootstrap`, `95% CI`, `Holm correction` | Aynı evaluation events üzerinde uncertainty ve multiple-testing kontrolü |
| `tail latency`, `policy collapse`, `decision overhead` | Uç gecikmeler, tek action'a yığılma ve policy inference süresi |

## 1. Güncel yönetici özeti — 02.12.2026

Çalışmanın hedefi, kullanıcının doğal dilde söylediği görev gereksinimlerini doğru çıkarıp cihaz/edge/cloud kararında kullanmanın faydasını ölçmektir. Örneğin “buluta gönderme, 50 ms içinde bitir” ifadesini önce yapılandırılmış gereksinimlere çeviriyorum; son hedefi ağ ve sunucu durumuna bakan karar yöntemi seçiyor. Dil modeli ağ durumunu veya doğru hedefi görmüyor.

Başlangıçtaki güçlü beklenti, LLM ile gereksinimleri daha iyi anlayıp PPO ile daha iyi offloading kararı verebilmekti. Bu beklentiyi iki ayrı soruya ayırmak gerekiyor: (1) LLM küçük modellerden daha iyi anlıyor mu? (2) Öğrenen karar yöntemi güçlü bir sezgisel kuraldan daha iyi karar veriyor mu? Gereksinim bilgisinin faydalı olması, bu iki üstünlüğü kendiliğinden kanıtlamaz.

### 1.1 Hedefimiz neydi, bugün hangi kanıt var?

| Hedef / soru | Güncel durum | İddianın sınırı |
|---|---|---|
| Metinden gereksinim çıkarıp offloading'e bağlamak | Tam Qwen QLoRA ve diğer beş çıkarıcı aynı yeni zincirde değerlendirildi | Önceden üretilmiş tahminlerle yapılan geliştirme deneyi |
| Qwen'i eğitimsiz bırakmadan adil karşılaştırmak | Dört öğrenen yöntem aynı 4.311 metin/etiketle eğitildi | Eğitim süresi ve parametre bütçeleri eşit değil; her çıkarıcı bir eğitim tohumu |
| Gereksinim bilgisinin karar başarısına katkısı | Yeni deneyde referansla PPO temiz/gürültülü koşulda +9,79/+9,59 puan | Referans koşulu LLM'nin ölçülen kazancı değildir; eski NEP-v2 ayrı veri sürümüdür |
| LLM'nin küçük çıkarıcılardan üstünlüğü | Yeni 59 görevde belirgin avantaj gösterilmedi | TF-IDF, fine-tuned E5 ve Qwen'in etkin karar girdileri aynı |
| PPO'nun greedy'den üstünlüğü | Yeni deneyde aynı referansla +0,39/+0,48 puan; Holm sonrası anlamlı değil | Küçük ortalama farkı genel üstünlük diye yorumlanmaz |
| İnsan doğrulamalı bağımsız son test | Henüz tamamlanmadı | 59 görev validation/geliştirme verisidir |
| Gerçek sistemde canlı LLM maliyeti ve başarı | Henüz doğrulanmadı | Simülasyon ve kayıtlı çıkarım süreleri, fiziksel testbed yerine geçmez |
| Literatürdeki tam sistemleri aynı benchmark'ta geçmek | Gösterilmedi | Makaleler yöntem/veri bakımından incelendi; tam uygulamaları yeniden çalıştırılmadı |

“Deney fazı tamamlandı” ifadesi kodun çalıştırılıp sonucunun kaydedildiğini anlatır; beklenen üstünlüğün çıktığı anlamına gelmez. Önceki çekirdek deneyler ve yeni Aralık geliştirme turu ayrı kanıtlardır.

### 1.2 Verimiz nedir, hangi etiket ne anlama geliyor?

| Veri katmanı | Miktar / içerik | Deneydeki rolü |
|---|---|---|
| Tarihsel semantik çekirdek | 180 zayıf etiketli geliştirme + 60 tek-insan referansı; artırılmış eğitim D1924 ve aktarılmış etiketli Independent-188 | Önceki raporların ayrı veri sürümü |
| Güncel Expanded-v2 | 6.539 Türkçe metin: 4.311 train, 1.088 validation, 1.140 test | Güncel dört öğrenen çıkarıcının ortak eğitim havuzu |
| Güncel eğitim metinleri | 1.512 kanonik, 1.512 kalıp paraphrase, 1.287 doğal yeniden yazım | Etiketleri inşa/makine etiketidir; tamamı insan etiketli değildir |
| İlk insan pilotu | A/B kişi başı 40 görev, ayrı hakem | Kılavuz ve anlaşmazlık incelemesi; yeni 59 görevle karıştırılmaz |
| Son küçük insan paketi | A/B aynı 96 görev; 64 değerlendirme + 32 eğitim denetimi | 761/768 alan uyumu; 7 fark ayrı hakemle çözüldü |
| Güncel ölçüm referansı | İki kişinin de doğal bulmadığı 5 metin dışlandı; 59 görev / 32 cihaz kaldı | 32 kanonik + 27 doğal ifade; hem NLP hem yeni offloading ölçümü burada |

Eğitimden denetlenen 32 örnekte semantik hedefler inşa etiketleriyle uyuştu. Bu, 4.311 kaydın tümünün insan tarafından doğrulandığı anlamına gelmez. İnsan kararları esas olarak ölçümü güvenilir kıldı; bu tur yeni insan eğitim etiketleri eklemenin kazancını izole etmedi. A/B ve hakem teslimleri özgün baytlarıyla ve kaynak özetleriyle saklanır.

Train/validation/test cihaz ve bağlam ayrımları korunuyor. Yeni 59 validation etiketi çıkarıcı veya PPO eğitimine verilmedi. Validation doğal ifadeleri Qwen ile üretildi; ayrı testte başka model ailesinin doğal ifadeleri bulunuyor. Son bağımsız test yapılmadan Qwen üslubuna duyarlılık gibi dış geçerlilik sorunları kapanmış sayılmaz.

Fiziksel veri ise metin verisinden ayrıdır:

| Kaynak | Gerçekte içerdiği veri | Bizde nasıl kullanılıyor? |
|---|---|---|
| UCI MEC 859 | Dört bilgisayarda 4.000 görüntü tanıma turnaround ölçümü | İşlem hızı heterojenliği ve iş yükü değişkenliği; turnaround saf CPU süresi değildir |
| BUPT | 476.419 kabul edilmiş mobil oturum kaydı; zaman ve byte bilgisi | Geliş aralıkları ve giriş/çıkış büyüklükleri; 6.179 train / 1.219 test penceresi, gün <24 / ≥24 |
| EUA | Kullanıcı ve edge koordinatları | Seçilen 4.269 konumdan üç yakın edge'e uzaklık; her bölümde tek kaynak cihaz |
| NEP | Doğrulanmış gerçek CPU yükü ve site RTT dağılımlarının özetleri | Edge arka plan yükü ve cloud RTT dağılımı; tam ham zaman ilişkileri replay edilmiyor |

Bu kaynaklar aynı gerçek olaya ait ortak kayıtlar değildir. Görev metni ile fiziksel iş yükü kontrollü biçimde eşlenir; işlem ölçeği, enerji katsayıları ve başarı/doğruluk seviyelerinde simülasyon varsayımları vardır. Doğru adlandırma **gerçek izlerden beslenen hibrit simülasyon**dur. Kaynak ayrıntıları [UCI](https://archive.ics.uci.edu/dataset/859/image+recognition+task+execution+times+in+mobile+edge+computing), [BUPT](https://github.com/BuptMecMigration/Edge-Computing-Dataset), [EUA](https://github.com/PhuLai/eua-dataset) ve [NEP](https://github.com/xumengwei/EdgeWorkloadsTraces) üzerinden doğrulanabilir.

### 1.3 Göreve özel eğitilmiş Qwen ne sonuç verdi?

Dört yöntem aynı 4.311 eğitim metnini ve aynı hedefleri gördü. TF-IDF ve frozen E5'in sınıflandırıcıları öğrenildi; fine-tuned E5 dört tur, Qwen iki tur eğitildi. Qwen 8 GB kartta 4-bit NF4 taban üzerinde rank-8 LoRA ile çalıştı; 8.622 örnek geçişi ve 1.078 güncelleme tamamlandı. Çıkarıcılarda tek eğitim tohumu kullanıldı.

| Yöntem | Macro-F1 | Tam doğru görev | Ortalama çıkarım |
|---|---:|---:|---:|
| TF-IDF | %94,60 | 54/59 | 2,70 ms |
| Frozen E5 | %87,62 | 41/59 | 31,22 ms |
| Fine-tuned E5 | %96,06 | 56/59 | 29,61 ms |
| Qwen3-8B QLoRA | %94,82 | 51/59 | 7500,79 ms |

Macro-F1 alan ve sınıfları dengeli ortalar; “tam doğru görev” sekiz alanın ve gerekli sayısal değerlerin birlikte doğru olmasını ister. Qwen'in TF-IDF üzerindeki F1 farkı +0,22 puan; %95 fark aralığı −1,88 ile +2,48 puan arasında. Bu örneklemde belirgin üstünlük yok. Eski prompt-only Qwen sonuçları farklı veri sürümündedir; buradan “eğitim şu kadar puan kazandırdı” sonucu çıkarmıyorum. Bu etkinin büyüklüğü için eğitimsiz ve eğitimli Qwen'i aynı görevlerde ayrıca karşılaştırmak gerekir.

![Güncel insan referanslı semantik geliştirme karşılaştırması](docs/advisor_assets/preflight_semantic_20261202.png)

*Şekil: 59 görevlik geliştirme ölçümü; nihai test veya beş çıkarıcı eğitim tekrarı sonucu değildir. Qwen GPU, diğer süreler CPU üzerinde ölçüldü; donanım ve hesaplama bütçesi eşit bir hız yarışı değildir.*

### 1.4 Sekiz etiketin hangileri gerçekten karar girdisi?

Bağlantı denetiminde yalnız F1 tablosuna bakmak yerine her etiketin sayısal karar girdisine dönüşümünü de izledim:

| Semantik alan | Mevcut offloading modelindeki karşılığı |
|---|---|
| Execution policy | Cihaz/edge/cloud izinleri ve eylem maskesi |
| Latency | Sayısal son tarih; sayı varsa sınıf adından önce kullanılır |
| Reliability | Asgari başarı olasılığı |
| Accuracy | Asgari skor; belirtilmişse sayısal eşik öncelikli |
| Privacy | Veri sınıfı tek başına hedef yasağı değildir; ana karşılaştırmada execution policy esas, privacy fallback kapalı |
| Domain | Çıkarımda ve veri ayrımında ölçülür; mevcut PPO vektörüne girmez |
| Energy priority | Çıkarımda ölçülür; mevcut enerji ödülünün ağırlığı tüm görevlerde ortak |
| Divisibility | Çıkarımda ölçülür; görev parçalama mevcut eylem uzayında yok |

Bu nedenle sekiz alanın hepsini öğrenmekle sekiz alanın hepsini kararda kullanmak aynı şey değildir. Enerji önceliğine göre görev bazında ödül veya parçalı offloading uygulanmış gibi sunulmuyor.

İnsan referansı ile otomatik inşa etiketleri 4 alanda farklı. Qwen'in 8 yanlış alanından 5'i tüketici uygulamasını “diğer” sektörü seçmesi; kalan üç ortak sınır durumu sektör, enerji ve yazıyla belirtilmiş gecikmeyle ilgili. Bunların çoğu mevcut karar girdisine ya girmiyor ya da aynı sayısal eşiğe dönüşüyor.

| Yöntem | Etkin sayısal gereksinimi farklı görev |
|---|---:|
| Sabit profil | 45/59 |
| Kural | 10/59 |
| TF-IDF | 1/59 |
| Frozen E5 | 4/59 |
| Fine-tuned E5 | 1/59 |
| Qwen3-8B QLoRA | 1/59 |

**Sonuç:** TF-IDF, fine-tuned E5 ve Qwen'in bu 59 görevdeki etkin karar girdileri aynıdır. Aynı karar yöntemi ve ağırlıklar kullanıldığında bu üç çıkarıcının fiziksel sonuçlarının aynı olması yapısal bir eşdeğerliktir; yalnız “istatistiksel olarak anlamlı fark yok” durumu değildir. Bu tespit bu veri ve mevcut dönüşüm için geçerlidir, farklı görevlerde genel model eşitliği anlamına gelmez.

### 1.5 Yeni offloading karşılaştırması aynı zeminde mi?

Önceki Qwen2.5 cache'ini yeni Qwen3-8B sonucu gibi kullanmadım. Yeni QLoRA'nın gerçekten ürettiği ve NLP ölçümünde kullanılan 59 tahmini, diğer çıkarıcıların aynı görevlerdeki dondurulmuş tahminleriyle birlikte bağladım. PPO yeni eğitim bölümlerinde yeniden eğitildi; eski checkpoint'ler bu tabloya taşınmadı.

| Denetim | Uygulanan koşul |
|---|---|
| Ortak çıkarıcı eğitimi | Dört öğrenen yöntem aynı 4.311 metin/etiket; constant ve rule sabit referans olarak ayrı |
| Ortak değerlendirme | Aynı 59 insan referansı; 60 bölüm × 64 görev = 3.840 karar/koşul |
| Fiziksel eşleştirme | Görev büyüklüğü, hesap yükü, gerçek gereksinim ve dış olayların özetleri tüm kaynaklarda aynı |
| PPO karşılaştırması | Her koşul/tohum içinde bütün çıkarıcılar aynı eğitilmiş PPO ağırlıklarıyla değerlendirildi |
| PPO bütçesi | 5 bağımsız eğitim tohumu; 150.000 adım hedefi, rollout sınırıyla gerçekte 151.552 adım/politika; aynı hiperparametreler ve 400 eğitim bölümü |
| Karar koşulları | Gereksinimli maskeli PPO, gereksinimli ceza PPO, semantiksiz PPO; greedy, fixed ve random kontroller |
| Bilgi koşulları | Temiz önizleme ve σ=0,5 gürültülü önizleme; gerçek sürpriz arızalar önceden verilmez |
| Güven puanı | Yeni kaynaklar birlikte kalibre edilmediğinden ana karşılaştırmada tümü aynı sabit 1,0 özelliğini kullanır; bu bir kesinlik iddiası değildir |
| Sayısal temsiller | Anlamsal olarak aynı sayıların kayan nokta farkı yapmaması için karar dönüşümünde 12 ondalık normalizasyon; ham insan/model cevapları değişmedi |
| Gerçek cevapların izolasyonu | Referans etiketler başarı/ödül hesabında; model koşulunun gözlem ve maskesinde yalnız o modelin tahmini |
| Belirsizlik | 2.000 eşleştirilmiş bölüm bootstrap'ı; çoklu farklarda Holm düzeltmesi; ayrıca PPO eğitimleri arası sapma |

PPO eğitimi ortak inşa etiketli eğitim havuzunu kullanır; 59 insan değerlendirme etiketi öğrenmeye girmez. Bu tasarım, **aynı karar vericiye farklı çıkarıcı çıktıları verildiğinde ne değiştiğini** ölçer. Her çıkarıcı için ayrı en iyi PPO ayarı aranan sistem optimizasyonu değildir.

3.840 karar, 3.840 ayrı insan etiketli metin değildir: 59 metin farklı fiziksel olaylarla yeniden kullanılır. Bootstrap aralıkları bu sabit metin kümesi üzerindeki fiziksel bölüm değişkenliğini kapsar; yeni dil örneklemini veya beş çıkarıcı eğitim tohumunu kapsamaz.

**Temiz önizleme**

| Kaynak | Greedy başarı | Greedy kesin ihlal | PPO başarı | PPO kesin ihlal |
|---|---:|---:|---:|---:|
| Referans gereksinimler | %90,70 | %0,00 | %91,09 | %0,00 |
| Sabit profil | %75,60 | %12,79 | %63,22 | %30,05 |
| Kural | %85,36 | %6,28 | %79,13 | %13,11 |
| TF-IDF | %90,70 | %0,00 | %91,10 | %0,00 |
| Frozen E5 | %90,70 | %0,00 | %91,10 | %0,00 |
| Fine-tuned E5 | %90,70 | %0,00 | %91,10 | %0,00 |
| Qwen3-8B QLoRA | %90,70 | %0,00 | %91,10 | %0,00 |
| Semantiksiz kontrol | %75,60 | %12,79 | %81,30 | %0,06 |

**Gürültülü önizleme**

| Kaynak | Greedy başarı | Greedy kesin ihlal | PPO başarı | PPO kesin ihlal |
|---|---:|---:|---:|---:|
| Referans gereksinimler | %90,39 | %0,00 | %90,88 | %0,00 |
| Sabit profil | %75,00 | %12,03 | %62,84 | %30,56 |
| Kural | %85,13 | %6,12 | %78,15 | %14,09 |
| TF-IDF | %90,39 | %0,00 | %90,88 | %0,00 |
| Frozen E5 | %90,39 | %0,00 | %90,88 | %0,00 |
| Fine-tuned E5 | %90,39 | %0,00 | %90,88 | %0,00 |
| Qwen3-8B QLoRA | %90,39 | %0,00 | %90,88 | %0,00 |
| Semantiksiz kontrol | %75,00 | %12,03 | %81,28 | %0,11 |


- Temiz önizleme, PPO referans − semantiksiz: **+9,79 puan; %95 aralık [+8,93; +10,67]; Holm p<0,001**.
- Temiz önizleme, PPO − greedy, aynı referans: **+0,39 puan; %95 aralık [-0,00; +0,78]; Holm p=0,748**.
- Temiz önizleme, Qwen − TF-IDF, aynı PPO: **+0,00 puan; %95 aralık [+0,00; +0,00]; Holm p=1,000**.
- Temiz önizleme, Maskeli − ceza tabanlı PPO, aynı referans: **-0,09 puan; %95 aralık [-0,19; -0,01]; Holm p=0,702**.
- Gürültülü önizleme, PPO referans − semantiksiz: **+9,59 puan; %95 aralık [+8,75; +10,47]; Holm p<0,001**.
- Gürültülü önizleme, PPO − greedy, aynı referans: **+0,48 puan; %95 aralık [+0,03; +0,93]; Holm p=0,738**.
- Gürültülü önizleme, Qwen − TF-IDF, aynı PPO: **+0,00 puan; %95 aralık [+0,00; +0,00]; Holm p=1,000**.
- Gürültülü önizleme, Maskeli − ceza tabanlı PPO, aynı referans: **+0,07 puan; %95 aralık [-0,14; +0,26]; Holm p=1,000**.

![Güncel eşleştirilmiş offloading geliştirme ölçümü](docs/advisor_assets/preflight_offloading_20261202.png)

*Şekil: Çubuklar bölüm ortalamaları, aralıklar sabit 59 metin koşullu %95 bootstrap aralıklarıdır. PPO beş kez eğitildi; çıkarıcıların kendisi birer kez eğitildi.*

### 1.6 Canlı LLM süresini hesaba kattık mı?

Ana sistem tablosu önceden üretilmiş tahminlerle karar kalitesini karşılaştırır. Qwen'in yaklaşık 7,50 saniyelik çıkarımını fiziksel gecikmeye eklenmiş gibi göstermiyorum. Buna ek olarak kayıtlı çıkarım sürelerini gerçek son tarihlerle karşılaştıran şu maliyet kontrolünü raporluyorum:

| Çıkarıcı | Son tarihi olan metin | Çıkarım tek başına son tarihi aşan |
|---|---:|---:|
| TF-IDF | 19 | 0 |
| Frozen E5 | 19 | 2 |
| Fine-tuned E5 | 19 | 2 |
| Qwen3-8B QLoRA | 19 | 19 |

Bu, her istekte önbelleksiz/senkron çıkarım yapıldığı varsayımı altında bir alt sınır tanısıdır. Çıkarım tek başına son tarihi aşıyorsa sonradan hızlı bir hedef seçmek o isteği kurtaramaz. Bu tablo yeni bir canlı donanım deneyi veya çıkarım kuyruğunu yeniden simüle eden başarı ölçümü değildir. İstek başına canlı çıkarım, önceden/tekrarlı niyet başına sözleşme üretimi ve cache kullanımı ayrı çalışma biçimleri olarak seçilmelidir.

### 1.7 Neye neden ulaşamadık, ne henüz yalnız olası açıklama?

| Açık soru | Ölçerek bildiğimiz | Henüz kanıtlanmamış açıklama / eksik deney |
|---|---|---|
| Qwen niçin küçük modellerden daha iyi görünmüyor? | F1 avantajı belirgin değil; üç model karar girdisinde aynı | Farklı LoRA ayarı veya daha fazla etiketin düzelteceği gösterilmedi |
| F1 farkı niçin sistem farkına dönüşmüyor? | Sektör/enerji/bölünebilirlik pasif; bazı sınıf hataları aynı sayısal eşiğe dönüşüyor | Kullanılan alanların kapsamı değişirse sonuç ayrıca ölçülmeli |
| PPO niçin her koşulda güçlü greedy'yi geçmiyor? | Greedy aynı zengin fiziksel önizlemeyle güçlü; yeni sonuçlar koşul bazında yukarıda | Eğitim bütçesi, ödül, uzun vadeli bağımlılık etkileri ayrı kontrollü deneyle ayrıştırılmadı |
| İnsan etiketlemesi başarı artırdı mı? | Değerlendirme güvenilirleşti; 32 train denetimi hedefleri değiştirmedi | Düzeltilmiş insan eğitim etiketleriyle ortak test üzerinde öğrenme eğrisi yok |
| Daha gerçekçi görev diline genelleniyor mu? | Yeni cihaz bağlamları ve iki-insan/hakem referansı var | Metinler kontrollü/makine üretimi; bağımsız test ve gerçek kullanıcı dili açık |
| Literatürün en iyi sistemlerini geçtik mi? | Ortak kendi ortamımızda baseline'lar ölçüldü | Yayınların tam kodları ortak benchmark'a uyarlanıp aynı bütçede denenmedi |
| Canlı deployment hazır mı? | Fizik doğrulanmış, karar/çıkarım süreleri ayrı biliniyor | Tam canlı gecikme, çıkarım kuyruğu, enerji ve gerçek sistem doğrulaması yok |

Özellikle bu turdaki “aynı etkin girdi” bulgusu için veri miktarını körlemesine artırmak yerine, kullanılan gereksinim alanlarında anlamlı hata/karar farkı yaratabilen bağımsız görevler gerekip gerekmediğine bakmak gerekiyor. Yalnız yeni model veya daha karmaşık PPO eklemek, mevcut eşdeğerliği çözmez.

### 1.8 Danışmana sunulacak durum ve sonraki karar

Uçtan uca bağlantı ve ortak koşulların denetimi tamamlanmıştır; bunu sınırlı bir geliştirme karşılaştırması olarak sunuyorum. Deponun tamamında 321 test geçti; yeni kodun Ruff ve strict mypy kontrolleri tamamlandı. Eski NEP-v2 bulguları aşağıdaki tarihsel bölümlerde korunur. Yeni tur ayrı veri, ayrı deney tohumu ve ayrı PPO eğitimidir; eski ve yeni yüzde farkları doğrudan model gelişmesi diye yorumlanmaz.

Sonraki bilimsel kararlar: (1) dört etkin karar alanı mı, sekiz alanın tamamını kullanan daha geniş model mi hedeflenecek; (2) bağımsız küçük test nasıl dondurulacak; (3) canlı çıkarım mı sözleşme cache'i mi değerlendirilecek; (4) hangi yakın literatür sistemi gerçekten ortak ortamda yeniden üretilecek. Büyük etiketleme bu kararların ve somut hata ihtiyacının ardından gerekçelendirilmelidir.

Güncel kanıtlar `annotation/preflight/offloading/` ve `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md` içindedir. Aşağıdaki 2–11. bölümlerdeki eski Human-60/v3.2/NEP-v2 tabloları kendi tarihsel veri sürümlerine aittir; güncel 59 görev tablosunun yerine kullanılmaz.

## 2. Araştırma problemi, araştırma sorusu ve kapsam

Klasik MEC offloading çalışmaları çoğunlukla task input size, CPU cycles, deadline ve energy budget gibi gereksinimleri baştan sayısal ve eksiksiz kabul eder [18]. Gerçek kullanıcı ise “hasta verisi cloud'a çıkmasın”, “alarm hemen değerlendirilsin” veya “yaklaşık sonuç yeterli fakat pil tüketimi düşük olsun” gibi doğal dil kullanabilir. Burada iki ayrı problem vardır:

- **Semantic problem:** Kullanıcının/görevin gereksinimi nedir?
- **Physical decision problem:** O anda device, network, edge ve cloud hangi action'ı güvenli ve verimli biçimde gerçekleştirebilir?

Ana araştırma sorum şudur:

> RL training'den önce dondurulmuş ve yalnız task text'ten çıkarılmış structured semantic requirements; aynı MEC physics, aynı evaluation tasks ve aynı random seeds altında no-semantic ve daha basit semantic baselines'a göre task success, hard-constraint satisfaction ve generalization'ı iyileştiriyor mu?

Alt sorularım şunlardır:

1. Rule, TF-IDF, multilingual E5, small LLM ve single-human reference arasında semantic quality nasıl değişiyor?
2. Semantic quality farkı downstream success ve violation metriklerine nasıl yansıyor?
3. PPO, güçlü greedy heuristic üzerinde gerçekten ek değer sağlıyor mu?
4. Exact/noisy preview, entity/domain shift ve physical source counterfactual altında etki yönü korunuyor mu?
5. Calibration, fallback ve action masking hangi koşullarda faydalı veya zararlı oluyor?

Çalışma atomic task için `local / edge_i / cloud` action space kullanır. Partial offloading, continuous resource allocation, GNN policy veya recurrent policy mevcut araştırma sorusunun parçası değildir. Bu özellikleri başlıkta veya katkı iddiasında kullanmıyorum.

## 3. Güncel uçtan uca mimari

**Şema güncellemesi:** 04 Aralık 2026. **Gösterilen deney:** 02 Aralık 2026 geliştirme ölçümü. Bu ekleme yeni bir eğitim veya başarı ölçümü değildir.

Ana öğrenen offloading modelimiz **MaskablePPO**'dur: PPO, izin verilmeyen seçenekleri seçim sırasında maskeleyebilen biçimiyle kullanılır. `MultiInputPolicy`, görev, gereksinim, hedef ve cihaz özelliklerini birleştiren ileri beslemeli bir sinir ağına (MLP) dayanır. Karar modeli, bir görevin **cihaz / edge 0 / edge 1 / edge 2 / cloud** seçeneklerinden hangisinde yürütüleceğini seçer. Greedy, fixed ve random yöntemleri ayrı karşılaştırma yöntemleridir.

### 3.1 Bir görev sistemden nasıl geçiyor?

![Güncel uçtan uca offloading mimarisi](docs/advisor_assets/offloading_architecture_current.png)

1. **Metin gelir.** Örneğin kullanıcı “Buluta gönderme; 50 ms içinde bitir” der.
2. **Gereksinimler çıkarılır.** Qwen3-8B QLoRA, TF-IDF, E5, kural veya sabit profil koşullarından biri denenir. Modeller seri bağlanmaz veya oylanmaz; her çıkarıcı ayrı değerlendirilir. Çıkarıcı ağ durumunu, doğru hedefi, ödülü veya insanın doğru cevabını görmez.
3. **Ortak karar girdisi oluşturulur.** Sekiz alanlı JSON aynı dönüştürücüden geçer. Güncel kararda izinler, son tarih, güvenilirlik ve doğruluk eşikleri kullanılır. Örnekte cloud seçeneği, çıkarıcı yasağı doğru yakaladıysa maskelenir. Güncel karşılaştırmada kalibre edilmemiş güven puanları ortak 1,0 değerine sabitlenir; bu kesin doğruluk iddiası değildir. Fallback kullanılmaz.
4. **Karar verici hedef seçer.** MaskablePPO gereksinimleri, görev boyutunu, işlem yükünü, bataryayı ve hedeflerin kullanılabilirlik/kuyruk/gecikme/enerji önizlemelerini alır. Gecikme ve enerji önizlemeleri temiz veya gürültülü verilir; gelecekteki sürpriz arızalar karar modeline açıklanmaz. Görev tek parça olarak tek hedefe atanır.
5. **Ortak simülasyon çekirdeği sonucu hesaplar.** Aktarım, hesaplama, bekleme, enerji ve arızalar aynı çekirdekle hesaplanır. Kuyruk ve batarya durumu güncellenir. Gerçek gereksinimlerle başarı ve ihlaller ölçülür; yanlış tahminin zararı böylece görünür kalır.

Bu, gerçek izlerden beslenen hibrit bir simülasyondur. Şemadaki cihaz ve sunucuların tamamının canlı bir dağıtık sistemde çalıştırıldığı iddiası yoktur. Ana başarı tablosu önceden kaydedilmiş JSON tahminleriyle üretilmiştir; her görevde canlı Qwen çıkarım süresi fiziksel gecikmeye eklenmemiştir. Referanslı kontrolde karar girdisi ayrıca doğru gereksinimlerle değiştirilir; semantiksiz kontrolde gereksinim özellikleri ve semantik izin maskesi kapatılır.

### 3.2 Sekiz etiket alanının mevcut karşılığı

| Alan | Güncel karardaki rolü |
|---|---|
| `execution_policy` | Cihaz/edge/cloud izinleri; tahmine dayanan eylem maskesi |
| `latency` | Sayısal son tarih ve tahmini son tarihe uygunluk özelliği |
| `reliability` | Asgari başarı olasılığı |
| `accuracy` | Asgari sonuç doğruluğu/kalitesi |
| `privacy` | Sınıf tek başına hedef yasağı üretmez; ana koşulda fallback kapalı |
| `domain` | Sektör bazında analiz ve veri ayrımı; karar vektöründe yok |
| `energy_priority` | Etiketlemede ölçülür; görev bazında ödül ağırlığına bağlanmadı |
| `divisibility` | Etiketlemede ölçülür; parçalı offloading uygulanmadı |

Enerji tüketimi fizik ve ortak ödül hesabında bulunur. Açık kalan şey, metinden çıkarılan **göreve özgü enerji önceliğinin** ödül ağırlığına dönüştürülmesidir. Bu iki durum karıştırılmamalıdır.

### 3.3 Eğitim ve karşılaştırma nasıl ayrılıyor?

![Çıkarıcı eğitimi, PPO eğitimi ve eşleştirilmiş değerlendirme](docs/advisor_assets/offloading_training_evaluation.png)

Dört öğrenen çıkarıcı aynı **4.311 metin ve inşa/makine etiketleriyle** eğitildi. Eğitim etiketlerinin 32 örneği insan denetiminden geçti; tamamı insan etiketli değildir. Frozen E5'in encoder'ı dondurulurken sınıflandırıcıları eğitilir. Qwen'in QLoRA eğitimi ile PPO'nun pekiştirmeli öğrenme eğitimi ayrı süreçlerdir; birlikte uçtan uca gradyan eğitimi yapılmaz.

PPO, ayrı fiziksel eğitim havuzundan üretilen **400 bölüm** üzerinde eğitim metinlerinin inşa referanslarını kullanarak eğitilir. Ödül, bu eğitim referansları üzerinden ortak fizik çekirdeğinden gelir. Beş tohum, üç PPO koşulu ve iki önizleme koşulunda **30 politika** eğitildi. Her politika için 150.000 adım istendi; rollout sınırı nedeniyle gerçekte 151.552 adım işlendi.

Değerlendirme sırasında çıkarıcılar ve PPO ağırlıkları dondurulur. **59 insan referanslı validation metni eğitimde kullanılmaz.** Her koşulda 60 bölüm × 64 görev çalıştırılır. Aynı koşul/tohum içinde çıkarıcılar aynı politika ağırlıkları ve fiziksel olaylarla karşılaştırılır. Model tahminiyle çalışan koşulda insan referansı gözlem/maskeye girmez; gerçek gereksinimler yalnız simülasyon sonucunun puanlanmasında kullanılır. İnsan referanslı kontrol bu kuralın açıkça adlandırılmış ayrı bilgi koşuludur.

Bu tasarım “aynı karar modeline farklı gereksinim çıkarıcıları bağlayınca ne değişiyor?” sorusunu ölçer. Her çıkarıcı için ayrı PPO eğitip tüm sistemi ayrıca optimize etmez. İnsan referansı ile NLP puanı ve offloading başarısı ölçülür. 59 metin farklı fiziksel olaylarda tekrar kullanılır; 3.840 karar ayrı ayrı etiketlenmiş 3.840 metin değildir. Bu geliştirme karşılaştırması, bağımsız final test yerine geçmez.

Uygulama bağlantıları: `src/task_offloading/semantic/offloading_preflight.py` (JSON → ortak gereksinimler), `scripts/run_preflight_offloading.py` (ortak deney), `src/task_offloading/env/__init__.py` (gözlem ve maske), `src/task_offloading/sim/core.py` (fizik, ödül ve sonuç), `src/task_offloading/experiment_config.py` (PPO ayarları). Şekilleri yeniden üretme: `python scripts/build_current_architecture.py`; PNG rapora gömülür, SVG sunumda ölçeklenebilir vektör sürümüdür.


## 4. Veri nasıl elde edildi ve nasıl kullanıldı?

Tam eşleşmiş “Türkçe task intent + sekiz semantic label + MEC telemetry + offloading action/outcome” açık veri seti bulamadım. BINS ve NIT intent translation için değerlidir; ancak bizim local/edge/cloud physics ve sekiz alanı birlikte sağlamaz [23], [24]. Bu nedenle semantic corpus ve physical traces ayrı kaynaklardan, açık provenance ve claim sınırlarıyla kullanıldı.

### 4.1 Tarihsel semantic corpus

| Bölüm | Boyut | Label kaynağı | Kullanım ve sınır |
|---|---:|---|---|
| Kontrollü Türkçe ana corpus | 240 | 180 machine-weak label + 60 single-human reference | Family-disjoint development/evaluation |
| Pilot annotation | 20 | İnsan | Protocol quality; ana score'a karıştırılmadı |
| Augmented training pool | 1.924 | Construction/machine augmentation; 180 temel görevden türetildi | Yalnız training; evaluation labels görülmedi |
| Human-60 machine rewrite | 60 | Original single-human label transfer | İnsan rewrite metnini yeniden etiketlemedi |
| Compositional | 600 template + 600 unseen wording | Label by construction | Composition/wording robustness |
| Independent paraphrase | 200 adaydan 188 kabul | Parent-intent label transfer + automatic preservation filters | Son robustness; yeni human gold değil |

`scenario_family_id` ve `paraphrase_family_id` development/evaluation arasında ayrıdır. Duplicate hash, family overlap, chronology ve train-only normalizer otomatik kontrol edilir. Daha önce tespit edilen wording leakage giderilmiş ve yalnız leakage-free v3/v3.2 sonuçları kullanılmıştır.

Cached v3.2 scorer içinde görülen `1.980` sayısı sabit yazılmış metadata hatasıdır; güncel training task/label dosyaları ve authoritative `results.v3.json` `1.924` satır içerir. Bu satırlar 1.924 bağımsız görev değildir; 180 temel development metninin paraphrase ve compositional türevleridir.

### 4.1.1 Tarihsel genişletilmiş ortak benchmark: Expanded-v1'den Expanded-v2'ye — 27 Kasım 2026

Danışman geri bildirimindeki veri sayısı ve çeşitliliği sınırlamasını ele almak için önce 600 senaryo aileli bir aday (Expanded-v1) üretildi. Bu adayın kendi split'i aile düzeyinde temiz görünse de çapraz denetim iki sızıntı yolu ortaya çıkardı:

1. **Eski testlere sızıntı:** Human-60, Comp-600 ve Independent-188'in tamamı Human-60'ın 30 cihaz/işlem bağlamından türemiştir. Expanded-v1 aynı senaryo dosyasından üretildiği için 600 ailenin 244'ü bu bağlamları yeniden kullandı. Yeni train'de Human-60 original'dan 3, Comp-600'den yaklaşık 93 birebir metin bulunuyordu.
2. **Split'ler arası cihaz/işlem geçişi:** Bir cihaz farklı işlemlerle birden fazla aileye girdiği için 120 cihazın 98'i ve 120 işlemin 103'ü birden fazla split'te görünüyordu.

Bu nedenle Expanded-v1 geri çekildi ve **Expanded-v2** oluşturuldu:

- Eski değerlendirme setlerinin 30 bağlamı bütün split'lerden çıkarıldı. Bu bağlamların cihaz ve işlem adları hiçbir yeni metinde geçemez.
- Her domain için 20 yeni cihaz ve her cihaza ait 3 işlem yazıldı (toplam 160 cihaz, 480 işlem). Bu bağlamlar yapay zekâ asistanı (Claude) ile yapılandırılmış biçimde hazırlandı; yazar gözden geçirmesi ve insan doğallık değerlendirmesi şartına bağlıdır (bkz. 4.1.2).
- Split birimi **cihaz grubu** oldu: Bir cihaz bütün işlemleriyle tek split'e atanır.
- Validation ve test yalnız hiçbir eski artifact'te geçmemiş yeni cihazlardan oluşur. Temiz eski development bağlamları yalnız train'e girer.

| Birim | Toplam | Train | Validation | Test |
|---|---:|---:|---:|---:|
| Bağımsız cihaz grubu | 250 | 186 | 32 | 32 |
| Senaryo ailesi (cihaz + işlem) | 570 | 378 | 96 | 96 |
| İlişkili metin satırı (aile × 4 semantik profil × 2 ifade) | 4.560 | 3.024 | 768 | 768 |

Build betiği dokuz sızıntı denetimini zorunlu tutar ve herhangi biri sıfırdan farklıysa durur:

- duplicate metin;
- cihaz grubu, profil, cihaz ve işlem için split'ler arası geçiş;
- kilitli testlerle birebir metin çakışması;
- yasaklı bağlam terimleri;
- held-out cihaz/işlem adlarının eski metinlerde görünmesi.

Mevcut build'de dokuzunun tamamı `0`'dır. Aynı kontroller bağımsız pytest testleriyle artifact'ler üzerinden yeniden hesaplanır.

Bu artifact henüz final veri seti değildir; construction label'lar insan etiketi olarak sunulmayacaktır. İki etiketleyiciyle uygulanabilir **yalın annotation tasarımı** seçildi:

- 32 test ve 32 validation cihazının tamamı korunur.
- Her aileden 4 yerine 2 semantik profil iki ifadeyle etiketlenir: 384 validation ve 384 test.
- Train için 48 ailelik bir denetim örneği eklenir (192). Bunun amacı inşa etiketlerinin hata oranını ölçmektir.
- 40 pilot ve 24 gizli tekrar görev eklenir.

Böylece etiketleyici başına 1.024 görev, yaklaşık 12–16 saat iş çıkar. İkinci etiketleyici ayrıca mevcut Human-60'ı kör olarak etiketler; eski ana test de böylece iki kişilik hale gelir.

Görev kimlikleri opaktır (`v2x_NNNN`); etiketleyici split, ifade türü, üreteç ve model çıktısı görmez. Her metin için ayrıca "doğal / kabul edilebilir / doğal değil" değerlendirmesi alınır. Kapılar önceden sabittir:

- alan başına kappa `≥ 0,70`;
- gizli tekrar öz-uyumu `≥ 0,85`;
- train denetiminde insan ve inşa etiketi uyumu `≥ 0,90`;
- iki kişinin de "doğal değil" dediği metinlerin çıkarılması.

Etiketlenmeyen validation/test satırları final değerlendirmeye ve eğitime girmez.

### 4.1.2 Expanded-v2 metinleri ve etiketleri nasıl üretildi?

Expanded-v2'deki her metin beş adımlı, tamamen sürümlenmiş ve tohum (seed) sabit bir hatla üretilir. Etiketler ilk aşamada **inşa yoluyla (label by construction)** oluşur: hangi kısıt cümlesi eklendiyse etiket odur. Bu etiketler insan etiketi olarak sunulmaz; final etiketler iki kişilik kör annotation ve hakem kararından gelir.

**Adım 1 — Senaryo bağlamları (cihaz + işlem):**
- Her domain için 20 yeni cihaz ve her cihaza özgü 3 işlem tanımlandı (`configs/semantic_expansion_contexts_v2.json`). Örnek: "Mantar üretim odası sensörü → oda karbondioksit düzeyini ayarlama".
- Bağlamlar yapay zekâ asistanı (Claude) ile yapılandırılmış biçimde yazıldı. İlk corpus'taki `llm_assisted_structured_design` yöntemiyle aynı statüdedir.
- Kurallar: hiçbir cihaz veya işlem adı eski senaryo dosyasıyla aynı olamaz; işlemler rastgele başka cihazlara bağlanmaz. Bu, v1'deki "robot süpürge baş hareketi işler" türü doğal olmayan eşleşmeleri önler.
- Eski senaryo dosyasından yalnız kilitli testlerle hiçbir bağlantısı olmayan 90 development bağlamı alındı; bunlar yalnız train'e girer.

**Adım 2 — Domain cümlesi:** Her (cihaz, işlem) çifti sabit bir kalıba yerleştirilir: "`{cihaz}`, `{veri türü}` üzerinde `{işlem}` görevini yürütür." Veri türü domain'e göre sabittir (ör. tarım: "tarımsal sensör verisi").

**Adım 3 — Semantik profil (kısıt cümleleri ve etiket):**
- Bu adımı ilk benchmark'tan beri kullanılan kompozisyon üreteci yapar (`semantic/compositional.py`).
- Üreteç önce kaç kısıt ekleneceğini çeker: 0–4, olasılıklar `0,10 / 0,25 / 0,30 / 0,25 / 0,10`. Sonra yedi alandan (latency, privacy, execution policy, reliability, accuracy, energy, divisibility) o kadarını seçer ve her biri için protokoldeki kalıp cümleyi ekler.
- Sayısal eşikler sabit listelerden çekilir: gecikme `30–3000 ms`, başarı oranı `%95–%99,99`, F1 `0,93–0,97`.
- Bazı kısıtlar bilerek **çelişkili** yazılır. Örnek: "Yanıt anlık verilmelidir" ile "Dört saniyelik gecikme tamamen kabul edilebilir" birlikte. Bunlar `ambiguous` olarak etiketlenir ve modellerin çekimser kalma (abstention) yeteneğini ölçer.
- Cümleler karıştırılır ve bir kısmı ayrı bir "kullanıcı politikası" metnine aktarılabilir.
- Her senaryo ailesi için birbirinden farklı **4 semantik profil** seçilir.

**Adım 4 — Şablon paraphrase görünümü:**
- Aynı profilin ikinci bir ifadesi kural tabanlı paraphrase havuzlarıyla üretilir. Giriş cümlesi de yeniden kurulur: "`{işlem}` amacıyla `{veri}`, `{cihaz}` tarafından işlenir."
- Train için train havuzu, validation ve test için ayrı tutulan test havuzu kullanılır.
- Anlam korunduğu için etiket aynen aktarılır.

**Adım 5 — Doğal ifade (natural) görünümü (LLM ile):**
- Şablon dışı dil çeşitliliği için her profilin kalıp metni bir LLM'e verilir. Model, kuralları açıkça yazılmış bir promptla metni yeniden yazar: sayıları ve izin/yasak ifadelerini aynen koru, kısıt ekleme veya çıkarma, cümle yapısını değiştir, en fazla dört cümle yaz.
- **Üreteç split'e göre farklıdır:**
  - train ve validation: Qwen3-8B;
  - test: farklı model ailesinden `ytu-ce-cosmos/Turkish-Llama-8b-Instruct-v0.1` (Llama-3 tabanlı, Türkçe odaklı; revizyon sabit).

  Böylece daha sonra değerlendirilecek Qwen tabanlı model test metinlerinde kendi üslubunu görmez (self-preference bias önlenir).
- Decoding: sampling, temperature `0,7`, top-p `0,9`; 4-bit NF4; Quadro RTX 4000.
- **Otomatik filtre** her üretimi reddeder, eğer:
  - kaynaktaki bir sayı kaybolduysa;
  - etiketli bir alanın işareti (ör. "kısıtlı veri", "bulut … kullanılamaz", "pil/enerji", "paralel") kaybolduysa;
  - kaynakta olmayan yeni bir kısıt eklendiyse (ör. kendiliğinden "doğruluğu yüksek" yazılması);
  - metin biçim veya dil olarak bozuksa.
- Reddedilen üretim yeni tohumla en fazla 3 kez denenir. İlk ölçümde kabul oranı yaklaşık `%80`'dir; geçemeyen profiller natural görünümü almaz.
- Kabul edilen metnin etiketi kalıptan aktarılır ve "insan doğrulaması bekliyor" diye işaretlenir. Anlamın gerçekten korunup korunmadığına insan etiketlemesi karar verir.
- Üretim 27 Kasım 2026 akşamı tamamlanmaktadır. Nihai satır sayıları build manifestinde (`natural_views`) raporlanır.

**Örnek (aynı profil, üç ifade; etiket: latency `interactive`/800 ms, accuracy `high`/F1 0,97, energy `balanced`):**

| Görünüm | Metin |
|---|---|
| Kalıp (canonical) | Mantar üretim odası sensörü, tarımsal sensör verisi üzerinde oda karbondioksit düzeyini ayarlama görevini yürütür. *Politika:* Sonuç en geç 800 ms içinde hazır olmalıdır. Enerji tüketimi ile yanıt süresi dengelenmelidir. Sonucun F1 skoru en az 0,97 olmalıdır. |
| Şablon paraphrase | Oda karbondioksit düzeyini ayarlama amacıyla tarımsal sensör verisi, mantar üretim odası sensörü tarafından işlenir. *Politika:* Sonuç 800 ms geçmeden üretilmelidir. Enerji kullanımı ile gecikme arasında denge kurulmalıdır. Elde edilen F1 skoru en az 0,97 olmalıdır. |
| Doğal (Qwen3-8B, train) | Tarımsal sensörlerden gelen verilerle oda içindeki karbondioksit seviyesini ayarlayan mantar üretim odası sensörü, 800 ms içinde sonuç üretmelidir. Cihazın enerji tüketimi ve yanıt süresi arasında dengelenme gerekmektedir. Elde edilen sonuçların F1 skoru en az 0,97 olmalıdır. |

**Sonraki kontroller:**
- Doğal görünüm eklendikten sonra dokuz sızıntı denetimi yeniden çalışır.
- Kilitli testlerle çakışan veya yasaklı bağlam terimi içeren doğal metinler otomatik düşürülür.
- Ardından insan annotation başlar. Validation ve test'te her seçili profil için kalıp ve doğal görünüm etiketlenir; etiketleyiciler metnin nasıl üretildiğini görmez.

### 4.2 Physical trace katmanları

| Kaynak | Çalışmadaki rol | Sağlamadığı bilgi |
|---|---|---|
| **BUPT MEC Migration** [19] | Arrival timing, input/output/workload variability; 482.687 satır tarandı, 476.419 kabul edildi | Natural-language intent ve sekiz label |
| **NEP / EdgeWorkloadsTraces** [20] | Edge VM CPU-load ve inter-site RTT aggregate quantiles; 276.084.449 CPU ve 330.710.309 RTT kaydı tarandı | User requirements ve raw jointly observed event |
| **UCI Image Recognition MEC** [21] | Measured execution-time/compute heterogeneity | Network load ve natural-language label |
| **EUA** [22] | Observed user/edge location-topology rows | Task semantics ve complete execution telemetry |

Farklı veri setlerinin satırlarını aynı anda ölçülmüş doğal ortak olay gibi sunmuyorum. Doğru tanım **multi-source trace-driven-hybrid simulation**dır. Source archive/revision/checksum, field provenance (`observed / measured / derived / matched / generated / human_labeled / simulated`) ve acceptance rules sürümlüdür. Büyük ham NEP dosyaları repoya alınmaz; aggregate quantile profile ve source hashes sürümlenir.

### 4.3 Dondurulmuş split/generalization protokolü

| Boyut | Uygulama | Doğru yorum |
|---|---|---|
| Temporal | BUPT day `<24` train, day `>=24` test | Chronological trace holdout |
| Entity | EUA location rows seeded `%80/%20`, disjoint; policy retraining | Unseen EUA entity/location rows |
| Application proxy | Scenario/paraphrase families disjoint | Real deployed application-ID holdout değil |
| Domain | `public_safety` ve `transportation` yalnız evaluation; policy retraining | Reference-semantics conditional policy generalization |
| Physical sources | Frozen `v2_nep` policy; bir source layer evaluation'da değiştirilir | Distribution counterfactual; retraining sensitivity değil |

## 5. Karşılaştırılan yöntemler, kullanım amaçları ve beklentiler

### 5.1 Semantic extraction yöntemleri

| Yöntem | Neden kullanıldı? | Sonuçtan önceki beklenti | Gözlenen sonuç |
|---|---|---|---|
| Constant profile | Metni anlamayan lower bound; class imbalance etkisi | En düşük genel kalite | Independent macro-F1 `%20,9` |
| Rule/keyword parser | Transparent ve çok hızlı non-learning baseline | Controlled wording güçlü, paraphrase kırılgan | Original `%78,0`; independent `%54,6` |
| TF-IDF + Logistic Regression | Küçük, hızlı, yorumlanabilir supervised baseline [17] | Augmentation ile paraphrase robustness artabilir | Independent en iyi machine result: `%80,9` |
| Frozen multilingual-E5 + LR | Pretrained multilingual representation etkisi [13] | Paraphrase'te TF-IDF üstünlüğü mümkün ama garanti değil | Independent `%73,8`; TF-IDF'i geçmedi |
| Fine-tuned multilingual-E5 | Task-specific representation learning | Temiz data yeterliyse artış; weak/small data'da overfit riski | D1924 ile Human-60 `%70,2`, üstünlük yok. Expanded-v2 ile v2 test `%89,3` ve Independent-188 `%85,5`; TF-IDF'i anlamlı geçti (geçici) |
| Qwen2.5-1.5B 4-shot | Generative small LLM schema/semantic capacity [14] | Flexible semantics; CPU latency/format riski | Independent `%42,0`; küçük classifiers'ı geçmedi |
| Qwen3-8B 0/4/8-shot | Aynı büyük modelde demonstrasyon katkısını izole etmek | Shot arttıkça bounded extraction iyileşebilir; training değildir | Independent `%47,3 / %55,3 / %52,4`; 4-shot en iyi, 8-shot iki kat yavaş ve ek kazanç yok |
| Qwen3-8B QLoRA | Aynı supervised data altında task-specific LLM adaptation | Prompt-only koşuldan daha iyi schema/label uyumu | 8 GB bellek optimizasyonları ve truncation koruması eklendi; final eğitim insan etiketi sonrası |
| Single-human reference | Erişilebilir semantic upper bound | En yüksek system alignment | NEP-v2 success yaklaşık `%91–93`, hard `%0` |

“LLM > encoder > bag-of-words” sırasını ön kabul olarak kullanmadım. Bounded contract extraction'da task fit ve data diversity model büyüklüğünden önemli olabilir; Jev çalışmasının düşük-latency bounded decision modeli bulgusu da bu beklentiyle uyumludur [5].

### 5.2 Offloading decision yöntemleri

| Yöntem | Neden kullanıldı? | Beklenen rol | Gözlenen ana bulgu |
|---|---|---|---|
| Always-local / edge / cloud | Physics uçlarını ve tek-action bias'ı görmek | Hiçbiri bütün QoS/safety amaçlarında iyi olmamalı | Local tail latency, cloud hard violation üretti |
| Random-valid | Action mask'in state-free alt sınırı | Greedy/PPO'dan zayıf | Success `%70,9`, hard `%3,62` |
| Greedy no-semantic | Güçlü, non-learning physical heuristic | Zayıf RL'yi geçebilir | `%78,8` success; `%7,45` hard |
| Greedy + semantics | Decision rule sabitken semantic source etkisi | Extractor contribution'ı izole etmek | Reference `%91,7`, hard `%0` |
| PPO-MLP no-semantic | Ana learning baseline [10] | Dynamic state'i öğrenmeli; collapse riski ölçülmeli | `%76,2`; max-action share `%99,7` |
| PPO + semantics | Semantic state/mask'in learning policy etkisi | Quality arttıkça success/safety artabilir | Reference `%91,2`; hard `%0`; collapse `%72,3` |
| Penalty-only PPO | Hard mask'e alternatif ablation | Mask'in gerekli olup olmadığını test etmek | Reference'ta iki yaklaşım da `%0` hard |
| Small exhaustive oracle | Simulator/reward/action validity kontrolü | Küçük instance upper bound | Ana deployed comparator değil |

PPO'yu greedy'ye göre otomatik üstün kabul etmiyorum. Greedy exact preview kullanır ve güçlü bir heuristic'tir. Literature'da da LLM/RL control layer'ın güçlü heuristic üzerinde measurable headroom göstermediğinde ek maliyeti hak etmeyebileceği vurgulanmaktadır [9].

## 6. Hangi metriklere neden bakıyorum?

### 6.1 Semantic metrics

| Metrik | Yanıtladığı soru | Neden gerekli? |
|---|---|---|
| Macro-F1 across fields | Rare classes dahil contract quality nedir? | Class imbalance altında accuracy'den daha adil |
| Exact-record accuracy | Sekiz alan aynı anda doğru mu? | Contract tek parça kullanıldığı için en katı ölçü |
| Field-wise macro-F1 | Hangi requirement kırılgan? | Domain hatası ile cloud prohibition hatası eşdeğer değil |
| Critical-privacy P/R/F1 | Safety-critical positives kaçıyor mu? | Yalnız recall false-positive cost'u gizler |
| Abstention F1 | Unknown/not-stated davranışı doğru mu? | Modelin uydurma requirement üretmesini ölçer |
| ECE ve Brier | Confidence correctness ile uyumlu mu? | Fallback ve uncertainty decision için calibration gerekir [12] |
| Schema validity/OOV | Output machine-consumable mı? | Generative LLM için format failure ayrıca ölçülmeli |
| Inference latency | Online/offline uygulanabilirlik nedir? | Quality aynı olsa bile compute cost farklı olabilir |

### 6.2 System metrics

| Metrik | Yanıtladığı soru | Yorum kuralı |
|---|---|---|
| Task success rate | Completion ve semantic QoS birlikte sağlandı mı? | Birincil end-to-end metric; reward tek başına raporlanmaz |
| Hard constraint violation rate | Privacy/execution prohibition ihlal edildi mi? | Task success rate'ten ayrı, safety-critical metric |
| Deadline/reliability/accuracy violation | Hangi soft/QoS boyut kırılıyor? | Aggregate success'in nedenini açıklar |
| Completion/drop/rejection | Task fiziksel olarak tamamlandı mı? | Semantic failure ile physical loss ayrılır |
| Mean, p50, p95, p99 latency | Ortalama ve tail latency nedir? | Interactive/real-time workload için tail şarttır |
| Queue wait | Congestion/policy collapse var mı? | Service time'dan ayrı raporlanır |
| Completed/s, successful/s | Sistem ne kadar faydalı iş üretiyor? | Yalnız percentage rate düşük volume'u gizleyebilir |
| Mean/episode/run energy ve energy/success | Başarısız tasks dahil energy cost nedir? | Düşük total energy başarısızlıkla elde edilmiş olabilir |
| Action histogram, normalized entropy, max-action share | Policy tek action'a çöktü mü? | PPO collapse'ını yakalar |
| Jain load/source-success fairness | Resource/use dağılımı dengeli mi? | Active sources ile yorumlanır; tek-source sınırlaması açıklanır |
| Reward component decomposition | Kazanç hangi cost bileşeninden geliyor? | Reward hacking veya dominant penalty riskini gösterir |
| Decision overhead mean/p95 | Policy seçiminin compute cost'u nedir? | Physical latency'ye eklenmez; host diagnostic'tir |

### 6.3 Statistical protocol

- Semantic tables task-level 1.000 bootstrap; system tables episode-level 2.000 paired bootstrap ile `%95 confidence interval (CI)` verir.
- PPO ana sonuçları 5 independent training seed içerir; seed standard deviation ayrıca raporlanır.
- Yalnız p-value değil, direction, percentage-point effect size ve CI birlikte yorumlanır [25].
- Aynı metric family içindeki multiple comparisons için Holm step-down correction uygulanır [26].
- Non-inferiority yalnız pre-registered margin ve CI kapısı birlikte geçerse ilan edilir.

## 7. Semantic benchmark v3.2 sonuçları

![Semantic extraction quality: original ve independent paraphrase](docs/advisor_assets/semantic_macro_f1.png)

### 7.1 Original single-human-60

| Yöntem | Exact-record | Macro-F1 | Critical privacy P/R/F1 | ECE raw→cal | Brier raw→cal |
|---|---:|---:|---:|---:|---:|
| Rule | `%38,3` | `%78,0` | `75,0 / 42,9 / 54,5` | `0,227→0,087` | `0,129→0,095` |
| TF-IDF(+data) | `%38,3` | **`%78,2`** | `75,0 / 42,9 / 54,5` | `0,132→0,089` | `0,113→0,091` |
| Frozen E5(+data) | `%36,7` | `%76,3` | `75,0 / 42,9 / 54,5` | `0,236→0,105` | `0,165→0,110` |
| Fine-tuned E5 | `%10,0` | `%70,2` | `75,0 / 42,9 / 54,5` | raw cache | raw cache |
| Qwen2.5-1.5B 4-shot | `%5,0` | `%48,3` | `30,0 / 42,9 / 35,3` | raw confidence | raw confidence |

Human-60 küçük ve single-annotator olduğu için yöntemler arasındaki küçük farkları genellemem. Buna rağmen small LLM'nin belirgin biçimde geride kalması ve fine-tuned E5'in frozen/simpler baselines'ı geçememesi önemli negative results'tır.

Bu Qwen sonucu “Qwen dört örnekle eğitildi” şeklinde yorumlanmamalıdır. Qwen2.5-1.5B'nin ağırlıkları task-specific güncellenmedi; 180 development anotasyonu izinli çıktı sözlüğünü oluşturdu, yalnız dört metin–etiket çifti prompt demonstrasyonu oldu. Bu nedenle sonuç prompt-only baseline'dır ve D1924 üzerinde parametre öğrenen TF-IDF/E5 ile eşit supervision altında mimari üstünlük kanıtı değildir.

### 7.2 Wording robustness

| Yöntem | Human-60 original | Machine rewrite-60 | Unseen compositional-600 | Independent-188 |
|---|---:|---:|---:|---:|
| Constant | `%25,3` | `%25,3` | `%20,7` | `%20,9` |
| Rule | `%78,0` | `%40,3` | `%47,5` | `%54,6` |
| TF-IDF(+data) | **`%78,2`** | **`%67,9`** | **`%73,6`** | **`%80,9`** |
| Frozen E5(+data) | `%76,3` | `%60,4` | `%70,9` | `%73,8` |
| Fine-tuned E5 | `%70,2` | `%62,3` | `%73,0` | Ölçülmedi; independent checkpoint yok |
| Qwen2.5 4-shot | `%48,3` | `%43,7` | Ölçülmedi | `%42,0` |

Bu tablo çalışmanın önemli bulgusudur: original controlled wording'de rule ve TF-IDF yakın görünürken independent wording'de aralarında `26,3` point macro-F1 farkı oluşmuştur. Bu nedenle yalnız canonical test, gerçek robustness kanıtı değildir.

### 7.3 Calibration yorumu

Calibration yalnız development/calibration records üzerinde isotonic regression ile fit edildi. Human-60, independent-188 ve compositional evaluation labels calibrator veya threshold selection için kullanılmadı. Human-60'ta TF-IDF(+data) ECE `0,132→0,089`, Brier `0,113→0,091`; frozen E5(+data) ECE `0,236→0,105`, Brier `0,165→0,110` oldu. Independent-188'de TF-IDF ECE iyileşirken Brier `0,117→0,121` ile hafif kötüleşti. Dolayısıyla “calibration her distribution'da her metric'i iyileştirir” demiyorum.

Fallback threshold `0,6` evaluation sonucuna bakılmadan donduruldu. Downstream H3 tablosunda yalnız PPO/TF-IDF success kaybı `<2` point iken hard violation'ı azalttı; diğer model/policy çiftleri aynı kapıyı geçmedi. Confidence calibration ile safe fallback aynı şey değildir.

### 7.4 Veri artırma ablation'ı

| Model | Set | D180 | D1924 | Fark |
|---|---|---:|---:|---:|
| TF-IDF + LR | Human-60 original | `%76,6` | `%78,2` | `+1,6` puan |
| TF-IDF + LR | Human-60 rewrite | `%48,1` | `%67,9` | `+19,8` puan |
| TF-IDF + LR | Independent-188 | `%44,0` | `%80,9` | `+36,9` puan |
| Frozen E5 + LR | Human-60 original | `%75,8` | `%76,3` | `+0,5` puan |
| Frozen E5 + LR | Human-60 rewrite | `%51,8` | `%60,4` | `+8,6` puan |
| Frozen E5 + LR | Independent-188 | `%51,7` | `%73,8` | `+22,1` puan |

Artış original kontrollü wording'de sınırlı, wording shift altında büyüktür. Dolayısıyla veri artırmanın ana katkısı canonical metni ezberletmekten çok lexical/wording robustness sağlamaktır. Bununla birlikte D1924 yalnız 180 temel kaynaktan türediği için bu sonuç daha fazla bağımsız scenario toplamanın yerini tutmaz; Expanded-v2 bu eksikliği 250 bağımsız cihaz grubu ve 570 senaryo ailesiyle hedefler (bkz. 4.1.1 ve 7.6).

### 7.5 Qwen3-8B prompt-only: 0/4/8-shot karşılaştırması

**Deney koşulları:**
- **Sabit tutulanlar:** Qwen3-8B, aynı label encoding (`signatures`), greedy decoding, thinking modu kapalı. Görevler ve setler, tarihsel Qwen2.5-1.5B koşusuyla aynı.
- **Değişen tek şey:** Promptta gösterilen paired demonstrasyon sayısı (`k`). `k` demonstrasyon development split'inden, domain'leri farklı olacak biçimde seçilir. Bütün development etiketleri yalnız izinli çıktı sözlüğünü tanımlar. Model ağırlıkları hiç güncellenmez.
- **Donanım:** Quadro RTX 4000 (8 GB). FP16 8B modelin ağırlıkları tek başına yaklaşık 15 GB tuttuğu için inference 4-bit NF4 ile yapıldı; bu, aynı 8B modeldir.

| Koşul | Human-60 original | Human-60 rewrite | Independent-188 | Ortalama gecikme |
|---|---:|---:|---:|---:|
| Rule/keyword (referans) | `%78,0` | `%40,3` | `%54,6` | `<1` ms |
| TF-IDF + LR (D1924) | `%78,2` | `%67,9` | `%80,9` | `~2` ms |
| Qwen2.5-1.5B 4-shot (tarihsel) | `%48,3` | `%43,7` | `%42,0` | `~14,7` s |
| **Qwen3-8B 0-shot** | `%50,2` [45,9; 56,6] | `%51,3` [47,7; 58,4] | `%47,3` [43,8; 49,7] | `8,2–9,3` s |
| **Qwen3-8B 4-shot** | `%55,4` [50,4; 61,2] | `%54,4` [50,4; 61,0] | `%55,3` [52,8; 57,2] | `9,3–10,9` s |
| **Qwen3-8B 8-shot** | `%54,8` [49,9; 60,4] | `%52,3` [47,8; 58,5] | `%52,4` [49,8; 54,6] | `19,4–22,0` s |

Değerler macro-F1'dir; köşeli parantezler görev-bootstrap %95 CI'dır.

**Yorum:**
1. **Ölçek tek başına yetmedi.** 0-shot Qwen3-8B, 4-shot Qwen2.5-1.5B'den yalnız `1,9–7,6` puan iyidir.
2. **Demonstrasyon 4'e kadar yardımcı oldu, sonra doydu.** 0'dan 4'e geçiş üç sette `+3,1` ile `+8,0` puan kazandırdı. 8-shot hiçbir sette 4-shot'ı geçmedi, fakat gecikmeyi yaklaşık iki katına çıkardı. Bunun nedeni, uzun prefix'in 8 GB VRAM'i neredeyse doldurmasıdır (yaklaşık 7,9 GB).
3. **İfade değişikliğine dayanıklıydı.** Qwen3-8B'nin original ile rewrite farkı 1–3 puandır. Rule aynı geçişte 38 puan kaybeder.
4. **Supervised yöntemlerin belirgin gerisinde kaldı.** En iyi Qwen koşulu Human-60'ta TF-IDF'in `22,8` puan, Independent-188'de `25,6` puan altındadır.
5. **Offloading güvenliği açısından en kritik alanlarda en zayıftır.** Independent-188 alan bazında, 4-shot'ta latency macro-F1 `%26,3` ve execution policy `%33,0`'dır. Kritik privacy F1 shot sayısı arttıkça düştü: `0,60 → 0,42 → 0,37`. Bunun karşılığında sözlük dışı (OOV) alan sayısı `123 → 60 → 41` azaldı. Yani demonstrasyonlar çıktı biçimini düzeltti ama gizlilik sınıflandırmasını kötüleştirdi.

Bu track eğitimsiz bir in-context baseline olarak raporlanır; supervised yöntemlerle "mimari üstünlük" karşılaştırması yalnız 7.6'daki eşit supervision koşulunda yapılır.

### 7.6 Tarihsel 27 Kasım karşılaştırması (construction-label sürümü)

**Koşullar:**
- Bütün supervised yöntemler aynı 3.024 satırlık Expanded-v2 train ile eğitildi.
- Hiperparametreler benchmark v3'ten aynen alındı. Validation yalnız raporlandı; test hiçbir seçimde kullanılmadı.
- Expanded-v2 setlerinde güven aralıkları **cihaz grubu** düzeyinde cluster bootstrap ile hesaplandı, çünkü aynı cihazdan 24 satır bağımsız değildir. Eski dış setlerde görev düzeyinde bootstrap kullanıldı.
- Etiketler construction label'dır; bu tablo insan etiketlemesinden sonra aynı komutla yeniden üretilecektir.

| Yöntem | v2 validation | **v2 test (32 yeni cihaz)** | Human-60 original | Human-60 rewrite | Comp-600 canonical | Comp-600 unseen wording | Independent-188 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Constant profile | `%20,6` | `%20,6` | `%25,3` | `%25,3` | `%20,7` | `%20,7` | `%20,9` |
| Rule/keyword | `%79,8` | `%79,7` | `%78,0` | `%40,3` | `%98,5` | `%47,5` | `%54,6` |
| TF-IDF + LR (v2 train) | `%86,9` | **`%87,6`** | `%78,2` | `%61,0` | `%99,4` | `%72,4` | **`%81,7`** |
| Frozen E5 + LR (v2 train) | `%84,2` | `%84,5` | `%70,6` | `%55,3` | `%93,0` | `%74,8` | `%78,6` |
| **Fine-tuned E5 (v2 train)** | **`%88,9`** | **`%89,3`** | `%77,3` | **`%65,8`** | `%98,6` | **`%80,5`** | **`%85,5`** |

**Yorum:**
1. **v2 testi eski şablon testinden belirgin biçimde zordur.** TF-IDF, Comp-600 canonical'da `%99,4` alırken yeni cihazlarda `%87,6` alır. Yani v2 test şablon tanımayı değil, görülmemiş cihaz ve görevlere genellemeyi ölçer.
2. **Daha çeşitli veriyle fine-tuned E5 ilk kez en iyi yöntem oldu.** Küçük veride (D1924) fine-tuned E5, TF-IDF'in gerisindeydi (Human-60 `%70,2`). Aynı v2 train ile eğitilince TF-IDF'i iki genelleme testinde anlamlı biçimde geçti. Eşleştirilmiş bootstrap farkları:

   | Set | Fine-tuned E5 − TF-IDF | 95% CI |
   |---|---:|---|
   | v2 test | `+1,7` puan | `[+0,1; +2,8]`, cihaz-grubu bootstrap |
   | Independent-188 | `+3,8` puan | `[+0,8; +7,6]` |
   | Human-60 rewrite | `+4,8` puan | `[−0,9; +12,9]`, anlamlı değil |
   | Human-60 original | `−0,9` puan | `[−1,8; −0,3]` |

   Bu, "veri büyüyüp çeşitlendikçe daha güçlü öğrenen model öne geçer" sezgisinin bu çalışmadaki ilk doğrudan kanıtıdır. Frozen E5'in TF-IDF'i geçememesi ise kazancın önceden eğitilmiş temsilden değil, göreve özel ince ayardan geldiğini gösterir.
3. **Rule'a göre farklar** (v2 test): fine-tuned E5 `+9,6` puan [95% CI `+7,9; +11,1`], TF-IDF `+7,9` puan [`+6,7; +9,4`], frozen E5 `+4,8` puan [`+3,0; +6,3`].
4. **Yeni verinin etkisi modele göre farklıdır.** Eski D1924 eğitimine göre:
   - Fine-tuned E5 neredeyse her sette kazandı: Human-60 original `+7,1`, Human-60 rewrite `+3,5`, Comp-600 canonical `+11,1`, Comp-600 unseen wording `+7,5` puan.
   - TF-IDF ve frozen E5 karışık: Independent-188'de TF-IDF `+0,8`, frozen E5 `+4,8` puan kazandı; Human-60 rewrite'ta sırasıyla `−6,9` ve `−5,1` puan kaybetti.

   Yeni veri cihaz/senaryo çeşitliliğini artırdı, fakat dil ve üslup çeşitliliği hâlâ şablon sınırındadır. Bu nedenle bir sonraki adım, Qwen3-8B ile insan denetimine tabi şablon dışı doğal ifadeler eklemektir.
5. **Maliyet:** Fine-tuned E5'in eğitimi Quadro RTX 4000'de yaklaşık 15 dakika sürer; TF-IDF'inki 7 saniyedir.
6. **Qwen3-8B QLoRA henüz bu tabloda yoktur.** 8 GB'de çalıştığı doğrulanmıştır (bkz. 7.7). Dolayısıyla "aynı veriyle eğitilen 8B LLM, fine-tuned E5'i geçer mi?" sorusu henüz açıktır.

### 7.7 Qwen3-8B task-specific eğitim: güncel durum

Tam QLoRA eğitimi 02.12.2026 tarihinde 4.311 satır × 2 turla tamamlandı. Bu bölümün önceki eğitim planı uygulanmıştır. Yeni insan referanslı sonuçlar ve offloading bağlantısı Bölüm 1.3–1.6 içinde birlikte verilir. Eski 16 örneklik teknik adaptör tam eğitim yerine kullanılmaz.

## 8. NEP-v2 uçtan uca offloading sonuçları

![NEP-v2 exact-preview success ve hard violation](docs/advisor_assets/offloading_success_and_violations.png)

### 8.1 Deney sözleşmesi

| Öğe | Dondurulan değer |
|---|---|
| Benchmark | Multi-source trace-driven-hybrid + NEP aggregate quantile layer |
| Evaluation | 60 episode × 64 task = 3.840 paired decisions/condition |
| PPO | 5 seed × 150.000 step |
| Physics | Shared deterministic transition core |
| Ana bilgi rejimi | Exact preview; ayrıca `σ=0,5` noisy preview |
| Uncertainty | Episode-paired bootstrap, 2.000 resample, `%95 CI` |
| Multiple testing | Metric-family içinde Holm correction |

### 8.2 Fixed ve güçlü baseline sonuçları

| Policy | Success ↑ | Hard violation ↓ | Deadline miss ↓ | Drop ↓ |
|---|---:|---:|---:|---:|
| Always-local | `%57,5` | `%0,00` | `%21,6` | `%0,00` |
| Always-edge-0 | `%76,1` | `%0,00` | `%9,4` | `%0,55` |
| Always-cloud | `%75,5` | `%17,71` | `%5,7` | `%0,03` |
| Random-valid | `%70,9` | `%3,62` | `%8,8` | `%0,34` |
| Greedy no-semantic | `%78,8` | `%7,45` | `%3,7` | `%0,31` |
| Greedy single-human reference | **`%91,7`** | **`%0,00`** | `%3,6` | `%0,18` |
| PPO no-semantic | `%76,2` | `%0,01` | `%9,4` | `%0,55` |
| PPO single-human reference | `%91,2` | **`%0,00`** | `%3,6` | `%0,12` |

Always-local hard violation'ı sıfırlarken queue/tail latency'yi büyütür. Always-cloud latency avantajı karşılığında `%17,71` hard violation üretir. Bu nedenle tek metric üzerinden “en iyi policy” seçmek bilimsel olarak doğru değildir.

### 8.3 Semantic source ablation

| Semantic source | Greedy success | Greedy hard | PPO success | PPO hard |
|---|---:|---:|---:|---:|
| No semantic | `%78,8` | `%7,45` | `%76,2` | `%0,01` |
| Rule paraphrase | `%81,5` | `%7,84` | `%79,5` | `%14,18` |
| TF-IDF(+data) paraphrase | `%85,3` | `%2,19` | `%85,7` | `%4,08` |
| Frozen E5(+data) paraphrase | `%86,9` | `%3,26` | `%86,8` | `%5,03` |
| Single-human reference | **`%91,7`** | **`%0,00`** | **`%91,2`** | **`%0,00`** |

Reference semantics'in no-semantic'e etkisi PPO için `+15,03` point, `%95 CI [+13,85; +16,27]`; greedy için `+12,94` point, `%95 CI [+11,77; +14,12]` oldu. Rule yerine TF-IDF(+data) kullanıldığında hard violation PPO'da `−10,10`, greedy'de `−5,65` point düştü.

### 8.4 Tail, queue, throughput, energy ve collapse

| Koşul | p50 / p95 / p99 latency | Queue wait | Successful task/s | Energy/success | Collapse/max share | Decision overhead mean |
|---|---:|---:|---:|---:|---:|---:|
| Greedy no-semantic | `66,7 / 124,9 / 154,3 ms` | `25,6 ms` | `25,68` | `7,71 mJ` | `%61,2` | yaklaşık `0,04 ms` |
| Greedy reference | `67,5 / 133,6 / 195,0 ms` | `26,0 ms` | `29,72` | `7,39 mJ` | `%58,6` | yaklaşık `0,04 ms` |
| PPO no-semantic | `241,0 / 554,1 / 688,7 ms` | `230,7 ms` | `21,63` | `23,63 mJ` | **`%99,7`** | yaklaşık `1,6 ms` |
| PPO reference | `76,8 / 192,6 / 304,7 ms` | `37,8 ms` | `28,96` | `8,84 mJ` | `%72,3` | yaklaşık `1,5 ms` |

Semantic state, no-semantic PPO'nun `edge_0` collapse'ını azaltmış ve queue/energy sonuçlarını iyileştirmiştir. Ancak reference greedy daha yüksek success, daha düşük energy/success ve çok daha düşük decision overhead verdi. Bu nedenle katkıyı “yeni PPO daha iyi” diye değil, “semantic constraint layer policy families boyunca ölçülebilir etki yaratıyor” diye konumlandırıyorum.

### 8.5 Independent-188: machine extractors ve small LLM

| Semantic source | Semantic macro-F1 | Greedy success / hard | PPO success / hard |
|---|---:|---:|---:|
| TF-IDF(+data) | **`%80,9`** | `%89,1 / %0,29` | `%89,2 / %0,98` |
| Frozen E5(+data) | `%73,8` | `%89,2 / %0,44` | **`%89,7 / %1,19`** |
| Qwen2.5 4-shot raw | `%42,0` | `%83,8 / %4,48` | `%82,1 / %7,36` |
| Qwen2.5 raw + fallback | `%42,0` | `%83,9 / %4,32` | `%82,4 / %6,80` |
| Single-human reference | Reference | `%92,3 / %0,00` | `%91,5 / %0,00` |

Small Qwen, TF-IDF/E5'i ne semantic quality ne downstream safety'de geçti. “LLM kullandığım için performans arttı” iddiası desteklenmiyor. Daha önemli bulgu, extractor error'ın system success ve hard violation'a ölçülebilir biçimde yayılmasıdır.

## 9. Noisy preview, fallback, mask ve reward ablation sonuçları

### 9.1 Exact/noisy PPO–greedy

Exact-preview reference koşulunda PPO − greedy success farkı `−0,5` point [%95 CI `−1,0; −0,1`]; Holm-adjusted `p=0,090` oldu. Noisy-preview `σ=0,5` koşulunda fark `−0,98` point [%95 CI `−1,44; −0,55`] oldu. Pre-registered `−1` point non-inferiority margin'in CI alt sınırı geçilmedi. PPO üstünlüğü veya non-inferiority ilan etmiyorum.

### 9.2 Fallback ablation

| Policy/source | Success farkı, fallback − raw | Hard violation farkı | H3 kapısı |
|---|---:|---:|---|
| PPO / TF-IDF | `−0,52 [−0,92; −0,13]` | `−0,40 [−0,59; −0,20]` | Geçti |
| PPO / frozen E5 | `−1,99 [−2,41; −1,56]` | `+0,10 [+0,05; +0,17]` | Geçmedi |
| Greedy / TF-IDF | `−0,36 [−0,78; +0,08]` | `−0,05 [−0,29; +0,16]` | Geçmedi |
| Greedy / frozen E5 | `−1,61 [−2,14; −1,12]` | `+0,26 [+0,00; +0,52]` | Geçmedi |

### 9.3 Action masking versus penalty

Reference mask-PPO − penalty-PPO hard violation farkı `0,00 [0,00; 0,00]`, success farkı `−0,18 [−0,36; −0,02]` oldu. İki yaklaşım da hard violation'ı sıfırladığı için “mask daha düşük violation üretir” yön hipotezi desteklenmedi. Bunun anlamı mask'in gereksiz olduğu değil; bu deney rejiminde penalty baseline'ın da reference conditions altında sıfır ihlale ulaşmasıdır.

### 9.4 Reward decomposition ve sensitivity

Reference semantics, greedy ve PPO'da hard cost'u sıfırlarken soft constraint ve queue/latency cost'u da düşürdü. Base weights ve her reward component'in ayrı ayrı `0,5× / 2×` yapıldığı 13 frozen-trajectory profilde en düşük scalar cost koşulu greedy-reference kaldı. Bu **post-hoc evaluation-cost robustness** kanıtıdır; her weight profile için PPO yeniden eğitilmediği için training sensitivity değildir.

## 10. Phase 7 generalization ve source-layer sonuçları

![Entity/domain holdout ve source-layer counterfactual sonuçları](docs/advisor_assets/generalization_and_sources.png)

### 10.1 Strict retraining holdout

| Koşul | Split | PPO reference success / hard | PPO no-semantic success | Paired success farkı [%95 CI] |
|---|---|---:|---:|---:|
| EUA entity holdout | `3415 train / 854 test row` | `%91,22 / %0,00` | `%76,19` | `+15,03 [+13,82; +16,25]` |
| Domain holdout | `public_safety`, `transportation` yalnız test | `%92,93 / %0,00` | `%79,53` | `+13,41 [+12,37; +14,51]` |

Domain holdout'ta greedy-reference `%93,45`, PPO-reference `%92,93` oldu; PPO − greedy `−0,52` point [%95 CI `−0,98; −0,08`, Holm `p=0,023`]. Semantic advantage no-semantic'e karşı korunurken PPO superiority yine desteklenmedi.

Domain sonucu extractor leave-domain-out generalization kanıtı değildir. Policy held-out domains olmadan yeniden eğitildi; evaluation semantics single-human-reference-derived construction'dan geldi. Doğru iddia **reference-semantics conditional policy-domain generalization**dır.

### 10.2 Frozen-policy source-layer counterfactual

| Evaluation layer | Greedy reference success | PPO reference success | Base'e göre Δ PPO success | PPO hard |
|---|---:|---:|---:|---:|
| Bütün layers | `%91,74` | `%91,21` | `0,00` | `%0,00` |
| NEP background çıkarıldı | `%91,35` | `%90,73` | `−0,48` | `%0,00` |
| UCI compute heterogeneity çıkarıldı | `%85,94` | `%82,29` | `−8,92` | `%0,00` |
| BUPT workload variability sabitlendi | `%92,84` | `%92,13` | `+0,92` | `%0,00` |
| EUA topology variability sabitlendi | `%92,01` | `%91,52` | `+0,31` | `%0,00` |

En büyük mutlak shift UCI compute heterogeneity çıkarıldığında görüldü. Bu tablo aynı frozen policy'nin evaluation distribution duyarlılığıdır; katmanın nedensel faydası veya retraining sensitivity değildir.

## 11. Pre-registered H1–H6 kararları

| Hipotez | Karar | Ana kanıt |
|---|---|---|
| H1: Reference semantics, no-semantic'e göre success'i artırır | **Desteklendi** | PPO `+15,03`, greedy `+12,94` point; CI'lar sıfırın üzerinde |
| H2: Rule hard violation, TF-IDF(+data)'dan yüksektir | **Desteklendi** | PPO `+10,10`, greedy `+5,65` point |
| H3: Calibrated fallback güvenliği başarıyı kabul edilebilir kayıpla artırır | **Desteklenmedi** | Dört model/policy çiftinden yalnız PPO/TF-IDF iki kapıyı geçti |
| H4: Mask-PPO, penalty-PPO'dan düşük hard violation üretir | **Desteklenmedi** | İki yöntem reference'ta `%0` hard |
| H5: Noisy reference PPO, greedy'ye `−1` point margin'de non-inferior | **Desteklenmedi** | CI alt sınırı `−1,44` |
| H6: H1/H2 yönü NEP layer'da korunur | **Desteklendi** | v1 ve NEP-v2 aynı direction |

Negative results çalışma başarısızlığı değildir. “LLM mutlaka basit modeli geçer”, “calibration/fallback her zaman güvenlidir” ve “PPO mutlaka greedy'yi geçer” ön kabullerini reddetmek, daha güvenilir bir bilimsel katkı sağlar.

## 12. Güncel literatürde konum, veri setleri ve gerçek karşılaştırmanın sınırı

**Aşağıdaki makalelerle yöntem ve veri tasarımı karşılaştırması yapıldı; tam sistemlerinin bizim ortamımızda yeniden üretilip çalıştırıldığı iddia edilmiyor.** Gerçekte çalıştırılan rakipler constant/rule/TF-IDF/frozen E5/fine-tuned E5/Qwen çıkarıcıları ve fixed/random/greedy/PPO karar yöntemleridir. Dolayısıyla farklı makalelerdeki başarı yüzdeleri bizim yüzdelerimizle doğrudan sıralanamaz.

| Çalışma | Onların problemi / yöntemi | Onların verisi | Bizim farkımız ve açık sınır |
|---|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537), §V ve Ek A | Dört boyutlu semantik sözleşme, oyun tabanlı zamanlama ve geri bildirim | LLM yardımlı/incelemeden geçmiş 120 kalibrasyon + 180 açık test isteği; ek belirsiz/çelişen/OOD örnekleri, OOD için CLINC150. Melbourne deneyi dört gerçek coğrafi edge noktasıyla, diğer iş/ağ koşulları sentetik | Biz Türkçe sekiz alan, dört ortak eğitimli çıkarıcı, insan A/B+hakem ve PPO/greedy hata yayılımı ölçüyoruz. Semantik sözleşme ve cache fikri ortak; yalnız “sekiz alan” özgünlük kanıtı değil |
| [AgentVNE](https://arxiv.org/html/2601.02021), §IV-A | Çok ajanlı iş akışlarının affinity kısıtlı graf yerleştirmesi; Qwen3-30B + graf ağı/PPO | Waxman sentetik topolojiler, 10–600 altyapı düğümü; 5–7 ajanlı dört sentezlenmiş iş akışı, Poisson gelişler | Biz tek parçalı görevin local/üç edge/cloud seçimini yapıyoruz. Graf yerleştirme, değişken topoloji ve aynı ölçek iddiamız yok |
| [LeDRL](https://arxiv.org/html/2605.05727v2), §V-A ve §VI-A | LLM ağ/görev/link durumundan karar yönlendirmesi üretir, attention ile DRL'ye birleşir | 10–20 düğümlü sentezlenmiş ağ ve işler; ayrıca COCO görüntüleri/YOLOv8 ile 10 Jetson düğümlü CoEdgeSys, Qwen3-4B sunucusu | Bizim LLM ağ durumunu görmez, gereksinim çıkarır. Onların fiziksel donanım doğrulamasını bizim hibrit simülasyon karşılamaz |
| [COMLLM](https://arxiv.org/html/2604.07148v2), §IV-C ve §V-A | LLM doğrudan eylem üretir; oracle SFT, GRPO ve ileriye bakışlı simülasyon ödülü | Sentetik MEC durum/eylem verisi: 1.000 SFT, 2.000 GRPO, 1.000 test; varsayılan altı edge sunucusu | Bizim 4.311 eğitim örneği eylem değil metin-gereksinim çiftidir. LLM doğrudan karar vermez; bu sayıların büyüklüğü aynı veri türünü karşılaştırmaz |
| [Jev](https://arxiv.org/html/2609.22753v2), §IV-B–C | Sınırlı karar sözleşmelerinde küçük modeller ile LLM'lerin doğruluk/gecikme karşılaştırması | EdgeIntent v1: 23 üretilmiş koşulda 8.280 test+dev örneği ve ek türetilmiş koşullar; ayrı LLM kör doğrulaması; üç düğümlü OCR uygulaması | Biz insan A/B+hakem referansı kullanıyoruz ancak yeni ölçüm yalnız 59 metin. Model doğruluğunun PPO/greedy'ye yayılımını ayrıca ölçüyoruz; küçük model maliyet sorusu ortak |
| [IoT-Brain](https://arxiv.org/html/2604.08033), §5.1 ve §6 | Dil sorgusundan fiziksel kamera/sensör yolu planlama ve deterministik doğrulama | OSM tabanlı TopoSense-Bench: 5.250 uzman doğrulamalı sorgu, 2.510 kamera; ayrıca 587 gerçek rota üzerinde değerlendirme | Bizim hedefimiz sensör yolu değil offloading'dir. Onların gerçek fiziksel topoloji ve rota anotasyonu düzeyinde veri kanıtımız yok |
| [MAS-DecStream](https://arxiv.org/html/2608.12371), §V-A | Çok ajanlı Contract Net görüşmesi ve LLM destekli stream iş yerleştirme | Alibaba ASI Trace 2026'dan 1.000 iş kaydı; MEC/stream nitelikleriyle zenginleştirme; beş küme snapshot'ı ile 5.000 iş-küme çifti | Biz farklı iz kaynaklarını kontrollü eşliyor, çıkarıcıyı sabitleyip ortak karar vericiye etkisini ayırıyoruz. İkisinde de zenginleştirme gerçek kaydın kendisi diye sunulamaz |
| [Privacy-aware MARL](https://arxiv.org/html/2611.25800), §IV | Kullanıcıya özgü sayısal gizlilik tercihiyle AWAC/PPO ve parçalı offloading | 10–45 kullanıcı, random-walk hareket, sentezlenmiş 0,8–1,2 MB işler; sayısal gereksinimler | Biz dilde açık izinleri çıkarıyor, atomik hedef seçiyoruz. Onların kısmi oran kontrolü bizim mevcut eylem uzayımızda bulunmuyor |
| [When Do LLM Agents Help?](https://arxiv.org/html/2608.19557), §V | Karma kritiklikli zamanlamada güçlü sezgisel ve LLM kontrol düzlemi katkısının ayrıştırılması | Sayısal referans benchmark marjinallerinden yeniden örneklenmiş 200 görev/örnek; üç topoloji ve 20 tohumla 60 örnek | Biz doğal dil gereksinim çıkarımını ayrıca etiketliyoruz. Güçlü heuristic varken LLM'ye kalan faydanın ölçülmesi iki çalışmada ortak bir soru |

Bu tablo bir literatür üstünlüğü sıralaması değildir. Savunulabilir mevcut katkı; Türkçe etiketleme kanıtı, ortak öğrenme verisi, bileşenler arası bilgi izolasyonu, fiziksel olayların eşleştirilmesi ve semantik puanın gerçek karar girdisine kadar izlenmesidir. Güncel denetim ayrıca yüksek F1 farklarının mevcut karar dönüşümünde etkisiz kalabildiğini gösteriyor. Bunun yeterli yayın özgünlüğü sağlayıp sağlamadığı, en yakın çalışmalarla açık tartışma ve gerekirse aynı ortamda doğrudan bir uyarlama deneyi gerektirir.

## 13. Güncel sınırlamalar ve eksikler

1. Yeni insan referansı 59 validation metni/32 cihazdır; bağımsız son test değildir. Tarihsel Human-60 ise tek-insan referansı olarak ayrı kalır.
2. Yeni çıkarıcıların her biri bir eğitim tohumu ile eğitildi. Beş PPO tekrarı, beş LLM/E5 eğitimi anlamına gelmez.
3. Eğitim etiketleri inşa/makine etiketidir; yalnız 32 örneği insan denetledi. Gerçek üretim kullanıcı dili geniş ölçekte toplanmadı.
4. Validation doğal metinlerinin üslubu Qwen kaynaklıdır; ayrı model ailesinden test metinleriyle son doğrulama açık.
5. Sektör, enerji önceliği ve bölünebilirlik mevcut sayısal karar vektöründe etkili değil. Privacy sınıfı ana raw izde tek başına izin yasağı üretmez.
6. Ana karşılaştırma güven puanını sabitler ve fallback kullanmaz. Yeni modeller için ortak, bağımsız confidence calibration tamamlanmış değildir.
7. Qwen'in per-request canlı çıkarım süresi fiziksel başarı tablosuna eklenmedi; verilen alt sınır tanısı tam canlı kuyruk veya donanım deneyi değildir.
8. BUPT/NEP/UCI/EUA aynı gerçek olayın birlikte ölçümleri değildir; sonuç iz güdümlü hibrit simülasyondur. NEP yalnız aggregate dağılımlar olarak kullanılır.
9. Her bölümde tek kaynak cihaz vardır; kullanıcı adaleti iddiası kurulmaz. Sabit üç edge ve cloud ile atomik offloading değerlendirilir.
10. Gerçek testbed, GNN-PPO, çok ajanlı kontrol, parçalı offloading veya doğrudan CPU/bant genişliği tahsisi uygulanmış gibi sunulmaz.
11. Eski domain holdout, referans gereksinimlerle politika genellemesidir; yeni Qwen'in domain dışı yeniden eğitilme kanıtı değildir.
12. Eski source-layer ve reward sensitivity tabloları frozen-policy karşı olgularıdır; her kaynak/ağırlık için yeniden eğitim değildir.
13. Yeni sabit 59 metin üzerinde bölüm bootstrap'ı, yeni metin örnekleminin belirsizliğini kapsamaz. Tekrarlı 3.840 kararı bağımsız 3.840 anotasyon saymıyorum.
14. Yakın literatürün tam sistemleri bu ortamda yeniden uygulanmadı. Karşılaştırmalı inceleme, doğrudan aynı-benchmark yeniden üretiminden ayrıdır.
15. Şema geçerliliği dönüştürülmüş çıktıya aittir; modelin bütün anlam kararlarının doğruluğu veya serbest JSON üretim güvencesi değildir.
16. Eski publication evidence tarihsel sürümü doğrular; güncellenen danışman dosyaları yeni deney manifestiyle ayrıca bağlanır. Ham trace'ler ve model checkpoint'leri Git dışında tutulur.

## 14. Makale/tez planı ve gerçekten kalan işler

### 14.1 Önerdiğim makale mesajı

> Çalışma, semantik gereksinim kalitesinin ve kullanılan karar sözleşmesinin offloading başarısı ve ihlallerle ilişkisini kontrollü biçimde ölçer. LLM veya PPO üstünlüğü, önceden kabul edilmez; her veri/bilgi koşulunda ayrıca sınanır.

### 14.2 Makale bölüm planı

1. **Introduction:** Numeric-requirement assumption ile natural-language intent arasındaki boşluk.
2. **Related Work:** MEC/DRL, semantic-aware scheduling, LLM-assisted orchestration, intent datasets.
3. **Problem Formulation:** Sekiz semantic fields, hard/soft constraints, MDP ve shared physics.
4. **Architecture:** Isolated extractor, frozen cache, calibration/fallback, action mask, PPO/greedy.
5. **Data and Protocol:** Corpus, BUPT/NEP/UCI/EUA provenance, splits, leakage tests, seeds/statistics.
6. **Semantic Results:** Original, paraphrase, compositional, independent, calibration/latency.
7. **End-to-End Results:** Success/safety/resource/policy diagnostics.
8. **Ablations and Generalization:** Noise, fallback, mask/penalty, reward, entity/domain/source.
9. **Limitations and Ethics:** Single annotator, constructed labels, hybrid simulation, compute cost.

### 14.3 Bu bilgisayarda tamamlanan zorunlu kapanış

| İş | Tamamlanma kanıtı | Durum |
|---|---|---|
| Advisor Markdown/DOCX ve figürlerini son artifact'lerle eşitlemek | Visible-text parity ve 5 embedded figure doğrulandı | **Tamamlandı** |
| Result/config/data/model/seed bağlarını dondurmak | Versioned suite, SHA-256 evidence manifest ve staged commands | **Tamamlandı** |
| Repository-wide kalite kapısı | 264 pytest; Ruff temiz; strict mypy 111 source file/0 issue | **Tamamlandı** |
| Phase 10 kapanışını raporlamak | `phase_reports/PHASE_10_REPRODUCIBILITY_AND_QUALITY.md` | **Tamamlandı** |
| Publication core'u version control altında dondurmak | Git commit `03dee8e` | **Tamamlandı** |

### 14.4 Aktif genişletmede tamamlananlar ve kalanlar

Tam Qwen QLoRA, 96 görevlik A/B-hakem süreci, 59 uygun insan referansı ve dört öğrenen yöntemin ortak offloading değerlendirmesi tamamlandı. Güncel karar, tekrar büyük etiketleme başlatmak değil; etkin gereksinimlerde gerçek hata/karar farkını, bağımsız test kapsamını ve maliyetli canlı çıkarımın çalışma biçimini belirlemektir. Eski görevlerin etiketleri korunur.

### 14.5 Danışmanımla netleştirilecek kararlar

1. Ana araştırma iddiası dört etkin karar alanı üzerine mi kurulacak, enerji önceliği ve diğer alanlar ayrıca modellenerek mi genişletilecek?
2. En yakın literatürden hangi uygulanabilir yöntem ortak ortamda doğrudan karşılaştırılacak?
3. Yeni bağımsız testte hangi gerçekçi/çelişen gereksinimler bulunacak ve insan bütçesi nasıl sınırlandırılacak?
4. Hedef canlı istek başına LLM mi, niyet başına önceden çıkarılmış/cache edilmiş sözleşme mi olacak?
5. LLM üstünlüğü çıkmadığında makale mesajı, hangi bileşenin ne zaman fayda sağladığının kontrollü analizi olarak mı kurulacak?

## 15. Sonuç

Ortak fizik ve veri kökeni altyapısı, önceki offloading deneyleri ve güncel tam Qwen QLoRA bağlantısı çalışır durumdadır. Güncel karşılaştırma, yalnız NLP puanlarını değil karar sisteminin gerçekten tükettiği girdileri de denetlemiştir. Bu 59 görevde TF-IDF, fine-tuned E5 ve Qwen aynı etkin sayısal gereksinimleri üretmiş ve ortak karar vericide aynı fiziksel sonuçları vermiştir.

Bu bulgu LLM'nin genel olarak faydasız olduğunu veya bütün hedeflere ulaşıldığını söylemez. Mevcut sınır, bağımsız ve gerçekçi yeni görevlerde etkin gereksinim farkı, maliyet ve karar faydasının birlikte gösterilmesidir. Literatüre karşı üstünlük, gerçek testbed, sekiz alanın tamamının karar etkisi veya büyük etiketlemenin otomatik faydası kanıtlanmış gibi sunulmuyor. Sonraki iş kapsamı bu açık sorulara göre seçilmelidir.

## Kaynaklar

[1] H. Qi, M. Liwang, X. Wang ve S. Hosseinalipour, “STEPS: Semantic-Contract-Guided Scheduling for LLM-Assisted Natural-Language-Driven Edge AI Services,” arXiv:2606.09537, 2026. <https://arxiv.org/abs/2606.09537>

[2] R. Zheng ve diğerleri, “AgentVNE: LLM-Augmented Graph Reinforcement Learning for Affinity-Aware Multi-Agent Placement in Edge Agentic AI,” arXiv:2601.02021, 2026. <https://arxiv.org/abs/2601.02021>

[3] H. Guo, K. Xv, Z. Ge ve L. Yang, “LLM-Enhanced Deep Reinforcement Learning for Task Offloading in Collaborative Edge Computing,” arXiv:2605.05727, 2026. <https://arxiv.org/abs/2605.05727>

[4] N. Yang, C. Cheng ve H. Zhang, “Multi-Turn Reasoning LLMs for Task Offloading in Mobile Edge Computing,” arXiv:2604.07148, 2026. <https://arxiv.org/abs/2604.07148>

[5] D. Li, X. Wang, H. Gong, R. Lang ve G. Yu, “Replacing Large Language Models with Jev Decision Models for Low-Latency Edge Service Orchestration,” arXiv:2609.22753v2, 2026. <https://arxiv.org/abs/2609.22753>

[6] Z. Zhou ve diğerleri, “IoT-Brain: Grounding LLMs for Semantic-Spatial Sensor Scheduling,” arXiv:2604.08033 / MobiCom 2026. <https://arxiv.org/abs/2604.08033>

[7] S. Lajili ve Z. Brahmi, “Multi-Agent Scheduling with LLM-Assisted Contract Net Negotiation for Stream Processing in Mobile Edge Computing,” arXiv:2608.12371, 2026. <https://arxiv.org/abs/2608.12371>

[8] M. Rafid, G. Famitafreshi, K. Ramantas, L. Alonso ve C. Verikoukis, “Personalized Privacy-Aware MARL Offloading in the Edge-Cloud Continuum,” arXiv:2611.25800, 2026. <https://arxiv.org/abs/2611.25800>

[9] R. Zakerian, “When Do LLM Agents Help? Deadline-Aware Mixed-Criticality Task Scheduling at the Autonomous-Vehicle Edge,” arXiv:2608.19557, 2026. <https://arxiv.org/abs/2608.19557>

[10] J. Schulman, F. Wolski, P. Dhariwal, A. Radford ve O. Klimov, “Proximal Policy Optimization Algorithms,” arXiv:1707.06347, 2017. <https://arxiv.org/abs/1707.06347>

[11] S. Huang ve S. Ontañón, “A Closer Look at Invalid Action Masking in Policy Gradient Algorithms,” FLAIRS 35, 2022. <https://arxiv.org/abs/2006.14171>

[12] C. Guo, G. Pleiss, Y. Sun ve K. Q. Weinberger, “On Calibration of Modern Neural Networks,” ICML, 2017. <https://arxiv.org/abs/1706.04599>

[13] L. Wang ve diğerleri, “Text Embeddings by Weakly-Supervised Contrastive Pre-training,” arXiv:2212.03533v2, 2024. <https://arxiv.org/abs/2212.03533>

[14] Qwen Team, “Qwen2.5 Technical Report,” arXiv:2412.15115, 2024. <https://arxiv.org/abs/2412.15115>

[15] A. Yang ve diğerleri, “Qwen3 Technical Report,” arXiv:2505.09388, 2025. <https://arxiv.org/abs/2505.09388>

[16] P. H. Martins ve diğerleri, “EuroLLM: Multilingual Language Models for Europe,” arXiv:2409.16235, 2024. <https://arxiv.org/abs/2409.16235>

[17] F. Pedregosa ve diğerleri, “Scikit-learn: Machine Learning in Python,” Journal of Machine Learning Research, 12, 2825–2830, 2011. <https://jmlr.org/papers/v12/pedregosa11a.html>

[18] Y. Mao, J. Zhang ve K. B. Letaief, “Dynamic Computation Offloading for Mobile-Edge Computing with Energy Harvesting Devices,” IEEE JSAC, 2016. <https://arxiv.org/abs/1605.05488>

[19] BUPT MEC Migration, “Edge Computing Dataset,” resmî veri/kod deposu. <https://github.com/BuptMecMigration/Edge-Computing-Dataset>

[20] M. Xu ve diğerleri, “From Cloud to Edge: A First Look at Public Edge Platforms,” IMC 2021; EdgeWorkloadsTraces resmî deposu. <https://github.com/xumengwei/EdgeWorkloadsTraces>

[21] I. A. Alghamdi, C. Anagnostopoulos ve D. Pezaros, “Image Recognition Task Execution Times in Mobile Edge Computing,” UCI Machine Learning Repository. <https://archive.ics.uci.edu/dataset/859/image+recognition+task+execution+times+in+mobile+edge+computing>

[22] P. Lai ve diğerleri, “EUA Datasets,” resmî veri deposu. <https://github.com/PhuLai/eua-dataset>

[23] J. Li, S. Zou, Y. Sun, H. Gao ve W. Ni, “Business Intent and Network Slicing Correlation Dataset from Data-Driven Perspective,” Scientific Data, 2025. <https://www.nature.com/articles/s41597-025-04736-z>

[24] A. A. AlSamarneh, O. Y. Al-Jarrah ve A. T. Al-Hammouri, “NIT: A Dataset for Network Intent Translation,” Data in Brief, 2025. <https://pmc.ncbi.nlm.nih.gov/articles/PMC12272756/>

[25] R. Dror, G. Baumer, S. Shlomov ve R. Reichart, “The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing,” ACL, 2018. <https://aclanthology.org/P18-1128/>

[26] S. Holm, “A Simple Sequentially Rejective Multiple Test Procedure,” Scandinavian Journal of Statistics, 6(2), 65–70, 1979. <https://www.jstor.org/stable/4615733>

## Ek A — Doğrudan kanıt dosyaları

Güncel 02.12.2026 geliştirme kanıtları:

- `phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md`
- `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md`
- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/comparison.paired_20261202.json`
- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/projection_audit.paired_20261202.json`
- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/advisor_evidence.v1.json`

Tarihsel yayın çekirdeği kanıtları:

- `phase_reports/PHASE_4_SEMANTIC_BENCHMARK.md`
- `phase_reports/SEMANTIC_RESULTS_V3_2_CACHE.md`
- `phase_reports/PHASE_5_BASELINES_ORACLE_NEP_V2.md`
- `phase_reports/PHASE_6_PPO_SEMANTIC_ABLATION_NEP_V2.md`
- `phase_reports/OFFLOADING_RESULTS_V2_NEP_EXACT.md`
- `phase_reports/OFFLOADING_RESULTS_V2_NEP_NOISY.md`
- `phase_reports/OFFLOADING_RESULTS_V2_NEP_INDEPENDENT.md`
- `phase_reports/HYPOTHESIS_DECISIONS_V2.md`
- `phase_reports/PHASE_7_GENERALIZATION_RESULTS.md`
- `phase_reports/OFFLOADING_RESULTS_V2_NEP_ENTITY_HOLDOUT.md`
- `phase_reports/OFFLOADING_RESULTS_V2_NEP_DOMAIN_HOLDOUT.md`
- `configs/generalization_protocol.v1.json`
- `configs/data_profiles/nep_quantiles_v1.json`

## Ek B — Reproducibility ve software verification

Güncel 02.12.2026 doğrulaması: `321 passed`; dokuz yeni kaynak/test dosyasında Ruff temiz; yedi üretim dosyasında strict mypy temiz. Mypy mevcut Python 3.12 ortamına uygun `--python-version 3.12 --follow-imports=silent` ile çalıştırıldı. Bu, bütün deponun strict mypy sonucunun temiz olduğu iddiası değildir. Güncel DOCX metin eşliği ve yedi gömülü şekil denetimi geçti. Beş tohum × üç PPO koşulu × iki önizleme düzeyinde 30 eğitim tamamlandı; aynı fiziksel olaylar ve kaynak/tohum başına aynı politika ağırlıkları doğrulandı. Aşağıdaki eski sayılar kendi tarihsel sürümlerini anlatır.

- Semantic extractor/cache ile PPO/greedy decision layer ayrı modüllerdir.
- Model/prompt/parser/config/data source revision ve hashes sürümlenir.
- Same seed/tasks/exogenous events methods arasında paylaşılır.
- Baseline ve PPO shared physics core kullanır.
- Phase 7 artifact gate her koşulda 5 PPO run ve run başına 3.840 decision şartını fail-closed doğrular.
- Büyük raw traces ve model weights repoya alınmaz; source identity/checksum, acceptance rules ve derived aggregate profiles sürümlenir.
- Bu belge canonical Markdown'dur. DOCX aynı kaynaktan üretilir; text parity ve embedded figure count build sırasında otomatik doğrulanır.
- Tarihsel yayın çekirdeği kapanışında repository-wide sonuç: `264 passed`; Ruff `All checks passed`; strict mypy `111 source file, 0 issue`. Publication read-only verify `issues=[]`; danışman DOCX parity kontrolü beş embedded figure ile geçti.
- Publication core commit: `03dee8e824cbf1291cbcf29997f8613868742241`.
- 27 Kasım 2026 Expanded-v2/Qwen3-8B genişletmesi ve annotation paketleri sonrası: `287 passed`; Ruff `All checks passed`. Yeni ve değişen semantic/LoRA modülleri strict mypy'den temiz geçti; repository-wide strict mypy'de yalnız mevcut makinedeki yeni numpy/gymnasium stub sürümlerinden kaynaklanan, değişmemiş `env/__init__.py` içinde iki önceden var olan tip uyumsuzluğu raporlandı.

> **Literatür notu:** 2026 preprint'lerinin venue/status bilgisi makale submission öncesinde yeniden doğrulanmalıdır. Kaynak numaraları bu belgede makale yazımına geçişi kolaylaştırmak için sabit tutulmuştur.
