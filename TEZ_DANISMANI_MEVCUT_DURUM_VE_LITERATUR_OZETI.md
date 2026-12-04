# Tez çalışması: hedef, mevcut durum ve tamamlama planı

**Rapor tarihi:** 04 Aralık 2026. **Son ölçüm:** 02 Aralık 2026.

**Okula bildirilen tez başlığı:** Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi

**Bugünkü durum:** LLM ile gereksinim çıkarma ve PPO ile görev boşaltma bağlantısı çalışıyor. Ancak **dinamik kaynak tahsisi uygulanmadı**, ana insan etiketlemesi tamamlanmadı ve **LLM'nin küçük modellere, PPO'nun güçlü Greedy'ye üstünlüğü henüz gösterilemedi**. Deney altyapısının çalışması, tezin deneysel hedeflerinin tamamlandığı anlamına gelmiyor.

## 1. Hedefimiz ne?

Örneğin kullanıcı “Görüntüyü 100 ms içinde işle, buluta gönderme, bataryayı koru” diyebilsin. Sistem bu gereksinimleri anlayıp **hem görevin nerede çalışacağını hem de hangi kaynakların ne kadar ayrılacağını** belirlesin. Amaç, gereksinimleri karşılayan görev oranını yükseltirken gecikme, enerji ve ihlalleri azaltmak.

| Resmî başlıktaki parça | Mevcut durum |
|---|---|
| Büyük dil modeliyle semantik gereksinim çıkarma | Qwen3-8B göreve özel eğitildi; alternatif çıkarıcılarla karşılaştırıldı |
| Derin pekiştirmeli öğrenmeyle görev boşaltma | MaskablePPO cihaz/edge/cloud hedefini seçiyor |
| Dinamik kaynak tahsisi | **Eksik:** PPO CPU veya bant genişliği miktarını seçmiyor |
| Semantik bilginin ölçülen katkısı | Gereksinim bilgisi faydalı; LLM'ye özgü ek üstünlük henüz yok |
| Nihai veri üzerinde tamamlanmış karşılaştırma | **Eksik:** insan doğrulamalı güncel ölçüm küçük geliştirme denemesi |

Depoda daha önce dondurulan dar çalışma başlığı görev boşaltmaya odaklanmıştı. Bu rapor **okula bildirilen başlığı** esas alıyor. Mevcut çalışma tezin bir alt bileşeni; resmî kapsamın tamamı değil.

## 2. Literatürde ne var, hangi açığı hedefliyoruz?

En yakın dört çalışma aşağıdadır. Bu yayınların tam uygulamalarını kendi ortamımızda yeniden çalıştırmadık; tablo yöntem ve veri incelemesidir.

| Araştırma | Yöntem ve verisi | Bizim için çıkarım |
|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537), Bölüm V ve Ek A | Doğal dil → gecikme/enerji/maliyet/güven sözleşmesi → oyun tabanlı zamanlama. 120 kalibrasyon, 180 açık test isteği; ayrıca belirsizlik/OOD grupları. LLM yardımlı, gözden geçirilmiş metinler; hibrit fiziksel koşullar | “LLM gereksinim çıkarıyor” tek başına yenilik değil. Bizde insan referansı, küçük model karşılaştırması ve semantik hatanın karar etkisi birlikte gösterilmeli |
| [LeDRL](https://arxiv.org/html/2605.05727v2), Bölüm V–VI | Ağ durumunu da gören LLM, attention ile DRL'yi yönlendiriyor. 10–20 düğümlü sentetik deneyler; ayrıca COCO görüntüleriyle 10 Jetson üzerinde test. VDN, MAPPO, MASAC ve sezgisel rakipler | Bizde LLM yalnız metni görüyor. Doğrudan aynı ortamda literatür rakibi, daha geniş dinamik ortam ve gerçek donanım doğrulaması eksik |
| [Jev / EdgeIntent](https://arxiv.org/html/2609.22753v2), Bölüm IV–V | Küçük karar modelleri ve LLM'ler. 8.280 İngilizce istek; önce etiket üretimi, ardından kör LLM doğrulaması. Canlı OCR hizmeti de ölçülüyor | Küçük modelleri geçmek ve çıkarım gecikmesini hesaba katmak gerekli. Bizim 59 insan referansımız farklı, küçük bir kanıt türü |
| [When Do LLM Agents Help?](https://arxiv.org/html/2608.19557), Bölüm V–VI | 200 görevli 60 örnekte güçlü zamanlayıcı; LLM katkısını ayrıca ayırıyor. Durağan yükte ek fayda yok, kritik görev artışında sınırlı fayda var | Karmaşık modelin her koşulda kazanması beklenmez. Hangi koşulda öğrenmeye ihtiyaç olduğunu ölçmek gerekir |

**Hedeflediğimiz araştırma açığı:** Türkçe görev gereksinimlerinin insan tarafından doğrulanması; LLM ve küçük çıkarıcıların aynı veriyle karşılaştırılması; çıkarım hatalarının **görev boşaltma ve kaynak tahsisine** etkisinin aynı fiziksel ortamda ölçülmesi. Bu, hedeflenen katkıdır; henüz tamamlanmış bir üstünlük veya tüm literatürde benzersizlik kanıtı değildir.

## 3. Tek veri setimiz ne, neden 59 görev kullanıyoruz?

Semantik karşılaştırmanın tek ana veri seti **Expanded-v2**'dir. Eğitim, geliştirme ve test bunun farklı bölümleridir; birbirinin rakibi değildir.

| Bölüm | Metin sayısı | Etiket ve kullanım |
|---|---:|---|
| Eğitim | 4.311 | Metin üretilirken atanmış otomatik etiketler. Dört öğrenen çıkarıcı aynı kayıtlarla eğitildi |
| Geliştirme | 1.088 | Model ayarları ve hata incelemesi için ayrılan bölüm |
| Test | 1.140 | Nihai karşılaştırma için ayrılan bölüm; insan referansı henüz tamamlanmadı |
| **Toplam** | **6.539** | Kalıp, paraphrase ve modelle yeniden yazılmış Türkçe metinler; tümü bağımsız gerçek kullanıcı isteği değil |

**59 ayrı bir veri seti değil; geliştirme bölümünün insan etiketli küçük bir alt kümesidir.** A ve B'nin doldurduğu 96 görev, 64 geliştirme metni ve 32 eğitim denetiminden oluşuyordu. İki kişinin de doğal bulmadığı 5 geliştirme metni dışlandı: **64 − 5 = 59**. 32 eğitim denetimi, değerlendirme sayısına eklenmez. Bu, veri azlığının teknik zorunluluğu değil; büyük etiketleme öncesi seçilen küçük kontrol paketidir.

Evet, güncel insan doğrulamalı sonuçlar hâlâ ön denemedir. **4.311 metinle eğitim yapılmış olması, 4.311 insan etiketi olduğu anlamına gelmez.** Eğitimden yalnız 32 örnek bu tur insan denetiminden geçti; hedefler değişmedi. İnsan etiketleriyle eğitimi iyileştirmenin kazancı henüz ölçülmedi.

Mevcut ana etiketleme planı **384 geliştirme + 384 test + 192 eğitim denetimi = 960 farklı kayıt** içeriyor. Bunun tamamı bitmedi; bu plan tüm 6.539 metnin insan etiketleneceği anlamına gelmiyor. Tamamlanan uygun görevler korunup tekrar kullanılabilir. Dışlanan metinlerin ve kalan kapsamın kararı final paket dondurulmadan verilmelidir.

Offloading için ayrıca UCI işlem süresi, BUPT trafik, EUA konum ve NEP yük/gecikme özetleri kullanılıyor. Bunlar dört ayrı semantik benchmark değil; **aynı simülasyonun fiziksel girdileri**. Metinlerle aynı gerçek olayda toplanmış değiller. Bu yüzden çalışmamız gerçek izlerden beslenen hibrit simülasyon olarak adlandırılır.

## 4. Tasarım mimarimiz

![Basit mevcut mimari](docs/advisor_assets/offloading_architecture_simple.png)

1. **Anlama:** Qwen veya karşılaştırılan küçük model, yalnız görev metninden gereksinim çıkarır.
2. **Karar:** PPO gereksinimleri ve ağ/cihaz durumunu alıp yürütme hedefini seçer. Greedy aynı bilgiyle ayrı denenir.
3. **Ölçüm:** Ortak simülasyon gecikme, enerji, başarı ve ihlali hesaplar. Modelin tahminiyle verilen karar, insanın doğru gereksinimlerine göre puanlanır.
4. **Eksik hedef bileşeni:** CPU/bant genişliği tahsis kararı ve kapasite paylaşımı. Şekildeki mevcut sistemde bu bileşen uygulanmış değil.

| Semantik alan | Bugün ne yapıyor? | Katılması gerekiyor mu? |
|---|---|---|
| Yürütme izinleri | Yasak cihaz/edge/cloud seçeneklerini maskeler | Evet; kullanılıyor |
| Gecikme | Son tarih ve uygunluk bilgisi | Evet; kullanılıyor |
| Güvenilirlik | Asgari başarı olasılığı | Evet; kullanılıyor |
| Sonuç doğruluğu | Asgari kalite eşiği | Evet; kullanılıyor |
| Enerji önceliği | Etiketleniyor, görev bazlı ödüle dönüşmüyor | Bu tercihi karşıladığımızı iddia edeceksek bağlanmalı. Enerji tüketiminin genel ödülde bulunması bunun yerine geçmez |
| Gizlilik sınıfı | Tek başına hedef yasağı üretmiyor; açık yasaklar izin alanında uygulanıyor | Kılavuza dayalı veri yerleşim politikası gerekir; “kişisel veri”den kendiliğinden bulut yasağı uydurulmaz |
| Sektör | Veri çeşitliliği ve hata analizi | Karar girdisi olması şart değil; gerekli fiziksel özellikler ayrıca veriliyor |
| Bölünebilirlik | Etiketleniyor; görev bölünmüyor | Kaynak tahsisi için zorunlu değil. Bir göreve CPU ayırmakla görevi parçalamak farklı şeyler |

Teknik olarak bu alanlar bağlanamaz değil; bazıları kapsam dışında bırakıldı, bazıları için politika/fizik eşlemesi uygulanmadı. Sekiz alan çıkarıldığı için sekizinin de kararı etkilediği söylenemez. Güncel ana koşulda güven puanı tüm yöntemlerde sabitlenir; yeni modeller için ortak güven kalibrasyonu iddiası yoktur.

## 5. Hangi yöntemler ve metrikler var?

**Gereksinim çıkarımı:** sabit profil, kural, TF-IDF, dondurulmuş E5 + sınıflandırıcı, eğitilmiş E5 ve **Qwen3-8B QLoRA**. Dört öğrenen yöntem aynı 4.311 eğitim kaydını gördü. Dondurulmuş E5'te yalnız sınıflandırıcı öğrenir. Qwen'de göreve özel küçük LoRA katmanları eğitildi.

**Offloading:** MaskablePPO ana öğrenen yöntem; Greedy güçlü sezgisel rakip. Sabit hedef ve rastgele seçim de alt kontroller. Doğru gereksinimler verilen kontrol ile gereksinim verilmeyen kontrol ayrı tanımlanır. Her çıkarıcı aynı koşul/tohumda aynı PPO ağırlıklarıyla denenir; bu tasarım çıkarıcının etkisini ayırır. Çıkarıcı ve PPO birlikte gradyanla eğitilmez.

| Metrik | Ne anlatır? |
|---|---|
| Macro-F1 | Gereksinim alanlarındaki sınıf başarısı; yüksek iyi |
| Tam doğru görev | Bütün alanların ve gerekli sayısal değerlerin doğru olduğu görev sayısı |
| Görev başarısı | İş bitmiş ve bütün gerçek gereksinimler karşılanmış mı? |
| Kesin ihlal | Örneğin yasak olmasına rağmen buluta gönderme; düşük iyi |
| Gecikme, uç gecikme, enerji | Kararın fiziksel bedeli; başarıyla birlikte okunur |
| Çıkarım süresi | Metni anlama aşamasının maliyeti |
| Güven aralığı ve eşleştirilmiş karşılaştırma | Fark ne kadar kararlı? Birden çok kıyaslama için Holm düzeltmesi kullanılır |

Güncel PPO beş farklı başlangıçla eğitildi; çıkarıcılar birer kez eğitildi. Değerlendirme 60 bölüm × 64 görev içeriyor. **3.840 karar, 3.840 ayrı insan etiketli metin değildir**; aynı 59 metin farklı fiziksel olaylarda kullanılır.

## 6. Güncel sonuç ve aynı offloading sonucunun açıklaması

**Aynı 59 insan referanslı metinde gereksinim çıkarımı:**

| Yöntem | Macro-F1 | Tam doğru görev | Ortalama çıkarım |
|---|---:|---:|---:|
| Sabit profil | %20,13 | 0/59 | 0,03 ms |
| Kural | %84,52 | 34/59 | 0,22 ms |
| TF-IDF | %94,60 | 54/59 | 2,70 ms |
| Dondurulmuş E5 | %87,62 | 41/59 | 31,22 ms |
| Eğitilmiş E5 | %96,06 | 56/59 | 29,61 ms |
| Qwen3-8B QLoRA | %94,82 | 51/59 | 7500,79 ms |

Süreler Qwen için GPU'da, diğer yöntemlerde CPU'da ölçüldü. Eşit donanımda hız karşılaştırması değildir. Qwen'in küçük modellere belirgin üstünlüğü bu ölçümle gösterilmedi.

**Aynı görevler ve fiziksel koşullarda offloading başarısı:**

| Gereksinim kaynağı | Greedy temiz | PPO temiz | Greedy gürültülü | PPO gürültülü |
|---|---:|---:|---:|---:|
| Doğru gereksinimler | %90,70 | %91,09 | %90,39 | %90,88 |
| Sabit profil | %75,60 | %63,22 | %75,00 | %62,84 |
| Kural | %85,36 | %79,13 | %85,13 | %78,15 |
| TF-IDF | %90,70 | %91,10 | %90,39 | %90,88 |
| Dondurulmuş E5 | %90,70 | %91,10 | %90,39 | %90,88 |
| Eğitilmiş E5 | %90,70 | %91,10 | %90,39 | %90,88 |
| Qwen3-8B QLoRA | %90,70 | %91,10 | %90,39 | %90,88 |
| Gereksinimsiz | %75,60 | %81,30 | %75,00 | %81,28 |

Tablodaki “gereksinimsiz” kontrol ilgili yöntemin semantik bilgi kullanmadığı koşuldur. Model tahmini yerine doğru gereksinimler verildiğinde PPO'nun gereksinimsiz PPO'ya farkı temiz/gürültülü koşulda **9,79 / 9,59 yüzde puan**. Bu, gereksinim bilgisinin faydasıdır; Qwen'e özgü üstünlük değildir. Temiz koşulda PPO'nun kesin ihlali doğru referansta ve dört öğrenen çıkarıcıda sıfır; sabit profilde %30,05, kuralda %13,11. Yanlış gereksinim bilgisi sonucu kötüleştirebilir.

### Qwen, TF-IDF ve eğitilmiş E5 neden aynı sonucu verdi?

**Farklı modellerin farklı karar vermesi zorunlu değildir.** Önce gerçek çıktıları, sonra PPO'nun tükettiği sayısal girdileri karşılaştırdık. Bu üç modelin etkin girdileri **59 görevin tamamında aynı**. Aynı fiziksel durum ve aynı deterministik politika da aynı seçimi üretir. Etiketleme puanları farklı; karar girdileri aynı.

Gerçek örnek: “Akıllı kapı zili, kişisel cihaz verisi üzerinde kargo teslimini algılama görevini yürütür. Sonuç en geç 500 ms içinde hazır olmalıdır.”

| Yöntem | Sektör etiketi | Son tarih | Etkin izinler |
|---|---|---:|---|
| TF-IDF | tüketici | 500,00 ms | cihaz, edge, cloud |
| Eğitilmiş E5 | tüketici | 500,00 ms | cihaz, edge, cloud |
| Qwen3-8B QLoRA | diğer | 500,00 ms | cihaz, edge, cloud |

Sektör hatası Qwen'in etiketleme puanını düşürüyor. Sektör PPO'ya verilmediği için 500 ms ve aynı izinlerle yapılan seçimi değiştirmiyor. Bazı sınıf farkları da aynı sayısal eşiğe dönüşüyor. Güven puanları ana karşılaştırmada ortak sabit tutuluyor. Kayıtlı girdiler ve fiziksel sonuçlar bunun için ayrıca denetlendi.

**Bu bir genel model eşitliği kanıtı değil; mevcut değerlendirme kümesi ve arayüzün ayırt ediciliğinin sınırlı olduğunu gösteriyor.** Kararı etkileyen alanlardaki yanlışları ve gerçekçi dil çeşitliliğini ölçmeden daha büyük modelden sistem kazancı bekleyemeyiz. Yalnız kaynak tahsisi eklemek de aynı gereksinim girdilerini kendiliğinden farklılaştırmaz.

Ana başarı tablosu kayıtlı tahminlerle üretildi. Qwen'in yaklaşık 7,50 saniyelik canlı çıkarım süresi tabloya eklenmedi. Kayıtlı süre, son tarihi olan 19 metnin 19'unda tek başına süreyi aşıyor. Canlı istek başına kullanım ile önceden/tekrarlı görev başına çıkarım kullanımını ayırmalıyız; bu tanı yeni bir canlı donanım deneyi değildir.

## 7. PPO neden Greedy'yi belirgin geçmiyor?

Bizdeki Greedy yalnız rastgele veya en yakın sunucuyu seçmiyor. PPO'yla aynı maske ve gecikme/enerji önizlemesini alıyor; önce tahmini gereksinim ihlallerini, sonra gecikmeyi azaltan hedefi seçiyor. Beş hedefli mevcut problemde bu güçlü bir rakip.

**Doğru gereksinimler verilerek karar yöntemleri ayrıştırıldığında, temiz koşul:**

| Karar yöntemi | Başarı | Ortalama gecikme | Cihaz enerjisi/görev |
|---|---:|---:|---:|
| Greedy | %90,70 | 74,79 ms | 6,68 mJ |
| PPO | %91,09 | 92,01 ms | 7,59 mJ |

PPO'nun başarı farkı **0,39 yüzde puan**; çoklu karşılaştırma düzeltmesinden sonra anlamlı değil. Temiz koşulda ortalama gecikmesi ve enerjisi de Greedy'den yüksek. Dolayısıyla yalnız küçük başarı farkına bakıp PPO'yu daha iyi ilan edemeyiz.

Koddan bildiğimiz iki ek durum var: PPO yalnız başarı oranını değil, enerji/gecikme/ihlallerin ağırlıklı toplamını optimize ediyor; ayrıca mevcut model hedef seçiyor, kaynak paylaşımını optimize etmiyor. Bunlar ayrıştırılması gereken nedenlerdir. “Daha fazla eğitim kesin düzeltir” veya “problem mutlaka çok kolay” sonucu henüz kanıtlanmadı.

**İlk yapılacak teşhis:** hedef metrik ile ödül uyumunu, öğrenme eğrilerini, eylem duyarlılığını ve aynı küçük senaryoda bir optimizasyon üst sınırını incelemek. Ardından resmî başlıktaki gerçek kaynak tahsisi/kuyruk takaslarını modele eklemek. Greedy'ye de aynı tahsis seçenekleri ve aynı bilgi verilerek karşılaştırma korunmalı.

Hedef, güçlü Greedy'ye karşı anlamlı ve pratik bir iyileşmedir. Karşılaştırmanın geçerli olması için bütün yöntemler aynı bilgi ve tahsis seçeneklerini kullanmalıdır. Yeni yük/kapasite koşulları önceden belirlenir ve olumlu/olumsuz sonuçları birlikte raporlanır. Gerçek gelişme çıkmazsa yöntem veya iddia yeniden ele alınır.

## 8. Bitirmek için kalan somut işler

| Sıra | İş | Tamamlandığını nasıl anlayacağız? |
|---|---|---|
| 1 | Resmî başlığa uygun kapsamı sabitle | Görev hedefiyle birlikte en az bir gerçek kaynak tahsis değişkeni (CPU veya bant genişliği), kapasite/paylaşım kısıtları ve amaç fonksiyonu yazılı ve uygulanmış olacak |
| 2 | Küçük teknik denemede modeli doğrula | Tahsis miktarı değişince kaynak kullanımı/gecikme gerçekten değişecek; kapasite korunacak. Enerji önceliği ve gizlilik eşlemesi iddia edilen kapsamla tutarlı olacak |
| 3 | PPO–Greedy açığını teşhis et ve yöntemi geliştir | Ödül/hedef uyumu ve optimizasyon sınırı incelenecek; aynı bilgi ve eylem alanında öğrenen yöntemin ne kattığı belirlenecek |
| 4 | Aynı Expanded-v2'nin ana insan referansını tamamla | Mevcut uygun etiketler yeniden kullanılacak; kalan geliştirme/test ve eğitim denetimi A/B+hakemle bitecek. 59 görev final test diye sunulmayacak |
| 5 | Final karşılaştırmayı tek protokolle tamamla | Bütün çıkarıcılar aynı eğitim, geliştirme ve test kayıtlarını kullanacak. PPO/Greedy aynı fiziksel olaylarda, çoklu eğitim tohumları ve güven aralıklarıyla kıyaslanacak; en az bir yakın literatür/DRL rakibi ortak ortamda uygulanacak |
| 6 | Son raporu gerçek kanıtla kapat | LLM ve DRL katkısı, gecikme/enerji bedeli ve kaynak tahsisi etkisi ayrı gösterilecek. Canlı sistem iddiası varsa canlı maliyet ölçülecek; yoksa simülasyon sınırı açık kalacak |

**Şimdi başlanacak iş 1–3'tür; büyük etiketleme bunların yerine geçmez.** Mevcut 6.539 metin havuzu ve tamamlanan insan etiketleri kullanılabilir. Şimdilik yeni veri seti ailesi, yeni model ailesi veya görev parçalama eklemek gerekmiyor. Kaynak tahsisi için fiziksel senaryo ölçeği ve hedef metrikler kontrollü olarak tamamlanmalıdır; mevcut koşulda tek kaynak cihaz ve üç edge vardır.

Test bölümünde daha önce makine etiketlerine karşı geçici skorlar hesaplandı. Nihai değerlendirmeden önce bu sonuçların ayar seçiminde kullanılıp kullanılmadığı denetlenmeli; “hiç görülmemiş test” iddiası otomatik kurulamaz. Gerekirse **aynı nihai veri seti içinde** yeni bir kilitli test bölümü tanımlanır. Final test sonuçları yöntem seçmek için kullanılmaz.

**Son durum:** İşleyen bir gereksinim çıkarma ve görev hedefi seçme altyapısı var. Tamamlanması gerekenler, resmî başlığın kaynak tahsisi bileşeni, ana insan referansı ve güçlü rakiplere karşı nihai katkı kanıtıdır.

Teknik kanıtlar: `annotation/preflight/model_results/comparison.preflight.v1.json`, `annotation/preflight/offloading/comparison.paired_20261202.json` ve `annotation/preflight/offloading/advisor_diagnostic.20261204.json` (üçü de `data/semantic_benchmark/expanded_v2/` altındadır). Eski model/veri sürümü sonuçları bu güncel tablolara karıştırılmaz; tarihsel kayıtlar Git geçmişinde ve teknik faz raporlarında korunur.
