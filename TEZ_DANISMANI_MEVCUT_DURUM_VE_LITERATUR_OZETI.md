# Tez çalışması: hedef, mevcut durum ve tamamlama planı

**Rapor tarihi:** 04 Aralık 2026. **Son ölçüm:** 02 Aralık 2026.

**Tarihsel rapor:** Güncel mimari, deney sonuçları ve danışman sunumu için [30 Aralık anlatımını](docs/advisor_2026_12_25/BENIM_AGZIMDAN_TEZ_ANLATIMI.md) kullanın. Bu rapor önceki atomik prototipin durumunu belgeliyor.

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

**Veri türü nasıl okunmalı?** Sentetik, yazarların kurallarla veya LLM ile ürettiği veridir. Gerçek veri, mevcut görüntü/iz/konum gibi bir kaynaktan gelir. Hibrit değerlendirme bunları birleştirir. Gerçek donanımda test yapılması, kullanılan görev metinlerinin de gerçek kullanıcılardan toplandığı anlamına gelmez.

| Araştırma | Yöntem / deney ölçeği | Veri türü ve kaynağı | Bizim için çıkarım |
|---|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537), Bölüm V ve Ek A | Doğal dil → gecikme/enerji/maliyet/güven sözleşmesi → oyun tabanlı **ortak hedef, CPU ve bant genişliği seçimi** | **Kendi ürettikleri sentetik istekler + hibrit simülasyon.** 120 kalibrasyon ve 180 açık test isteği LLM yardımıyla üretilip gözden geçirilmiş; ek belirsizlik/OOD gruplarında CLINC150 de kullanılıyor. Melbourne deneyinde dört edge konumu gerçek coğrafi noktalara dayanıyor; 100 kullanıcının konumu, istekler, işler ve ağ koşulları sentetik | Gereksinim çıkarımı, kaynak tahsisi ve semantik hatanın karar etkisi zaten inceleniyor. Bu parçalar tek başına özgünlük sağlamaz; modelden bağımsız mimari adayının ayrımı Ek G.10'da sınırlandırılıyor |
| [LeDRL](https://arxiv.org/html/2605.05727v2), Bölüm V–VI | Ağ durumunu da gören LLM, attention ile DRL'yi yönlendiriyor. 10–20 düğüm; VDN, MAPPO, MASAC ve sezgisel rakipler | **Sentetik simülasyon + açık görüntü verisiyle gerçek donanım deneyi.** İş boyutu, gelişler ve ağ topolojisi araştırmacılarca üretiliyor. Ayrıca **COCO** görüntüleri YOLOv8 ile **10 Jetson** üzerinde işleniyor. COCO burada görüntü içeriği; doğal dil görev gereksinimi verisi değil | Bizde LLM yalnız metni görüyor. Doğrudan aynı ortamda literatür rakibi, daha geniş dinamik ortam ve gerçek donanım doğrulaması eksik |
| [Jev / EdgeIntent](https://arxiv.org/html/2609.22753v2), Bölüm IV–V | Küçük karar modelleri ve LLM'lerin yorumlama ve hizmet tamamlama karşılaştırması | **Kendi ürettikleri sentetik EdgeIntent v1 + canlı OCR deneyi.** 8.280 İngilizce istekte önce etiketler belirleniyor, sonra LLM metni yazıyor; ayrı kör LLM doğrulaması uygulanıyor. Ayrıca üç düğümlü OCR hizmeti gerçekten çalıştırılıyor; bu, metin havuzunun gerçek kullanıcı isteklerinden toplandığı anlamına gelmiyor | Küçük modelleri geçmek ve çıkarım gecikmesini hesaba katmak gerekli. Bizim 59 insan referansımız farklı, küçük bir kanıt türü |
| [When Do LLM Agents Help?](https://arxiv.org/html/2608.19557), Bölüm V–VI | 200 görevli 60 örnekte güçlü zamanlayıcı; LLM katkısını ayrıca ayırıyor. Durağan yükte ek fayda yok, kritik görev artışında sınırlı fayda var | **Referans benchmark dağılımlarından yeniden örneklenmiş sayısal simülasyon verisi.** Görev gelişi, son tarih, iş yükü ve dosya boyutu istatistiklerden üretiliyor; üç topoloji × 20 tohum kullanılıyor. Doğrudan ham gerçek izleri oynatan veya gerçek kullanıcı metni toplayan bir deney olarak sunulmuyor | Karmaşık modelin her koşulda kazanması beklenmez. Hangi koşulda öğrenmeye ihtiyaç olduğunu ölçmek gerekir |

**Mevcut deneyimizin araştırma sorusu:** Türkçe görev gereksinimlerinin insan tarafından doğrulanması; LLM ve küçük çıkarıcıların aynı veriyle karşılaştırılması; çıkarım hatalarının **görev boşaltma ve kaynak tahsisine** etkisinin aynı fiziksel ortamda ölçülmesi. Bu bir değerlendirme hedefidir; tek başına benzersiz yöntem iddiası değildir. Daha belirgin yöntem farkı için modelden bağımsız mimari adayı Ek G.10'da, sınayacak benchmark Bölüm 8.1'de önerilmiştir; henüz uygulanmış değildir.

### 2.1 Planladığımız hangi parçalar literatürde de yapıldı?

Araştırma sözleşmemizin depoda doğrulanabilen ilk kaydı **14 Eylül 2026, `fdd27ea`** commit'idir. O tarihte semantik bilginin uçtan uca faydası, küçük çıkarıcılarla karşılaştırma ve aynı fiziksel görevde semantik değişimin karar etkisi hedefleniyordu. Bu, okula başlığın bildirildiği tarih veya fikrin ilk düşünüldüğü gün olarak yorumlanmaz.

| Planımızdaki / değerlendirdiğimiz parça | Literatürde yapılan karşılığı | Doğrulanan yayın veya sürüm tarihi | Zaman ve katkı açısından anlamı |
|---|---|---|---|
| Doğal dil gereksinimini görev boşaltma ve CPU/bant genişliği kararına bağlamak | [STEPS v1, III–IV](https://arxiv.org/html/2606.09537v1): semantik sözleşme ve ortak hedef/kaynak seçimi | **8 Haziran 2026**; son sürüm 1 Kasım | Depodaki Eylül planından önce vardı; kaynak tahsisini şimdi eklemek bu fikri yeni yapmaz |
| LLM ile DRL'yi birlikte kullanmak | [LeDRL v2, IV-B–C](https://arxiv.org/html/2605.05727v2): LLM eylem önceliği ve attention destekli DRL | İlk 7 Mayıs; v2 **10 Haziran 2026** | Önceden mevcut; yalnız LLM+PPO birleşimi katkı sayılmaz |
| Semantik çıkarım doğruluğu, güven puanı ve hatanın karar sonucuna etkisini ayrı ölçmek | [STEPS v3, Ek A](https://arxiv.org/html/2606.09537v3): bağımsız kalibrasyon, açık istek değerlendirmesi ve aşağı akış hata etkisi ekleri | **29 Ekim 2026**; v4 1 Kasım | İncelenen 15 Haziran v2'de bulunmayan bu ayrı doğrulama ekleri çalışma sürecimizde yayımlandı; hedeflediğimiz değerlendirme alanıyla örtüşmeyi artırdı |
| Küçük semantik modelleri LLM'lerle aynı hizmet hattında karşılaştırmak; yorumlama gecikmesini hesaba katmak | [Jev/EdgeIntent, III–V](https://arxiv.org/html/2609.22753v2): ortak sözleşme, doğrulayıcı, zamanlayıcı ve hizmet sonucu | İlk **19 Eylül**; v2 **26 Eylül 2026** | Eylül sözleşmemizden sonra yayımlanan yakın çalışma; yalnız küçük model kıyası veya gecikme ölçümüyle ayrışamayız |
| LLM'yi görev boşaltma sonucuna göre eğitmek | [COMLLM v2, IV-D–E](https://arxiv.org/html/2604.07148v2): eylem üreten LLM'yi GRPO ve ileriye bakış ödülüyle iyileştirmek | İlk 8 Nisan; v2 **26 Ağustos 2026** | Önceden mevcut. Bizim gereksinim çıkarıcımızla aynı çıktı türü değil; yine de “LLM'yi offloading geri bildirimiyle eğitmek” geniş iddiası yeni değil |
| Doğal dilden gizlilik/konum kısıtı üretip yürütmede uygulamak | [LLM-Driven Intent-Based Privacy-Aware Orchestration, III–IV](https://arxiv.org/html/2602.16100): compute yerleşimi ve ağ yolu kuralları | **18 Şubat 2026**, HTML sürüm kaydı | Önceden mevcut; yalnız bulut yasağı veya konum kuralı eklemek özgünlük sağlamaz |
| Bağımlı görevleri grafikle temsil edip kaynaklarla birlikte zamanlamak | [Graph-Aware Scheduling](https://www.mdpi.com/1999-5903/18/5/265); [DAFML](https://www.mdpi.com/2078-2489/17/11/1063) | **17 Mayıs / 25 Ekim 2026** | Grafik, DAG veya GNN eklemek tek başına yeni değil. Bunlar yeni mimari adayının yakın öncülleridir; bizde aynı tarihlerde bu ayrıntıların dondurulduğu iddia edilmiyor |

STEPS'te iki farklı “kalibrasyon” anlamı karıştırılmamalıdır: belirsizliğe göre sözleşme sınırlarını ayarlamak eski sürümlerde de vardır; çıkarıcının ham güven puanını bağımsız doğru/yanlış örnekleriyle eşleştiren ayrıntılı değerlendirme v3 Ek A'da açıkça gösterilir. Bir fikrin ilk kez dünyada ortaya çıktığı tarih, yalnız bu sürüm tablosundan çıkarılmaz.

**Danışmana aktarılabilecek ifade:** “Temel araştırma sorumuzu 14 Eylül'de depoda kayıt altına almıştık. Çalışma sürerken STEPS'in 29 Ekim sürümüne ayrıntılı semantik doğrulama ve hata etkisi ekleri, Eylül ayında da küçük modelleri uçtan uca hizmet sonucuyla karşılaştıran Jev çalışması geldi. Bunlar hedeflediğimiz değerlendirme alanıyla örtüşmeyi artırdı. Doğal dil sözleşmesi ve ortak kaynak tahsisi ise STEPS'te Haziran'dan beri vardı; bu yüzden onları sonradan ortaya çıkan yenilik gibi sunmuyoruz. Daha belirgin katkı için problem temsili ve karar mimarisini yeniden değerlendiriyoruz.”

### 2.2 Literatür hangi semantik alanları çıkarıyor, biz hangilerini çıkarıyoruz?

Burada **alan**, çıkarılan gereksinim boyutudur; tarım/sağlık gibi uygulama sektörü değildir. Metinden gereksinim çıkarmak ile zaten sayısal verilmiş ağ durumunu LLM'ye metin biçiminde sunmak da farklı işlemlerdir.

| Çalışma | Yorumladığı veya kullandığı alanlar | Çıktının karar katmanındaki rolü | Bizimle karşılaştırma sınırı |
|---|---|---|---|
| [STEPS, III-B ve Ek A](https://arxiv.org/html/2606.09537v4) | Gecikme, enerji, parasal maliyet duyarlılığı; yürütme güveni (T4E); ayrıca çıkarım güven puanı | Seviyeler tercih ağırlığına ve sınır değerlerine çevrilir; hedef/CPU/bant genişliği seçimine girer | T4E bir yürütme güven puanıdır; bizim veri gizliliği, doğruluk ve başarı olasılığı etiketleriyle birebir aynı değildir |
| [Jev/EdgeIntent, Tablo II](https://arxiv.org/html/2609.22753v2) | Temel dört: hizmet, yerellik izni, kalite alt sınırı, aciliyet. Altılı: saklama ve enerji eklenir. Sekizli: yedeklilik ve gecikme sınıfı eklenir | Ortak hizmet kabulü ve zamanlayıcıda yürütülebilir seçimler | Sekiz alan olması aynı sekiz anlamın ölçüldüğünü göstermez; onların saklama/yedeklilik boyutları bizde ayrı alan değil |
| [LLM-Driven Privacy-Aware Orchestration, III–IV](https://arxiv.org/html/2602.16100) | Veri gizlilik seviyesi; bölge/konum, sahiplik/güven etiketleri; kaçınılacak ve zorunlu uğranacak ağ düğümleri | Pod yerleşim ve ağ yolu kuralları | Gizliliği yalnız hedef sınıfına değil ağ güzergâhına da uygular; bizde bu ayrıntılı ağ kural şeması yok |
| [LeDRL, IV-B](https://arxiv.org/html/2605.05727v2) | İş boyutu, işlem yoğunluğu, son tarih, aktarma sayısı, bekleme; düğüm kapasitesi/kuyruk/arıza ve bağlantı bilgisi | LLM ağ durumunu görüp eylem önerir, DRL bundan yönlendirme alır | Bunlar bizimki gibi sekiz insan etiketli doğal dil alanının çıkarım benchmark'ı değildir |
| [COMLLM, III ve IV](https://arxiv.org/html/2604.07148v2) | Sayısal görev/kanal/yerel kapasite ve edge kuyruk/yük/geçmiş durumunun metne çevrilmiş temsili | LLM doğrudan görev boşaltma eylemi üretir | Kullanıcı metninden gizlilik/izin/doğruluk alanı çıkarma başarısı olarak okunamaz |
| [SCP-NL2TL, Bölüm 3](https://arxiv.org/html/2608.05439) | Doğal dilde zamansal/mantıksal koşullar; STL, LTL ve SpaTiaL şartnameleri | Biçimsel şartnameyi doğrulama, kabul veya çekimserlik | Sabit MEC alan listesi değildir; koşullu/sıralı gereksinim temsili için yakın öncüldür |
| **Bizim mevcut şema** | **Sektör, gecikme, veri gizliliği, yürütme izinleri, güvenilirlik, doğruluk, enerji önceliği, bölünebilirlik** | Dördü mevcut sayısal karar dönüşümünü etkiliyor; aşağıda ayrı gösteriliyor | Daha çok etiket alanı tek başına daha güçlü mimari veya daha iyi sonuç anlamına gelmez |

| Bizim alanımız | Basit anlamı | Bugünkü görev boşaltma kararına giriyor mu? |
|---|---|---|
| Sektör (`domain`) | Görev tarım, sağlık vb. hangi bağlamda? | Hayır; semantik doğrulukta ölçülüyor |
| Gecikme (`latency`) | Sonuç en geç ne zaman gerekli? | **Evet**; kullanılabilir sayı/sınıf son tarih sınırına çevriliyor |
| Veri gizliliği (`privacy`) | Verinin hassaslık sınıfı ne? | Sınıf tek başına hedef yasaklamıyor; izin alanından ayrı tutuluyor |
| Yürütme izinleri (`execution_policy`) | Cihaz/edge/bulutta işleme açıkça izin var mı? | **Evet**; çıkarıcının bildirdiği izinler eylem maskesine giriyor |
| Güvenilirlik (`reliability`) | Gereken asgari başarılı yürütme olasılığı ne? | **Evet**; başarı olasılığı sınırı olarak |
| Doğruluk (`accuracy`) | Sonucun gereken doğruluk/kalite düzeyi ne? | **Evet**; mevcut sistemin kalite puanına karşı sınır olarak |
| Enerji önceliği (`energy_priority`) | Bu görevde enerji tasarrufu ne kadar önemli? | Hayır; genel enerji cezası var ama göreve özel tercih henüz kullanılmıyor |
| Bölünebilirlik (`divisibility`) | Görev parçalara ayrılabilir mi? | Hayır; mevcut görev tek hedefte bütünüyle çalışıyor |

Bizim sekiz uygulama bağlamımız tarım, tüketici, sağlık, endüstri, kamu güvenliği, akıllı şehir, ulaşım ve diğer'dir. Bunlar sekiz semantik boyutla karıştırılmaz. Sayısal eşiklerin bir kısmı bütün çıkarıcılarda aynı deterministik metin ayrıştırıcısıyla doldurulduğundan, o ortak bileşenin başarısı LLM'ye özgü öğrenme kazancı diye yazılmaz.

### 2.3 Framework'ümüzün katkısı ve bugün gösterebildiği artı nedir?

**Mevcut framework'ün teknik katkısı**, farklı metin yorumlayıcılarını ortak gereksinim arayüzünden aynı görev boşaltma fiziğine bağlayıp, çıkarıcının ve karar politikasının etkisini ayrı ölçülebilir kılmasıdır. Bu Qwen'e özel bir sistem değildir; kural, TF-IDF, E5 ve başka LLM'ler aynı arayüze bağlanabilir. **Bilimsel özgünlük ve üstünlük ise ayrı kanıt ister.**

| Katkı başlığı | Mevcut kanıt | Bugün yazabileceğimiz sonuç / sınır |
|---|---|---|
| Denetlenebilir metin → gereksinim → karar hattı | Kaynak/sürüm özetleri, ortak eğitim verisi, eşleştirilmiş fiziksel olaylar ve etkin girdi denetimi | Yöntemleri aynı zeminde inceleyen yeniden üretilebilir altyapı var; bunun dünyada ilk olduğu iddia edilmiyor |
| İnsan referansıyla semantik değerlendirme | İki bağımsız nitelikli kişi ve ayrı hakemle mevcut geliştirme referansı | Etiket kalitesini makine referansından ayırıyoruz; bütün 6.539 metin insan doğrulamalı değil |
| Semantik gereksinim bilgisinin sistem değeri | Doğru gereksinimli PPO ile gereksinimsiz PPO arasında geliştirmede yaklaşık 9,6–9,8 puan başarı farkı | Gereksinim bilgisinin faydasını destekliyor; LLM'nin veya yeni bir algoritmanın tek başına üstünlüğünü kanıtlamıyor |
| LLM ve DRL'ye özgü ek fayda | Aynı 59 metinde TF-IDF/E5/Qwen etkin girdileri aynı; PPO–Greedy farkı anlamlı değil | **Henüz gösterilmedi.** Mevcut sonuçlar daha iyi Qwen veya daha iyi PPO diye sunulamaz |
| Daha belirgin yöntem katkısı | Ek G.10'daki aşama/koşul durumunu koruyan modelden bağımsız mimari adayı | **Öneri.** Uygulama, öncül çalışma sınırı ve Bölüm 8.1'deki benchmark ile sınanması gerekiyor |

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
| 4 | Tek nihai benchmark'ın insan referansını tamamla | Mevcut uygun Expanded-v2 etiketleri yeniden kullanılacak; kalan kapsam A/B+hakemle bitecek. Koşullu iş akışı adayı seçilirse gereken yeni yapı etiketleri ayrıca doğrulanacak. 59 görev final test diye sunulmayacak |
| 5 | Final karşılaştırmayı tek protokolle tamamla | Bütün çıkarıcılar aynı eğitim, geliştirme ve test kayıtlarını kullanacak. PPO/Greedy aynı fiziksel olaylarda, çoklu eğitim tohumları ve güven aralıklarıyla kıyaslanacak; en az bir yakın literatür/DRL rakibi ortak ortamda uygulanacak |
| 6 | Son raporu gerçek kanıtla kapat | LLM ve DRL katkısı, gecikme/enerji bedeli ve kaynak tahsisi etkisi ayrı gösterilecek. Canlı sistem iddiası varsa canlı maliyet ölçülecek; yoksa simülasyon sınırı açık kalacak |

**Şimdi başlanacak iş 1–3'tür; büyük etiketleme bunların yerine geçmez.** Mevcut 6.539 metin havuzu ve tamamlanan insan etiketleri kullanılabilir. Ek G.10'daki mimari adayı seçilirse koşul/aşama ilişkilerini temsil eden yeni veri kapsamı gerekir; mevcut metinler otomatik olarak bu yeni yapının insan referansı sayılmaz. Kaynak tahsisi için fiziksel senaryo ölçeği ve hedef metrikler kontrollü olarak tamamlanmalıdır; mevcut koşulda tek kaynak cihaz ve üç edge vardır.

**04.12.2026 devam önerisi:** Literatürden farkı sınanabilir bir katkı ve nihai etiket kapsamı birlikte tasarlanmalıdır. Ek G'de çalışma bazında train/geliştirme/test karşılaştırması, mevcut havuz için insan doğrulama hedefi, yeniden yapılan literatür taraması ve modelden bağımsız mimari adayı yazılmıştır. Bunlar **öneri/protokol taslağıdır**; mevcut 960 görevlik etiketleme planı veya eğitim kodu değiştirilmiş değildir. Danışmanla görüşülecek alternatif katkı adayları (kısıt kaynağının yetkisini koruyan mimari, koşullu izinler, belirsizlikte soru sorma ve Türkçe benchmark) ve bunlar için yapılan kapsamlı öncül taraması Ek G.11'dedir.

### 8.1 Çalışmamızın artısını sınayacak benchmark

**Durum: önerilen deney tasarımı; sonuç tablosu değildir.** Benchmark, bütün yöntemlerin aynı görevler ve koşullarda sınandığı ortak ölçüm düzenidir. Amacı, hangi bileşenin hangi koşulda fayda sağladığını ayırmaktır. Yöntemin kazanacağı görevleri seçerek veya rakibe eksik bilgi vererek kurulmaz. Ek G.10'daki mimari seçilirse aşağıdaki kapsam kullanılır; mevcut atomik sürüm ve geçmiş skorlar bu kapsam uygulanmış gibi yeniden adlandırılmaz.

| Ortak senaryo bölümü | Görev neyi gerektiriyor? | Sınanacak artı | Gerekli kontrol |
|---|---|---|---|
| Basit, tek aşamalı işler | Açık izin ve tek son tarih | Ek mimarinin kolay işlerdeki bedeli; kazanım olmayan koşulu da görmek | Mevcut yöntemler ve aynı kaynak seçenekleri |
| Koşullu veri aktarımı | Örneğin ham veri yerelde kalır; tanımlı dönüşüm tamamlanınca izinli çıktı buluta çıkabilir | Koşulu ve verinin durumunu koruyarak doğru hedef seçimi | Düzleştirilmiş izin yalnız bileşen kontrolü; güçlü rakipler de gerçek koşulu görür |
| Aşamalı son tarih ve bağımlılık | Ön işleme bitmeden sonraki iş başlayamaz; bütün akışın ortak süre sınırı var | Yerel olarak iyi görünen kararın sonraki aşamalara etkisini hesaba katmak | Bağımlılıkları bilen Greedy, uygun iş akışı sezgiseli ve sınırlı ufuklu optimizasyon |
| Ortak kaynakta yoğun yük | Birden çok iş aynı CPU ve bağlantı kapasitesini paylaşır | Hedef ile CPU miktarının birlikte seçimi | Aynı kapasite kısıtları, işlem seçenekleri ve gözlemler; geleceği bilen çözüm ayrı üst sınır |
| Görülmemiş bağlam ve ifade | Yeni cihaz/iş akışı grubu, doğal ifade, olumsuzluk, koşul sırası | Ezber yerine semantik/genelleme başarısı | Grup ayrımlı test; metinler A/B+hakemce doğrulanır, model hatasına bakıp seçilmez |

**Hangi yöntemler karşılaştırılacak?** Semantik ekseninde kural, TF-IDF, eğitilmiş E5, Qwen ve başka açık bir LLM ailesinin aynı görev için eğitilmiş sürümü; ayrıca erişilebilir en iyi gereksinim bilgisini gösteren insan referansı. Yeni şema seçilirse bütün çıkarıcıların aynı koşul/aşama çıktısına erişecek sürümleri gerekir; yalnız Qwen'e daha zengin şema verilmez. İnsan referansı üretimde kullanılabilir yöntem diye sıralanmaz.

Karar ekseninde aynı koşulları ve kaynak durumunu bilen güçlü Greedy; iş akışına uygun HEFT benzeri sezgiselin kısıtları içeren uyarlaması; uygun ölçeklerde MILP/CP-SAT veya sınırlı ufuklu optimizasyon; mevcut PPO temeli ve önerilen politika. Tam STEPS yeniden üretimi veya daha dar bir uyarlaması yapılırsa kapsam açıkça yazılır. Bir rakibin makaledeki sayısı, başka görevlerdeki kendi skorlarımızın yanına doğrudan üstünlük sıralaması olarak konmaz.

**Verinin kaynağı ne olacak?** Mevcut Türkçe metin/etiket katmanı ve doğrulanmış fiziksel kaynaklar başlangıçtır. İş akışı yapısını keyfî üretmemek için [WfCommons'un gerçek yürütme örnekleri ve bunlardan türettiği sentetik üreticiler](https://docs.wfcommons.org/en/stable/) değerlendirilebilir. Bu kaynaklar kendiliğinden doğal dil gizlilik/koşul etiketleri sağlamaz; bunlar bizim insan doğrulamalı kontrollü katmanımız olur. HPC çalışma süreleri MEC cihaz süresi diye doğrudan alınmaz; ölçekleme ve fiziksel eşleme açıkça doğrulanır. Tek nihai benchmark sürümü dondurulur, bütün yöntemler onun aynı train/geliştirme/test bölümlerini kullanır. Bağımsız cihaz/iş akışı grupları ayrılır; kesin örnek sayısı kalite ve grup bazlı güç/hassasiyet hesabıyla belirlenir.

**Hangi sonuç artıyı gösterecek?** Birincil ölçüt, sunulan bütün iş akışları içinde **bütün zorunlu koşulları sağlayarak süresinde tamamlanan akış oranı**dır. Başarısız, reddedilen veya çekimser kalınan işler paydadan atılmaz. Kritik izin/sıra ihlali, p95 uçtan uca gecikme, cihaz ve tanımlanmış sistem enerji kapsamı, kaynak kullanımı, karar/semantik çıkarım süresi ayrıca raporlanır. Alan F1'ine koşulların ve aşama ilişkilerinin doğruluğu eklenir. Canlı çıkarım ve önbellekli koşullar ayrı gösterilir; bütün süreler aynı zaman çizelgesinde sayılır.

Ana politika karşılaştırmasında aynı bilgi ve eylem seçenekleri korunur. Koşul durumu, güvenlik denetimi veya dinamik CPU seçimi çıkarılan sürümler **bileşen deneyleri** olarak ayrıca ölçülür. Pratik olarak önemli fark, kritik ihlal sınırı ve istatistiksel testler son testten önce sabitlenir; en az beş politika eğitim tekrarı ve semantik eğitim değişkenliğiyle eşleştirilmiş, grup bağımlılığını gözeten aralıklar verilir. Gelişme görülürse hangi bileşenden geldiği gösterilir; bu benchmark'ın henüz olumlu sonuç verdiği iddia edilmez.

Test bölümünde daha önce makine etiketlerine karşı geçici skorlar hesaplandı. Nihai değerlendirmeden önce bu sonuçların ayar seçiminde kullanılıp kullanılmadığı denetlenmeli; “hiç görülmemiş test” iddiası otomatik kurulamaz. Gerekirse **aynı nihai veri seti içinde** yeni bir kilitli test bölümü tanımlanır. Final test sonuçları yöntem seçmek için kullanılmaz.

**Son durum:** İşleyen bir gereksinim çıkarma ve görev hedefi seçme altyapısı var. Tamamlanması gerekenler, resmî başlığın kaynak tahsisi bileşeni, ana insan referansı ve güçlü rakiplere karşı nihai katkı kanıtıdır.

Teknik kanıtlar: `annotation/preflight/model_results/comparison.preflight.v1.json`, `annotation/preflight/offloading/comparison.paired_20261202.json` ve `annotation/preflight/offloading/advisor_diagnostic.20261204.json` (üçü de `data/semantic_benchmark/expanded_v2/` altındadır). Eski model/veri sürümü sonuçları bu güncel tablolara karıştırılmaz; tarihsel kayıtlar Git geçmişinde ve teknik faz raporlarında korunur.

---

## Teknik ekleri okuma rehberi

Ana anlatım Bölüm 1–8'dir. Aşağıdaki ekler, kullanılan veri ve yöntemlerin ayrıntısını kontrol etmek veya sonuçları yeniden üretmek içindir. **Sayısal tabloların tamamı ana rapordaki aynı Expanded-v2 eğitim verisine ve 59 insan referanslı geliştirme metnine aittir.** Başka veri sürümlerindeki skorlar bu tablolara eklenmemiştir.

| Aranan ayrıntı | Yeri |
|---|---|
| Metin/etiket üretimi ve insan etiketleme süreci | Ek A |
| Fiziksel kaynaklar, varsayımlar ve ödül | Ek B |
| Eğitim ayarları ve karşılaştırma kontrolleri | Ek C |
| Ayrıntılı metrikler, güven aralıkları ve kontrollü deneyler | Ek D |
| Dokuz yakın çalışmanın yöntem/veri farkları | Ek E |
| Kaynakça, kanıt dosyaları ve yeniden üretme | Ek F |
| Sınanacak katkı, alternatif katkı adayları, literatürdeki veri bölümleri ve önerilen nihai veri hedefi | Ek G |

## Ek A — Veri ve etiketler nasıl üretildi?

### A.1 Metinlerin üretim hattı

1. **Cihaz–işlem bağlamı:** Sekiz sektör için cihazlar ve bunlara uygun işlemler tanımlandı. Cihazın işlemleri birlikte aynı veri bölümüne atandı. Yeni bağlamlar ve yalnız eğitimde kullanılan temiz eski bağlamlar, `configs/semantic_expansion_contexts_v2.json` ve üretim kodunda kayıtlıdır.
2. **Gereksinim profili:** Her senaryo ailesi için dört farklı profil oluşturuldu. Gecikme, gizlilik, izin, güvenilirlik, doğruluk, enerji ve bölünebilirlik alanlarından bazıları metne açıkça yazıldı; söylenmeyen alanlar ayrıca işaretlendi. Kontrollü belirsizlik/çelişki örnekleri de üretildi.
3. **Kalıp metin ve yeniden ifade:** Aynı profil önce temel cümleyle, sonra ayrı cümle havuzundan kalıp paraphrase ile yazıldı. Aynı anlamın bu görünümleri bağımsız olaylar sayılmaz.
4. **LLM ile doğal ifade:** Eğitim ve geliştirme metinleri Qwen3-8B, test metinleri farklı model ailesinden Turkish-Llama-8B ile yeniden yazıldı. Sayıların, izin/yasakların ve gereksinim işaretlerinin korunması otomatik denetlendi. Farklı üretici kullanmak üslup etkisini azaltmayı amaçlar; tarafsızlığı tek başına garanti etmez.
5. **İnsan referansı:** Otomatik etiketler anlam korunmuş varsayımıyla aktarılır. İnsanlar ifadeyi yeniden okuyup etiketler; anlaşmazlığı ayrı hakem çözer. Dolayısıyla otomatik etiket, insan doğrulaması yapılmış etiketle aynı statüde değildir.

| Bölüm | Cihaz/konu grubu | Senaryo ailesi | Kalıp + paraphrase | Doğal ifade | Toplam metin |
|---|---|---|---|---|---|
| Eğitim | 186 | 378 | 3024 | 1287 | 4311 |
| Geliştirme | 32 | 96 | 768 | 320 | 1088 |
| Test | 32 | 96 | 768 | 372 | 1140 |

Veri manifestinde toplam **250 cihaz/konu grubu, 570 cihaz–işlem ailesi** vardır. 6.539 satır, bunların profil ve ifade türevlerini içerir. Eğitimde 186, geliştirmede 32 ve testte 32 cihaz/konu grubu vardır. Bunlar simülasyonda aynı anda çalışan fiziksel cihaz sayısı değildir.

### A.2 İnsanların yaptığı iş ve kalite kontrolü

| Aşama | Gerçekte tamamlanan iş | Doğru yorum |
|---|---|---|
| İlk pilot | İki kişi aynı 40 metni bağımsız etiketledi; ayrı hakem 17 alan farkını çözdü | Ham uyum 303/320 alan, 26/40 tam görev. Hakem kararı ham anlaşma ölçümünü geriye dönük değiştirmez |
| Küçük kontrol paketi | İki kişi aynı 96 görevi farklı sırada gördü: 64 geliştirme, 32 eğitim denetimi | 761/768 alan, 89/96 tam görev aynıydı. Bu %99,09 model başarısı değil, etiketleyici uyumudur |
| Hakem | Yedi görevde yedi fark: beş sektör, bir güvenilirlik, bir enerji önceliği | Bağımsız üçüncü kişi altı alanda A'yı, bir alanda B'yi seçti; yazılı gerekçe teslim edilmedi |
| Doğallık dışlaması | İki kişinin de doğal bulmadığı beş geliştirme metni dışlandı | Referans 59 metinde ölçüldü: 32 temel kalıp, 27 doğal ifade. Özgün kayıtlar silinmedi |
| Eğitim denetimi | Örneklenen 32 kaydın semantik hedefleri otomatik etiketlerle uyuştu | Eğitim hedefleri bu örneklerde değişmedi; 4.311 kaydın tamamı doğrulanmış sayılmaz |

A/B cevapları ve hakem teslimleri kaynak özetleriyle korunur. Etiketleyici model tahminini görmez; görev kimlikleri körlenir. Ana pakette gizli tekrarlarla kişinin kendi tutarlılığını ölçme tasarımı da vardır. Güncel iş yükü için esas dosya `annotation/annotation_plan.v2.json` içindeki 960 ana görevlik plandır; daha geniş aday havuzunun manifesti tamamlanmış etiketleme gibi okunmaz.

### A.3 Eğitim ve test arasında bilgi sızıntısı nasıl engellendi?

Manifestte aynı görünür metnin tekrarı, cihaz/işlem/grup/profilin bölümler arası taşması ve kilitli değerlendirme bağlamlarıyla çakışma için dokuz otomatik denetimin sonucu sıfırdır. İlişkili ifadeler grup olarak ayrılır. Metin özellikleri ve sınıflandırıcılar yalnız eğitim kayıtlarına uydurulur; değerlendirme kimliği veya yazım metadatası model girdisi değildir.

Bu kontroller veri bölümlerinin bağımsızlığına ilişkin belirli hataları yakalar; metinlerin gerçek kullanıcı dilini temsil ettiğini kanıtlamaz. Testte daha önce otomatik etiketlere karşı geçici skorların görüldüğü de unutulmaz. Nihai testin yöntem seçimini etkilemediği ayrıca denetlenmelidir.

## Ek B — Fiziksel kaynaklar, varsayımlar ve ödül

### B.1 Fiziksel kaynakların rolü

| Kaynak | Ölçülen içerik ve kullanılan bölüm | Bu çalışmaya sağladığı / sağlamadığı |
|---|---|---|
| [UCI MEC execution times](https://archive.ics.uci.edu/dataset/859/image+recognition+task+execution+times+in+mobile+edge+computing) | Dört farklı bilgisayarda toplam 4.000 görüntü tanıma turnaround ölçümü | İşlem hızı heterojenliği ve iş yükü ölçeği. Turnaround, saf CPU süresi değildir |
| [BUPT Edge Computing Dataset](https://github.com/BuptMecMigration/Edge-Computing-Dataset) | Yerel kabul kaydında 476.419 mobil oturum; geliş aralığı ve byte bilgisi. Havuz 6.179 eğitim, 1.219 değerlendirme penceresi | Trafik/görev boyutu değişkenliği; doğal dil gereksinimi içermez. Gün <24 eğitim, gün ≥24 değerlendirme |
| [EUA Dataset](https://github.com/PhuLai/eua-dataset) | Kullanıcı ve edge koordinatlarından seçilen 4.269 konum | Üç yakın edge'e uzaklık/topoloji girdisi. Tam görev yürütme kaydı veya doğal dil etiketi değildir |
| [NEP / EdgeWorkloadsTraces](https://github.com/xumengwei/EdgeWorkloadsTraces) | Doğrulanmış CPU yükü ve site RTT dağılımlarının yüzdelik özetleri | Edge arka plan yükü ve cloud RTT örnekleme. Ham olayların ortak zaman ilişkisi bu koşuda yeniden oynatılmaz |

**Ölçülen:** oturum, koordinat, çalışma süresi, yük/gecikme izleri. **Türetilen/eşlenen:** iş miktarı ölçeği, uzaklık ve metin–fizik eşlemesi. **Simüle edilen:** kuyruk gelişimi, batarya hesabı, arızalar ve hedefin doğruluk/güvenilirlik kapasitesi. Bunların tamamı aynı gerçek olayda birlikte gözlenmiş veri değildir. Kaynak sürümü, kullanım kapsamı ve dosya SHA-256'ları `configs/data_sources.v1.json` içinde kayıtlıdır; büyük ham dosyalar Git dışında tutulur.

### B.2 Fizik çekirdeği ne hesaplıyor?

Uzak yürütmede gecikme; kuyrukta bekleme, gönderim, işlem ve dönüş bileşenlerinden oluşur; cloud yolunda backhaul da hesaba girer. İşlem süresi hesap yükü ile hedefin işlem kapasitesine bağlıdır. Cihaz enerjisi gönderim/alım, yerel işlem ve ilgili bekleme tüketiminden hesaplanır. Bu metrik bütün veri merkezinin enerji tüketimi değildir.

Güvenilirlik ve doğruluk, simülasyondaki bağlantı/hedef kapasitesiyle gerçek gereksinim eşiklerine göre değerlendirilir. Her fiziksel görevde gerçek bir görüntü modeli yeniden çalıştırılarak doğruluk ölçülmüş değildir. Sürpriz arızalar önceden üretilen dış olaylardır; karar modeline doğru gelecek eylem bilgisi olarak verilmez.

Başarı için görevin tamamlanması **ve** gerçek son tarih, güvenilirlik, doğruluk, yürütme izni koşullarının birlikte sağlanması gerekir. Gözlem/maskede modelin tahmini, sonuç ölçümünde gerçek gereksinimler kullanılır. Yanlış tahminin ihlali böylece gizlenmez.

### B.3 PPO'nun ödülünün açık biçimi

PPO, aşağıdaki maliyetin negatifini ödül olarak kullanır:

```text
maliyet = gecikme / 0,2 saniye + cihaz enerjisi / 0,1 joule
        + 5 × son tarih ihlali
        + 5 × (güvenilirlik ihlali + doğruluk ihlali)
        + 10 × tamamlanamama
        + 20 × kesin yürütme izni ihlali
```

İhlal terimleri gerçekleştiğinde 1, aksi halde 0'dır. Bu ağırlıklar bütün görevlerde ortaktır; çıkarılan enerji önceliği ağırlığı değiştirmez. LLM'nin önerisine katılma bonusu yoktur. PPO'nun optimize ettiği maliyet ile yalnız başarı oranının aynı hedef olmadığı bu formülden görülebilir. Kaynak: `domain/models.py`, `sim/core.py`, `experiment_config.py`.

## Ek C — Eğitim ayarları ve adil karşılaştırma kontrolleri

### C.1 Göreve özel eğitim ayarları

| Yöntem | Kaydedilen uygulama |
|---|---|
| TF-IDF + lojistik regresyon | Sözcük içi karakter 3–5-gram; en çok 20.000 özellik; min_df=2; sınıf dengeli, C=1, en çok 2.000 iterasyon; alan başına sınıflandırıcı |
| Dondurulmuş E5 | `multilingual-e5-small`, 384 boyutlu normalize temsil, `query:` öneki; encoder sabit, alan başına aynı dengeli lojistik sınıflandırıcı |
| Eğitilmiş E5 | Encoder ve alan başlıkları güncellenir; 4 epoch, batch=16, standart AdamW lr=3e-5, weight decay=0,01; en çok 128 token |
| Qwen3-8B QLoRA | NF4 4-bit taban; LoRA rank=8, alpha=16, dropout=0,05; q/k/v/o projeksiyonları; 2 epoch, lr=2e-4, gradient accumulation=8, mikro batch=1, en çok 320 token |
| MaskablePPO | `MultiInputPolicy`; rollout=2.048, batch=256, lr=3e-4, gamma=0,95, entropi katsayısı=0,01; 400 eğitim bölümü; koşul başına 5 tohum |

Qwen eğitiminde 8.622 örnek geçişi, 1.078 optimizer güncellemesi tamamlandı. Yaklaşık süre 116 dakika, tepe ayrılmış GPU belleği 6,39 GiB; optimizer `paged_adamw_8bit`. Bu, 16 örneklik teknik denemenin sonucu değildir. Eğitim tohumları ve prompt/codec aynı ortak veri sözleşmesine bağlanır.

Eğitim metinlerinde Qwen'in tam prompt+cevabı en fazla **315/320 token**, E5 girişi **111/128 token** oldu; denetimde kesilmiş örnek sıfırdı. Bu çıkarım sözleşmesi, sekiz alanın durum/sınıf imzalarını öğrenir. Sayısal değerler bütün yöntemlerde görünür metinden **ortak deterministik ayrıştırıcıyla** alınır. Dolayısıyla deney, modellerin birbirinden bağımsız serbest sayısal çıkarım başarısını ölçmez. Şema geçerliliği de dönüştürülmüş çıktıya aittir; bütün anlam kararlarının doğru olduğunu göstermez.

Qwen'in eğitim kaydında taban model revizyonu boş döndüğü için sürüm, koşu sonrasında tek yerel snapshot üzerinden ayrıca kaydedildi. Kullanılan Qwen snapshot'ı `b968826d9c46dd6066d109eabc6255188de91218`, E5 sürümü `0e60b8d9d2166d80387f86e3b48ec9ced55f4d15` idi. Donanım/sürüm kayıtları `model_results/runtime_environment.v1.json` içindedir.

### C.2 Karşılaştırmayı eşit zeminde tutan kontroller

| Kontrol | Uygulama ve sınırı |
|---|---|
| Aynı eğitim ve ölçüm | Dört öğrenen çıkarıcı aynı 4.311 eğitim, aynı 59 insan referanslı geliştirme metni; sabit/kural ek kontroller |
| Bilgi izolasyonu | Çıkarıcı yalnız görev/politika metnini görür. Ağ, ödül, doğru eylem ve insan referansı çıkarıcıya verilmez |
| Aynı fizik | Her yöntem için görevlerin fiziksel büyüklükleri, gerçek gereksinimleri ve dış olay kimlikleri eşleştirilir |
| Ortak PPO | Her bilgi/maske koşulu ve tohum içinde bütün çıkarıcılar aynı politika ağırlıklarıyla denenir; aynı çıkarıcıya göre yeniden PPO ayarı yapılmaz |
| Eğitim etiketlerinin rolü | PPO eğitiminde eğitim havuzunun inşa referansları; 59 insan geliştirme etiketi öğrenmede kullanılmaz |
| Üç PPO koşulu | Gereksinimli maskeli, gereksinimli ceza tabanlı ve gereksinimsiz; iki önizleme düzeyiyle 30 politika eğitimi |
| Eşit bütçe ayrımı | Aynı eğitim verisi sağlanır; model parametre sayısı, epoch sayısı ve donanım bütçeleri eşit değildir |
| Donanım | Qwen: Quadro RTX 4000 8 GB; bu tabloda diğer çıkarıcılar CPU. PPO tohum başına bir CPU iş parçacığıyla çalıştırıldı |
| Sayısal/güven dönüşümü | Eşikler 12 ondalıkla normalleştirilir; ham etiketler değişmez. Ana koşulda confidence=1,0, fallback kapalı |
| Yorum sınırı | Önceden üretilmiş tahminlerle karar kalitesi ölçülür; canlı LLM süresi fiziksel gecikmenin içinde değildir |

Semantiksiz kontrolde gereksinim gözlemi ve semantik izin maskesi kapatılır. Referanslı kontrol açıkça adlandırılmış ayrı bilgi koşuludur. Bütün seçenekler yasak/kapalı olduğunda ortamın çalışmasını sürdürmesi için kullanılan koruma, başarı garantisi değildir; çekirdek başarısızlığı kaydeder.

Her PPO için 150.000 adım istendi; rollout sınırı nedeniyle 151.552 gerçek adım işlendi. Temiz önizleme arızasız gecikme/enerji hesabını, gürültülü önizleme bunlara uygulanan ortalaması 1 olan log-normal çarpanları kullanır (sigma=0,5). Gürültü aynı bölüm/adım/eylemde yöntemler arasında aynıdır; gerçek fizik bu önizleme gürültüsüyle değiştirilmez. Diğer PPO ayarları kayıtlı `stable-baselines3` / `sb3-contrib` 2.9.2 sürümünün varsayılanlarıyla birlikte yeniden üretilir. Kaydedilen temel ortam Python 3.12.0, torch 2.7.1+cu118, transformers 5.24.0, PEFT 0.22.0, bitsandbytes 0.50.2 ve scikit-learn 1.9.1'dir.

## Ek D — Ayrıntılı sonuçlar, belirsizlik ve bileşen deneyleri

### D.1 Gereksinim çıkarımında güven aralıkları

| Yöntem | Macro-F1 | %95 aralık | Tam doğru görev oranı | %95 aralık |
|---|---|---|---|---|
| Sabit profil | %20,13 | %19,38 – %23,68 | %0,00 | %0,00 – %0,00 |
| Kural | %84,52 | %80,05 – %89,64 | %57,63 | %50,00 – %65,52 |
| TF-IDF | %94,60 | %91,66 – %99,66 | %91,53 | %81,36 – %98,39 |
| Dondurulmuş E5 | %87,62 | %81,52 – %93,80 | %69,49 | %56,14 – %81,36 |
| Eğitilmiş E5 | %96,06 | %94,64 – %100,00 | %94,92 | %89,29 – %100,00 |
| Qwen3-8B QLoRA | %94,82 | %93,05 – %98,94 | %86,44 | %74,99 – %96,49 |

Bu aralıklar **32 cihaz/konu grubundan 1.000 bootstrap** ile üretildi. Aynı cihaz bağlamındaki ilişkili ifadeler birlikte örneklenir. Her çıkarıcı bir kez eğitildiği için eğitim başlangıcının değişkenliğini kapsamaz. Güven aralıkları sınırlı geliştirme kümesinde belirsizliği gösterir; yeni gerçek kullanıcı diline genellemenin kanıtı değildir.

**Kararda etkin alanların Macro-F1 değerleri:**

| Yöntem | İzin | Gecikme | Güvenilirlik | Doğruluk |
|---|---|---|---|---|
| TF-IDF | %100,00 | %84,84 | %100,00 | %100,00 |
| Dondurulmuş E5 | %97,59 | %80,59 | %71,34 | %92,86 |
| Eğitilmiş E5 | %100,00 | %96,51 | %100,00 | %100,00 |
| Qwen3-8B QLoRA | %100,00 | %96,51 | %100,00 | %100,00 |

**Diğer etiket alanlarının Macro-F1 değerleri:**

| Yöntem | Sektör | Gizlilik | Enerji önceliği | Bölünebilirlik |
|---|---|---|---|---|
| TF-IDF | %98,30 | %100,00 | %73,68 | %100,00 |
| Dondurulmuş E5 | %98,30 | %86,60 | %73,68 | %100,00 |
| Eğitilmiş E5 | %98,30 | %100,00 | %73,68 | %100,00 |
| Qwen3-8B QLoRA | %88,38 | %100,00 | %73,68 | %100,00 |

Bu ayrım, sektör hatasıyla yürütme izni hatasının aynı fiziksel etkiye sahip olmadığını görünür kılar. Model kalitesi ile karar etkisi birlikte değerlendirilmelidir.

### D.2 Çekimserlik, kritik gereksinimler ve güven puanı

| Yöntem | Çekimserlik F1 | Kritik gizlilik F1 | Brier | ECE (10 aralık) |
|---|---|---|---|---|
| TF-IDF | %99,65 | %100,00 | 0,0428 | 0,1393 |
| Dondurulmuş E5 | %98,26 | %94,12 | 0,1206 | 0,2700 |
| Eğitilmiş E5 | %99,65 | %100,00 | 0,1727 | 0,3711 |
| Qwen3-8B QLoRA | %99,65 | %100,00 | 0,0968 | 0,2831 |

Kritik gizlilik F1'i bu örneklemde yalnız **9 pozitif**, kritik gecikme ölçümü 7 pozitif metne dayanır; yüksek skor geniş kapsamlı güvenlik kanıtı değildir. Çekimserlik, söylenmeyen/belirsiz alanları uydurmama davranışını ölçer. ECE ve Brier düşük olduğunda güven puanı ile doğruluk daha uyumludur; bunlar **ham çıktı tanılarıdır**, bu turda ayrıca kalibre edilmiş model sonucu değildir. Buradaki Brier, 59 × 8 = 472 alan kararında güven puanıyla 0/1 alan doğruluğunun kare hatasıdır; bütün sınıfların olasılık vektörü üzerinden hesaplanan çok sınıflı Brier değildir.

Qwen'in kaydedilmiş alan güveni sabit 0,7 ve kalibre edilmemiştir. Offloading karşılaştırmasında bütün yöntemlerin güven özelliği ortak 1,0 yapılmıştır. Bu iki değer farklı aşamalara aittir. Yeni modellerde bağımsız kalibrasyon/fallback çalışması tamamlanmış sayılmaz.

### D.3 PPO'nun fiziksel ve kısıt sonuçları

Önce Greedy ve PPO, çıkarıcı farkı kaldırılıp **aynı doğru gereksinimler** verilerek karşılaştırılır. Böylece karar yönteminin gecikme, enerji ve ihlal davranışı ayrıca görülebilir:

| Metrik | Greedy temiz | PPO temiz | Greedy gürültülü | PPO gürültülü |
|---|---|---|---|---|
| Başarı (%) | 90,70 | 91,09 | 90,39 | 90,88 |
| Kesin ihlal (%) | 0,00 | 0,00 | 0,00 | 0,00 |
| Son tarih ihlali (%) | 5,08 | 4,76 | 5,23 | 4,99 |
| Güvenilirlik ihlali (%) | 3,88 | 3,92 | 4,17 | 3,90 |
| Doğruluk ihlali (%) | 0,03 | 0,01 | 0,05 | 0,01 |
| Kayıp/drop (%) | 0,31 | 0,24 | 0,29 | 0,25 |
| Ortalama gecikme (ms) | 74,79 | 92,01 | 83,21 | 94,56 |
| p95 gecikme (ms) | 133,30 | 186,09 | 169,18 | 188,76 |
| p99 gecikme (ms) | 168,63 | 235,60 | 244,23 | 239,33 |
| Kuyruk bekleme (ms) | 27,48 | 39,76 | 28,49 | 41,50 |
| Cihaz enerjisi (mJ/görev) | 6,68 | 7,59 | 8,05 | 7,80 |
| Enerji/başarı (mJ) | 7,68 | 8,96 | 9,22 | 9,32 |
| En yüksek eylem payı (%) | 60,76 | 64,69 | 54,14 | 66,80 |

Aşağıdaki kaynak bazlı tablolar **maskeli PPO ve gereksinimsiz kontrolü** içindir. Her PPO satırı beş politika eğitiminin aynı 60 fiziksel bölümdeki ortalamasıdır. Gecikme ve enerji rakamlarına canlı metin çıkarımı dahil değildir.

**Temiz önizleme — kısıt ve kayıp oranları (%)**

| Kaynak | Kesin ihlal | Son tarih | Güvenilirlik | Doğruluk | Kayıp/drop |
|---|---|---|---|---|---|
| Doğru gereksinimler | 0,00 | 4,76 | 3,92 | 0,01 | 0,24 |
| Sabit profil | 30,05 | 6,07 | 4,08 | 0,27 | 0,01 |
| Kural | 13,11 | 4,28 | 3,93 | 0,01 | 0,21 |
| TF-IDF | 0,00 | 4,75 | 3,92 | 0,01 | 0,24 |
| Dondurulmuş E5 | 0,00 | 4,75 | 3,92 | 0,01 | 0,24 |
| Eğitilmiş E5 | 0,00 | 4,75 | 3,92 | 0,01 | 0,24 |
| Qwen3-8B QLoRA | 0,00 | 4,75 | 3,92 | 0,01 | 0,24 |
| Gereksinimsiz | 0,06 | 10,02 | 10,16 | 2,09 | 0,46 |

**Temiz önizleme — gecikme (ms)**

| Kaynak | Ortalama | p95 | p99 | Kuyruk bekleme |
|---|---|---|---|---|
| Doğru gereksinimler | 92,01 | 186,09 | 235,60 | 39,76 |
| Sabit profil | 113,89 | 221,46 | 273,20 | 54,57 |
| Kural | 94,51 | 182,52 | 237,98 | 39,21 |
| TF-IDF | 91,85 | 184,65 | 233,96 | 39,60 |
| Dondurulmuş E5 | 91,49 | 183,24 | 232,75 | 39,20 |
| Eğitilmiş E5 | 91,85 | 184,65 | 233,96 | 39,60 |
| Qwen3-8B QLoRA | 91,85 | 184,65 | 233,96 | 39,60 |
| Gereksinimsiz | 279,52 | 564,57 | 627,08 | 239,15 |

**Temiz önizleme — cihaz enerjisi ve eylem dağılımı**

| Kaynak | mJ/görev | mJ/başarılı görev | En yüksek eylem payı |
|---|---|---|---|
| Doğru gereksinimler | 7,59 | 8,96 | %64,69 |
| Sabit profil | 8,57 | 13,44 | %96,52 |
| Kural | 7,77 | 10,19 | %77,47 |
| TF-IDF | 7,59 | 8,93 | %64,69 |
| Dondurulmuş E5 | 7,58 | 8,92 | %64,73 |
| Eğitilmiş E5 | 7,59 | 8,93 | %64,69 |
| Qwen3-8B QLoRA | 7,59 | 8,93 | %64,69 |
| Gereksinimsiz | 18,01 | 23,33 | %99,75 |

**Gürültülü önizleme — kısıt ve kayıp oranları (%)**

| Kaynak | Kesin ihlal | Son tarih | Güvenilirlik | Doğruluk | Kayıp/drop |
|---|---|---|---|---|---|
| Doğru gereksinimler | 0,00 | 4,99 | 3,90 | 0,01 | 0,25 |
| Sabit profil | 30,56 | 6,08 | 4,02 | 0,19 | 0,02 |
| Kural | 14,09 | 4,85 | 3,90 | 0,01 | 0,22 |
| TF-IDF | 0,00 | 4,99 | 3,90 | 0,01 | 0,25 |
| Dondurulmuş E5 | 0,00 | 4,99 | 3,90 | 0,01 | 0,25 |
| Eğitilmiş E5 | 0,00 | 4,99 | 3,90 | 0,01 | 0,25 |
| Qwen3-8B QLoRA | 0,00 | 4,99 | 3,90 | 0,01 | 0,25 |
| Gereksinimsiz | 0,11 | 9,99 | 10,13 | 2,09 | 0,46 |

**Gürültülü önizleme — gecikme (ms)**

| Kaynak | Ortalama | p95 | p99 | Kuyruk bekleme |
|---|---|---|---|---|
| Doğru gereksinimler | 94,56 | 188,76 | 239,33 | 41,50 |
| Sabit profil | 113,95 | 219,62 | 266,48 | 54,36 |
| Kural | 99,00 | 189,91 | 245,06 | 42,72 |
| TF-IDF | 94,38 | 187,87 | 238,45 | 41,32 |
| Dondurulmuş E5 | 93,95 | 185,59 | 236,28 | 40,85 |
| Eğitilmiş E5 | 94,38 | 187,87 | 238,45 | 41,32 |
| Qwen3-8B QLoRA | 94,38 | 187,87 | 238,45 | 41,32 |
| Gereksinimsiz | 274,45 | 559,18 | 623,24 | 233,99 |

**Gürültülü önizleme — cihaz enerjisi ve eylem dağılımı**

| Kaynak | mJ/görev | mJ/başarılı görev | En yüksek eylem payı |
|---|---|---|---|
| Doğru gereksinimler | 7,80 | 9,32 | %66,80 |
| Sabit profil | 8,53 | 13,73 | %98,01 |
| Kural | 8,06 | 10,95 | %80,62 |
| TF-IDF | 7,79 | 9,31 | %66,80 |
| Dondurulmuş E5 | 7,79 | 9,31 | %66,82 |
| Eğitilmiş E5 | 7,79 | 9,31 | %66,80 |
| Qwen3-8B QLoRA | 7,79 | 9,31 | %66,80 |
| Gereksinimsiz | 17,75 | 23,05 | %99,52 |

p95/p99, bölüm içindeki gecikme yüzdeliklerinin bölüm/tohum ortalamasıdır; bütün olaylar birleştirilerek hesaplanmış tek yüzdelik değildir. Enerji/başarı metriği başarısız görevlerin maliyetini de görünür kılar. En yüksek eylem payı, politikanın bir hedefe yığılmasını izlemek içindir; tek başına yüksek olması hatalı politika olduğunu kanıtlamaz.

Karar hesaplama süresi sonuç JSON'unda ayrıca vardır; makinenin iş yüküne duyarlı bir tanıdır. Eski çekirdekteki throughput, eylem entropisi ve kaynak/kullanıcı adaleti ölçümlerinin eski değerleri bu güncel tabloya taşınmadı. Özellikle bölüm başına tek kaynak cihaz varken kullanıcılar arası adalet iddiası kurulmaz.

### D.4 Aynı veri üzerinde kontrollü karşılaştırmalar

| Önizleme | Karşılaştırma | Fark (puan) | %95 aralık (puan) | Holm p |
|---|---|---|---|---|
| Temiz | Referanslı − gereksinimsiz PPO | 9,79 | [+8,9271 ; +10,6720] | 0 (bootstrap) |
| Temiz | PPO − Greedy, doğru gereksinimler | 0,39 | [-0,0001 ; +0,7760] | 0,748 |
| Temiz | Qwen − TF-IDF, ortak PPO | 0,00 | [+0,0000 ; +0,0000] | 1,000 |
| Temiz | Maskeli − ceza tabanlı PPO | -0,09 | [-0,1927 ; -0,0051] | 0,702 |
| Gürültülü | Referanslı − gereksinimsiz PPO | 9,59 | [+8,7500 ; +10,4688] | 0 (bootstrap) |
| Gürültülü | PPO − Greedy, doğru gereksinimler | 0,48 | [+0,0260 ; +0,9323] | 0,738 |
| Gürültülü | Qwen − TF-IDF, ortak PPO | 0,00 | [+0,0000 ; +0,0000] | 1,000 |
| Gürültülü | Maskeli − ceza tabanlı PPO | 0,07 | [-0,1354 ; +0,2553] | 1,000 |

Farklar yüzde puandır. Pozitif değer soldaki koşulun başarı oranının yüksek olduğunu gösterir. Sistem güven aralıkları, sabit 59 metin üzerinde **60 fiziksel bölümden 2.000 eşleştirilmiş bootstrap** ile hesaplandı; beş PPO tohumunun ortalaması bölüm içinde alınır, tohumlar arası standart sapma sonuç JSON'unda ayrıca verilir. Bu aralıklar yeni metin örnekleminin belirsizliğini veya beş ayrı LLM eğitimini kapsamaz.

Holm düzeltmesi her bilgi koşulu/metrik ailesindeki tanımlı karşılaştırmalar üzerinde uygulanır. Aralıklar tek karşılaştırmaya ait %95 aralıklardır; Holm ile eşzamanlı düzeltilmiş aralık değildir. Bu nedenle bir aralık sıfırı dışlarken düzeltilmiş p değeri üstünlüğü desteklemeyebilir. Kayıtta p=0 olması gerçek olasılığın sıfır olduğunu değil, sonlu bootstrap örnekleminin çözünürlük sınırını anlatır.

### D.5 Önceki kontrol deneylerinden korunan yöntem bilgisi

| Kontrol | Yanıtladığı soru | Güncel sonuç için sınır |
|---|---|---|
| Kaynak katmanı çıkarma | İşlem, trafik, topoloji veya arka plan yükünün sonucu ne kadar etkilediği | Önceki fazda sabit politika altında karşı olgusal dağılım değişimleri yapıldı; bunlar güncel Qwen'le her kaynak için yeniden eğitim değildir |
| Cihaz/konum veya sektör tutma | Görülmeyen gruplarda politika genelliyor mu? | Önceki ayrı koşullardaki referanslı politika deneyleri korunur; güncel çıkarıcının sektör dışı başarısını kanıtlamaz |
| Ödül bileşeni/duyarlılık | Bir ceza veya enerji ağırlığı sonucu baskılıyor mu? | Önceki sabit-politika çözümlemeleri, yeni ödülle PPO eğitiminin yerine geçmez |
| Güven/fallback | Düşük güvende geri dönüş faydalı mı? | Yeni çıkarıcılar için ortak kalibrasyon gerekir; önceki eşiklerin aynen taşınması doğrulanmadı |
| Görev miktarı veya ifade türü | Eğitim miktarı ve dil çeşitliliğinin etkisi | Ana tabloda veri sabit tutuldu. Eğitimli/eğitimsiz Qwen etkisi için aynı metinlerde ayrıca kontrol gerekir |

Bu deneylerin teknik raporlarına Ek F'den erişilebilir. Başka veri sürümlerinin yüzdeleri güncel model ilerlemesi olarak yeniden sunulmaz. Hedeflerden gereksinim bilgisinin geliştirme faydası desteklenirken, LLM'ye özgü üstünlük, nihai genelleme ve dinamik kaynak tahsisi katkısı açık kalır.

## Ek E — Genişletilmiş literatür karşılaştırması

Ana raporda dört yakın çalışma özetlendi. Burada önceki incelemedeki dokuz çalışmanın yöntem ve veri farkları birlikte korunur. **Bu, doğrudan aynı benchmark'ta çalıştırılmış dokuz rakip tablosu değildir.** Problem, bilgi erişimi, eylem alanı ve başarı tanımı farklı olduğu için makale yüzdeleri bizim yüzdelerimizle sıralanmaz.

| Çalışma | Yöntem ve veri | Bizimle ilişkisi ve açık kalan fark |
|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537) | Dört boyutlu semantik sözleşme, belirsizlik ve oyun tabanlı hedef/CPU/bant genişliği tahsisi; 120 kalibrasyon, 180 açık test ve ek belirsizlik/OOD grupları | Bizde Türkçe insan A/B+hakem ve ortak eğitimli çıkarıcılar var. Sözleşme ve kaynak tahsisi birleşimi tek başına özgünlük sağlamıyor; yöntem farkı ve karar faydası gösterilmeli |
| [AgentVNE](https://arxiv.org/html/2601.02021) | Qwen3-30B, graf temsili/PPO ve affinity kısıtlı ajan yerleştirme; 10–600 düğümlü Waxman topolojileri, 5–7 ajanlı dört sentetik iş akışı | Biz tek parçalı görevin hedefini seçiyoruz. Graf yerleştirme, değişken topoloji ve çok kaynaklı kapasite eşlemesi aynı ölçekte uygulanmadı |
| [LeDRL](https://arxiv.org/html/2605.05727v2) | Durum gören LLM ve attention destekli DRL; 10–20 düğümlü simülasyon, COCO ile 10 Jetson üzerinde doğrulama | Bizim çıkarıcımız ağdan izole. Doğrudan rakip uyarlaması, çoklu DRL rakipleri ve fiziksel sistem doğrulaması eksik |
| [COMLLM](https://arxiv.org/html/2604.07148v2) | LLM doğrudan eylem üretir; 1.000 oracle durum–eylem SFT, 2.000 GRPO etkileşim örneği, 1.000 sentetik test durumu; altı edge | Bizim 4.311 örneğimiz metin–gereksinim çiftidir. İki örnek sayısı aynı veri türünü temsil etmez; LLM'nin karardaki rolü de farklıdır |
| [Jev / EdgeIntent](https://arxiv.org/html/2609.22753v2) | 23 üretilmiş koşulda 8.280 dev/test isteği, ek türetilmiş koşullar; etiket-önce üretim ve kör LLM doğrulaması; üç düğümlü OCR | Bizde insan referansı var fakat mevcut küçük deneme 59 metin. Canlı çıkarım maliyeti ve gerçek sistem tamamlanma başarısının birlikte ölçülmesi bizde eksik |
| [IoT-Brain](https://arxiv.org/html/2604.08033) | Semantik–mekânsal sensör planlama; 5.250 sorgu ve 2.510 kamera içeren TopoSense-Bench, ayrıca 587 gerçek rota | Bizim problemimiz sensör yolu değil hesaplama boşaltma. İnsan onaylı büyük metin/gerçek fiziksel topoloji kapsamı aynı değil |
| [MAS-DecStream](https://arxiv.org/html/2608.12371) | LLM destekli çok turlu Contract Net; Alibaba ASI Trace 2026'dan 1.000 işin MEC/stream nitelikleriyle zenginleştirilmesi, beş küme ile 5.000 çift | Biz de izleri ek varsayımlarla birleştiriyoruz. Nitel bağlam erişimi farklı olan tam sistem kıyaslaması, çıkarıcının tek başına etkisi gibi yorumlanamaz |
| [Privacy-aware MARL](https://arxiv.org/html/2611.25800) | AWAC/PPO, kişiselleştirilmiş sayısal gizlilik ve parçalı offloading; 10–45 kullanıcı, random-walk, 0,8–1,2 MB sentetik işler | Bizde açık izinler ve atomik hedef seçimi var. Öğrenilen kısmi oran, kişisel gizlilik tercihi ve dinamik kaynak kontrolü uygulanmış gibi sunulamaz |
| [When Do LLM Agents Help?](https://arxiv.org/html/2608.19557) | Kritik görev önceliği, pencereleme, güçlü sezgisel yöntem ve LLM kontrol düzlemi; 200 görevli 60 örnek | Biz metin çıkarım hatasını ayrıca ölçüyoruz. Her iki problemde de güçlü rakibe karşı kalan gerçek iyileştirme payı belirlenmeli |

Yayın iddiasını güçlendirecek şey yalnız daha büyük model veya daha fazla alan sayısı değil; insan referansının kapsamı, karara giren anlam farkları, gerçek kaynak tahsisi ve güçlü rakibe karşı ölçülen faydadır. 2026 çalışmalarının sürüm/yayın durumu tez teslimi öncesinde yeniden kontrol edilmelidir.

## Ek F — Kaynakça, kanıtlar ve yeniden üretilebilirlik

### F.1 Yöntem kaynakları

- Schulman ve arkadaşları, 2017, [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347): kullanılan PPO ailesinin temel kaynağı.
- Huang ve Ontañón, 2022, [A Closer Look at Invalid Action Masking in Policy Gradient Algorithms](https://arxiv.org/abs/2006.14171): geçersiz eylemleri maskeleme yaklaşımı.
- Wang ve arkadaşları, 2024, [Multilingual E5 Text Embeddings](https://arxiv.org/abs/2402.05672): kullanılan çok dilli encoder ailesi.
- Qwen ekibi, 2025, [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388): güncel dil modeli ailesi.
- Hu ve arkadaşları, 2021, [LoRA](https://arxiv.org/abs/2106.09685) ve Dettmers ve arkadaşları, 2023, [QLoRA](https://arxiv.org/abs/2305.14314): düşük-rank adaptasyon ve kuantize taban üzerinde eğitim.
- Guo ve arkadaşları, 2017, [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html): güven puanının doğruluk olasılığıyla uyumu.
- Holm, 1979, [A Simple Sequentially Rejective Multiple Test Procedure](https://www.jstor.org/stable/4615733): çoklu karşılaştırma düzeltmesi.

Problem odaklı dokuz yayının birincil kaynak bağlantıları Ek E'de, fiziksel veri kaynakları Ek B'dedir. TF-IDF/lojistik regresyon ve diğer yazılım sürümleri koşu ortamı kaydında saklanır; güncel yöntem ayarları Ek C'de kodla eşleştirilmiştir.

### F.2 Hangi kanıt hangi dosyada?

Aşağıdaki göreli yollar depo kökünden okunur. Bir dosyanın varlığı, bütün deneysel hedeflerin tamamlandığı anlamına gelmez.

| Kanıt | Dosya / dizin |
|---|---|
| Okul başlığı ve eksik kaynak tahsisi kapsamı | `configs/registered_thesis_scope.v1.json` |
| Ortak veri sözleşmesi ve kaynak özetleri | `data/semantic_benchmark/expanded_v2/annotation/preflight/model_input_manifest.v1.json` |
| Veri üretimi, grup ayrımı ve sızıntı denetimleri | `data/semantic_benchmark/expanded_v2/split_manifest.candidate.json`; `scripts/build_semantic_expansion_v2.py` |
| İnsan teslimleri ve hakem referansı | `data/semantic_benchmark/expanded_v2/annotation/preflight/submissions/`; `adjudication/preflight_reference.v1.jsonl` aynı preflight kökünde |
| Çıkarıcı skorları, aralıkları, tahminleri ve eğitim kayıtları | `data/semantic_benchmark/expanded_v2/annotation/preflight/model_results/` |
| Offloading tablosu, eşleştirilmiş farklar ve koşu sözleşmesi | `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/comparison.paired_20261202.json` |
| Alan hatası → etkin karar girdisi denetimi | Aynı offloading kökünde `projection_audit.paired_20261202.json`; `advisor_diagnostic.20261204.json` |
| Bu raporun dosya özetleri | Aynı offloading kökünde `advisor_evidence.v1.json` |
| Fizik, ödül, gözlem ve deney ayarları | `src/task_offloading/sim/core.py`; `domain/models.py`; `env/__init__.py`; `experiment_config.py` aynı paket kökünde |
| Önceki kaynak/genelleme/ödül denetimlerinin tarihsel kanıtı | `phase_reports/PHASE_7_GENERALIZATION_RESULTS.md`; `OFFLOADING_RESULTS_V2_NEP_ENTITY_HOLDOUT.md`; `OFFLOADING_RESULTS_V2_NEP_DOMAIN_HOLDOUT.md` aynı phase_reports kökünde |

Model ağırlıkları, ham fiziksel arşivler, PPO checkpoint'leri ve tam bölüm çıktıları Git dışında tutulur. Kayıtlı küçük sonuçlar raporu okumaya yeterlidir. Model revizyonu, veri/tahmin SHA-256'ları ve koşul başına politika özetleri karşılaştırma JSON'unda bulunur. Aynı kaynak sürümü ve yazılım ortamı tekrar üretimde korunur.

### F.3 Raporu ve metin eşliğini yeniden üretme

Aşağıdaki komutlar model eğitmez. Mevcut tahminler ve küçük karşılaştırma dosyalarından rapor üretilir:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts\build_current_architecture.py
.\.venv\Scripts\python.exe scripts\build_advisor_preflight_update.py
.\.venv\Scripts\python.exe scripts\build_advisor_report.py
.\.venv\Scripts\python.exe scripts\build_advisor_report.py --verify-only
```

Word üretimi için `pandoc` PATH üzerinde olmalıdır. Bu makinede paketle gelen `.venv/Lib/site-packages/pypandoc/files/pandoc.exe` kullanıldı. Build, bütün görünür metinlerin eşliğini ve şeklin gömüldüğünü denetler; `--verify-only` metin eşliğini yeniden kontrol eder. Kaynak dosya bu Markdown'dır; Word aynı kaynaktan üretilir.

Tam offloading deneyi yeniden koşulacaksa ayrı çalışma kopyasında, önce koordinatör anahtarı ve SHA doğrulamalı fiziksel havuz hazırlanır; sonra `run_preflight_offloading_parallel.py --tag paired_20261202` ve `summarize_preflight_offloading.py` kullanılır. Bu adım 30 politika eğitimi içerir ve rapor üretmek için gerekli değildir. Ayrıntılı komutlar `docs/HOME_PC_RESUME.md` içindedir. TF-IDF/E5 yeniden eğitimi `run_preflight_baselines.py`, Qwen eğitimi `train_qwen_lora.py`, tam adaptörün insan referanslı ölçümü `evaluate_qwen_preflight.py` ile yapılır. Bu betikler mevcut tahmin dosyalarına yazabildiği için tekrar eğitim ayrı çalışma kopyasında yürütülür. Yeni Qwen çıkarımı için tam adaptör ve aynı taban model ayrıca gerekir; bunlar Git'ten otomatik gelmez.

### F.4 Bu sürümde korunan sınırlar

Ana insan etiketlemesi, dinamik kaynak tahsisi, yeni çıkarıcıların çoklu eğitim tekrarı, bağımsız son test ve canlı sistem doğrulaması açık kalır. Teknik eklerin geri eklenmesi bu eksikleri tamamlanmış yapmaz. Mevcut sayısal sonuçlar değişmedi; ekler aynı kayıtların daha ayrıntılı açıklamasıdır.

## Ek G — Sınanacak katkı ve nihai veri protokolü önerisi

**Durum: 04.12.2026 tarihli çalışma taslağı.** Aşağıdaki yöntem uygulanmadı, yeni etiketleme paketi başlatılmadı ve katkı kanıtlanmış değildir. Amaç, çalışmanın hangi tek iddiayı sınayacağını ve bunun için gereken veri kanıtını belirlemektir.

### G.1 Literatürde hangi train/geliştirme/test ayrımı gerçekten var?

| Çalışma / örnek birimi | Eğitim | Geliştirme / kalibrasyon | Test | Etiket türü ve karşılaştırma sınırı |
|---|---|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537), Ek A / doğal dil isteği | Ayrı SFT kümesi tanımlanmıyor | 120 | 180 açık; ayrıca 60'ar belirsiz, çelişkili ve OOD örneği | LLM üretimi + inceleme; kategori etiketleri ile tam gereksinim referansı farklı |
| [Jev / EdgeIntent](https://arxiv.org/html/2609.22753v2), Bölüm IV-B / doğal dil isteği | Ayrı train yok; dev eğitimde de kullanılıyor | 23 × 60 = 1.380 | 23 × 300 = 6.900 | Toplam 8.280 LLM üretimi/kör doğrulama; ek 10 türetilmiş koşul bağımsız metin değil |
| [COMLLM](https://arxiv.org/html/2604.07148v2), Bölüm V-A / MEC durum–eylem örneği | 1.000 oracle etiketli SFT + 2.000 GRPO etkileşim örneği | Bu veri dökümünde ayrı sayı belirtilmiyor | 1.000 bağımsız üretilmiş durum | Sayısal MEC durumları ve eylemler; bizim metin–gereksinim çiftleriyle aynı örnek türü değil |
| [LeDRL](https://arxiv.org/html/2605.05727v2), Bölüm V–VI / RL deneyimi ve görüntü işi | Üretilmiş MEC ortamında politika eğitimi | Ayrı doğal dil etiketli bölüm sayısı verilmiyor | Simülasyon ve COCO/Jetson deneyi; bu bölümde ayrı doğal dil test sayısı yok | Görev boyutu/ağ rastgele üretiliyor; gerçek donanımda görüntü işi çalıştırılıyor. COCO'nun bütün veri sayısı bu çalışmanın semantik train sayısı olarak yazılamaz |
| Bizim mevcut koşumuz / metin–gereksinim çifti | 4.311 otomatik etiketli metin; 32'si insan denetimli | 59 uygun insan referansı; 1.088'lik geliştirme havuzunun alt kümesi | Yeni insan referanslı final test tamamlanmadı | Güncel kanıt küçük deneme. 59'u 1.088 veya 1.140 insan etiketi gibi gösteremeyiz |

Bu tablo iki nedenle tek bir sayı sıralaması değildir: örnek türleri farklıdır; etiket doğrulama yöntemleri de farklıdır. Özellikle **mevcut 6.539 toplamımız, EdgeIntent'in 8.280 toplamından küçüktür**. “Bütün yayınlardan daha büyük veri” iddiası kuramayız. Aynı şekilde makine etiketi, tek insan kontrolü, çift insan/hakem referansı ve RL etkileşim adımı aynı kalite/birim sayılmaz.

### G.2 Daha güçlü nihai veri hedefi

Yeni bir veri seti adı açmadan mevcut tek havuz için önerilen hedef:

| Bölüm | Mevcut havuz | Önerilen insan doğrulaması | Bugün tamamlanmış mı? |
|---|---:|---|---|
| Train | 4.311 metin | Her metnin gereksinim/etiket eşleşmesini birincil insan kontrolü; ayrıca en az mevcut plandaki 192 kayıtta bağımsız ikinci kontrol, hata görülürse kapsam genişletme | Hayır; güncel ortak koşuda yalnız 32 eğitim örneği denetlendi |
| Validation | 1.088 metin | Uygun metinlerin tamamında iki bağımsız insan, farklarda üçüncü hakem; yalnız model seçimi/kalibrasyon için | Hayır; küçük pakette 64 incelendi, 59'u uygun bulundu |
| Test | 1.140 metin | Uygun metinlerin tamamında iki bağımsız insan ve hakem; eğitim/ayar seçiminden kilitli son ölçüm | Hayır |

Bu yaklaşımda train'in tamamı çift etiketli gold diye adlandırılmaz; tek insan kontrollü eğitim ve örneklemde ikinci denetim ayrı raporlanır. Tam çift insan hedeflenirse 6.539 × 2 = **13.078 brüt metin incelemesi** gerekir. Önerilen kademeli doğrulama ise 4.311 + 2 × (1.088 + 1.140) + 192 = **8.959 brüt inceleme** eder. Pilotlar, gizli tekrarlar ve hakem işleri bu hesaba dahil değildir; uygun tamamlanmış teslimler eşleştirilerek yeniden kullanılır, net ek iş buna göre hesaplanır.

Kullanıcı planlama kapasitesini **mevcut iki nitelikli etiketleyici ve ayrı hakem** olarak doğruladı. Train'in birincil kontrolü iki kişi arasında dengeli paylaşılır; 192 kaydın ikinci denetimini diğer kişi kör biçimde yapar. Validation/testi iki kişi de bağımsız inceler. Brüt yük böylece kişi başı yaklaşık **4.480 metin incelemesi** olur; hakem yalnız anlaşmazlıklara bakar. Bu kapasite bilgisi, önerilen bütün satırların etiketlenmesinin tamamlandığı veya yeni formların dağıtıldığı anlamına gelmez.

Mevcut 960 görevlik plan seçilmiş 384 geliştirme/384 test/192 eğitim denetimi içeriyordu. Buradaki öneri kapsamı artırır; eski formlar veya kaynak dosyalar sessizce değiştirilmez. Beş dışlama ve olası yeni kalite dışlamaları nedeniyle son metin sayıları temizleme sonrası kesinleşir. Ana iddia için bütün bölümlerde hangi tür etiket bulunduğu yazılır.

**Sayı kadar gerekli kabul ölçütleri:** sekiz sektörün ve kritik izin/gecikme/güvenilirlik/doğruluk sınıflarının yeterli temsili; gerçekçi kullanıcı dili; belirsizlik/çelişki ve çekimserlik yönergelerinin tutarlılığı; cihaz/konu gruplarının ayrılması; grup bazında güven aralıkları. Mevcut test yalnız 32 cihaz/konu grubundan türevler içeriyor. Bağımsız örnek desteği veya hedeflenen fark için güç yetersizse aynı grubun paraphrase sayısını artırmak yerine yeni bağımsız senaryo grupları eklenmelidir. Gereken ek büyüklük grup bağımlılığını gözeten güç/hassasiyet hesabıyla belirlenir.

Testin önceki geçici sonuçlarının yöntem seçimine taşındığı görülürse final test aynı veri seti içinde yeni kilitli gruplarla kurulmalıdır. Son test etiketleri, örnek sayısını veya modeli sonradan en iyi gösterecek şekilde seçmek için kullanılmaz.

### G.3 İlk katkı adayı: karar maliyetine duyarlı semantik öğrenme

Kaynak tahsisi eklemek resmî başlığın eksiğini kapatır; [STEPS](https://arxiv.org/html/2606.09537) bunu zaten yapmaktadır. LLM+DRL birleşimi de tek başına yöntem yeniliği değildir. Ayrıca tahmin doğruluğu yerine son kararın kalitesini gözeten öğrenme genel fikri, [Wilder, Dilkina ve Tambe'nin decision-focused learning çalışmasında](https://www.cais.usc.edu/wp-content/uploads/2018/11/aaai_diff_opt_final.pdf) zaten vardır.

**Önerilen somut araştırma sorusu:** “Semantik alan hatalarını MEC'te oluşturdukları kısıt ihlali ve kaynak maliyetine göre ağırlıklandırarak eğitmek, aynı etiket verisiyle standart semantik eğitime göre ortak görev boşaltma–kaynak tahsisini iyileştiriyor mu?”

Örneğin sektör etiketindeki bir hata kararı değiştirmiyorsa etkisi düşük; bulut yasağını kaçırmak veya son tarihi yanlış anlamak önemli bir karar maliyeti oluşturabilir. Öneri, sınıf dengesini ve makro-F1'i ölçmeye devam ederken bu maliyet farkını öğrenme hedefinde açıkça sınamaktır.

Bu adayın sınırları ve gereken tasarım:

1. **Kaynak kararı:** Önce hedef + CPU tahsisi gibi en az bir gerçek kaynak değişkeni, toplam kapasite/paylaşım kısıtlarıyla uygulanır. Yalnız değişken adı eklenmiş veya süreyi keyfî azaltan bir eylem yeterli değildir. Bant genişliği birlikte ele alınacaksa ayrı kapasite kısıtı bulunur.
2. **Eğitim maliyeti:** Alan/hata maliyetleri yalnız eğitim etiketleri ve eğitim fiziksel senaryolarında, sabit referans karar vericiyle hesaplanır. Test doğrusu, gelecekteki arıza veya doğru eylem LLM girdisine verilmez. LLM çalışma anında yalnız metni görmeye devam eder.
3. **Adil öğrenme:** Ek maliyet bilgisi yalnız Qwen'e verilmez. TF-IDF/E5/Qwen'in standart ve maliyet duyarlı sürümleri aynı kayıtlar ve aynı erişilebilir eğitim bilgisiyle karşılaştırılır. Ortak deterministik sayı ayrıştırıcısının yaptığı işi LLM'nin öğrendiği iddia edilmez; o bileşen ayrı denetlenir.
4. **Yöntem farkının sınırı:** Yakın çalışmalarla karşılaştırılacak aday, doğal dilden gereksinim çıkarıcının görev boşaltma/kaynak bedeliyle eğitilmesi ve bunun izole hata etkisidir. Bunun dünyada ilk olduğu veya yayın için yeterli olduğu henüz kanıtlanmadı. Daha kapsamlı öncül çalışma incelemesi ve danışman değerlendirmesi gerekir; erişilemeyen tam metinlerde özelliğin olmadığı varsayılmaz.

Bu yöntem uygulanmış değildir. Mevcut 59 metinde üç modelin etkin girdisi zaten aynı olduğundan, aynı metinlerde bu adayın kazanç sağlayacağını peşinen söyleyemeyiz. Önce kararı gerçekten etkileyen hata ve iyileştirme payı görülmelidir.

### G.4 Katkıyı kanıtlamak için asgari deneyler

| Ayrıştırılacak etki | Ortak koşul ve karşılaştırma | Kabul edilebilir kanıt |
|---|---|---|
| Semantik öğrenme hedefi | Aynı model/veri; standart eğitim ve karar maliyetine duyarlı eğitim; aynı dondurulmuş karar politikası | Önceden seçilen metriklerde daha düşük kısıt/karar maliyeti veya daha yüksek başarı; F1 ve canlı çıkarım bedeli birlikte raporlanır |
| LLM'ye özgü katkı | Qwen ile TF-IDF/E5; hepsinde eşit veri ve maliyet bilgisi | Küçük modellerin zaten sağladığı fayda Qwen'e yazılmaz; fark çıkmazsa LLM üstünlüğü ilan edilmez |
| PPO'nun katkısı | Aynı hedef/tahsis seçenekleri, fizik ve amaçla ortak maliyeti en aza indiren güçlü Greedy; en az bir yakın optimizasyon/DRL rakibi | Grup/episode bağımlılığını gözeten çoklu eğitim tekrarı, eşleştirilmiş fark ve pratik etki büyüklüğü |
| Kaynak tahsisinin katkısı | Aynı altyapıda sabit kaynak payı ve dinamik tahsis | Kapasite korunurken başarı/gecikme/enerji takasının ölçülmesi; mevcut başlığın eksik kısmının gerçekten uygulanması |
| Kazanç için kalan pay | Küçük örneklerde optimum/üst sınır; değişken yük ve kuyruk koşulları | Güçlü Greedy'ye göre ne kadar düzeltilebilir kayıp bulunduğunun gösterilmesi; imkânsız görevlerin politikadan kaynaklanan kayıptan ayrılması |

Birincil başarı ve kritik ihlal ölçütü, amaç ağırlıkları, pratik olarak önemli fark ve çoklu test ailesi final sonuçlar görülmeden belirlenir. Greedy ve diğer rakipler aynı bilgiye erişir; yöntem farkı bilgi eksikliğiyle oluşturulmaz. “Daha çok veri” ya da “daha uzun PPO eğitimi” tek başına katkı kanıtı değildir.

### G.5 Şimdi hangi işten başlayacağız?

**İlk teknik teslim:** doğru gereksinimlerle çalışan küçük bir **hedef + CPU tahsisi** ortamı, kapasite koruma kontrolleri, aynı amaçlı Greedy ve küçük örnek optimum karşılaştırması. Bu çalışma, insanlardan binlerce yeni karar istemeden önce kaynak tahsisi ve öğrenme ihtiyacını sınar.

Ardından geliştirme verisinde karara etkili hata analizi ve literatür yenilik denetimi tamamlanır; adayın fayda potansiyeli varsa eğitim/hedef eşlemesi dondurulur. İnsan kapasitesiyle uyumlu nihai etiket kapsamı sabitlenip mevcut uygun etiketler yeniden kullanılır. Son aşamada ortak nihai test bir kez açılır. Bu kapılar geçilmeden “literatüre kanıtlanmış katkı” veya “bütün deneyler tamamlandı” denmez.

### G.6 Bu öneri PPO'ya yeni reward/penalty eklemek mi?

**İlk öneri, semantik modelin eğitim kaybını değiştirmektir.** İki ayrı öğrenme işi vardır:

| Öğrenen bileşen | Neyi öğreniyor? | Geri bildirim | Bu önerideki yeri |
|---|---|---|---|
| TF-IDF / E5 / Qwen semantik çıkarıcısı | Metinden doğru gereksinimi çıkarmak | Etiket hatasını ölçen eğitim kaybı (loss) | Karara daha fazla zarar veren hatalara eğitimde daha fazla ağırlık verme adayı |
| PPO karar politikası | Görevin yerini ve uygulanınca kaynak miktarını seçmek | Fiziksel sonucun ödül/cezası (reward) | Zaten var; semantik eğitim etkisini ayıran deneyde sabit tutulur |

Mevcut fizik çekirdeği ödülü gecikme, enerji, son tarih, güvenilirlik/doğruluk, başarısızlık ve izin ihlali maliyetlerinin negatif toplamı olarak hesaplıyor (`RewardComponents`). Dolayısıyla “ceza ekledik” yeni katkı değildir. İzin gibi sert bir kural da yalnız büyük ceza verilerek güvence altına alınmış sayılmaz; çalışma anındaki eylem maskesi çıkarıcının bildirdiği izinleri uygular, gerçek ihlal ölçümde bağımsız referansa göre hesaplanır.

Basit örnek: Aynı metindeki sektör hatası eylemi değiştirmeyebilir; bulut yasağını atlamak izin ihlaline yol açabilir. Eğitim aşamasında bu iki hatanın bedelini **aynı sabit karar verici ve aynı eğitim senaryolarında** karşılaştırabiliriz. Başlangıç tasarımı, önceden hesaplanan bu bedellerle örnek/alan eğitim kaybını ağırlıklandırmaktır. Bu, PPO'dan LLM'ye uçtan uca türev geçirildiği veya Qwen'in yeni bir RLHF/GRPO eğitimine alındığı anlamına gelmez. JSON alanlarına uygulanacak somut ağırlıklandırma, model/veri kontrolüyle ayrıca uygulanıp doğrulanacaktır; bugün yalnız araştırma tasarımıdır.

Eğitimde gerçek etiket ve simülasyon sonucunun öğretici sinyal olarak kullanılması, bunların çalışma anında LLM girdisine verilmesi anlamına gelmez. Test etiketleri maliyet hesabına veya ağırlık seçimine katılmaz. TF-IDF/E5 aynı ek eğitim bilgisine erişir. Normal etiket doğruluğu tamamen terk edilmez; sektör gibi yardımcı alanların başarısı da raporlanır. PPO ödülü ileride değiştirilecekse bu ayrı bir kontrollü deney olur; iki değişikliğin kazancı birbirine yazılmaz.

### G.7 Çeşitlilik ve mevcut hatalar için yapılan somut denetim

04.12.2026'da dondurulmuş eğitim kayıtları ve mevcut 59 insan referanslı geliştirme tahmini yeniden sayıldı. **Yeni model eğitimi, tahmin veya final test ölçümü yapılmadı.** Eğitim sayımları halen insan kontrolü tamamlanmamış üretim etiketlerine dayanır.

| Ölçü | Bulgu | Anlamı |
|---|---|---|
| Eğitim metni / cihaz-konu grubu | 4311 / 186 | Aynı cihazın farklı cümleleri bağımsız örnek sayılmaz |
| Sektör sayısı | 8 | Sektör dengesi karar gereksinimi çeşitliliğini tek başına sağlamaz |
| Farklı etkin gereksinim birleşimi | 176 | Sayı yalnız mevcut karar dönüşümüne göredir; bağımsız grup sayısı değildir |
| Etkin yürütme izni deseni | 2 | Yalnız bütün hedefler açık veya bulut kapalı desenleri görülüyor |
| Son tarih + güvenilirlik + doğruluk birlikte | 60 metin / 18 grup | Birleşik kısıtların desteği ayrıca izlenmeli |

Bu tablo, sekiz sektör bulunmasına rağmen mevcut karar sisteminin gördüğü izin desenlerinin dar kaldığını gösterir. Yeni bağımsız bağlamlarda yerel/edge zorunlulukları, farklı yasaklar, birden çok gereksinimin birlikte oluşması, doğal dilde sayı/olumsuzluk ve belirsizlik gibi durumların temsili denetlenmelidir. Her olası birleşimi sırf tabloyu doldurmak için üretmek yerine, fiziksel olarak anlamlı ve gerçekçi durumlar seçilir. Test dağılımı herhangi bir modeli üstün gösterecek örnekler seçilerek kurulmaz.

Mevcut geliştirmede insan referansına göre etkin alan hataları:

| Model | İzin hatası | Son tarih hatası | Güvenilirlik hatası | Doğruluk hatası | En az bir etkin hatalı metin / 59 |
|---|---|---|---|---|---|
| TF-IDF | 0 | 1 | 0 | 0 | 1 |
| Eğitilmiş E5 | 0 | 1 | 0 | 0 | 1 |
| Qwen3-8B QLoRA | 0 | 1 | 0 | 0 | 1 |

Üç model aynı tek metindeki son tarih gereksinimini kaçırıyor. Metinde “en fazla dört saniyelik gecikme” yazıyor; insan açık/rahat gecikme seçmiş, üç tahmin de belirsiz seçmiş. İnsan referansının sınıf dönüşümü 4 saniye verirken modellerin etkin son tarihi boş kalıyor. Bu, ortak bir hata örneğidir; yalnız sayı ayrıştırıcısından veya yalnız model boyutundan kaynaklandığı bu sayımla kanıtlanamaz. Yeni maliyet duyarlı eğitimin aynı 59 metinde modelleri mutlaka ayıracağı söylenemez. Önce doğru eğitim etiketleri, yeterli karar çeşitliliği ve doğal hata desteği gerekir.

Denetim `scripts/audit_contribution_readiness.py` ile yeniden üretilir; küçük kanıt dosyası `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/contribution_readiness.20261204.json` içindedir. Farklı etkin sözleşme sayısı ne bağımsız insan sayısıdır ne de yeni performans skoru.

### G.8 Literatürden fark ve tezin kapanış ölçütü

**İlk aday için sınanacak iddia:** “Karar maliyetine göre eğitilen, çalışma anında yalnız metni gören semantik çıkarıcı; standart eğitimli aynı çıkarıcıya göre, ortak görev boşaltma–CPU tahsisi sisteminde kullanıcı gereksinimlerini karşılayan görev oranını artırır.” Bu aday resmî başlığın semantik, LLM, DRL ve dinamik kaynak tahsisi parçalarıyla uyumludur; yeni ve alakasız bir tez konusu açmaz. Kullanıcının güncel tarama talebi üzerine G.9'da alternatifler ve öncelik değerlendirmesi eklendi; bu ilk aday nihai yöntem diye dondurulmuş değildir.

| Yakın yöntem / fikir | Zaten yaptığı | Bizim adayımızda sınanacak ayrım |
|---|---|---|
| [STEPS, Ek A-C](https://arxiv.org/html/2606.09537) | Semantik hata → hedef/tahsis/karşılama etkisini ölçüyor | Etkiyi ölçmekten çıkarıcı eğitim hedefinde kullanmaya geçiş; yalnız denetim tablosu yenilik değildir |
| [LeDRL, IV-B–C](https://arxiv.org/html/2605.05727v2) | Ağ durumunu gören LLM'nin eylem önerisiyle DRL'yi yönlendiriyor | LLM yalnız gereksinim çıkarır; karar ve kaynak seçimi ayrı politikada kalır; bilgi ve eğitim hedefi farkı ölçülür |
| [COMLLM, IV-D–E](https://arxiv.org/html/2604.07148v2) | Eylem üreten LLM'yi MEC sonucuna dayalı GRPO ve ileriye bakış ödülüyle eğitiyor | LLM'nin çıktısı eylem değil gereksinimdir; ilk aday eğitim ağırlıklı denetimli öğrenmedir, yeni GRPO değildir |
| [Karar odaklı öğrenme](https://www.cais.usc.edu/wp-content/uploads/2018/11/aaai_diff_opt_final.pdf) ve [kontrolle uyumlu edge yük tahmini](https://www.mdpi.com/2076-3417/16/20/10086) | Tahmin hatalarının karar açısından eşit olmadığını zaten ele alıyor | Genel fikir sahiplenilmez; MEC doğal dil gereksinim çıkarımı için somut mekanizma ve eşit koşullu kanıt gerekir |

Bu sınırlı tarama adayın dünya çapında ilk olduğunu kanıtlamaz. Özellikle STEPS'in hata etkisi analizi ile karar odaklı öğrenmenin varlığı, katkı iddiasının kapsamını daraltır. Doğrudan aynı mekanizmayı kullanan bir öncül bulunursa ayrım yeniden değerlendirilir. Bir çalışmanın sayısal sonuçlarını farklı veri setinde elde ettiğimiz skorlarla doğrudan sıralamayız; uygulanacak yakın rakip aynı fizik, bilgi ve olaylarda çalıştırılır.

Kapanış için iş sırası ve kabul ölçütü:

1. **Teknik doğrulama:** Hedef + CPU eylemi, gerçek kapasite kısıtları, aynı amaçlı güçlü Greedy ve küçük örnek optimumu. Aynı görülebilir bilgiyle yarışabilecek kayıp ile geleceği bilen optimumun iyimser üst sınırı ayrılır. Yalnız geleceği bilmenin kazancı PPO'nun erişebileceği kazanç diye sunulmaz.
2. **Veri ve etiket doğrulama:** Yukarıdaki çeşitlilik boşlukları eğitim/geliştirmede incelenir; bağımsız gruplar ayrılır. İki etiketleyici/hakem planı ve etiket kalite kontrolleriyle tek nihai havuz tamamlanır. Teste daha önce bakılmasının ayar seçimindeki etkisi denetlenir; gerekiyorsa yeni kilitli test grupları ayrılır. Grup bağımlılığına göre örnek desteği hesaplanır.
3. **Katkı deneyi:** Standart ve maliyet duyarlı semantik eğitim, aynı dondurulmuş karar politikasıyla karşılaştırılır. Önerilen birincil ölçüt bütün denemelerde gereksinimleri karşılayan görev oranıdır; kritik izin ihlali ayrıca güvenlik ölçütüdür. F1, p95 gecikme, enerji ve çıkarım bedeli de raporlanır. Pratik olarak anlamlı artış, kritik ihlal toleransı ve çoklu test düzeni son testten önce sayısal olarak dondurulur. Maliyeti hesaba katılmamış bir LLM hız iddiası kurulmaz.
4. **İddiaları ayıran nihai ölçüm:** Qwen'in küçük modellere katkısı, PPO'nun aynı amaçlı Greedy/kararlaştırılan yakın rakibe katkısı ve CPU tahsisinin katkısı ayrı kontrollü deneylerde değerlendirilir. En az beş politika eğitim tekrarı ve semantik eğitim değişkenliğini gösterecek tekrarlarla grup/episode bağımlılığını gözeten eşleştirilmiş belirsizlik hesabı yapılır. Kilitli test protokol tamamlandıktan sonra açılır; rapor yalnız desteklenen iddialarla kapatılır.

Bu dört adım kalan kapsamı sınırlar. GNN, çok ajanlı yeni mimari, görev bölme veya her semantik alanı zorla eyleme bağlamak şu aşamanın ek hedefleri değildir. Dinamik kaynak tahsisi ve nihai insan referanslı ölçüm tamamlanmadan tez deneyleri tamamlanmış sayılmaz. Beklenen üstünlük çıkmazsa deney sonucu saklanmaz veya Greedy zayıflatılmaz; hangi iddianın desteklendiği ayrı yazılır.

### G.9 Güncel literatür taraması: yapılmış hedefler ve seçilebilecek katkı

**Tarama kesim tarihi: 4 Aralık 2026.** Eylül–Aralık dönemindeki kaynaklar ve bilinen makalelerin son sürümleri özellikle kontrol edildi; karar odaklı öğrenme ve yönlendirme için daha eski öncüllere de dönüldü. Bu bir hedefli öncül çalışma taramasıdır; bütün alanı tüketen sistematik derleme veya kabul garantisi değildir. Genel ağ/iş yükü tahmini, görüntü semantik sıkıştırması, LLM çıkarımını başka cihaza aktarma ve doğal dilden MEC gereksinimi çıkarma aynı problem sayılmadı.

| Doğrulanan kaynak / sürüm tarihi | Zaten ele aldığı hedef | Bizim iddiamıza etkisi |
|---|---|---|
| [STEPS v4 — 1 Kasım 2026](https://arxiv.org/abs/2606.09537v4), yöntem ve Ek A-C | Doğal dil sözleşmesi, kalibre belirsizlik, ortak hedef/CPU/bant genişliği, değişime uyum ve hata etkisi | Bu bileşenleri eklemek veya hata etkisi tablosu yapmak tek başına yenilik değil |
| [EquiRouter v2 — 5 Kasım 2026](https://arxiv.org/abs/2602.03478v2), Bölüm 3–4 | Benzer yarar veren modeller arasında gereksiz pahalı model seçimini azaltan karar odaklı sıralama | “Küçük model yeterliyse büyüğünü çağırma” genel fikri de yeni değil |
| [Small Language Models for Inference-Capability Routing — 12 Kasım 2026](https://arxiv.org/abs/2611.16414) | Küçük yönlendiricinin hata türleri, model kapasitesi ve aşağı akış kalite/maliyet ilişkisi | Yalnız F1 ile sistem başarısını eşitleyemeyiz; yönlendirici bedeli de ölçülmeli |
| [Freshness-Aware LLM Inference Routing — 23 Kasım 2026](https://www.mdpi.com/2673-8732/6/4/108), Bölüm 2 ve 5 | Eski telemetri altında SLO yönlendirmesi ve sabit conformal kalibrasyonun yüksek yükte bozulması | Kalibre güven veya bir risk eşiği eklemek yeni değil; dağılım değişince garanti otomatik sürmez. Burada LLM çıkarımı iş yüküdür, bizim doğal dil gereksinim katmanımızla aynı görev değildir |
| [Think Short, Defer Smart v3 — 25 Eylül 2026](https://arxiv.org/abs/2607.26865v3), Bölüm 3–5 | Edge ajanında düşünmeyi durdurma ve buluta erteleme; bölüm ödülü ve çağrı oranını birlikte kalibre etme | Genel akıllı erteleme/çağrı tasarrufu veya sertifikalı yönlendirme ilk kez yapılmış gibi sunulamaz |
| [SCP-NL2TL — 5 Ağustos 2026](https://arxiv.org/abs/2608.05439), Bölüm 3 | Doğal dilden biçimsel şartname, semantik doğrulama, risk kalibrasyonu ve çekimserlik | “Belirsiz doğal dilde güvenli çekimserlik” de genel olarak mevcut; deneyleri MEC görev boşaltma verisi değil |
| [Active Learning for Contextual Linear Optimization v3 — 18 Kasım 2026](https://arxiv.org/abs/2305.06584v3) | Karar kaybı ve karar sınırına göre insan/etiket edinimi | “Önemli örneği etiketlet” genel fikri yeni değil; MEC uygulamasında ayrıca yöntem ve bütçe kanıtı gerekir |

[CoSMO](https://arxiv.org/abs/2609.01082) karar yararına göre durum güncelleme ve seçici görev boşaltmayı; [CRO](https://arxiv.org/html/2611.05392v1) belirsiz ajan iş akışlarına conformal kaynak rezervasyonunu zaten ele alıyor. İlki doğal dil etiketleri yerine uzak sunucu durum temsiliyle, ikincisi çalışma sırasında ortaya çıkan kaynak talebiyle ilgilidir. Bunlar yakın genel fikirlerdir; doğal dil gereksinimi + model sorgu kararı + MEC CPU tahsisinin birebir yeniden üretimi olarak gösterilmez. CRO sayfasının gönderim tarihi ile arXiv numara ayı tutarsız olduğundan kesin gün/ay üzerinden yenilik sıralaması yapılmadı.

**Çok yeni ve kısmen erişilebilen kayıtlar:** Yayıncının indekslenmiş [Nature Machine Intelligence PDF kaydı](https://www.nature.com/articles/s42256-026-01340-7.pdf) *Interpretable attribution of decision-relevant uncertainty in AI* için **2 Aralık 2026** çevrimiçi tarihini ve belirsizliğin karar değeri ayrımını gösteriyor. Tam metin bu araçla açılamadığı için bütün mekanizması incelenmiş sayılmadı. [Semantic-aware resource orchestration…](https://www.sciencedirect.com/science/article/abs/pii/S1568494626021484) kaydında Ocak 2027 sayısı ve doğal dil/kısıt güdümlü orkestrasyon özeti görünüyor; 4 Aralık öncesi çevrimiçi tarih ve tam yöntem doğrulanamadı. Bu kaynaklarda önerdiğimiz mekanizmanın bulunmadığı varsayılmadı; yenilik kararı öncesi açık kalan yakın kayıtlar olarak tutuldu.

**Sonuç:** G.3'teki yalnız maliyet ağırlıklı eğitim fikrini kesin özgün ana yöntem diye seçmek için kanıt yok. Buna karşılık, burada incelenen birincil yöntemlerde aşağıdaki dar birleşimin birebir yapıldığı doğrulanamadı; bu “literatürde yoktur” veya “dünyada ilk” sonucu değildir.

Genel maliyet ağırlıklı eğitim, model yönlendirme ve etiket bütçesi seçimi destekleyici yöntemler olabilir; hiçbiri tek başına bu çalışmanın doğrulanmış yeni ana katkısı diye seçilmedi. Özellikle Qwen'e ne zaman başvurulacağını optimize etmek güncel ana öneri değildir. Araştırma sorusu tek bir çıkarıcı modelin kullanımına daraltılmadan, görev boşaltma probleminin temsilinde ve çözümünde belirgin fark aranmaktadır.

### G.10 Modelden bağımsız mimari adayı: koşullu gereksinimler ve aşama durumuyla görev boşaltma

**Durum: incelenmek üzere somutlaştırılan mimari önerisi; uygulanmış veya deneysel olarak doğrulanmış değil.** Önerilen araştırma sorusu: “Doğal dildeki koşullu ve aşamalı kullanıcı gereksinimlerini yürütme sırasında koruyan bir gereksinim temsili ve karar mimarisi, hedef–CPU seçiminde bütün iş akışının koşullarını karşılama başarısını artırır mı?” Hedef, Qwen'in ne zaman çağrılacağını belirlemekten daha geniştir; aynı çerçeve farklı çıkarıcılarla sınanır.

**Örnek:** “Ham görüntü cihazdan çıkmasın. Kimlik bilgilerini kaldıran dönüşüm doğrulanırsa ortaya çıkan izinli çıktı bulutta işlenebilir. Dönüşüm ve analiz birlikte son tarihe yetişsin.” Sistem, işi tamamen yerelde bitirmek ile önce dönüşüme kaynak ayırıp sonraki aşamayı buluta göndermek arasında karar verebilir. Bu örnek ölçülmüş deney sonucu değildir. Ayrıca kimlik kaldırma işleminin adı, verinin gerçekten anonim olduğunun kanıtı sayılmaz; dönüşümün etkisi ve doğrulama varsayımı ayrıca tanımlanır.

Mevcut bütün-görev için tek `allowed_tiers` kümesi, “önce yasak, doğrulanmış dönüşümden sonra izinli” anlamını tek başına koruyamaz. Bulutu daima kapatmak sonradan izin verilen seçeneği kaybettirir; daima açmak ilk aşamadaki yasağı kaybettirir. Durumun ve koşulun temsile girmesi gerekir. Bu **bir temsil ihtiyacı gerekçesidir**; literatürde ilk olduğunun veya PPO'nun kazanacağının kanıtı değildir.

| Katman | Önerilen değişiklik | Bugünkü sistemden farkı |
|---|---|---|
| Gereksinim çıkarıcı | Metinden alanların yanında aşama, koşul, izinli veri türü ve ortak son tarih ilişkisini aynı yapılandırılmış şemaya çıkarmak | Yalnız sekiz bağımsız alan listesiyle sınırlı kalmaz; Qwen/E5/uygun küçük yapılandırılmış çıkarıcılar aynı hedefi öğrenir |
| Gereksinim doğrulayıcı | Çıktıyı izinli koşul diline ve yürütme durumlarına derlemek; belirsiz/çelişkili kuralları açık işaretlemek | Yalnız JSON biçiminin geçerli olması yeterli sayılmaz |
| Durum takibi ve eylem denetimi | Hangi aşama tamamlandı, veri hangi doğrulanmış durumda ve hangi işlem şu anda izinli bilgisine göre geçerli eylemleri üretmek | İzin yalnız metnin başında verilmiş sabit hedef kümesi değildir; başarısız dönüşüm tamamlanmış sayılmaz |
| Karar politikası | Hangi hazır işlemin, hangi hedefte, ne kadar CPU ile yapılacağını ortak kapasite altında seçmek | Hedef seçiminin yanına gerçek tahsis ve sonraki aşamalara etkisi eklenir; gerekiyorsa alternatif işlem yolu da seçilir |
| Fizik ve ölçüm | Ortak fizik çekirdeğinde aşama süreleri, veri aktarımı, kapasite ve başarısızlığı ilerletmek; bütün akışın koşullarını bağımsız referansa göre ölçmek | Yalnız bir alt görevin tamamlanması bütün isteğin başarısı sayılmaz |

İlk küçük prototip iki–üç işlem ve tanımlı alternatif yürütme yollarıyla kurulabilir. Gerekli durum bilgisi açıkça gözleme girer; başlangıçta bunun için büyük bir GNN zorunlu değildir. Değişken iş akışı/topoloji grafiği öğrenmenin gerekli olduğu gösterilirse grafik tabanlı politika ayrıca karşılaştırılır. “GNN ekledik” katkı iddiası yapılmaz. Geçerli eylem kalmadığında reddetme/başarısızlık ölçüme dahil edilir; politika bu durumları gizleyerek güvenli görünmez.

**Yakın öncüllerle sınır:** DAG zamanlama ve kaynak tahsisi zaten [DAFML](https://www.mdpi.com/2078-2489/17/11/1063) ve başka işlerde vardır. Doğal dilden compute/ağ gizlilik kuralları [Su ve arkadaşlarının orkestrasyonunda](https://arxiv.org/html/2602.16100) vardır. Koşullu gizlilik ve veri dönüşümünün biçimsel temeli [POET, 2019](https://dsg.tuwien.ac.at/team/sd/papers/PerCom_2019_C_Tsigkanos_POET.pdf) ile; doğal dilin biçimsel şartnameye güvenilir dönüşümü [SCP-NL2TL](https://arxiv.org/html/2608.05439) ile; RL eylemini biçimsel kurallarla sınırlama ise [Safe Reinforcement Learning via Shielding, 2018](https://cdn.aaai.org/ojs/11797/11797-13-15325-1-2-20201228.pdf) ile ilişkilidir. Bunların hiçbiri yeni icat edilmiş parçalar gibi sahiplenilmez.

**Sınanacak belirgin fark**, metindeki koşuldan türetilen yürütme durumu ile izinli işlem yollarının, görevin hedefi ve CPU tahsisiyle birlikte ele alınmasıdır. Yalnız sabit gizlilik seviyesi veya önceden verilmiş sabit DAG değil; işlemin tamamlanması/veri durumunun değişmesi sonraki hangi eylemlerin izinli olduğunu belirler. Bu dar problem ve mekanizmanın birebir yapıldığı incelenen kaynaklarda doğrulanmadı; erişilemeyen yakın tam metinler ve daha geniş öncül taraması nedeniyle “kesin çalışılmamış” denmez. Özgünlük kararı yalnız farklı bileşenleri bir araya getirmeye değil, somut temsil/denetim mekanizması ve karşılaştırma kanıtına dayanmalıdır.

Çerçeve için üç sınanabilir katkı ayrılır: (1) koşul ve aşama durumunu kaybetmeyen, farklı çıkarıcılara açık gereksinim arayüzü; (2) bu durumu ve ortak CPU kapasitesini kullanan yürütme/karar mekanizması; (3) insan doğrulamalı, grup ayrımlı ve aynı fiziksel olaylarla çalışan tek benchmark. Üçü de öneridir; bugün tamamlanmış bilimsel katkı diye işaretlenmez. Karşılaştırma ve kabul ölçütleri Bölüm 8.1'dedir.

Sert koşul denetiminin güvencesi, derlenmiş gereksinimin doğru olmasına ve yürütme durumunun doğru gözlenmesine bağlıdır. Yanlış semantik çıkarım kendiliğinden düzelmez; gerçek görev ihlali insan referansına göre ayrıca ölçülür. Modelin daha iyi olması, kaynak planının daha iyi olması ve denetimin ihlali engellemesi farklı kontrollü deneylerle ayrılır. Güçlü Greedy ve optimizasyon rakipleri de aynı koşulları/durumu görür; yalnız önerilen politikaya bu bilgi verilerek üstünlük oluşturulmaz.

Bu aday seçilirse mevcut metinler görev/alan altyapısı olarak değerlidir; **koşul, aşama ve veri durumu etiketlerini zaten içerdiği varsayılmaz**. Yeni yapı etiketleri iki bağımsız kişi ve hakemle doğrulanmalıdır. G.2'deki satır sayıları mevcut atomik metin havuzunun insan kontrolü önerisidir; yeni iş akışı kapsamının kesin örnek sayısı değildir. Mevcut sonuçlar tarihsel ön deneme olarak korunur; yeni mimari uygulanmış gibi eski skorlarla birleştirilmez. Bu belge işi kaynak tahsisi, yeni mimari veya nihai benchmark'ı tamamlamış sayılmaz.

### G.11 Danışmanla görüşülecek alternatif katkı adayları ve kapsamlı öncül taraması

**Durum: görüşme için hazırlanan değerlendirme; hiçbir aday uygulanmış veya özgünlüğü kesinleşmiş değildir.** 4 Aralık 2026'da dört aday için ayrı ayrı genişletilmiş web taraması yapıldı (aday başına yaklaşık 20–35 sorgu; arXiv, IEEE, ACM, MDPI, Elsevier, ACL Anthology ve Türkçe kaynaklar). Kaynakların çoğu özet düzeyinde, bir kısmı tam metin düzeyinde incelendi; erişilemeyenler aşağıda ayrıca belirtilmiştir. Bu nedenle “bulunamadı” ifadesi “literatürde yoktur” anlamına gelmez. Seçilen aday için tam metin düzeyinde öncül incelemesi yapılacaktır.

**Elenmiş veya tek başına katkı sayılmayan yönler (Bölüm 2.1 ve G.9):** metinden gereksinim çıkarıp hedef/CPU/bant genişliği seçmek (STEPS), LLM ile DRL'yi birleştirmek (LeDRL), semantik hatanın karar etkisini ölçmek (STEPS v3), küçük modelleri LLM ile karşılaştırmak (Jev), LLM'yi görev boşaltma geri bildirimiyle eğitmek (COMLLM), doğal dilden gizlilik kuralı üretmek (Su vd.), DAG/GNN ile zamanlama ve Qwen'e ne zaman başvurulacağını optimize etmek.

| Aday | Araştırma sorusu | Tarama sonucu: zaten yapılmış olanlar | Görülen açık | Değerlendirme |
|---|---|---|---|---|
| **A. Kısıt kaynağının yetkisini koruyan, manipülasyona dayanıklı gereksinim mimarisi** | Görev metni ile politika metni çeliştiğinde veya görev metni yetkisiz biçimde izin genişletmeye çalıştığında, kısıtın kaynağını koruyan mimari yasak hedefe gönderimi azaltır mı? | “İstekten türeyen yetki yalnız daraltabilir, genişletemez” ilkesi genel LLM ajanlarında var: [IGAC](https://arxiv.org/abs/2606.22916), [PACE](https://arxiv.org/abs/2610.01349), [CaMeL](https://arxiv.org/pdf/2503.18813). LLM güdümlü O-RAN kontrolüne prompt injection ve tutarlılık savunması: [CLIC, 29 Ekim 2026](https://arxiv.org/abs/2610.40744). Intent enjeksiyonu tespiti: [arXiv 2609.12144](https://arxiv.org/abs/2609.12144). Operatör değişmezlerine göre politika doğrulama: [NetInspector](https://arxiv.org/abs/2609.21103). Doğal dil kuralını eylem maskesine çevirme: [LangNCO](https://arxiv.org/abs/2610.23190) | Politika ve istek metninin ayrı çıkarılması, katı olanın kazandığı birleştirme kuralının DRL eylem maskesi olarak uygulanması ve görev boşaltmada çelişki/manipülasyon benchmark'ı birlikte bulunmadı | Yeni güvenlik yöntemi değil; **görev boşaltmaya aktarım + benchmark** katkısıdır. TF-IDF/E5 talimat izlemediği için onlarda saldırı sözcüksel manipülasyondur; gerçek prompt injection yalnız LLM çıkarıcı için ayrı raporlanmalıdır |
| **B. Koşullu/aşamalı izinler (Ek G.10)** | Doğrulanmış dönüşümden sonra değişen izinleri çalışma zamanı durumu olarak koruyan mimari, hedef–CPU seçiminde iş akışının koşullarını karşılama başarısını artırır mı? | Doğal dilden kısıt/iş akışı çıkarma: STEPS, [AgentVNE](https://arxiv.org/abs/2601.02021), [Action Engine](https://arxiv.org/html/2411.19485v1). Veri akışı etiketine göre fonksiyon yerleşimi (statik): [SecFaaS2Fog, 2023](https://mdpi.com/2079-9292/12/6/1332). Hassas işlem yerelde, anonimleştirilmiş veri bulutta (statik bölme): [US 10242209](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10242209). Geçmişe bağlı ifşa bütçesi (zamanlayıcı yok): [PlanTwin](https://arxiv.org/html/2603.18377). Gizlilik kısıtlı DNN bölme: [arXiv 2502.16091](https://arxiv.org/pdf/2502.16091). Güvenlik katmanlı offloading: [CRLO](https://dl.acm.org/doi/10.1145/3715695) | İzinlerin, doğrulanmış dönüşüm tamamlandığında değişen **çalışma zamanı MDP durumu** olması; bunun doğal dilden çıkarılması ve ortak kapasite altında hedef + CPU seçimine maske olarak uygulanması birlikte bulunmadı. Okunan işlerde izinler ya statik ya da zamanlayıcı yok | **En net yöntem açığı ve resmî başlıkla en uyumlu aday.** Açık risk: tam metni açılamayan [Graph-structured risk-aware edge offloading for smart-city LLM-agent workflows](https://www.researchgate.net/publication/417070640_Graph-structured_risk-aware_edge_offloading_for_smart-city_LLM-agent_workflows) (DAG-GNN + MaskablePPO) incelenmelidir |
| **C. Belirsizlikte soru sorma / temkinli davranma / karar verme** | Sormanın gecikme bedeli ile ihlal bedeli birlikte değerlendirilerek üçlü seçim yapılabilir mi? | Genel “sor ya da hareket et” sorusu 2026'da yoğun çalışılmış: [When Should AI Agents Ask?](https://arxiv.org/html/2610.41129v1), [REVOIR](https://arxiv.org/html/2609.37588), [Act or Clarify?](https://arxiv.org/abs/2602.02843), [Ask, Relax, or Act?](https://arxiv.org/abs/2610.03102), [KnowNo](https://arxiv.org/abs/2307.01928). 6G intent çeviride yuva bazlı netleştirme: [arXiv 2610.33007](https://arxiv.org/html/2610.33007). STEPS belirsizlikte sınırı sıkılaştırır veya reddeder | Sorma süresinin görevin kendi son tarihinden düşüldüğü ve görev boşaltma kararına bağlandığı çalışma bulunmadı | **Zayıf aday.** İnsan yanıt süresi dakikalar düzeyindeyken MEC son tarihleri milisaniye–saniye düzeyindedir; gerçek kullanıcı olmadan modelleme inandırıcılığı sınırlıdır. Ana katkı olarak önerilmez |
| **D. Türkçe, insan doğrulamalı MEC gereksinim benchmark'ı** | Türkçe görev gereksinimleri için iki bağımsız etiketleyici ve hakemle doğrulanmış, offloading simülatörüne bağlı benchmark kurulabilir mi? | Doğal dil → yapılandırılmış alan → aşağı akış karar etkisi benchmark'ları var: [EdgeIntent](https://arxiv.org/abs/2609.22753) (8.280, LLM üretimi ve LLM doğrulaması), [RANIntent](https://arxiv.org/abs/2609.23136), [Intent Engine](https://arxiv.org/html/2608.20388) (716, çoğu LLM üretimi), STEPS, [NLACBench](https://arxiv.org/html/2606.06726). Türkçe yakın veri setleri farklı alanlarda: yazılım gereksinimleri ([Yucalar vd., 2023](https://www.mdpi.com/2076-3417/13/20/11127)), sanal asistan niyetleri (MASSIVE tr-TR, Türkçe ATIS) | Türkçe olması, iki insan + hakem etiketlemesi, alan bazında kanıt ve açık çekimserlik, ayrı politika metni ve çoklu çıkarıcı/politika offloading değerlendirmesinin birleşimi bulunmadı | “İlk doğal dil–offloading benchmark'ı” denemez; **Türkçe ve insan hakemli veri katkısı** olarak savunulabilir. Metinlerin gerçek kullanıcıdan değil üretim hattından gelmesi, etiketleyici uyumu (kappa/alpha) ve nihai hakemli örnek sayısı açıkça raporlanmalıdır |

**Taramadan sonra önerilen yol:**

1. **Tezin ana yöntem katkısı B olsun.** Önerilen dar ifade: “Çok aşamalı MEC görev boşaltmada, doğal dilden çıkarılan ve veri durumuna bağlı değişen izinlerin PPO eylem maskesine derlenmesi ve hedef–CPU tahsisiyle birlikte uygulanması.” “İlk LLM güdümlü”, “ilk gizlilik farkındalıklı DAG” veya “ilk maskeli PPO” iddiası yapılmaz.
2. **Makale şartı için D hazırlansın; A'nın çelişki/manipülasyon örnekleri D'ye alt küme olarak eklensin.** Bu, veri makalesini EdgeIntent ve Intent Engine'den ayıran ek bir değerlendirme ekseni sağlar. Taramada konuya uygun olduğu görülen yayın yerleri: Turkish Journal of Electrical Engineering and Computer Sciences, Gazi Üniversitesi Mühendislik Mimarlık Fakültesi Dergisi, Politeknik Dergisi, Data in Brief ve Scientific Data. Kabul garantisi yoktur.
3. **C ana katkı olarak bırakılsın.**

**B seçilirse asgari deney:** Aynı iş yüklerinde (a) bütün görevi en katı katmana sabitleyen bugünkü statik izin, (b) katmanların birleşimini veren gevşek statik izin, (c) koşullu durum makinesi karşılaştırılır. Güçlü rakipler aynı durum bilgisini görür: en erken bitiş zamanlı Greedy, küçük örneklerde kesin çözüm (MILP/DP), maskesiz ceza tabanlı (CMDP/Lagrangian) PPO ve durumu gözleyen ama maskesiz PPO. Ölçütler: son tarihe yetişme, CPU kullanımı, ihlal oranı ve koşullu izinden kaynaklanan kazanç. TF-IDF, E5 ve Qwen'in çıkardığı şartnamelerle uçtan uca ihlal ayrıca ölçülür; dönüşüm doğrulaması rastgele başarısız olabilecek şekilde modellenir.

**Erişim sınırları:** ResearchGate (B'deki risk kaynağı), bazı MDPI sayfaları, Nature BINS sayfası ve [ScienceDirect'teki doğal dille güven gereksinimi çıkarımı çalışması](https://www.sciencedirect.com/science/article/pii/S1389128626008273) açılamadı. arXiv 2602.16100'ün özet sayfası başlıkla uyumsuz bir özet gösterdi; HTML sürümü içeriği doğruladı, atıfta [ACM sürümü](https://dl.acm.org/doi/10.1145/3793811.3793824) de verilebilir. İncelenen 2026 kaynaklarının çoğu hakemli olmayan arXiv ön baskılarıdır.
