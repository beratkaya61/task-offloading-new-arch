# Tez çalışmasını yeniden hatırlama ve danışman görüşmesi

25 Aralık 2026 • Son deney 2 Aralık 2026 • Son yerel bilimsel denetim 4 Aralık 2026

Bu belge 25 Aralık'ta devralınan önceki deney durumunu kaydeder. Güncel framework ve sonuçlar [30 Aralık danışman anlatımında](BENIM_AGZIMDAN_TEZ_ANLATIMI.md) yer alır.

**Okula kayıtlı tez başlığı** — Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi

## 1. Problem, motivasyon ve bugün geldiğimiz yer

Bir IoT cihazı görüntü işlemek, sensör verisini analiz etmek veya bir alarm üretmek için hesaplama yapar. Yerelde çalıştırmak veriyi cihazda tutar fakat işlem gücü ve batarya sınırlıdır. Edge sunucusu yakındır fakat kuyruk ve bağlantı değişir. Cloud yüksek kapasite sunabilir fakat ağ gecikmesi ve veri aktarım kısıtları vardır. Kullanıcı gereksinimi bazen sayı olarak, bazen doğal dilde ifade edilir. Örneğin “Sonuç 100 ms içinde gelsin, ham görüntü buluta çıkmasın.” En kısa gecikmeyi veren seçenek bu istekte izinli olmayabilir.

Tezimizin amacı, Türkçe doğal dildeki gereksinimleri yürütülebilir bir sözleşmeye dönüştürmek ve değişken MEC koşullarında bu sözleşmeye uygun kararlar almaktır. Görev başarısını artırmak, izin ve kalite ihlallerini azaltmak, fiziksel gecikmeyi ve cihaz enerjisini yönetmek istiyoruz. Resmî kapsam aynı zamanda paylaşılan işlem/iletişim kaynaklarının dinamik tahsisini içeriyor.

Bugün modelle gereksinim çıkarma, bu gereksinimleri karar girdisine çevirme, MaskablePPO/Greedy ile hedef seçme ve ortak fizik çekirdeğinde ölçme çalışıyor. İnsan referansı doğru gereksinimlerle verilen kararın değerini destekledi. Qwen'in küçük modellere ve PPO'nun güçlü Greedy'ye üstünlüğü gösterilemedi. CPU/bant genişliği miktarı eylem olarak seçilmiyor. Nihai testin insan referansı henüz hazır değil. Dolayısıyla tez tamamlanmış değil, fakat kanıtlanmış ve tekrar kullanılabilir bir deney altyapımız var.

## 2. Geliştirme geçmişi ve neden yön değiştirdik?

| Aşama | Gerçekte yapılan | Öğrendiğimiz |
|---|---|---|
| Faz 0–3 | Eski depo denetimi, araştırma sözleşmesi, deterministik fizik çekirdeği, UCI/BUPT/EUA/NEP kaynaklarının manifesti ve split protokolü | Her yöntem aynı fizik ve dış olaylarda ölçülmeli; çok kaynaklı simülasyon gerçek bir testbed sayılmaz. |
| İlk semantik benchmark | Pilot A/B/C etiketleme, 180 makine-zayıf eğitim örneği ve 60 tek-insan referansı, kurallar, TF-IDF, E5, Qwen2.5 few-shot; genişletme ve paraphrase | Kural ve küçük sınıflandırıcılar güçlü; metnin yeniden ifade edilmesi önemli. İki insanlı uzlaşma ve yeni bağlamlar gerekli. |
| Tarihsel v3.2 / NEP-v2 | Geliştirme kalibrasyonu, 5-seed PPO, exact/noisy/independent değerlendirme, ön kayıtlı H1–H6, entity/domain holdout ve kaynak duyarlılığı | Semantik gözlemin faydası korunuyor. Fallback, maskenin cezaya üstünlüğü ve PPO'nun Greedy'ye karşı hedefi her koşulda desteklenmedi. |
| Expanded-v1 denetimi | 600 ailenin 244'ü eski kilitli değerlendirme bağlamına değiyordu; 120 cihazın 98'i split'ler arasında bulunuyordu | Sızıntı nedeniyle v1 geri çekildi. Skorları geçerli final kanıtı olarak kullanmayız. |
| Expanded-v2 | Cihaz/konu grubu ayrımı; 6.539 metin; Qwen3 eğitim/geliştirme doğal ifadeleri, Turkish-Llama ayrı test doğal ifadeleri | 250 konu grubunu eğitim/geliştirme/teste ayırdık. Gerçek kullanıcı verisi ve tüm insan etiketleri henüz yok. |
| 2 Aralık 2026 | İki etiketleyici/hakem, 59 geliştirme metni, dört eşit verili öğrenen model, Qwen3-8B QLoRA; 30 PPO koşusu | Yüksek F1 tek başına daha iyi offloading getirmiyor; küçük model ve Greedy güçlü rakipler. |
| 4 Aralık 2026 | Resmî tez kapsamı ve etkin sözleşme denetimi; katkı adayları ve kaynak tahsisi açığı | Öğrenen yöntemleri karardan önce doğru problem temsilinde ayrıştırmak gerekiyor. |

Tarihsel sonuçlar ayrı protokolün kanıtıdır. Örneğin D180 → D1924 genişletmesi TF-IDF'nin Human-60 yeniden ifade F1'ini %48,1 → %67,9'a yükseltti; bağımsız makine paraphrase için %44,0 → %80,9 oldu. Qwen3-8B 0/4/8-shot Human-60 original F1 sırasıyla %50,2/%55,4/%54,8 idi. Bunlar başka veri ve eğitim koşulunda ölçüldü. Güncel QLoRA tablosuyla doğrudan bir iyileşme yüzdesi çıkarılamaz. Eski cache'teki 1.980 eğitim sayısı metadata hatasıdır; denetlenen eski sayım 1.924'tür.

## 3. Veri ve etiketleme

| Bölüm | Metin | Cihaz/konu | Aile | Etiket durumu |
|---|---:|---:|---:|---|
| Train | 4.311 | 186 | 378 | Otomatik inşa etiketi; 32 örnek insan denetimli |
| Development | 1.088 | 32 | 96 | Şu an 59 hakemli kullanılabilir metinde sonuç |
| Test | 1.140 | 32 | 96 | İnsan referansı tamamlanmadı |
| Toplam | 6.539 | 250 | 570 | Kalıp, paraphrase, LLM doğal ifade |

Her aile cihaz–işlem bağlamından ve dört gereksinim profilinden türetilir. İlişkili ifadeler bölümler arasında taşınmaz. Dokuz kayıtlı split kontrolü sıfır çakışma bulmuştur. 6.539 satırın bağımsız 6.539 insan isteği olduğunu varsayamayız. Önceden aday testin otomatik etiketlerine göre skorlar görüldüğü için bağımsızlık, nihai insanlı test tasarımında tekrar ele alınmalı.

İnsan pilotunda A/B 40 görevin 303/320 alanında anlaştı, hakem 17 farkı çözdü. Sonraki 96 görevde 761/768 alan ve 89/96 tam görev uyuştu. 96 = 64 development + 32 train denetimi. İki kişinin de doğal bulmadığı 5 metin çıkarılınca 59 geliştirme görevi kaldı (32 kalıp, 27 doğal ifade). Yedi alan farkı ayrı hakemle çözüldü; hakemin yazılı gerekçesi yok. Bu ham anlaşma değerleri model accuracy ya da kappa değildir. Mevcut 960 ana kayıt planı 384 development + 384 test + 192 train denetimidir. Önceki görüşmede daha geniş insan denetimi ayrıca önerilmişti, kesin iş yükü olarak kabul edilmedi.

Fiziksel kaynaklar ayrı rol oynuyor.

| Kaynak | Deneyde kullanılan bilgi | Sınır |
|---|---|---|
| UCI MEC | 4.000 görüntü tanıma turnaround kaydı, işlem heterojenliği | Saf CPU ölçümü değil |
| BUPT | 476.419 kabul edilmiş mobil oturum, 6.179 train/1.219 eval penceresi; gün <24 / ≥24 | İş/geliş dağılımı, doğal dil yok |
| EUA | 4.269 konum, yakın edge topolojisi | Uzaklık ve yerleşim girdisi |
| NEP | CPU yükü ve site RTT yüzdelikleri | Bu koşuda ortak ham zaman ilişkileri oynatılmıyor |

Kuyruk/arıza/enerji/kalite ve metin ile fiziksel görev eşleşmesi simüle edilir. Gecikme kuyruğu, aktarımı, hesaplamayı ve dönüşü içerir. Cihaz enerjisi ölçütü veri merkezinin toplam tüketimini kapsamaz. [UCI](https://archive.ics.uci.edu/dataset/859/image+recognition+task+execution+times+in+mobile+edge+computing), [BUPT](https://github.com/BuptMecMigration/Edge-Computing-Dataset), [EUA](https://github.com/PhuLai/eua-dataset), [NEP](https://github.com/xumengwei/EdgeWorkloadsTraces).

## 4. Mevcut framework nasıl çalışıyor?

![Uygulanmış mimari](../advisor_assets/offloading_architecture_simple.png)

1. Kullanıcının görev ve politika metni kural, TF-IDF, E5 veya Qwen3-8B çıkarıcısına girer. Çıkarıcı fiziksel ağ durumu ve doğru eylemi görmez. Yapılandırılmış sınıf/durum alanları, ortak deterministik sayısal ayrıştırma ve şema ile gereksinime çevrilir.
2. Sözleşme yürütme izinlerini, son tarih, asgari güvenilirlik ve doğruluk sınırlarını verir. PPO ağ/iş yükü gözlemini ve bu gereksinimleri kullanır. İzin ve fiziksel uygunluğa göre eylem maskesi oluşturulur. Eylemler cihaz, üç edge ve cloud hedefidir. Greedy de aynı fiziksel önizleme ve gereksinimleri kullanır.
3. Ortak çekirdek seçilen hedefte geçişi, kuyrukları, gecikmeyi, cihaz enerjisini, arızayı ve kaliteyi hesaplar. İnsan referansı değerlendirme aşamasında kullanılır. Böylece tahmin yanlışsa gerçek ihlal ölçülebilir. Eğitimde inşa etiketleri kullanılır, geliştirme insan etiketleri eğitimde kullanılmaz.
4. PPO ödülü negatif maliyettir. Gecikme/0,2 s + enerji/0,1 J + 5×son tarih + 5×(güvenilirlik+doğruluk ihlali) + 10×tamamlanamama + 20×kesin izin ihlali. Görev bazlı enerji tercih ağırlığı bulunmuyor. Bu amaç ile tek başına başarı maksimizasyonu aynı değildir.

| Semantik alan | Karardaki bugünkü etkisi |
|---|---|
| Gecikme | Son tarih, sayı varsa sınıfa öncelikli |
| Yürütme izinleri | İzinli hedefler ve maske |
| Güvenilirlik | Asgari başarı olasılığı |
| Doğruluk | Asgari kalite skoru |
| Sektör | Yalnız veri/çıkarım analizi |
| Gizlilik | Açık izin alanından ayrı sınıf; privacy fallback kapalı |
| Enerji önceliği | Etiketleniyor; göreve özgü ödül yok |
| Bölünebilirlik | Etiketleniyor; atomik yürütme |

Model çıktısı ile etkin karar girdisi ayrıdır. Örneğin kayıtlı akıllı kapı zili metninde TF-IDF ve E5 sektörü tüketici, Qwen diğer seçti. Üçü aynı 500 ms son tarih ve cihaz/edge/cloud izinlerini üretti. Sektör bu karara girmediği için model hatası sonuçta değişiklik yaratmadı. Üç modelin 59 görevin tamamındaki etkin girdileri birebir eşit, her birinde aynı bir son tarih hatası var. Frozen E5'in 4 etkin hata görevi var fakat bu fiziksel senaryolarda karar başarısı yine aynı seviyede. Eğitim havuzunun 4.311 metni yalnız 176 farklı etkin sözleşmeye ve iki izin desenine indirgeniyor. Üç sayısal eşik aynı anda yalnız 60 metin/18 grupta var. Bu yüzden görev dilinin çeşitlenmesi ile karar probleminin çeşitlenmesi ayrı ölçülmeli.

## 5. Deneyler ve güncel metrikler

### Semantik çıkarım

Tüm dört öğrenen yöntem aynı 4.311 otomatik etiketli metni kullandı. TF-IDF karakter 3–5-gram ve lojistik regresyon; frozen E5 384 boyutlu sabit embedding ve LR; fine-tuned E5 4 epoch ve 3e-5 LR; Qwen3-8B 4-bit NF4, LoRA r=8, alpha=16, 2 epoch, 2e-4 LR ile eğitildi. Qwen eğitimi yaklaşık 116 dakika, 1.078 optimizer adımı ve 6,39 GiB tepe ayrılmış GPU bellek kullandı. Qwen Quadro RTX 4000 8 GB, diğer çıkarıcılar CPU. Sayılar ortak ayrıştırıcıdan geldiği için bu özgün serbest sayısal çıkarım kıyası değildir.

| Çıkarıcı | Macro-F1 (%) [95% GA] | Tam doğru görev | Ortalama çıkarım (ms) |
|---|---|---:|---:|
| Sabit | 20,13 [19,38–23,68] | 0/59 | 0,03 |
| Kural | 84,52 [80,05–89,64] | 34/59 | 0,22 |
| TF-IDF | 94,60 [91,66–99,66] | 54/59 | 2,70 |
| Frozen E5 | 87,62 [81,52–93,80] | 41/59 | 31,22 |
| Fine-tuned E5 | 96,06 [94,64–100] | 56/59 | 29,61 |
| Qwen3-8B QLoRA | 94,82 [93,05–98,94] | 51/59 | 7500,79 |

Macro-F1 sınıfları dengeli tartan alan performansıdır. Tam görev doğruluğu tüm gerekli alanların doğru çıkmasını gerektirir. GA 32 cihaz grubunun 1.000 bootstrap örneklemesine aittir. Çıkarıcılar bir eğitim tohumu ile eğitildi. Fine-tuned E5 en yüksek nokta tahminine, TF-IDF en iyi düşük gecikme/yüksek F1 birleşimine sahip. Farklı donanım karşılaştırması canlı GPU/CPU enerji kıyası değildir. Qwen'in 8 yanlış alanından 5'i tüketici → diğer sektör hatası. Aynı 59 geliştirmede TF-IDF'nin eski 1.924 → yeni 4.311 veri koşulu F1 %94,84 → %94,60; frozen E5 %83,87 → %87,62. Bu keşif karşılaştırmasında veri bileşimi de değişti.

### Offloading

MaskablePPO MultiInputPolicy, lr=3e-4, gamma=0,95, rollout=2.048 ve batch=256. Üç karar koşulu (maskeli semantik, ceza temelli semantik, semantiksiz) × iki önizleme (temiz, σ=0,5 gürültü) × 5 seed = 30 eğitim. Her politika 151.552 gerçek adım. Dondurulmuş çıkarıcı tahminleriyle 60 bölüm × 64 görev = 3.840 karar/koşul/seed. Fiziksel olaylar eşleştirildi. Her seed ve koşulda çıkarıcılar ortak PPO ağırlıklarını kullandı. Güven özelliği tüm yöntemlerde sabit 1,0. Canlı çıkarım süreleri alttaki sistem gecikmesine dahil değil.

| Gereksinim kaynağı | Greedy temiz başarı (%) | PPO temiz başarı (%) | PPO temiz kesin ihlal (%) | PPO gürültülü başarı (%) |
|---|---:|---:|---:|---:|
| İnsan referansı | 90,70 | 91,09 | 0,00 | 90,88 |
| Sabit profil | 75,60 | 63,22 | 30,05 | 62,84 |
| Kural | 85,36 | 79,13 | 13,11 | 78,15 |
| TF-IDF | 90,70 | 91,10 | 0,00 | 90,88 |
| Frozen E5 | 90,70 | 91,10 | 0,00 | 90,88 |
| Fine-tuned E5 | 90,70 | 91,10 | 0,00 | 90,88 |
| Qwen3-8B QLoRA | 90,70 | 91,10 | 0,00 | 90,88 |
| Semantiksiz | 75,60 | 81,30 | 0,06 | 81,28 |

Başarı tamamlanma ile gerçek izin, deadline, güvenilirlik ve doğruluk gereksinimlerinin birlikte sağlanmasıdır. Doğrudan insan referansı ideal bilgi koşuludur. Kesin ihlal yürütme izni ölçütüdür, bütün gizlilik risklerini kapsamaz.

| Karşılaştırma | Temiz fark (yüzde puan, %95 GA) | Gürültülü fark | Holm p temiz / gürültülü |
|---|---|---|---|
| Referans PPO − semantiksiz PPO | +9,79 [8,93;10,67] | +9,59 [8,75;10,47] | <0,001 / <0,001 |
| Referans PPO − referans Greedy | +0,39 [−0,00;+0,78] | +0,48 [0,03;0,93] | 0,748 / 0,738 |
| Qwen − TF-IDF, aynı PPO | 0,00 [0;0] | 0,00 [0;0] | 1 / 1 |
| Maskeli − ceza PPO, referans | −0,09 [−0,19;−0,01] | +0,07 [−0,14;0,26] | 0,702 / 1 |

GA eşleştirilmiş 2.000 bölüm bootstrap'ıdır; 59 metin sabittir, yeni dil örneklemindeki belirsizliği kapsamaz. Holm-düzeltilmiş p ve düzeltilmemiş tekil GA farklı ölçümlerdir. Beş tohum PPO'ya aittir.

| Fiziksel metrik (temiz, doğru gereksinim) | Greedy | PPO | Semantiksiz PPO |
|---|---:|---:|---:|
| Başarı (%) | 90,70 | 91,09 | 81,30 |
| Ort. gecikme (ms) | 74,79 | 92,01 | 279,52 |
| p95 gecikme (ms) | 133,30 | 186,09 | 564,57 |
| Cihaz enerjisi (mJ/görev) | 6,68 | 7,59 | 18,01 |
| Son tarih ihlali (%) | 5,08 | 4,76 | 10,02 |
| Güvenilirlik ihlali (%) | 3,88 | 3,92 | 10,16 |
| Doğruluk ihlali (%) | 0,03 | 0,01 | 2,09 |

Canlı semantik çıkarım önemli bir başka sorun. Son tarihi olan 19 metnin 19'unda Qwen'in ölçülen çıkarımı tek başına son tarihi aşarken TF-IDF'de 0/19, iki E5'te 2/19. Bu önbelleksiz senkron istek için alt sınır tanısıdır. Canlı kuyruk/servis testi yapılmadı. Niyet önceden biliniyorsa sözleşmenin bir kez çıkarılması başka bir çalışma modu olarak ölçülebilir.

### Önceki v2 sistem deneyleri (ayrı kanıt)

| Tarihsel kontrol | Sonuç |
|---|---|
| Ön kayıtlı H1/H2/H6 | Desteklendi; referans semantik PPO exact +15,03 puan vs semantiksiz. Kuralın TF-IDF'ye göre kesin ihlali daha yüksek. NEP yönü korundu. |
| H3/H4/H5 | Desteklenmedi; kalibre edilmiş fallback her koşulda geçmedi, maske ve ceza referansında kesin ihlal eşit, noisy PPO non-inferiority sınırı geçilmedi. |
| EUA entity holdout | Referans PPO %91,22 vs semantiksiz %76,19, +15,03 puan [13,82;16,25]. |
| Domain holdout | Referans PPO %92,93 vs semantiksiz %79,53, +13,41 [12,37;14,51]; Greedy %93,45. |
| Kaynak katmanı karşıolgusalı | Aynı dondurulmuş politikada UCI heterojenliği kaldırılınca −8,92 puan, NEP −0,48; BUPT +0,92; EUA +0,31. |

Bunlar eski veri/protokolde politika genellemesini ve duyarlılığı gösterir. Güncel Türkçe çıkarıcının nihai test genellemesi olarak kullanılmaz.

## 6. Literatür güncellemesi ve benchmarking

25 Aralıkta doğal dil temelli MEC, LLM/DRL offloading, gizlilik ve iş akışı, aralık 2026 yayınları için arXiv/yayıncı araması yenilendi. Aşağıdaki çalışma/ölçek tablosu literatür kıyasıdır. Sayısal sonuçların tanımı, donanımı ve senaryosu farklı olduğundan doğrudan başarı sıralaması yapılamaz.

| Çalışma | Karar / veri | Yazarların kendi kanıtı ve bizim açığımız |
|---|---|---|
| STEPS (Qi vd., Haziran 2026; sonraki sürümler) | LLM sözleşmesi, oyun teorisi, ortak hedef+CPU+bant; eski yerel taramada 120 kalibrasyon/180 açık test | Bizim kaynak tahsisi eksik; semantik sözleşme ve hata etkisi öncüleri mevcut. [Makale](https://arxiv.org/abs/2606.09537) |
| LeDRL (Guo vd., Mayıs/Haziran) | Ağ durumu LLM'ye gidiyor, attention/DRL; simülasyon ve Jetson prototipi | Yazarlar başarı artışı >%17 raporluyor. Bizde çıkarıcı yalnız metni görüyor; testbed yok. [Makale](https://arxiv.org/abs/2605.05727v2) |
| Jev / EdgeIntent (Li vd., Eylül) | 8.280 sentetik İngilizce istek, kör LLM doğrulaması, 4–8 alan, canlı OCR | 33 koşulda en hızlı LLM'ye göre medyan karar gecikmesinde %22,7–64,5 düşüş. Türkçe insan hakemli referansımız farklı kanıt türü, ama 59 çok küçük. [Makale](https://arxiv.org/html/2609.22753v2) |
| COMLLM (Nisan/Ağustos) | Sayısal ağ durumundan doğrudan eylem, SFT ve GRPO | Offloading ödülüyle LLM eğitimi genel fikri mevcut. [Makale](https://arxiv.org/html/2604.07148v2) |
| When Do LLM Agents Help? (Ağustos) | 60 × 200 görev, güçlü zamanlayıcı ve LLM etkisi | Uygun koşul ve güçlü baseline ile katkı ayrıştırma mevcut. [Makale](https://arxiv.org/html/2608.19557) |
| Privacy-aware MARL (Rafid vd., 19 Kasım) | Kişiye göre gizlilik, AWAC/PPO, kısmi offloading oranı ve hedef, simülasyon | Gizlilik ve PPO bileşimi önceden çalışılmış. Bizim izinler açık metin kısıtları. [Makale](https://arxiv.org/abs/2611.25800) |
| UGQP (Yu vd., 28 Ekim, Scientific Reports) | DAG-GNN + MaskablePPO, kuyruk, risk/izin ve çok aşamalı LLM-agent işleri; Qwen3/vLLM prototipi | 5 seed/9 yöntem, kendi proxy joint başarı %51,75 ± 0,90; DTODRL-joint'e +4,60 puan. Grafik, maske ve iş akışı katkısı tek başına yeterli değil. [Yayıncı](https://doi.org/10.1038/s41598-026-78117-w) |
| Deadline-Aware LLM-Assisted Offloading (Shafaie vd., **10 Aralık 2026**) | Qwen3-4B ile doğrudan hedef kararı, oracle SFT, zaman aşımı/Greedy fallback, 5–20 kullanıcı/3–10 edge | Seçilmiş 15 kullanıcı/5 edge koşulunda ortalama kontrol 303,79 ms, p95 408,54 ms. Yüksek yükte 300 ms kontrol bütçesinde yaklaşık %20 zamanında cevap. Canlı gecikme ve fallback artık açık bir yakın öncül. [Makale](https://arxiv.org/html/2612.17007v1) |
| Intent Engine (Islam/Calheiros, 2026) | 716 testbed-türevi intent/SLO kayıt, doğrulamalı çıkarım | GPT-4.1 mini ile F1 0,941; kendi placement hata oranı %30,8 → %2,1. Bizim çıkarım-doğrulama fikrine yakın. [Makale](https://arxiv.org/abs/2608.20388) |
| Semantic-aware resource orchestration (Applied Soft Computing, Ocak 2027 sayısı) | Metinsel çok kaynaklı girdi, doğal dil ve kısıtlı optimizasyon | Yayıncıda özeti ve DOI mevcut. Tam mekanizma/çevrimiçi yayın tarihi teyidi açık, yenilik iddiamız için yakın kayıt. [Yayıncı](https://doi.org/10.1016/j.asoc.2026.116700) |

Önemli iki güncelleme. 4 Aralıkta yalnız ResearchGate'ten görülebilen UGQP'nin yayınevi sayfası bulundu. Yayınevinin erişilebilir özeti DAG, maskeli PPO, mahremiyet/risk ve kuyruk durumuyla yönlendirmenin zaten yapıldığını doğruluyor. Koşullu izin mekanizmasının bütün ayrıntıları tam metinden denetlenmeli. 10 Aralık yayını ise zaman bütçesi, geciken LLM cevabının atılması ve Greedy fallback ile gerçek zamanlı kontrolü ele alıyor. Bizim çalışma metin gereksinimi çıkarıyor, onların LLM'si sayısal durumdan eylem çıkarıyor. Buna rağmen zaman ölçümü/fallback tek başına özgünlük sayılmayacak. [UGQP](https://www.nature.com/articles/s41598-026-78117-w), [Deadline-Aware](https://arxiv.org/html/2612.17007v1).

STEPS'in 4 Aralık raporunda incelenmiş v4 bağlantısı bu taramada açılmadı; erişilebilen arXiv kaydı v2 gösterdi. Önceki sürüm inceleme kaydını koruyup kesin güncel sürüm iddiasını sınırlandırıyoruz. Çok yeni çalışmaların bir bölümü hakemli olmayan ön baskılar. Yeni taramada tüm koşullu veri-durumu yöntemlerinin tüketildiği iddia edilemez.

### Aynı ortamda yapılması gereken sayısal benchmark

Bugünkü ölçüm kendi baseline'larımızı kapsıyor. Doğrudan literatür benchmark'ı için STEPS'in sözleşmeli hedef/tahsis çözümünü, LeDRL gibi aynı problemde uygulanabilen bir öğrenen rakibi, UGQP benzeri iş akışı durumunu gören politikayı ve küçük örneklerde MILP/DP sınırını ortak kapasite modeline uyarlamak gerekir. Aynı görev/iz/topoloji, aynı bilgi ve eylemler, aynı son tarih bütçesi, aynı eğitim ve fiziksel olay seed'leri, aynı başarı/ihlal tanımı kullanılmalı. Orijinal yayınların kendi yüzdeleri yalnız kaynak içi sonuç olarak raporlanmalı.

## 7. Katkı, çözülmemiş noktalar ve tez önerisi

Bugünkü savunulabilir katkı bir deneysel yöntem ve bulgu çiftidir. Türkçe semantik gereksinim arayüzüne farklı çıkarıcılar bağlayan, model hatasını etkin sözleşmeye yansıyan hatadan ayıran, ortak fizik/insan referansıyla eşleştirilmiş deney yapan bir altyapı geliştirdik. Bu altyapıda gereksinim bilgisi başarıyı yaklaşık 9,6–9,8 puan artırdı. Küçük modellerin karmaşık LLM kadar iyi karar girdisi üretebildiğini ve güçlü Greedy'nin PPO'nun büyük kısmını yakaladığını gösterdik. Kısa ve düzenli metinler için yüksek F1 ve büyük model kullanımı, karar faydası garantisi oluşturmuyor.

Ana yöntem katkısı için en somut aday, **koşullu izinleri ve iş akışı aşamalarını yürütme durumuna derleyen, hedef ve gerçek CPU tahsisini ortak kapasite altında seçen modelden bağımsız mimari**. Örnek olarak ham görüntüyü cihazda tut, doğrulanmış veri dönüştürme aşaması başarıyla biterse yalnız izinli çıktı buluta gidebilir, bütün iş 500 ms içinde bitmeli. Bugünkü sabit `allowed_tiers` bu değişen izni ifade edemiyor. Öneri aşama, bağımlılık, veri durumu, koşul ve ortak deadline'ı bir gereksinim şemasına alır. Durum makinesi geçerli eylem maskesini günceller. Eylem (hazır aşama, hedef, CPU payı); payların toplamı aynı sunucunun kapasitesini aşamaz. Dönüşüm doğrulanmazsa çıktı izinli duruma geçmez. Görevin toplam başarı ölçümü bütün akışı kapsar. Bu yöntem henüz uygulanmadı ve özgünlüğü tam öncül denetimine bağlı.

UGQP, DAFML, STEPS, doğal dilde biçimsel kural çıkarımı ve safe RL shielding nedeniyle yalnız DAG, GNN, izin kuralı veya kaynak tahsisi eklemek yeterli olmayacak. Sınanabilir dar mekanizma doğal dilden gelen **koşullu veri durumu değişiminin** ortak kaynak ve aşama seçimine bağlanmasıdır. Statik katı maskede fırsat kaybını, statik gevşek maskede gerçek ihlali, durum makinesiyle her ikisini ölç. Güçlü optimal/Greedy rakiplerin de doğru durum ve izin bilgisi olsun. Maskesiz ceza PPO ve durumu görüp maske kullanmayan PPO ile maske etkisini ayır. Basit işlerde ilave işlem yükünü de ölç.

| Açık problem | Bir sonraki kontrol |
|---|---|
| Kaynak tahsisi yok | CPU tahsis adımları ve kapasite korunumu; işlem süresi iş yükü/ayrılmış hız ile gerçekten değişmeli. Birden çok hazır iş ve ortak kaynak çekişmesi eklenmeli. |
| PPO–Greedy farkı küçük | Ödül-başarı uyumu, uzun vadeli bağımlılık, yük ve ufuk çeşitliliği, küçük oracle'da gerçek optimalite farkı. |
| LLM–küçük model farkı yok | Etkin sözleşme çeşitliliği, koşullar/negasyon/çelişki, aynı insanlı bağımsız test, kritik hatalar; yeni QLoRA eğitim ayarını yalnız geliştime ile seç. |
| Kalibrasyon ve canlı maliyet | Yeni modellerin güvenini ayrı kalibrasyon setinde değerlendirme; cold/warm/cache ve gecikme/enerji dahil uçtan uca ölçüm. |
| Etiketleme ve genelleme | Mevcut 960 kayıt iş planını gözden geçir, 2 etiketleyici + hakem, kappa/alpha ve alan bazlı hata/çekimserlik. Önceden görülmemiş final test. |
| Özgünlük | UGQP tam metni, koşullu veri gizliliği, veri akışı izinleri, ortak CPU tahsisi ve iş akışı zamanlayıcılarında en yakın yöntemi belirle. |

Alternatif yönler de masada. Türkçe iki insanlı/hakemli benchmark, kanıt/çekimserlik ve bağımsız politika metniyle veri katkısı olabilir. Politika–istek çelişkisi ve yetkisiz izin genişletme örnekleri ek alt küme olabilir. Belirsiz istekte soru sorma seçeneği, milisaniyelik görev süresinde insan yanıtı gerçekçi değilse zayıf ana yöntem adayıdır. Qwen çağrı yönlendirmesi önceki görüşmede ana tez katkısı olarak elenmişti. Yeni yayımlanan deadline-aware çalışma da bu geniş fikrin yakın öncülüdür.

## 8. Danışmanlarla karara bağlanacak konular

- Tezin ana yenilik hipotezi koşullu/aşamalı veri durumu + hedef/CPU tahsisi olsun mu? Yakın UGQP/STEPS öncülleri altında hangi mekanizma ayırt edici ve uygulanabilir?
- CPU tahsisi ilk prototip için yeterli mi, bant genişliği de ayrı eylem değişkeni olmalı mı? Tek kaynak cihaz yerine kaç eşzamanlı kullanıcı/iş gerekli?
- Güçlü Greedy ve küçük MILP/DP rakip şartı, PPO'nun özellikle gelecekteki kaynak çekişmesinde değer gösterme hipotezi için yeterli mi?
- İnsan etiketleme kapasitesi ne? 960 planı tamamlanabilir mi, koşullu iş akışı şemasına geçilecekse yeni pilot ve bağımsız test nasıl tasarlanmalı?
- Makale rotası mevcut değerlendirme/negatif bulgu ağırlıklı çalışma mı, Türkçe veri benchmark'ı mı, yoksa yeni yöntemin sonucu beklenerek tek yöntem makalesi mi? Hedef dergiye göre format ve deney eşiği nasıl değişecek?
- LLM katmanı için canlı çıkarım ve gerçek sistem doğrulaması hangi ölçekte bekleniyor? Önbelleksiz istek ile önceden hazırlanmış sözleşme için ayrı SLO tanımı uygun mu?

Önerilen ilk görüşme akışı. Hedef → mimari → veri → ölçülen bulgu → neden ek üstünlük yok → yakın yayınlar → tez ve makale için iki somut karar. İkinci danışmana sunulacak makale taslağı, eldeki çalışmayı değerlendirme ve ön bulgular makalesi olarak çerçeveliyor; dinamik tahsis ve yeni yöntem tamamlanana kadar sonuç olarak yazmıyor. Yayın hedefi seçilince LaTeX şablonu ve bağımsız nihai deneyler tamamlanmalı.

## 9. Kanıt dosyaları ve tekrar başlama

- [4 Aralık kapsamlı danışman raporu](../../TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.md), [resmî kapsam](../../configs/registered_thesis_scope.v1.json), [görev listesi](../../task.md)
- [Güncel semantik deney raporu](../../phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md), [ortak offloading raporu](../../phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md)
- [Semantik karşılaştırma CSV](../../data/semantic_benchmark/expanded_v2/annotation/preflight/model_results/comparison.preflight.v1.csv), [sistem karşılaştırma JSON](../../data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/comparison.paired_20261202.json), [etkin girdi denetimi](../../data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/contribution_readiness.20261204.json)
- [Tarihsel veri/yöntem denetimi](../../phase_reports/SEMANTIC_DATA_AND_METHOD_AUDIT_2026_11_27.md), [hipotez kararları](../../phase_reports/HYPOTHESIS_DECISIONS_V2.md), [genelleme](../../phase_reports/PHASE_7_GENERALIZATION_RESULTS.md), [yeniden üretilebilirlik](../../REPRODUCIBILITY.md)

Bu belge 25 Aralıkta kayıtlı kanıtlardan ve yenilenen literatür taramasından hazırlanmıştır. Yeni eğitim, simülasyon, etiketleme veya canlı ölçüm başlatılmadı.

## 10. 25 Aralık yöntem kararı ve hangi bilgisayarda devam edeceğiz?

Görüşme öncesinde yöntem yönünü belirleme kararı verildi. Ana hipotez doğal dildeki koşula bağlı veri aktarım iznini çalışma zamanı durumuna derleyen, doğrulama başarısızlığı halinde izni açmayan ve hazır aşama/hedef/CPU payını ortak kapasite altında seçen sistemin gerçek iş akışı başarısını iyileştirebilmesidir. Önemli bir daraltma, literatürde gizlilik dönüşümü veya DAG üzerinde yerleşimin zaten mevcut olmasıdır. 2019 tarihli **Task scheduling on hybrid clouds using anonymization** patentinde DAG ve özel/açık cloud arasına anonimleştirme yerleştirilmesi; Lachner vd. 2021 çalışmasında edge yüz anonimleştirme iş hattı; 2016 Information Flow Audit for PaaS Clouds çalışmasında başarılı dönüşümle güvenlik bağlamı değiştirilmesi; 2023 SecFaaS2Fog çalışmasında bilgi akışına dayalı güvenli yerleşim bulunuyor. Bu nedenle ana bilimsel soru, koşullu doğal dil sözleşmesinin açık doğrulama durumuna derlenmesi, doğrulama belirsizliği altında çevrimiçi kaynak seçimi ve bu mekanizmanın eşit bilgiyle rakipler karşısında ölçülmesidir. [Patent](https://patents.google.com/patent/US10242209B2/en), [Lachner vd.](https://www.cs.bme.hu/~mann/publications/EAI-2021/Lachner_Mann_Dustdar_EAI_2021.pdf), [IFC Audit](https://tfjmp.org/publications/2016/ic2e.pdf), [SecFaaS2Fog](https://www.mdpi.com/2079-9292/12/6/1332).

| Adım | Makine | Kabul ölçütü |
|---|---|---|
| 1. CPU tahsisli küçük fizik prototipi | Ev/CPU | İş yükünün ayrılmış hıza bağlı süresi değişir; eşzamanlı işlerin tahsisleri kapasiteyi aşamaz. |
| 2. Koşullu sözleşme ve durum geçişi | Ev/CPU | Ham/verifiye/başarısız veri durumu; yalnız doğrulanmış geçiş izin açar; hatalı ve eksik doğrulama açıkça test edilir. |
| 3. Küçük kesin çözüm ve koşulu bilen Greedy | Ev/CPU | Aynı bilgi ve kaynakla fırsat/ihlal/kazanç ayrıştırılır; statik katı ve gevşek kontroller ayrı. |
| 4. PPO prototip ve büyüyen yük | Ev/CPU | Ortak fizik; maskeli ve ceza tabanlı koşullar, beş seed planı, gerçek başarı/enerji/gecikme/ihlal. |
| 5. Yeni koşullu metin şeması ve insan pilotu | Ev/CPU + insan | Düzenli ve doğal ifadeler, iki bağımsız etiketleyici/hakem, grup ayrımlı veri, ayrı bağımsız test. |
| 6. Çıkarıcıları ortak yeni şemaya eğit/ölç | Quadro özellikle Qwen için | Mevcut modelin yeni şemaya zero-shot davranışı ve yeni adaptör kontrollü; TF-IDF/E5 dahil. |
| 7. Son uçtan uca deney | CPU + Quadro | Kaydı alınmış tahminleri aynı senaryoda kullan; canlı çıkarım maliyeti ayrıca dahil edilir. |

Evdeki aktif Python ortamı PyTorch 2.15.0+cpu ve `cuda.is_available() = False` döndürüyor. Mevcut 59 görevin Qwen/E5 tahminleri ve sonuçları depoda bulunuyor. Yeni Qwen eğitimi veya yeniden canlı ölçüm gerektiğinde Quadro RTX 4000 8 GB makinesine geçilecek. Daha önce 2 Aralıkta orada QLoRA 6,39 GiB tepe ayrılmış bellekle tamamlandı. Tam adaptörün kayıtlı yolu `models/adapters/Qwen3-8B_semantic_expanded_v2_4bit_preflight_full_20261202/`; taban model snapshot'ı `b968826d9c46dd6066d109eabc6255188de91218`. Evde adaptör dizini mevcut görünmüyor. Yeni şema eski sekiz alan adapter'ının doğrudan aynı çıktıyı vereceğini varsayamaz. Quadro'ya geçmeden önce şema ve fiziksel prototip netleşebilir. Her aşamada önce eski kayıtlar korunur; yeni koşul için ayrı sonuç alanı kullanılır.
