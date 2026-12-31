# Tez danışman görüşmesi · 31 Aralık 2026

Ana sunum 1–42. slaytları kapsıyor. Eklerde yöntem ayrıntılarına, önceki deneylere ve kaynaklara ulaşabilirsiniz. Her bölümde önce görselin veya tablonun ana fikrini, ardından konuşma metnimi verdim. 9–13. slaytlarda aynı kamera isteğinin üç katmanda nasıl işlendiğini izleyebilirsiniz.

- [Giriş ve motivasyon](#bolum-1) · 1–4
- [Literatür ve araştırma sorusu](#bolum-2) · 5–8
- [Önerilen mimari](#bolum-3) · 9–16
- [Veri ve deney tasarımı](#bolum-4) · 17–21
- [Eğitim ve model seçimi](#bolum-5) · 22–29
- [Bağımsız değerlendirme](#bolum-6) · 30–35
- [Mimari ablation](#bolum-7) · 36–38
- [Sonuç ve gelecek çalışmalar](#bolum-8) · 39–42
- [Ek A · Model ve eğitim ayrıntıları](#bolum-9) · 43–54
- [Ek B · Development deneyleri](#bolum-10) · 55–65
- [Ek C · İstatistik ve sorular](#bolum-11) · 66–70
- [Ek D · Kaynakça ve kayıtlar](#bolum-12) · 71–77

<a id="bolum-1"></a>

# 01 · Giriş ve motivasyon

## 01 · Tez ilerleme görüşmesi | Yüksek lisans tezi
Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi

> Aynı görev, hangi koşul sağlandığında cihazın dışına çıkabilir?

Hocam, bu soruyu bir kamera görüntüsü üzerinden anlatmak istiyorum. Görüntüyü işleyecek en hızlı sunucuyu bulabilirim. Ancak görüntüdeki kişilerin kimlikleri görünüyorsa kullanıcı verinin cihazdan çıkmasını sınırlandırabilir. Tezimde önce bu koşulu metinden çıkarmayı, ardından koşulun sağlandığı anda işlem yerini ve CPU payını seçmeyi araştırıyorum.

## 02 · Navigation | Sunumun akışı
> Bölüm adına tıklayarak ilgili slayta, sağ üstteki İçindekiler bağlantısıyla buraya dönebilirsiniz.

Önce kamera örneğiyle problemi ve neden önemli olduğunu anlatacağım. Ardından literatürdeki çözümlerden hangi araştırma sorusuna ulaştığımı ve mimariyi nasıl geliştirdiğimi göstereceğim. Aynı isteği katmanlar boyunca izledikten sonra deney düzenine, eğitim sürecine ve bağımsız testlere geçeceğim. Son olarak hangi bileşenin ne kazandırdığını, sınırlılıkları ve sonraki deneyleri tartışacağım.

## 03 · Problem | Bir kamera kaydı ne zaman Edge’e gönderilebilir?
“Yüzleri cihazda gizle. Kontrol başarılı olursa görüntüyü Edge’e gönderebilirsin. Sonucu 500 ms içinde istiyorum.”

| Aşama | Verinin durumu | İzin verilen hedef |
| --- | --- | --- |
| Transform | Yüzleri cihazda gizliyorum. | Local |
| Verify | İşlemin sonucunu kontrol ediyorum. | Local |
| Compute | Kontrol başarılıysa iki seçenek açılıyor. | Local veya Edge |
| Compute | Kontrol başarısızsa görüntü cihazda kalıyor. | Local |

> Kontrol için geçen süre de 500 ms’lik bütçeden düşüyor.

Bu, karar mantığını göstermek için kurduğum bir örnek. İki Compute satırı aynı aşamanın olası iki sonucunu gösteriyor. Cloud izni verilmediği için iki durumda da kapalı. Kontrol başarılı olsa bile veri aktarımı uzun sürecekse Local daha iyi olabilir. Simülasyonda görüntü üzerinde gerçek bir yüz gizleme işlemi yapmıyorum. İşlem maliyetini ve doğrulama sonucunu modelliyorum.

## 04 · Motivation | Neden tek bir hedef seçmek yetmiyor?
| Karar | Kazanım | Karşılaştığım sınır |
| --- | --- | --- |
| Local execution | Ham veri cihazda kalır. | Uzun hesaplama deadline’ı aşabilir. |
| Edge / Cloud | Daha fazla CPU kullanılabilir. | Aktarım süre alır ve veri izni gerekebilir. |
| Wait | Boşalacak bir kaynağa erişim sağlar. | Beklenen süre de görev bütçesinden düşer. |

> Amacım, izinleri ve süre sınırını birlikte karşılayan iş akışlarının oranını artırmak.

Bir görüntüyü en hızlı sunucuya göndersem bile aktarım süresi kazanımı silebilir. Üstelik kayıttaki yüzler görünüyorsa o sunucuyu kullanma iznim henüz olmayabilir. Bu yüzden işlem yerini, ayrılan CPU payını ve bekleme kararını aynı iş akışı içinde ele aldım. Başarıyı ölçerken bütün aşamaların bitmesini ve gerçek izinlerle süre sınırının karşılanmasını aradım.

<a id="bolum-2"></a>

# 02 · Literatür ve araştırma sorusu

## 05 · Related work | Doğal dil ve kaynak seçimi literatürde nasıl birleşiyor?
| Çalışma | Yazarların çözümü | Benim çalışmama etkisi |
| --- | --- | --- |
| SecFaaS2Fog [1] | Bilgi akışı ve güvenlik kurallarıyla her işlev için uygun hedefleri belirliyor. | Birden çok aşama boyunca verinin nerede işlenebildiğini izliyorum. |
| STEPS [2] | İstekten bir contract çıkarıyor. Hedef, CPU ve bandwidth seçimini birlikte ele alıyor. | Kontrol sonrası açılan izinleri CPU seçimine bağlıyorum. |
| LeDRL [3] | LLM, görev ve ağ durumuna göre DRL’ye strateji öneriyor. | Qwen’e verdiğim rol, metindeki izinleri ve aşamaları çıkarmak. |

> [1] Electronics, 2023. [2] ve [3] 2026 tarihli arXiv sürümleri. Tam künyeler ve bağlantılar ekte.

Hocam, doğal dilden contract üretme fikrinin güçlü bir öncülü var. Qi ve arkadaşları STEPS’te kaynak kararını bir potential game ile çözüyor. Guo ve arkadaşları LeDRL’de karar politikasına yön veriyor. Bu nedenle katkımı, kontrol sonucu değiştiğinde hangi eylemlerin açıldığı ve yanlış onayın neye mal olduğu üzerinden sınadım.

## 06 · Related work | Güncel çalışmalar hangi ölçümleri gerektiriyor?
| Çalışma | Çözüm | Deneyime yansıması |
| --- | --- | --- |
| Jev / EdgeIntent [4] | Aynı validator ve scheduler ile farklı dil modellerinin karar süresini karşılaştırıyor. | Karar süresi ve metin doğruluğu ayrı ölçütler. |
| UGQP [5] | Workflow bağımlılıklarını, kuyrukları ve riski birlikte izleyerek PPO ile hedef seçiyor. | Yoğun yük ve kısa süre grubunu ayrıca raporladım. |
| Shafaie ve ark. [6] | LLM karar süresini izliyor. Yanıt geç kalırsa yedek yöntemi çalıştırıyor. | Canlı karar maliyetini Future Work’e ayırdım. |

> [4] Eylül 2026, arXiv. [5] Scientific Reports, 2026. [6] 10 Aralık 2026, arXiv.

Bu çalışmalardaki başarı yüzdelerini kendi tablomun yanına koymadım. Örneğin UGQP bir LLM-agent workflow için kaliteyi bir proxy ile ölçüyor. Benim başarı tanımımda izin ihlali olan görev başarısız sayılıyor. Ortak bir deney için aynı iş yükünü, yetkileri, CPU seçeneklerini ve süre bütçesini kullanmam gerekiyor.

## 07 · Research gap | Doğrulama, izin verilen işlem yerini nasıl değiştiriyor?
| Literatürden aldığım fikir | Tezimde sorduğum soru |
| --- | --- |
| Semantic contract [2] | İzinler bir görevin aşamaları arasında değişirse ne olur? |
| Güvenli yerleştirme [1] | Ajan hatalı bir onay gördüğünde gerçek ihlali nasıl sayarım? |
| DRL ile kaynak seçimi [3, 5] | O anda izinli hedeflerden hangisi, hangi CPU payıyla seçilmeli? |

> Katkı önerim, doğrulama sonucuna bağlı izinleri her kararda kullanılabilen bir Action Mask’e dönüştürmek.

İlk tasarımımda bir istek için sabit bir hedef kümesi çıkarıyordum. Kamera örneğinde bu yaklaşım beni iki uçtan birine götürüyordu. Ya Edge’i sürekli kapatacaktım ya da kontrol başarısız olsa bile kullanılabilir gösterecektim. Bu nedenle başlangıç ve doğrulama sonrası izinleri ayrı sakladım. Aynı PPO ağırlıklarıyla iki sabit kuralı da deneyerek bu tercihin sonucunu ölçtüm. İncelediğim yayınlarla karşılaştırma yöntem düzeyinde. Sayısal kıyası kendi simülatörümde aynı koşulları paylaşan yöntemler arasında yaptım.

## 08 · Research path | Sabit izinlerden çok aşamalı görevlere nasıl geçtim?
| Aşama | Ne denedim? | Sonraki adımı ne belirledi? |
| --- | --- | --- |
| İlk prototip | Metinden tek bir hedef kümesi çıkardım. | İşlem sonrası izin değişimini temsil edemedim. |
| Workflow | Transform, Verify ve Compute adımlarını ayırdım. | Hangi durumda hangi hedef açılacak? |
| Kaynak paylaşımı | CPU payını ve Wait seçeneğini ekledim. | Yoğun yükte aynı kaynağa talep arttı. |
| Ortak deney | Ajanları eğittim ve Qwen çıktılarını bağladım. | Semantik hata ile karar hatasını ayırdım. |

> İlk prototiplerden sonra topolojiyi sabitleyip aynı görevlerle kontrollü karşılaştırmalara geçtim.

Başlangıçta görev metninden çıkarılan kısıtları tek bir offloading kararına bağlıyordum. Dar kapsamlı ilk denemelerde farklı metin modelleri aynı karar girdisini üretebildi. Bu nedenle daha büyük bir dil modeli seçmenin tek başına ne kazandırdığını göstermek zordu. Veri durumunun görev sırasında değiştiği örnekleri ele aldığımda hem semantik çıkarım hem kaynak tahsisi için ölçülebilir bir soru ortaya çıktı. İlk CPU ve izin deneylerinin sonuçlarını eski koşullarıyla eklerde verdim. Bu denemelerden sonra metni yorumlama, karar verme ve uygulama işlerini üç ayrı katmanda topladım.

<a id="bolum-3"></a>

# 03 · Önerilen mimari

## 09 · System design | Bir istek nasıl yürütme kararına dönüşüyor?
![Semantic Layer, Control Layer ve Execution Layer arasındaki veri ve karar akışı](../advisor_assets/mec_semantik_mimari.png)

> İsteği bir kez yorumluyorum. Görev ilerledikçe kararları güncel izinlere ve kaynaklara göre yeniliyorum.

Hocam, başta verdiğim 500 ms’lik kamera örneğine dönmek istiyorum. Mimaride üç ayrı soruyu ele aldım. Semantic Layer kullanıcı hangi koşullara izin veriyor sorusunu yanıtlıyor. Control Layer o anda hangi kararın alınacağını belirliyor. Execution Layer ise bu kararı simülasyonda uygulayıp sonucu bildiriyor. Şekildeki dönüş oku önemli. Bir aşama bittiğinde kalan süre ve izinler değişebiliyor. Bu nedenle aynı görev için birden fazla karar anı var. Şimdi bu üç katmanın sorumluluğunu tek tek, ardından birbirlerine hangi sırayla bilgi verdiklerini göstereceğim.

## 10 · Semantic Layer | Kullanıcının koşulunu nasıl temsil ediyorum?
| Bileşen | İşlev | Kamera örneği |
| --- | --- | --- |
| Task request | Kullanıcı süreyi ve verinin hangi koşulda cihazdan çıkabileceğini söylüyor. | “Yüzleri cihazda gizle. Onaydan sonra Edge’e gönderebilirsin. Süre 500 ms.” |
| Qwen3-8B + QLoRA | Metinden aşamaları, süreyi ve iki ayrı izin kümesini çıkarıyor. | Transform → Verify → Compute |
| Contract Validator | Çıktıyı metindeki açık izinlerle ve sözleşme şemasıyla karşılaştırıyor. | Önce Device, onaydan sonra Device veya Edge. |
| Workflow contract | Deadline · 500 ms | Cloud her aşamada kapalı. |

> Contract Validator, kullanıcının neye izin verdiğini kontrol ediyor. Görüntüyü incelemiyor.

Örnekteki kullanıcı sonucu 500 ms içinde istiyor ve görüntünün ancak yüzler gizlendikten ve kontrol başarılı olduktan sonra Edge’e gönderilmesine izin veriyor. Qwen3-8B’yi 4-bit QLoRA ile bu bilgileri Türkçe metinden çıkaracak şekilde eğittim [7]. Eğitimde rank 8 ve bir epoch kullandım. Modelin çıkardığı stage plan, base tiers, verified tiers ve deadline alanlarını bir arada tutuyorum. Contract Validator açık bir yasakla çelişen izni kaldırabiliyor. Geçersiz veya desteklenmeyen bir isteği yürütmeye almıyorum. Bu aşamada yalnızca izin kuralını biliyorum. Koşulun gerçekleşip gerçekleşmediği görev çalışırken belli olacak.

## 11 · Control Layer | Hangi seçenekler ne zaman açılıyor?
| Bileşen | İşlev | Kamera örneği |
| --- | --- | --- |
| Runtime state | Gözlenen onayı, sözleşmeyi, boş CPU paylarını ve kalan süreyi birlikte değerlendiriyorum. | Onay yoksa Compute yalnızca Device üzerinde çalışabilir. |
| Action Mask | İzni veya yeterli boş kapasitesi olmayan işlem seçeneklerini eliyorum. | Onay gelirse boş kapasitesi olan Edge de seçilebilir. |
| Policy | Geçerli seçenekler arasından görev, hedef ve CPU payı seçiyorum. | Edge için 1 veya 2 CPU slice seçimi boş kapasiteye bağlı. |
| Scheduling action | Dispatch · Wait · Reject | Wait seçilirse bir sonraki olayda karar yenilenir. |

> Edge’e izin verilse bile aktarım uzun sürecekse ajan cihazda çalışmayı seçebilir.

Burada izin ile kararı ayırıyorum. Transform ve Verify aşamaları bu örnekte cihazda çalışıyor. Verify tamamlandığında simülatörün bildirdiği sonuca bakıyorum. Onay gelirse Compute aşaması için Device ve Edge değerlendirilebiliyor. İzin tek başına yetmiyor. Örneğin Edge’de bir CPU slice boşsa iki slice isteyen eylem maskede kapalı kalıyor. Maskable PPO veya Double DQN geçerli eylemleri değerlendiriyor [8, 9]. Greedy’yi de karşılaştırma için aynı koşullarda çalıştırdım. Bu yöntemlerden her deneyde yalnızca biri karar veriyor. Sonraki bir olay varsa Wait, hazır bir görev için Reject de mümkün. Şimdi bu kararın sonucunun sisteme nasıl geri döndüğünü göstereceğim.

## 12 · Execution Layer | Seçilen kararın sonucunu nasıl ölçüyorum?
| Bileşen | İşlev | Kamera örneği |
| --- | --- | --- |
| MEC simulator | Seçilen hedefte CPU ayırıyor, aktarım ve işlem süresini hesaplıyor. | Transform ve Verify süreleri 500 ms’den düşülüyor. |
| Event feedback | Bir aşama bitince zamanı, kaynakları ve gözlenen sonucu güncelliyor. | Verify sonucu bir sonraki Action Mask’i değiştiriyor. |
| Workflow outcome | Tamamlanma süresini, cihaz enerjisini ve gerçek izin ihlalini kaydediyor. | Yanlış onayla Edge’e giden görüntü ihlal sayılıyor. |
| Sonraki adım | Aşama kaldıysa Control Layer’a dön. | Görev bittiyse başarıyı ve maliyeti kaydet. |

> Simülatörün ajana bildirdiği onay ile gerçek izin durumunu ayrı tutuyorum.

Bu katmanda fiziksel cihazları ve ağ bağlantılarını simüle ediyorum. Kamera örneğinde gerçek bir görüntüyü anonimleştirmiyorum. Dönüşümün süresini, başarılı olup olmadığını ve ajana ulaşan kontrol sonucunu modelliyorum. Bu sayede yanlış onayı da inceleyebiliyorum. Örneğin gizleme başarısız olduğu hâlde onay gelirse ajan Edge’i kullanılabilir görebilir. Görüntüyü oraya gönderirse görev 500 ms içinde bitse bile ihlal kaydediyorum ve başarısız sayıyorum. Henüz tamamlanmamış görevlerde güncel durumu yeniden karar katmanına iletiyorum.

## 13 · Event sequence | Kamera görevi üç katman arasında nasıl ilerliyor?
| Sıra | Katman | Olay | Sonraki adım |
| --- | --- | --- | --- |
| 1 | Semantic Layer | İsteği yorumla | 500 ms ve koşullu Edge iznini kaydet. |
| 2 | Control Layer | Hazırlığı planla | Transform ve Verify için tek izinli hedef cihaz. |
| 3 | Execution Layer | Cihazda işle | Kalan süreyi güncelle ve Verify sonucunu bildir. |
| 4 | Control Layer | Action Mask’i yenile | Onay varsa Edge’i kapasiteye göre aç. |
| 5 | Control Layer | Compute için karar ver | Örneğin Edge’de 1 CPU slice ayır. |
| 6 | Execution Layer | Sonucu değerlendir | Aktarım ve işlemden sonra süreyi ve gerçek izni kontrol et. |

> Onay gelmezse 4. adımda Edge kapalı kalır. Ajan 5. adımda Edge’i seçemez.

Burada bir örnek akışı zaman sırasıyla gösteriyorum. İlk adımda metni bir kez yorumladım. Hazırlık sırasında Transform ve Verify için ayrı kararlar veriliyor. İkisi de yalnızca cihazda çalışabildiği için bu iki karar ve yürütme döngüsünü şekilde birlikte gösterdim. Şimdi onay geldiğini ve Edge’de en az bir payın boş olduğunu varsayalım. Ajanın Edge’de tek pay seçtiği olası bir yolu izliyorum. Bu, karar mantığını açıklayan temsili bir örnek. Onay gelmeseydi Edge kapalı kalacaktı. Bekleme seçilseydi bir sonraki olayda güncel durumla tekrar karar verecektim. Şimdi bu kararların verildiği fiziksel ortamı ve CPU payının hesaplama süresine etkisini göstereceğim.

## 14 · Simulation topology | Görevler nerede çalışıyor?
![Device / Edge / Cloud topology](../advisor_assets/mec_topoloji_50_5_1.png)

> 50 cihaz, 5 Edge server ve 1 Cloud instance kullandım. Şekilde yalnızca en yakın Edge bağlantılarını gösterdim.

Bir önceki örnekte tek bir kamera görevini izledik. Simülasyonda ise aynı kaynakları paylaşan 50 cihaz var. Her on cihazın yakın olduğu bir Edge var. Yakın bağlantıyı 50–200, diğerlerini 10–100 Mbit/s aralığından örnekliyorum. Cloud yolunda ayrıca 100–1.000 Mbit/s backhaul ve tek yönde 5–25 ms ek gecikme var. Bu değerler simülasyon varsayımları. GHz işlemci saat hızını, Mbit/s veri aktarım hızını gösteriyor. Radyo taşıyıcı frekansı bu modelde yer almıyor.

## 15 · Resource example | Aynı Edge sunucusunu iki görev nasıl paylaşır?
| Seçenek | Görev başına CPU | 510 Mcycle için hesaplama |
| --- | --- | --- |
| Fixed CPU | 1 slice · 5,1 Gcycle/s | 100 ms |
| Dynamic CPU · yarım | 1 slice · 5,1 Gcycle/s | 100 ms |
| Dynamic CPU · tam | 2 slice · 10,2 Gcycle/s | 50 ms |

> Tam pay bir işi hızlandırır. Yarım pay ikinci bir işe kapasite bırakır.

Buradaki 510 Mcycle açıklama için seçtiğim bir iş yükü. Hesaplama süresini gerekli çevrim sayısını ayrılan CPU hızına bölerek buldum. Örnekteki 50 ve 100 ms yalnız hesaplama süreleri. Simülasyonda aktarım, bekleme ve diğer aşamalar da deadline bütçesini tüketiyor. Uzak işlem için CPU payını yanıt dönene kadar ayırıyorum. Hemen başlatılabilecek bir görev varken Wait seçersem saat bir sonraki varışa veya tamamlanma olayına ilerliyor. Hiçbir iş başlatılamıyorsa bu ilerleme zorunlu.

## 16 · MDP | State, action and reward
| Bileşen | Deneyde kullandığım bilgi veya karar |
| --- | --- |
| State | Kalan süre, işlem ve transfer maliyeti, izinler, boş CPU payı, kuyruk, cihaz enerji bütçesi |
| Action | Workflow + hedef + CPU payı veya Wait / Reject. Seçenekleri Action Mask sınırlar. |
| Device energy | CPU 0,9 W, Tx 0,5 W, Rx 0,3 W, idle 0,05 W (model varsayımı) |
| Workflow reward | S − 2V − I − 0,05(E/0,05) − 0,1(T/0,5) |

> S: success, V: violation, I: incomplete, E: device energy (J), T: latency (s).

Her iş akışının sonunda hesapladığım bu ödüle gözlenen ilerlemeye bağlı dispatch shaping ve kaynak/bekleme cezaları ekleniyor. Ana konfigürasyonda gamma 0,999, her eğitim için 65.536 adım, her yöntem için 5 seed, 32 teacher episode, 3 teacher epoch var. PPO imitation weight 0,1 ve DQN 3-step return kullanıyor. Buradaki formül terminal bileşenini gösteriyor. Tam uygulama `src/task_offloading/env/workflow.py` dosyasında. Eğitim verisi ayrı bir sabit metin tablosu yerine episode sırasında üretilen simülasyon durumları ve geçişlerden oluşuyor.

<a id="bolum-4"></a>

# 04 · Veri ve deney tasarımı

## 17 · Data design | Metinleri ve simülasyon deneylerini nasıl hazırladım?
| Veri | Kapsam | Kullanım |
| --- | --- | --- |
| QLoRA training | 37.216 metin · 84 şablon ailesi | Türkçe istek → contract |
| Development | 3.240 metin · 18 aile | Model ve kural geliştirme |
| Synthetic holdout | 6.480 metin · 27 aile | Yeni ifadeler ve yanlış kabul |
| DRL training | Her episode’da 100 görev | Kaynak ve eylem deneyimi |

> Qwen metinlerden öğrendi. PPO ve DQN simülatörde karar vererek deneyim topladı.

Önce izinleri, aşamaları ve süreyi belirleyip bunlara karşılık gelen Türkçe istekler ürettim. Hedef alanlar üretim sırasında bilindiği için etiketi otomatik elde ettim. QLoRA eğitiminde 12 uygulama alanı, holdout’ta 16 alan var. Şablon ailelerini böldüm. İnsan değerlendirmesi bu deney turunun kapsamı dışında kaldı. DRL eğitiminde görevlerin gelişini, ağ hızlarını, doğrulama olaylarını ve kaynak kullanımını simülatörde ürettim. Entegrasyon içinse her fiziksel görevin koşullarına karşılık gelen bir metin oluşturdum.

## 18 · Experiment design | Üç yöntemi ortak koşullarda karşılaştırdım
| Policy | Kararı nasıl veriyor? |
| --- | --- |
| Energy Greedy + Wait | Süresi en yakın işe öncelik veriyor. Deadline’a uygun daha düşük cihaz enerjili seçeneği tercih ediyor ve bekleyebiliyor. |
| Maskable PPO | Geçerli eylemler için bir olasılık dağılımı öğreniyor. |
| Double DQN | Geçerli eylemlerin gelecekte sağlayacağı toplam ödülü tahmin ediyor. |

> Üç karar yaklaşımı var. Bağımsız testte iki farklı Double DQN sürümünü ayrı satırlarda gösterdim.

Aynı iş yükünü, CPU kapasitesini, bağlantıları ve izinleri bütün yöntemlere verdim. Üç yaklaşımda da Wait mümkün. Greedy, süresi yakın işi seçip anlık maliyeti değerlendiriyor. Kaynak boşaldığında daha iyi bir seçenek öngörüyorsa o işi erteleyebiliyor. PPO ve DQN kararların ilerideki ödüllere etkisini eğitimde öğreniyor. Bir DRL ajanı ayrıca bir işi reddedebiliyor. Greedy için tek deterministik koşu, öğrenen sürümler için beş eğitim tekrarı kullandım.

## 19 · DRL algorithms | Maskable PPO ve Double DQN ne anlama geliyor?
| Policy | Algoritmanın özelliği | Offloading kararındaki karşılığı |
| --- | --- | --- |
| Maskable PPO | Action mask, geçersiz eylemleri policy seçiminden çıkarır. | İzin verilmeyen Edge veya Cloud ve tahsis edilemeyen CPU payları seçilemez. |
| Double DQN | Online network en iyi eylemi seçer, target network seçilen eylemin değerini hesaplar. | Offloading ve CPU kararlarının beklenen ödülünü daha dengeli tahmin etmeyi amaçlar. |

> Action mask her iki DRL ajanında da uygulanıyor. İzin kontrolü ajanın gözlediği verification sonucuna dayanıyor.

Hocam, Proximal Policy Optimization (PPO), hangi geçerli eylemin hangi olasılıkla seçileceğini öğrenen bir policy gradient algoritmasıdır. Maskable PPO’da o anda izin dışı veya fiziksel olarak uygulanamayan kararlar action mask ile eleniyor [8, 11]. Örneğin ham kamera verisine yalnızca Local izni verilmişse Edge ve Cloud seçimleri maskeleniyor. Verification onayından sonra sözleşmenin izin verdiği hedefler açılabiliyor. Hatalı onay varsa gerçek veri durumuna göre ihlal ortaya çıkabileceği için bu durumu ayrıca ölçüyorum.

Double DQN ise Deep Q-Network'ün bir geliştirmesi. Gelecekteki eylemi seçmek ve o eylemin beklenen ödül değerini hesaplamak için online network ve target network ayrı roller üstleniyor. Bu ayrım klasik Q-learning’de ortaya çıkabilen sistematik fazla değer tahminlerini azaltmayı amaçlıyor [9]. Benim DQN uygulamamda da yalnızca action mask ile izin verilen eylemler seçilebiliyor. Her iki ajan, aynı fiziksel simülasyon ve reward function üzerinde eğitiliyor.

## 20 · Evaluation sets | Hangi veri hangi soruyu yanıtlıyor?
| Aşama | Görev sayısı | Kullanım |
| --- | --- | --- |
| Validation | 4.200 | Eğitim sonu ölçümü ve checkpoint seçimi |
| Development | 37.800 | CL ve CL + HS karşılaştırması |
| Development preview | 4.200 ⊂ 37.800 | Tüm eğitim sürümlerini karşılaştırma |
| Integration pilot | 2.100 | İlk Qwen entegrasyonu |
| Independent test | 12.600 | Yeni fiziksel senaryolarda dört aday |
| Integration test | 4.200 ⊂ 12.600 | Aynı görevlerde üç contract koşulu |

> Alt kümeleri üst kümelerine eklemedim. Beş training seed aynı fiziksel görevleri tekrar değerlendiriyor.

Her episode 100 görev içeriyor. Altı deadline factor, yedi offered load ve üç verification koşulunun çarpımı 126 kombinasyon veriyor. Development’ta her kombinasyonu üç kez, nihai testte yeni seed ile bir kez çalıştırdım. Preview ve entegrasyon alt kümelerinde her yük ve süre çifti için bir verification koşulu seçtim, koşulları dönüşümlü dağıttım. Preview ile eşleştirilen development metinleri aynı fiziksel görevleri kullanıyor. Nihai 4.200 metin, yeni 12.600 görevin önceden seçtiğim 42 senaryosuna ait. Metinlerde sayıları normalize ederek önceki kümelerle birebir tekrar olmadığını kontrol ettim.

## 21 · Metrics | Bir görevi ne zaman başarılı saydım?
| Ölçüt | Nasıl hesapladım? |
| --- | --- |
| Joint Success | Tüm aşamalar tamamlandı, deadline ve gerçek izinler sağlandı. |
| Hard Success | Offered load ≥ 2,5 ve deadline factor ≤ 1,4 grubundaki başarı. |
| Violation | Gerçek yürütme iznini ihlal eden görevlerin tüm görevlere oranı. |
| Device Energy / Latency | Görev başına cihaz enerjisi (mJ) ve simüle edilen süre (ms). |
| Exact Contract Accuracy | Referansın tüm alanlarıyla eşleşen isteklerin oranı. |

> Zor grupta 12.600 görevin 2.700’ü, entegrasyondaki 4.200 görevin 900’ü yer alıyor.

Her görevi bir kez saydım. Reddedilen ya da süresinde bitmeyen görev de paydada kaldı. Varsa reliability ve accuracy eşiklerini de başarıya dahil ettim. Hard Success için görevleri sonuçlarına bakarak ayırmadım. Development incelemesinde belirlediğim yüksek yük ve kısa süre tanımını yeni testte korudum. İhlali, ajanın gördüğü onaydan bağımsız olarak simülatörün gerçek veri durumundan hesapladım. Qwen tahminlerini önceden üretip aynı isteklere tekrar uyguladığım için süreler simülasyon içindeki iş akışına ait.

<a id="bolum-5"></a>

# 05 · Eğitim ve model seçimi

## 22 · Curriculum Learning | Neden ve nasıl aşamalı eğitim uyguladım?
Yoğun görev yükü ve kısa deadline koşullarında ajanın doğru kararları keşfetmesini kolaylaştırmak istedim.

| Training stage | Ajan hangi koşullarla karşılaşır? | Öğrenme amacı | Training share |
| --- | --- | --- | --- |
| 1 — Low load | Görevler daha seyrek gelir. Tamamlamak için daha geniş süre vardır. | Uygun offloading hedefini, CPU payını ve Wait kararını keşfetmek. | ≈ %20 |
| 2 — Increasing load | Daha fazla görev aynı anda kaynak bekler. Kısa deadline’lar görülmeye başlar. | Kaynak rekabetinde CPU ve görev önceliğini yönetmek. | ≈ %20 |
| 3 — Full diversity | Çok yoğun gelişler ve çok kısa deadline’lar dahil bütün koşullar görülür. | Değişen iş yükü altında verimli kararlar öğrenmek. | ≈ %60 |

> Her episode 100 görev içeriyor. Ajanın eğitim ağırlıkları aşamalar arasında korunuyor.

Hocam, ilk deneylerde yoğun yük ve kısa deadline bir araya geldiğinde, PPO ve DQN’in başarısının belirgin biçimde düştüğünü gördüm. Eğitim sırasında başarısız olan bir görev negatif geri bildirim üretiyor. Ancak çok sayıda iş aynı anda kaynak beklerken, ajan hangi offloading veya CPU allocation kararının daha iyi olduğunu keşfetmekte zorlanabiliyor. Bengio ve arkadaşlarının Curriculum Learning yaklaşımından [10] hareketle eğitim zorluğunu aşamalı artırmayı denedim.

İlk aşamada görece düşük görev geliş yoğunluğu ve geniş deadline kullanıyorum. Ajanın izin verilen hedefleri, uygun CPU payını ve Wait seçeneğini deneyimlemesini amaçlıyorum. İkinci aşamada daha kısa deadline’lar ve yüksek görev geliş yoğunlukları da kullanılarak kaynak rekabeti artırılıyor. Üçüncü aşamada tüm yük ve deadline kombinasyonları eğitimde kullanılabiliyor. Her aşamada üç verification koşulu da örnekleniyor.

**Sayısal parametrelerin anlamı:** Offered load = 1 referans görev geliş hızını ifade ediyor. Değer 4 olduğunda görevlerin ortalama geliş aralığı referansın dörtte birine düşüyor. Yani aynı 100 görev, ortalama dört kat daha yoğun biçimde sisteme geliyor. Deadline factor = 1, görevin referans süre bütçesini ifade ediyor. Değer 3 olduğunda aynı referans sürenin üç katı ayrılıyor. Örneğin bir görevin referans süresi 100 ms ise, factor = 1 için yaklaşık 100 ms ve factor = 3 için yaklaşık 300 ms deadline oluşur. Gerçek senaryolarda görevlerin işlem ve transfer maliyetlerine göre bu süreler değişiyor.

Deneydeki teknik ayarları daha sonra tekrar üretmek için burada tutuyorum. Birinci aşamada offered load değerleri 0,3 / 0,5 / 1,0 / 1,5 ve deadline factor değerleri 1,8 / 2,5 / 3,0. Üç verification koşuluyla 36 farklı kombinasyon ortaya çıkıyor. İkinci aşamada load 0,5 / 1,0 / 1,5 / 2,5 / 3,0 ve deadline factor 1,15 / 1,4 / 1,8 / 2,5 / 3,0 değerlerinden örnekleniyor ve 75 kombinasyon oluşuyor. Son aşamada 7 yük seviyesi, 6 deadline katsayısı ve 3 verification koşulu ile 126 kombinasyon var. Her kombinasyondan farklı rastgele episode üretilebiliyor.

PPO ve DQN aynı eğitim planını kullanıyor. Toplam 65.536 environment step’lik bütçenin ilk yaklaşık %20’sini birinci, sonraki %20’sini ikinci ve kalan %60’ını üçüncü aşamaya ayırdım. Environment step, ajanın simülasyondaki bir eylemini ifade ediyor. Her episode 100 görev barındırıyor ve bir görevin birden çok aşaması veya bekleme kararı olabiliyor. 13.312 step sonunda ikinci koşul grubuna, 26.624 step sonunda üçüncü koşul grubuna geçiliyor ve 65.536 step sonunda eğitim bitiyor. Ajanı yeniden başlatmadan yeni episode’ların hangi koşullardan üretildiğini değiştiriyorum. Aşama geçişleri adım sayısına bağlı. Doğrulama performansının belirli bir eşiği aşması şartı kullanılmıyor. Ödül fonksiyonu ve 50 Device / 5 Edge / 1 Cloud kapasitesi sabit.

## 23 · Curriculum results | Aşamalı eğitim başarıyı nasıl etkiledi?
| Stage | Cumulative steps | Energy Greedy + Wait | PPO curriculum | PPO mixed | DQN curriculum | DQN mixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 13.312 | 71,55% | 72,71% | 41,48% | 72,79% | 71,93% |
| 2 | 26.624 | 71,55% | 72,26% | 71,21% | 70,36% | 70,62% |
| 3 | 65.536 | 71,55% | 76,19% | 76,21% | 65,71% | 71,07% |

> Tek eşleşmiş seed • Her aşama sonunda aynı 42 validation episode ve 4.200 görev.

Curriculum Learning’in kendi katkısını ölçmek için aynı PPO ve DQN yapılarını, bir de bütün zorlukları başlangıçtan itibaren gören Mixed Training kontrol grubuyla eğittim. Eğitim bütçeleri, model ayarları ve validation görevleri ortak. Validation seti her aşamada tüm yük ve deadline aralıklarını temsil ediyor. Böylece ilk aşamada yüksek başarı elde edilirse ajanın karma koşullarda da erken öğrenip öğrenmediğini görebiliyorum.

İlk aşamada Curriculum Learning uygulanan PPO %72,71’e ulaştı. Mixed Training ile eğitilen PPO %41,48’de kaldı. Yuvarlanmamış değerlerle aradaki fark +31,24 yüzde puan. Bu, PPO’nun daha az adımla etkili bir policy öğrenebildiğine dair pilot bulgu. Eğitim sonunda iki PPO arasındaki fark −0,02 puana indi. DQN’de Curriculum Learning’in eğitim sonu katkısı −5,36 puan oldu. Dolayısıyla bu düzenin PPO için erken öğrenmeyi hızlandırdığını söyleyebiliyorum. Genel başarıyı kalıcı olarak artırdığını iddia etmek için çoklu seed ve bağımsız test gerekiyor.

**Neden üçüncü aşamada Greedy değişmedi?** Greedy bir öğrenme aşamasından geçmiyor. Her ölçümde aynı Energy Greedy + Wait policy’sini, aynı 4.200 validation görevi üzerinde çalıştırıyorum. %71,55 değeri bu nedenle sabit.

**Bu tabloda %76,19 ile ana benchmark sonucundaki %73,67 neden farklı?** %76,19 tek seed’in 4.200 görevli validation ölçümü. %73,67 ise ayrı 37.800 görevli development benchmark’ta beş PPO seed’inin ortalaması.

Karşılaştırma kaynakları [Curriculum Training](../../artifacts/workflow_v1/hardware_network_100_stage_dev/stage_comparison_0.json), [Mixed Training](../../artifacts/workflow_v1/hardware_network_100_stage_control/stage_comparison_0.json) ve [Bengio et al., 2009](https://icml.cc/2009/papers/119.pdf).

## 24 · Training variants | Eğitim stratejilerini nasıl birleştirdim?
| Training strategy | Uygulama | Amaç |
| --- | --- | --- |
| Curriculum Learning (CL) | Üç aşamada düşük yükten tüm koşullara geçiş. | Erken öğrenmeyi kolaylaştırmak. |
| CL + Hard Sampling (HS) | Son aşamada %30 olasılıkla yüksek yük ve kısa deadline seçmek. | Ajanın zor koşullarla daha sık karşılaşmasını sağlamak. |
| CL + HS + Prioritized Level Replay (PLR) | Son aşamada %50 olasılıkla önceki senaryolara döndüm. Önceliği öğrenme sinyali ve son tekrardan geçen süre belirledi. | Öğrenme fırsatı olan senaryolara dönmek. |
| PPO + CL + HS + PLR + Deadline Shaping | Tamamlanabilir acil görevlerde potansiyel tabanlı ek ödül sinyali. | Deadline ve bekleme kararlarını iyileştirmek. |
| DQN + CL + Prioritized Experience Replay (PER) | TD error yüksek geçmiş geçişleri daha sık örneklemek. | Kritik karar deneyimlerinden tekrar öğrenmek. |

> Her DRL sürümü 65.536 step ve beş seed ile eğitildi. Son iki strateji kendi ajanına uygulandı.

Hard Sampling, Curriculum Learning’in üçüncü aşamasındaki senaryo dağılımını değiştiriyor. Prioritized Level Replay ise ajan tarafından daha önce görülen örnekleri öğrenme sinyaline göre yeniden seçiyor [15]. Bu çalışmada PPO için rollout advantage büyüklüğünü, DQN için TD error büyüklüğünü öncelik hesabında kullandım. Yeni senaryolar Hard Sampling dağılımından geliyor, replay seçildiğinde daha önce karşılaşılan bir eğitim senaryosu tekrar oluşturuluyor. Her iki ajan için de aynı aşamalar ve öğrenme bütçesi kullanılıyor.

## 25 · Preview results | Ayrı 4.200 görevli development benchmark
| Policy & training | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,40 | 36,22 | 85,01 | 186,61 | 0,357 |
| PPO · CL | 74,33 ± 2,87 | 50,02 | 90,53 | 278,94 | 0,348 |
| PPO · CL + HS | 73,31 ± 3,46 | 46,16 | 86,69 | 243,24 | 0,357 |
| PPO · CL + HS + PLR | 75,80 ± 3,18 | 49,42 | 88,05 | 313,17 | 0,348 |
| PPO · CL + HS + PLR + DS | 73,68 ± 1,77 | 45,56 | 86,00 | 200,89 | 0,352 |
| DQN · CL | 74,30 ± 3,71 | 53,67 | 109,84 | 245,91 | 0,262 |
| DQN · CL + HS | 74,40 ± 1,25 | 51,00 | 103,34 | 216,58 | 0,276 |
| DQN · CL + HS + PLR | 71,67 ± 6,42 | 46,20 | 108,93 | 225,91 | 0,257 |
| DQN · CL + PER | 74,46 ± 1,13 | 41,00 | 95,15 | 195,39 | 0,319 |

> Validation'dan ayrı 4.200 görev/seed, beş seed, ± standart sapma. DS = Deadline Shaping.

Hocam, ajan seçiminden önce her iki DRL algoritmasının bütün eğitim sürümlerini aynı 4.200 development görevinde ölçtüm. Her sürüm için beş seed, yani 21.000 görev değerlendirmesi var. Önceden tamamlanan benchmark'lardan aynı senaryoları aldım ve eksik senaryoları ayrıca değerlendirdim.

Eğitim sonunda ölçtüğüm validation seti ve bu preview benchmark'ın fiziksel scenario seed'leri farklı. Validation senaryoları `101000000000000` tabanından, development benchmark senaryoları `121000000000000` tabanından oluşturuldu. Validation tablosu 65.536 step sonundaki başarıyı, preview tablosu validation ile seçilmiş checkpoint'in farklı görevler üzerindeki başarısını gösteriyor. Her ikisinde de görev sayısı 4.200 olduğu için tablo kapsamını ayrıca belirtiyorum.

PPO + CL + HS + PLR genel başarıda %75,80 ile en yüksek sonucu verdi. Greedy’ye göre fark 5,39 yüzde puan. Deadline Shaping eklediğim PPO'da başarı %73,68'e düşerken ortalama gecikme 313,17 ms'den 200,89 ms'ye indi. DQN'in genel başarı açısından en iyi sürümü CL + PER (%74,46), zor koşullarda en yüksek başarıyı sağlayan sürümü CL (%53,67). CL + HS (%74,40) ile CL + PER arasında genel başarı farkı 0,06 puan, HS zor görevlerde %51,00, PER %41,00 başarı verdi. PER ile cihaz enerjisi 95,15 mJ ve ortalama gecikme 195,39 ms oldu. PPO + PLR genel başarı ve DQN'e göre enerji avantajıyla ön adayım. İki DQN sürümünü de deadline eşleştirilmiş Qwen entegrasyon deneyine dahil ettim.

CL, HS ve PLR için [variant comparison](../../artifacts/workflow_v1/hardware_network_100_plr_preview/variant_comparison.csv), Deadline Shaping ve PER için [yeni benchmark kayıtları](../../artifacts/workflow_v1/hardware_network_100_deadline_per_preview/) kullanıldı.

## 26 · Training ablation | Her eğitim değişikliği ne kazandırdı?
| Karşılaştırma | Success (%) / Δ pp | Hard success (%) / Δ pp | Energy (mJ) / Δ | Latency (ms) / Δ |
| --- | --- | --- | --- | --- |
| PPO: CL → CL + HS | 74,33 → 73,31 (Δ −1,02) | 50,02 → 46,16 (Δ −3,87) | 90,53 → 86,69 (Δ −3,84) | 278,94 → 243,24 (Δ −35,71) |
| PPO: CL + HS → CL + HS + PLR | 73,31 → 75,80 (Δ +2,49) | 46,16 → 49,42 (Δ +3,27) | 86,69 → 88,05 (Δ +1,36) | 243,24 → 313,17 (Δ +69,93) |
| PPO: CL + HS + PLR → + DS | 75,80 → 73,68 (Δ −2,12) | 49,42 → 45,56 (Δ −3,87) | 88,05 → 86,00 (Δ −2,05) | 313,17 → 200,89 (Δ −112,28) |
| DQN: CL → CL + HS | 74,30 → 74,40 (Δ +0,10) | 53,67 → 51,00 (Δ −2,67) | 109,84 → 103,34 (Δ −6,51) | 245,91 → 216,58 (Δ −29,33) |
| DQN: CL + HS → CL + HS + PLR | 74,40 → 71,67 (Δ −2,73) | 51,00 → 46,20 (Δ −4,80) | 103,34 → 108,93 (Δ +5,59) | 216,58 → 225,91 (Δ +9,33) |
| DQN: CL → CL + PER | 74,30 → 74,46 (Δ +0,16) | 53,67 → 41,00 (Δ −12,67) | 109,84 → 95,15 (Δ −14,69) | 245,91 → 195,39 (Δ −50,52) |

> 4.200 ortak görev/seed · önce → sonra · Δ yuvarlanmamış değerlerden hesaplandı.

Energy Greedy + Wait ortak referansı %70,40 genel başarı, %36,22 zor görev başarısı, 85,01 mJ cihaz enerjisi ve 186,61 ms gecikme. Tablodaki Δ değerleri ise her yeni eğitim sürümünün kendi önceki sürümüne göre değişimini gösteriyor. PPO için PLR genel görev başarısını en fazla artıran ek eğitim stratejisi oldu. Deadline Shaping daha düşük gecikme sağladı ancak başarıyı geriletti. DQN tarafında PER, CL'ye göre enerji ve gecikmeyi düşürdü, zor görev başarısında belirgin bir kayıp oluştu.

## 27 · Semantic extraction | Qwen hangi alanları doğru çıkarıyor?
| Qwen3-8B · QLoRA v4 | Doğru / Ölçülen | Accuracy |
| --- | --- | --- |
| Deadline | 3.240 / 3.240 | %100,00 |
| Başlangıç izinleri | 1.782 / 2.160 | %82,50 |
| Doğrulama sonrası izinler | 1.584 / 2.160 | %73,33 |
| Tüm sözleşme (Exact match) | 2.614 / 3.240 | %80,68 |

> 37.216 training örneği • 3.240 development örneği • 6.480 ayrılmış holdout örneği

Bu Qwen eğitiminde 37.216 metin, bir epoch ve 4.652 optimizer update kullandım. Burada iki farklı soruyu yanıtlıyorum. Tüm sözleşme 3.240 isteğin 2.614’ünde doğru. İzin alanını değerlendirebildiğim 2.160 isteğin 576’sında doğrulama sonrasındaki hedef kümesi hatalı. Kalan 1.080 metinde bu alanı puanlamıyorum. Bu nedenle iki yüzdeyi aynı payda üzerinden okuyamam. Development bölümünde 12 alan ve 18 şablon ailesi var. Train bölümünde 12 alan ve 84 aile, holdout bölümünde 16 alan ve 27 aile bulunuyor. Sentetik isteklerin insan dilini ne ölçüde temsil ettiğini ayrıca sınamam gerekiyor.

Qwen v3 ve Qwen v4'ü aynı 3.240 development metni üzerinde de karşılaştırdım. Tam contract exact match v3'te %36,23, v4'te %80,68 oldu. QLoRA eğitimi ve veri sürümünü birlikte yenilediğim bu karşılaştırmada yuvarlanmamış değerlerle 44,44 yüzde puan artış ölçtüm.

## 28 · Contract validation | Qwen kaynaklı izin hatalarını nasıl azalttım?
| Metrik (3.240 development metni) | Qwen | Qwen + Validator |
| --- | --- | --- |
| Exact Contract Accuracy | %80,68 | %89,54 |
| Base tier overgrant (adet) | 93 | 0 |
| Verified tier overgrant (adet) | 239 | 0 |
| Stage mismatch (adet) | 53 | 0 |

> Aynı development setinde Exact Contract Accuracy 8,86 yüzde puan arttı.

Hocam, Qwen bir görev için hangi katmanların izinli olduğunu çıkarıyor. Model bazen açık bir yasağa rağmen Cloud veya Edge kullanımına izin verebiliyor. Bu nedenle kaynak metindeki açık izin yasaklarını ve aşama koşullarını denetleyen Contract Validator geliştirdim. Örneğin "Önce cihazda anonimleştir, doğrulama başarılı olursa Edge kullan, Cloud yasak" isteğinde yanlış çıkarılmış Cloud iznini kaldırıyorum. Doğrulayıcı açık metin dayanağıyla izinleri sınırlandırıyor ve geçersiz contract'ları reddediyor. Runtime Permission Control, gözlenen verification sonucuna göre Action Mask'i güncelliyor. Gerçek verification sonucunu simülatördeki ihlal hesabı için ayrı tutuyorum. Bu iki mekanizmanın etkisini ayrı ölçüyorum.

Bağımsız 6.480 sentetik holdout metninde Qwen ve Qwen + Validator Exact Contract Accuracy %98,70 oldu. Bu sette ham Qwen'in base/verified tier overgrant sayısı zaten sıfırdı ve desteklenmeyen 75 isteğin yanlış kabulü validator sonrasında da devam etti. Development verisindeki kazanım tek başına tüm yeni metinlerde güvenlik garantisi vermiyor. Validator etkisini daha sonra ayrı fiziksel görevler üzerinde de ölçtüm.

## 29 · Pilot lesson | İlk entegrasyon deneyini neden tekrarladım?
| Deney | Median deadline | Greedy (%) | PPO (%) |
| --- | --- | --- | --- |
| İlk pilot · 2.100 görev | 5.428 ms | 92,43 | 92,19 |
| Eşleşmiş development · 4.200 | 176 ms | 70,38 | 75,70 |

> Her iki geliştirme deneyinde Qwen + Validator kullandım. Bağımsız testi bir sonraki bölümde ele alıyorum.

İlk pilotta Greedy’nin avantajı 0,24 yüzde puandı. Görevlerin sürelerini incelediğimde pilotun çok daha geniş bir süre bütçesine sahip olduğunu gördüm. Bu nedenle fiziksel görevleri önce oluşturdum, sonra her görevin kendi deadline ve izinlerini metne taşıdım. Metin şeması için süreyi en yakın milisaniyeye yuvarladım. İki deneyin görev dağılımı da değiştiği için aradaki farkın tamamını deadline’a yükleyemem. Eşleştirme sonrasında aynı görevlerde contract kaynağını tek başına değiştirebildim. Bu düzeni sabitleyip önce karar yöntemlerini, ardından metin yorumlamanın etkisini yeni görevlerde ölçtüm.

<a id="bolum-6"></a>

# 06 · Bağımsız değerlendirme

## 30 · Final DRL | 12.600 yeni görevde karar yöntemleri
| Policy | Success (%) | Hard (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 71,07 | 30,85 | 81,14 | 189,13 | 0,294 |
| PPO · CL + HS + PLR | 75,36 | 45,64 | 84,22 | 327,54 | 0,287 |
| DQN · CL + HS | 73,62 | 45,32 | 100,59 | 220,31 | 0,252 |
| DQN · CL + PER | 75,03 | 36,32 | 92,11 | 197,94 | 0,262 |

> PPO, Greedy’yi 4,29 puan geçti. DQN + PER ile aradaki 0,33 puanlık fark küçük.

Adayları geliştirme deneylerinden seçip ağırlıkları sabitledim. Her aday için aynı 126 fiziksel senaryoyu kullandım. Bu aşamada doğru izinleri doğrudan verdim. Böylece dil modelinin hatalarından önce karar yönteminin etkisini ölçtüm. PPO genel başarıda en yüksek ortalamayı verdi. Greedy en düşük süreyi ve enerjiyi sağladı. DQN + HS en düşük ihlal oranına ulaştı. PPO seçimini savunurken gecikmenin daha yüksek olduğunu da hesaba katıyorum.

## 31 · Final groups | PPO’nun Greedy karşısındaki farkı nerede oluştu?
| Policy | Zor görevler (%) | Diğer görevler (%) |
| --- | --- | --- |
| Energy Greedy + Wait | 30,85 | 82,04 |
| PPO · CL + HS + PLR | 45,64 | 83,47 |
| DQN · CL + HS | 45,32 | 81,33 |
| DQN · CL + PER | 36,32 | 85,59 |

> PPO’nun Greedy’ye göre farkı zor grupta +14,79 puan, diğer görevlerde +1,43 puan.

Yüksek yük ve kısa deadline bir araya geldiğinde işler aynı kaynak için yarışıyor. Tablonun solunda bu 27 senaryodaki 2.700 görevi, sağında kalan 99 senaryodaki 9.900 görevi gösteriyorum. DQN + PER diğer görevlerde en yüksek başarıya sahip. PPO ve DQN + HS zor grupta birbirine yakın. Dolayısıyla yöntemlerin sıralaması yük dağılımına duyarlı. Zor grupta en yüksek ortalama bile %50’nin altında. Bu grubun hâlâ açık bir araştırma konusu olduğunu düşünüyorum.

## 32 · Final semantics | Qwen 4.200 yeni isteğin kaçını doğru yorumladı?
| Ölçüm | Qwen | Qwen + Validator |
| --- | --- | --- |
| Exact Contract Accuracy | %94,02 | %99,52 |
| Tam eşleşen istek | 3.949 | 4.180 |
| Fazladan başlangıç izni | 217 | 12 |
| Fazladan doğrulama sonrası izin | 23 | 0 |
| Aşama planı uyuşmazlığı | 22 | 20 |
| Eksik doğrulama sonrası izin | 0 | 8 |

> Validator ile 231 ek sözleşme doğru eşleşti. 20 istekte hâlâ hata var.

Aynı modelin çıktısını kaynak metinde açıkça yazan kurallarla karşılaştırdım. Satırları toplamak yanıltıcı olur çünkü bir istekte birden fazla alan hatalı olabilir. Buradaki 4.200 isteğin tamamı simülatörün desteklediği görevler. Bu yüzden %99,52’yi yeni kullanıcıların her türlü isteğine genelleyemem. Desteklenmeyen istekleri de içeren 6.480 metinlik ayrı holdout’ta doğruluk %98,70 ve 75 yanlış kabul var. Bu tabloda sözleşme alanlarının eşleşmesini ölçüyorum. Sonraki deney, bu hataların görevin tamamlanmasını nasıl etkilediğini gösteriyor.

## 33 · Final integration | Metinden çıkarılan izinler görev başarısını nasıl etkiledi?
| Policy | Reference (%) | Qwen (%) | Qwen + Validator (%) | Validator etkisi (puan) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,71 | 69,52 | 70,90 | +1,38 |
| PPO · CL + HS + PLR | 75,02 | 73,69 | 74,80 | +1,11 |
| DQN · CL + HS | 73,49 | 72,23 | 73,25 | +1,01 |
| DQN · CL + PER | 74,82 | 73,42 | 74,63 | +1,21 |

> PPO’nun doğrulanmış Qwen ile başarısı, aynı görevlerdeki Reference Contract sonucunun 0,22 puan altında.

Bu kez 12.600 görevin içinden önceden belirlediğim dengeli 4.200 görevi alıyorum. Her satırda aynı ajanı üç kez çalıştırdım. Önce sözleşmeyi doğru verdim, sonra Qwen’in ham çıktısını, en son da Validator’dan geçen çıktıyı kullandım. Farkı son iki sütundaki yuvarlanmamış başarı oranlarından hesapladım. Reference Contract doğru bilgiyle çalışan bir karşılaştırma koşulu. Sabit bir politika için matematiksel üst sınır oluşturmuyor. Örneğin Greedy’de çok küçük bir artış görüyoruz. Önceden üretilmiş tahminleri simülatörde kullandım. Qwen inference süresi bu deadline hesabına girmiyor.

## 34 · Final costs | Qwen + Validator ile başarı, enerji ve gecikme
| Policy | Success (%) | Hard (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,90 | 27,56 | 82,22 | 190,74 | 0,286 |
| PPO · CL + HS + PLR | 74,80 | 42,44 | 85,30 | 338,07 | 0,286 |
| DQN · CL + HS | 73,25 | 40,78 | 100,51 | 221,55 | 0,262 |
| DQN · CL + PER | 74,63 | 33,18 | 91,72 | 199,98 | 0,257 |

> PPO zor koşullarda Greedy’yi 14,89 puan geçti. Ortalama süre Greedy’den 147,33 ms daha uzun.

PPO’yu genel başarı, zor görevler ve iki DQN sürümüne kıyasla daha düşük cihaz enerjisi nedeniyle ana inceleme için seçtim. DQN + PER genel başarıda yalnızca 0,17 puan geride ve daha düşük gecikmeye sahip. Süre ya da ihlal oranına öncelik veren bir uygulama farklı bir tercih yapabilir. Gecikmenin yüksek olmasıyla deadline başarısı çelişmiyor. Her görevin bütçesi farklı ve ortalama süreye başarısız görevler de dahil. Tabloyu yorumlarken başarı ve maliyeti birlikte okuyorum.

## 35 · Uncertainty | PPO ile diğer yöntemlerin farkı ne kadar kesin?
| PPO eksi karşılaştırılan yöntem | 12.600 · fark | %95 GA | 4.200 · fark | %95 GA |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | +4,29 | 1,71 … 6,99 | +3,90 | 0,78 … 7,42 |
| DQN · CL + HS | +1,75 | −1,53 … 5,13 | +1,55 | −1,73 … 4,70 |
| DQN · CL + PER | +0,33 | −1,90 … 2,76 | +0,17 | −2,52 … 3,20 |

> PPO’nun Greedy’ye göre avantajı iki testte de pozitif. DQN ile farkın yönü belirsiz.

Solda Reference Contract ile 12.600 görevi, sağda Qwen + Validator ile 4.200 görevlik alt kümeyi gösteriyorum. Tüm farklar yüzde puan. Aynı fiziksel senaryoda ve eşleşen training seed’lerinde başarı farkını aldım. Senaryoları ve seed’leri ayrı eksenlerde tekrar örnekleyerek 20.000 bootstrap tekrarıyla yüzde 2,5 ve 97,5 sınırlarını hesapladım. Greedy deterministik olduğundan tüm seed’lerde aynı değeri kullandım. Aralıklar ayrı ayrı hesaplandı. Beş seed ve entegrasyonda dokuz zor senaryo, özellikle alt grup yorumlarını sınırlıyor. İki sütun grubunun ortak görevler içerdiğini de dikkate alıyorum.

<a id="bolum-7"></a>

# 07 · Mimari ablation

## 36 · Runtime ablation | Tek bir kararı değiştirince başarı ne kadar değişiyor?
| Değiştirdiğim bileşen | Kontrol (%) | Aktif (%) | Fark (puan) |
| --- | --- | --- | --- |
| Fixed → Dynamic CPU | 69,26 | 75,02 | +5,76 |
| Strict → Conditional Permission | 62,60 | 75,02 | +12,43 |
| Loose → Conditional Permission | 71,75 | 75,02 | +3,28 |
| Zorunlu ilerleme → Wait | 71,27 | 75,02 | +3,75 |
| Qwen → Qwen + Validator | 73,69 | 74,80 | +1,11 |

> İlk dört satır Reference Contract, son satır aynı görevlerin Qwen çıktılarıyla ölçüldü.

Dört farklı kontrolü aynı tam mimariyle kıyasladığım için aktif sütununda %75,02 tekrarlanıyor. Bunlar art arda eklenen kazanımlar değil. Aynı 42 senaryoda ve beş PPO seed’inde her seferinde tek bir koşulu değiştirdim. Ağırlıklar sabit olduğu için ölçtüğüm etki mevcut ajanın bu mekanizmaya ne ölçüde dayandığını gösteriyor. Her ablation için sıfırdan ayrı bir ajan eğitilse sonuç değişebilir. Validator satırında dil modelinin çıktısı gerekli olduğu için o satırın referansı ham Qwen.

## 37 · Permission evidence | İzinleri sabit tutmanın iki farklı sonucu var
| İzin kuralı | Başarı (%) | İhlal (%) | Enerji (mJ) | Süre (ms) |
| --- | --- | --- | --- | --- |
| Static Strict | 62,60 | 0,000 | 150,97 | 926,89 |
| Static Loose | 71,75 | 6,295 | 71,49 | 300,06 |
| Conditional | 75,02 | 0,286 | 85,73 | 341,90 |

> Strict’e göre başarı 12,43 puan arttı. Loose’a göre ihlal 6,01 puan azaldı.

Kamera örneğine dönersem, Strict başarılı doğrulamadan sonra bile yeni bir hedef açmıyor. İhlal sıfır ama kullanılabilecek kaynaklar sınırlı. Loose ise Compute aşamasında kontrol sonucunu dikkate almadan geniş izin kümesini kullanıyor. Bu durumda süre ve enerji düşük, fakat gerçek ihlaller artıyor. Conditional, gözlenen onaya göre izinleri güncelliyor. Hatalı onay ihtimali nedeniyle ihlali sıfıra indirmiyor. Tezimin ana bulgusu, aynı ajan ve kapasiteyle bu üç izin kuralının başarı ve ihlal dengesini nasıl değiştirdiği.

## 38 · Resource evidence | CPU ve Wait kararlarının maliyeti
| PPO koşulu | Başarı (%) | Zor (%) | Enerji (mJ) | Süre (ms) | İhlal (%) |
| --- | --- | --- | --- | --- | --- |
| Fixed CPU | 69,26 | 39,51 | 85,67 | 538,34 | 0,286 |
| No Intentional Wait | 71,27 | 37,78 | 132,16 | 189,12 | 0,171 |
| Dynamic CPU + Wait | 75,02 | 42,64 | 85,73 | 341,90 | 0,286 |

> Wait ile cihaz enerjisi yaklaşık %35 azaldı. Ortalama gecikme 152,78 ms arttı.

İlk satırda her uzak görevi tek CPU dilimiyle sınırladım. Tam mimaride boşsa ikinci dilim de seçilebiliyor. Böylece başarı 5,76 puan arttı, ortalama süre 196,45 ms azaldı. İkinci satırda başlatılabilir bir iş varken isteğe bağlı Wait seçimini kapattım. Kaynaklar doluysa saatin ilerlemesi yine mümkün. Beklemeye izin verdiğimde cihaz enerjisi azaldı, ancak ortalama süre ve ihlal oranı yükseldi. Bu kıyas, her bekleme kararının doğru olduğunu göstermiyor.

<a id="bolum-8"></a>

# 08 · Sonuç ve gelecek çalışmalar

## 39 · Conclusions | Araştırma sorularına nasıl yanıt veriyorum?
| Araştırma sorusu | Deneyden çıkardığım sonuç |
| --- | --- |
| İzinleri ne zaman güncellemeliyim? | Kontrol sonucu geldiğinde güncellemek iki sabit kurala göre başarıyı artırdı. |
| CPU seçimi ne kazandırdı? | Uzak sunucuda 1 veya 2 slice seçimi, sabit tek paya göre +5,76 puan sağladı. |
| Metin hatasının etkisi ne oldu? | Validator ile PPO ihlali %0,929’dan %0,286’ya düştü. |
| PPO’yu neden seçtim? | Zor grupta yüksek ortalama ve iki DQN’e göre daha düşük cihaz enerjisi elde ettim. |

> En güçlü kanıt, aynı görevlerde yalnızca izin kuralını değiştirerek yaptığım karşılaştırma.

İlk sorum, doğrulaması başarılı bir verinin yeni bir kaynaktan faydalanıp faydalanamayacağıydı. Bunu aynı isteğin iki farklı izin kümesiyle temsil ettim. Gözlenen doğrulama sonucu, işlem yeri ve CPU payı için kullanılabilecek eylemleri değiştirdi. Üç izin kuralının sonuçlarını birlikte gösterdiğimde mekanizmanın hem faydasını hem maliyetini açıklayabiliyorum. PPO’nun DQN’e karşı genel üstünlüğü konusunda ise bu deney kesin bir sonuca izin vermiyor.

## 40 · Limitations | Sonuçları hangi koşullarda yorumlayabilirim?
| Sınır | Sonuca etkisi |
| --- | --- |
| Sentetik Türkçe istekler | Şablonlar kontrollü. Gerçek kullanıcı dili daha belirsiz olabilir. |
| Simüle edilmiş Verify | Veri dönüşümünü ve onayı olay olarak temsil ettim. |
| Offline replay | Gecikme, kayıtlı contract hazır olduktan sonraki iş akışını kapsıyor. |
| Sabit topoloji ve ağırlıklar | Sonuçları 50 / 5 / 1 topolojisi ve seçilen ajanlar için yorumluyorum. |

> Genel başarıda %80 ve zor grupta %75 araştırma hedeflerine bu testte ulaşamadım.

Bu oranları açıklarken ölçüm sınırını net tutuyorum. Örneğin %99,52, desteklenen sentetik isteklerde tüm contract alanlarının doğru çıktığı oran. Gerçek bir görüntünün doğru anonimleştirildiğini ölçmüyor. Ayrıca literatürdeki çözümler farklı iş yükleri ve başarı tanımları kullanıyor. STEPS ve LeDRL ile ortak simülatörde doğrudan performans karşılaştırması yapmadım. Model seçiminin ve keşifsel alt grup analizinin etkisini de dikkate alıyorum.

## 41 · Future Work | Sonraki deneylerde hangi hipotezleri sınayacağım?
| Açık bulgu | Önerdiğim deney | Ölçüt |
| --- | --- | --- |
| Zor grupta %45,64 | Sampling for Learnability [25] ile kısmen çözülebilir senaryoları seçmek | Hard Success ve genel başarı |
| Kötü senaryolarda kayıp | CVaR-PPO [26] ile en kötü sonuçlara ağırlık vermek | En düşük %10’un başarısı |
| Hatalı onay ve yanlış kabul | Belirsiz isteklerde ek kontrol veya güvenli ret seçeneği | İhlal ve gereksiz ret |
| Uygulama maliyeti | Fiziksel testbed ve canlı inference ile süre bütçesini sınamak [4, 6] | Deadline miss ve cihaz enerjisi |

> İlk önceliğim, zor görevlerdeki kaybın ne kadarının daha iyi kararla önlenebileceğini ölçmek.

Önce küçük örneklerde uygulanabilir en iyi planı hesaplayıp ajanın kaçırdığı görevleri fiziksel olarak yetişemeyenlerden ayırmak istiyorum. Ardından aynı eğitim bütçesinde SFL ile senaryo seçimini ve CVaR tabanlı risk kontrolünü ayrı ayrı sınayabilirim. Bu iki yaklaşımın MEC ortamıma aktarımı bir araştırma önerisi. Ayrıca farklı bir semantic extractor ve ortak problem tanımına uyarlanmış yakın bir literatür yöntemiyle karşılaştırma yapmak istiyorum. Sonraki aşamada fiziksel testbed ve canlı karar maliyeti gündeme gelebilir.

## 42 · Discussion | Tez ve makale için tartışmak istediğim noktalar
| Konu | Görüşmede değerlendirmek istediğim soru |
| --- | --- |
| Ana katkı | İzin kuralı, işlem yeri ve CPU seçiminin birlikte incelenmesi yeterince açık mı? |
| Kanıt | Strict ve Loose kontrollerine hangi yakın literatür yöntemini eklemek en anlamlı olur? |
| Ajan tercihi | Zor görev başarısı ile gecikme arasındaki dengeyi hangi uygulama üzerinden tartışmalıyım? |

> Makalenin ana deneyini üç izin kuralı üzerine kurmayı, DRL ve Qwen sonuçlarıyla desteklemeyi öneriyorum.

Hocam, katkımı en iyi anlatan sonucun aynı görevleri üç farklı izin kuralıyla çalıştırdığım deney olduğunu düşünüyorum. Bu nedenle makaleyi örnek bir iş akışıyla açıp izin değişiminden kaynak kararına nasıl geçtiğimi göstermek istiyorum. Model seçimimi ve hangi koşulda farklı bir yöntemin tercih edilebileceğini de sonuçlarla birlikte tartışmak isterim.

<a id="bolum-9"></a>

# 09 · Ek A · Model ve eğitim ayrıntıları

## 43 · Appendix | Hardware-informed simulation parameters
| Parameter | Device | Edge | Cloud |
| --- | --- | --- | --- |
| Node count | 50 | 5 | 1 |
| Reference platform | Raspberry Pi 4B | Jetson Orin Nano Super | AWS EC2 c7i.4xlarge |
| Nominal CPU | 4 × 1,8 GHz | 6 × 1,7 GHz | 8 × 3,2 GHz |
| Modeled capacity | 1,8 Gcycles/s | 10,2 Gcycles/s | 25,6 Gcycles/s |
| Reference RAM | 4 GB | 8 GB | 32 GiB |
| CPU share per task | 100% (1 core) | 50% / 100% | 50% / 100% |

> CPU pool idealizasyonu. GPU, RAM contention ve gerçek RF ölçümleri modellenmedi.

Kaynak tahsisinde bir Edge server’ın 10,2 Gcycles/s kapasitesinin yarısını ayırırsam 5,1 Gcycles/s kullanıyorum. Tamamını verirsem 10,2 Gcycles/s kullanılıyor. Aynı sunucuda payların toplamı %100’ü geçemez. Cloud için toplam 25,6 Gcycles/s varsayıyorum. RAM değerleri referans donanımı tarif ediyor. Gerçek cihaz, sürücü ve işletim sistemi performansını ölçmedim. Donanım referansları [12–14].

## 44 · Appendix | İlk CPU tahsisi deneyinde ne öğrendim?
| Scheduler | Success (%) | Latency (ms) | Energy (mJ) |
| --- | --- | --- | --- |
| EDF · Fixed share | 26,91 | 316,03 | 7,32 |
| EDF · Dynamic (full) | 39,59 | 277,93 | 3,83 |
| EDF · Adaptive share | 35,87 | 296,53 | 5,44 |
| FIFO · Fixed share | 25,54 | 346,33 | 7,32 |
| FIFO · Dynamic (full) | 36,57 | 315,46 | 3,83 |

> 8.100 episode, yöntem başına 113.400 görev • Önceki prototip

İlk EDF deneyinde sabit CPU payından daha fazla pay verebilen yönteme geçince başarı 12,68 puan arttı. Bu deneyde dynamic (full) bütün dispatch’lerde iki payı da kullandı. Adaptive ise yarım veya tam pay arasında seçim yaptı. Bu nedenle ilk sonuç, daha büyük CPU tahsisinin faydasını gösteriyor. Nihai testte aynı PPO ile tek pay ve dinamik pay seçimini karşılaştırdım. Geçmiş deneyin kapasite ve iş yükü bugünkü 50/5/1 benchmark’tan farklı.

## 45 · Appendix | Koşullu izin mekanizmasının ilk sonuçları
| Policy · dynamic CPU + wait | Success · stress (%) | Success · relaxed (%) | Violation · relaxed (%) |
| --- | --- | --- | --- |
| Strict | 19,71 | 35,70 | 0,000 |
| Loose | 41,79 | 66,58 | 16,332 |
| Conditional | 48,59 | 77,00 | 0,834 |

> Her süre koşulunda 8.100 episode ve yöntem başına 113.400 görev • Önceki prototip

Bu deneyde Strict başlangıçtaki izinleri korudu. Loose doğrulama sonucunu beklemeden sonraki izinleri açtı. Conditional doğrulama sonucunu kullandı. Üç yöntemde aynı CPU ve Wait stratejisiyle izin modelini karşılaştırdım. Geniş deadline koşulunda Conditional, Loose’a göre hem daha fazla görevi başarıyla tamamlıyor hem de daha düşük ihlal oranına sahip. Sıkı izinlerin sıfır ihlal avantajı var fakat başarı oranı düşük. Hatalı onay nedeniyle Conditional’da hâlâ ihlal oluşuyor. Yeni topolojide bu üç kuralı dondurulmuş PPO ile yeniden karşılaştırdım.

## 46 · Curriculum motivation | Curriculum Learning (CL) — aşamalı öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Ajanın önce seyrek geliş ve geniş deadline altında hedef/CPU kararlarını öğrenmesini, sonra kaynak rekabetine uyum sağlamasını istiyorum. |
| Uygulama | İlk %20 düşük yük, sonraki %20 artan yük, son %60 bütün yük/deadline kombinasyonları. Ajan ağırlıkları korunuyor. |
| Literatür | Bengio vd. (2009) [10] temel yöntem. Ma vd. (2025) [22], büyük ölçekli vehicular MEC offloading için phased curriculum training. |
| Ölçülen etki | Tek eşleşmiş validation seed'inde ilk aşama PPO: CL %72,71, Mixed Training %41,48. Eğitim sonu CL %76,19, Mixed %76,21. |

> İlk aşamadaki öğrenme avantajı, eğitim sonunda üstünlük garanti edilmedi.

MEC simülatöründe ajan aynı anda hangi iş akışını, hangi yürütme katmanını ve kaç CPU payını seçeceğini öğreniyor. Bu nedenle eğitim görevlerini aniden hepsi yoğun olacak şekilde vermek yerine üç aşamada zorluk dağılımını genişlettim. İlk aşamada load multiplier 0,3–1,5 ve deadline factor 1,8–3,0 aralığında. İkinci aşamada yük 0,5–3,0 ve deadline factor 1,15–3,0. Son aşamada yük 0,3–4,0 ve deadline factor 1,0–3,0. Her model 65.536 karar adımı boyunca eğitiliyor. Bengio vd.'nin curriculum ilkesinden [10] yararlandım. Ma vd. (2025) [22] de vehicular MEC ortamında çok ajanlı öğrenmenin yakınsama güçlüğü için aşamalı eğitim uyguluyor. Bizim yük ve deadline dağılımlarımız kendi MEC ortamımıza ait. Tek eşleşmiş seed'de PPO ilk aşamada daha hızlı gelişti fakat Mixed Training eğitim sonunda farkı kapattı. Bu yüzden aşamalı öğrenmeyi kontrollü bir eğitim stratejisi olarak değerlendiriyorum.

## 47 · Hard sampling | Hard Sampling (HS) — zor senaryo örnekleme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Çok sayıda eşzamanlı iş ve kısa deadline altında yanlış Wait, hedef ve CPU tahsisi kararlarını azaltmayı hedefliyorum. |
| Uygulama | CL'nin son aşamasında %30 olasılıkla yük ≥ 2,5 ve deadline factor ≤ 1,4, diğer örneklerde bütün dağılım. |
| Literatür | Curriculum Learning [10], Ma vd. (2025) [22] ve Paknejad vd. (2025) [21]. %30 sabit zor örnekleme oranı çalışmamıza özgü. |
| Ölçülen etki | 4.200 görevli preview, PPO %74,33 → %73,31, DQN %74,30 → %74,40. Her iki ajan için enerji ve gecikme düştü. |

> Zor görevleri daha sık göstermek tek başına başarı artışını garanti etmedi.

Hard Sampling'de, zorluğu doğrudan fiziksel koşullarla tanımladım. Özellikle 2,5, 3 ve 4 load multiplier ile 1,0, 1,15 ve 1,4 deadline factor kombinasyonları sıkı süre ve yoğun kaynak rekabetini temsil ediyor. Curriculum'un son aşamasındaki yeni senaryoların %30'unda bu zor alt dağılımdan örnek alıyorum, kalan %70'inde tüm koşullar açık. Bu sabit zorluk ağırlıklı örnekleme bizim tasarımımızdır. [10] ve [15] eğitim örneklerinin seçiminden öğrenme avantajı elde etme fikrini, [21] ise gerçek zamanlı MEC problemlerinde deadline önceliğinin önemini destekliyor. Ölçülen sonuçlarda HS genel başarıyı belirgin artırmadı, PPO ve DQN'nin cihaz enerjisi ve gecikmesi azaldı. Bu nedenle HS'nin katkısını diğer stratejilerle birlikte ve ayrı ablation'la inceliyorum.

## 48 · PLR rationale | Prioritized Level Replay (PLR) — senaryoyu yeniden öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Ajanın öğrenme hatasının yüksek olduğu veya uzun süredir tekrar görmediği MEC senaryolarına dönmesini sağlamak. |
| Uygulama | Son aşamada %50 replay olasılığı. Senaryo seed'leri öğrenme skoru sırasına (%90) ve örneklenmeme süresine (%10) göre seçiliyor. |
| Literatür | Jiang vd. (2021) [15] senaryo replay temeli. Teoh vd. (2025) [23], novelty ve regret ile environment çeşitliliğini geliştirmeyi araştırıyor. |
| Ölçülen etki | PPO + CL + HS %73,31 → PLR %75,80, DQN + CL + HS %74,40 → PLR %71,67. |

> PPO'da +2,49 puan genel başarı, DQN'de −2,73 puan (ortak 4.200 görev).

PLR'deki replay birimi 100 workflow içeren ve fiziksel ağ koşullarını tanımlayan senaryo seed'idir. PPO'da mutlak rollout advantage, Double DQN'de mutlak TD error ortalamasını öğrenme skoru olarak kullanıyorum. Skor eski ve yeni ölçümün 0,5 ağırlıklı ortalaması ile güncelleniyor. Bir replay seçildiğinde sıralama temelli olasılıkların %90'ı ve tekrar görülmeme süresi olasılıklarının %10'u ile senaryo seçiyorum. Bu PLR'nin [15] MEC iş yüklerine uyarlaması. Teoh vd. (2025) [23], öğrenme potansiyeline ek olarak ortam yeniliğini ölçerek curriculum çeşitliliğini geliştiren CENIE yöntemini öneriyor. Bizim uygulamamız rank ve staleness kullanan PLR uyarlaması. PPO + CL + HS + PLR, 4.200 görevli ortak ön benchmark'ta Greedy'ye göre 5,39 yüzde puan başarı avantajı sağladı. DQN'de aynı uyarlama başarıyı düşürdüğü için genellenmiş bir PLR üstünlüğü iddia etmiyorum.

## 49 · Deadline shaping | Deadline-aware Reward Shaping (DS) — acil görevin ödülü
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Deadline'a yetişmesi öngörülen acil görevlerde erken öğrenme sinyali vererek gecikmeyi ve gereksiz beklemeyi azaltmak. |
| Uygulama | PPO'nun mevcut ödülüne potansiyel farkı ekledim. Uygun son Compute aşamasının potansiyeli aciliyet ile 1–1,25 arasında ölçekleniyor. |
| Literatür | Ng vd. (1999) [20] potential-based reward shaping. Paknejad vd. (2025) [21] deadline odaklı MEC ödülü. Shafaie vd. (2026) [6] canlı controller deadline maliyeti. |
| Ölçülen etki | PPO + PLR %75,80 → DS %73,68. Mean latency 313,17 → 200,89 ms, enerji 88,05 → 86,00 mJ. |

> Gecikme 112,28 ms azaldı, genel başarı 2,12 yüzde puan geriledi.

Uygulamada seçilen son Compute eyleminin gözlenebilir preview sonucunda zamanında tamamlanması ve varsa kalite/güvenilirlik eşiklerini karşılaması öngörülüyorsa running potential değeri 1 olarak başlıyor. Görev için absolute deadline ile predicted finish arasındaki farkı deadline bütçesine bölerek normalize edilmiş slack elde ediyorum. Urgency = 1 − clip(slack, 0, 1), uygun eylemin potansiyeli 1 + 0,25 × urgency oluyor. Tamamlama anında ilgili potansiyel kaldırılıyor. Ajanın mevcut ödülüne F(s,s') = γΦ(s') − Φ(s), γ = 0,999 ekleniyor. Ng vd.'nin [20] potansiyel tabanlı ödül formu ve Paknejad vd.'nin [21] deadline duyarlı offloading motivasyonunu birleştiren bir uyarlama. Asıl terminal görev başarısı, gerçek simülatör sonucuna göre ölçülüyor. Bu deneyde gecikme iyileşti ancak başarı düşüşü nedeniyle DS'yi tek başına nihai PPO seçimi olarak kabul etmedim.

## 50 · PER rationale | Prioritized Experience Replay (PER) — kritik geçişleri yeniden öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Double DQN'in büyük tahmin hatası olan karar deneyimlerinden daha sık öğrenmesini ve buffer kullanımını iyileştirmek. |
| Uygulama | Replay buffer'da mutlak TD error + 10⁻⁶ önceliği, α = 0,6, β = 0,4 → 1.0 importance-sampling düzeltmesi. CL ile birlikte kullanıldı. |
| Literatür | Schaul vd. (2016) [16] PER'in temeli. Han, Chai ve Li (2025) [24] MEC offloading kararlarında prioritized replay kullanıyor. |
| Ölçülen etki | DQN + CL %74,30 → CL + PER %74,46, enerji 109,84 → 95,15 mJ, latency 245,91 → 195,39 ms. Zor başarı %53,67 → %41,00. |

> PER genel başarı ve maliyeti iyileştirdi, zor görev başarısı geriledi.

Double DQN daha önceki (state, action, reward, next state) geçişlerini replay buffer'da saklıyor. Bizim proportional PER uyarlamasında i geçişinin önceliği pᵢ = |δᵢ| + ε, ε = 10⁻⁶. Örneklenme olasılığı P(i) = pᵢ^α / Σⱼ pⱼ^α, α = 0,6 olarak belirleniyor. Importance-sampling ağırlığı (N × P(i))^(−β) normalize ediliyor ve β eğitim boyunca 0,4'ten 1'e yükseltiliyor. Mevcut deney 20.000 geçişlik buffer, 64 geçişlik minibatch, her dört adımdaki güncelleme ve 3-step return ile uygulanıyor. Schaul vd. [16] önceliklendirme ve örnekleme yanlılığını düzeltme mekanizmasının temel kaynağıdır. Han vd. (2025) [24] MEC ortamında prioritized replay ile dueling DQN tabanlı çok amaçlı offloading optimizasyonunu inceliyor. PLR bütün senaryo seed'lerini, PER ise buffer'daki tekil geçişleri önceliklendiriyor. Bu DQN sürümü CL + PER'dir ve diğer replay/sampling modülleri kapalıdır. Genel başarı artışı 0,16 puan olmasına karşın enerji ve gecikme daha düşük. Zor görev başarısındaki 12,67 puanlık düşüşü de raporluyorum.

## 51 · PPO training results | PPO — eğitim sonu validation seti
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) | + Deadline Shaping (%) |
| --- | --- | --- | --- | --- |
| 0 | 72,95 | 77,38 | 77,98 | 73,12 |
| 1 | 73,07 | 71,26 | 78,40 | 72,93 |
| 2 | 78,12 | 70,64 | 71,43 | 74,00 |
| 3 | 71,74 | 73,21 | 75,83 | 76,33 |
| 4 | 75,55 | 76,10 | 75,12 | 74,45 |
| Ortalama | 74,29 | 73,72 | 75,75 | 74,17 |

> Validation · 4.200 görev/seed · 65.536 step · preview senaryoları farklı.

Hocam, tablodaki CL sütunu beş seed’lik Curriculum Learning eğitimim. Hard Sampling ile CL'ye zor koşul örneklemesi, PLR ile de ikisine öğrenme potansiyeline göre yeniden örnekleme ekledim. Validation ortalamam CL’de %74,29, CL + HS’de %73,72, CL + HS + PLR’de %75,75 oldu. PLR ile önceki Hard Sampling konfigürasyonuma göre 2,03 yüzde puanlık yükseliş görüyorum. Beş PPO eğitiminin tamamı bitti ve seed bazındaki sonuçları checkpoint history dosyalarından doğruladım. Bu değerler eğitim sonu validation sonuçları.

Curriculum Learning’in kendi etkisini ise aşama deneyinde aynı budget ve seed ile baştan tüm koşulları gören Mixed Training kontrol grubuyla ölçtüm. Bu kontrollü deney tek seed üzerindeydi. Beş seed’lik CL/HS/PLR tablosundan ayrı yorumluyorum.

## 52 · DQN training results | Double DQN — eğitim sonu validation seti
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) | CL + PER (%) |
| --- | --- | --- | --- | --- |
| 0 | 64,05 | 68,33 | 75,69 | 75,64 |
| 1 | 64,79 | 72,62 | 58,60 | 75,45 |
| 2 | 75,33 | 65,64 | 72,52 | 74,60 |
| 3 | 64,81 | 76,71 | 71,83 | 76,76 |
| 4 | 76,60 | 72,29 | 70,74 | 75,69 |
| Ortalama | 69,11 | 71,12 | 69,88 | 75,63 |

> Validation · 4.200 görev/seed · 65.536 step · preview senaryoları farklı.

Double DQN’de CL + HS uygulandığında eğitim sonu validation ortalaması %69,11’den %71,12’ye yükseldi. CL + HS + PLR’de ortalama %69,88 oldu. PLR bu doğrulamada Hard Sampling'e göre 1,24 yüzde puan düşüş gösterdi. Özellikle seed 1'de %58,60 olan başarı ortalamayı aşağı çekti. Ardından CL ile Prioritized Experience Replay (PER) uyguladım. TD error yüksek geçişleri replay buffer içinde daha sık örnekledim. CL + PER'in eğitim sonu validation ortalaması %75,63 oldu. Model seçimine yönelik validation ve ayrı 4.200 görevli development benchmark sonuçlarını ayrı yorumluyorum.

## 53 · Validation comparison | Validation setinde Greedy’ye göre kazanım
| Training strategy | PPO success (%) | PPO Δ (pp) | DQN success (%) | DQN Δ (pp) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 71,55 | — | 71,55 | — |
| Curriculum Learning | 74,29 | +2,74 | 69,11 | −2,43 |
| CL + Hard Sampling | 73,72 | +2,17 | 71,12 | −0,43 |
| CL + HS + PLR | 75,75 | +4,20 | 69,88 | −1,67 |
| CL + HS + PLR + Deadline Shaping | 74,17 | +2,62 | — | — |
| CL + PER | — | — | 75,63 | +4,08 |

> Eğitim sonu validation seti, farklar Energy Greedy + Wait'e karşı yüzde puan cinsinden.

Bu tablo eğitim stratejilerinin aynı validation koşullarındaki etkisini gösteriyor. PPO, PLR ile Greedy’nin 4,20 yüzde puan önüne çıkıyor ve DQN'in aynı eğitim konfigürasyonundan 5,88 yüzde puan daha yüksek sonuç veriyor. DQN + PLR, Greedy’nin 1,67 yüzde puan gerisinde kaldı. Bu nedenle PPO + PLR ön adayım. Eğitim sonu model seçiminde kullanılan validation setinden sonra ayrı geliştirme görevlerinde ortak ön benchmark ile karşılaştırıyorum.

Ön benchmark için 6 deadline seviyesi × 7 load seviyesi üzerinden dengeli 42 senaryo seçtim (4.200 görev/seed). Üç verification koşulu da bu sette yer alıyor. Yoğun yük ve kısa deadline grubu 9 senaryo (900 görev), diğer koşullar 33 senaryo (3.300 görev) içeriyor. Bu görevler 37.800 görevli development benchmark'ın başarı sonuçlarından bağımsız seçilmiş bir alt kümesi. Eğitim sırasında ölçülen önceki 4.200 validation göreviyle farklı senaryo seed’lerine sahip.

## 54 · Appendix | Literature-based improvements
| Yöntem | Projedeki durum |
| --- | --- |
| Curriculum Learning [10] | Uygulandı, eşleşmiş kontrol ölçüldü. |
| Hard sampling [10, 15, 21] | Son aşamada %30 zor koşul, beş seed tam benchmark tamamlandı. |
| Maskable PPO [11] | Geçersiz eylemler için action mask kullanılıyor. |
| Prioritized Level Replay [15] | CL + HS ile birlikte uygulandı. PPO ve DQN eğitimleri tamamlandı. |
| Prioritized Experience Replay [16] | DQN + CL + PER uygulandı, beş seed ve 4.200 görevli benchmark tamamlandı. |
| Deadline-aware Reward Shaping [20, 21] | PPO + CL + HS + PLR üzerine uygulandı, beş seed ve ortak benchmark tamamlandı. |
| Risk-sensitive optimization | Zor alt grupları inceleme var. CVaR eğitimi henüz doğrulanmadı. |

> Yöntemi seçerken kazanımın bağımsız testte ve farklı seed’lerde sürmesini arıyorum.

Hard Sampling sabit bir örnekleme olasılığı kullanıyor. PLR uyarlamam geçmiş senaryolara öğrenme hatası ve yeniden görülme süresine göre dinamik öncelik atıyor. PER ise DQN'in replay buffer içindeki geçmiş geçişlerini TD error ile önceliklendiriyor. Deadline Shaping PPO için beklenen ilerlemeye ek ödül sinyali sağlıyor. CVaR, kötü sonuçların kuyruğuna göre risk ölçüsü tanımlayan henüz uygulanmamış ayrı bir araştırma adayı.

<a id="bolum-10"></a>

# 10 · Ek B · Development deneyleri

## 55 · Scheduling results | 37.800 görevli tam benchmark — CL modelleri
| Policy | Success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 81,92 | 187,88 | 0,304 |
| Maskable PPO + CL | 73,67 ± 2,77 | 87,58 | 289,08 | 0,295 |
| Double DQN + CL | 73,92 ± 3,84 | 106,14 | 248,40 | 0,242 |

> Reference Contract · 37.800 görev/seed · beş CL seed · ± standart sapma.

Bu tablo, 378 senaryodan oluşan 37.800 görevli tam development benchmark'ta yalnızca Curriculum Learning (CL) uygulanmış PPO ve DQN modellerini karşılaştırıyor. Bu nedenle 4.200 görevli preview'daki PLR ve PER adaylarıyla aynı sonuç beklenmiyor. Bir görev tamamlandığında deadline, reliability ve accuracy koşullarına bakıyorum. İzin ihlali varsa görevi başarısız sayıyorum. Energy Greedy + Wait’e göre PPO + CL 3,62 yüzde puan, DQN + CL 3,87 yüzde puan önde. DQN + CL'in başarı ortalaması PPO + CL'den 0,25 puan yüksek. PPO + CL ise DQN + CL'e göre görev başına yaklaşık %17,5 daha az cihaz enerjisi tüketiyor. Energy Greedy + Wait en düşük ortalama cihaz enerjisini ve gecikmeyi verdi.

## 56 · Workload analysis | 37.800 görevli CL benchmark — zor ve diğer koşullar
| Policy | High load / short deadline (%) | Other scenarios (%) |
| --- | --- | --- |
| Energy Greedy + Wait | 32,26 | 80,35 |
| Maskable PPO + CL | 47,84 | 80,71 |
| Double DQN + CL | 50,02 | 80,44 |

> Full CL benchmark · 8.100 zor / 29.700 diğer görev · Reference Contract.

Hocam, benim için önemli bulgulardan biri genel başarı oranının yanında ağın zorlandığı durumdaki performans. Aynı 100 görevli episode’ları, offered load ve deadline factor bakımından iki grupta inceledim. Load değeri 2,5, 3,0 veya 4,0 olduğunda ve deadline factor 1,0, 1,15 veya 1,4 olduğunda görevler birbirine daha yakın zamanlarda geliyor ve tamamlanmaları için süre daha kısıtlı. Üç verification koşulu ve her hücre için üç episode ile bu grup 81 senaryo ve 8.100 görev içeriyor.

Energy Greedy + Wait bu grupta görevlerin %32,26’sını başarıyla tamamladı. PPO %47,84, DQN %50,02 başarı sağladı. Bu, PPO için +15,58 ve DQN için +17,76 yüzde puanlık fark demek. Geri kalan 297 senaryoda üç yöntemin başarı oranı %80,35 ile %80,71 arasında. Bu koşullarda PPO'nun farkı 0,36, DQN'in farkı 0,08 yüzde puan.

Sonuç, öğrenen yöntemlerin avantajının kaynak rekabetinin daha yoğun olduğu ve karar için zamanın kısıtlı kaldığı koşullarda büyüdüğünü gösteriyor. Greedy seçili görevin anlık maliyetini değerlendiriyor. DRL ajanları, kararların sonraki durum ve ödüllere etkisini de öğrenebiliyor. Bu mekanizmanın katkısını hangi eylemler aracılığıyla sağladıklarını ayrıca karar bazında incelemem gerekiyor. Zor alt grubu development sonuçlarını incelerken belirledim. Bağımsız testte aynı tanımı korudum.

## 57 · Hard scenario results | CL benchmark — 8.100 zor görevde seed sonuçları
| Policy | Success range (%) | Seeds above Greedy | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 32,26 | — | 82,72 | 240,05 | 0,346 |
| Maskable PPO + CL | 39,84–56,52 | 5/5 | 80,32 | 484,97 | 0,363 |
| Double DQN + CL | 43,65–54,02 | 5/5 | 103,14 | 346,66 | 0,306 |

> Full CL benchmark'ın zor alt grubu · 81 senaryo · 8.100 görev/seed.

Hocam, bu avantajı yalnızca ortalama başarıya bakarak değerlendirmedim. Aynı 8.100 görevi beş PPO ve beş DQN training seed’i ile ayrı ayrı ölçtüm. PPO’nun seed bazında en düşük başarısı %39,84 ve en yüksek başarısı %56,52. DQN için bu aralık %43,65–54,02. Her iki model de beş tekrarın tamamında Energy Greedy + Wait’in %32,26 başarısını geçti. Beş eğitim tekrarı başına aynı 8.100 görev ölçüldüğünden ajan başına 40.500 görev değerlendirmesi mevcut.

Zor koşullarda PPO, görev başına 80,32 mJ enerji harcadı. Bu, Greedy’nin 82,72 mJ değerinden yaklaşık %2,9 ve DQN’in 103,14 mJ değerinden yaklaşık %22,1 düşük. DQN daha yüksek başarı ortalaması ve daha düşük gecikme sağlıyor. PPO’nun gecikmesi 484,97 ms ve izin ihlali oranı %0,363. Dolayısıyla PPO’nun enerji avantajıyla birlikte gecikme ve güvenlik maliyetlerini de göz önünde tutuyorum. Bu sonuçlar bağımsız nihai test öncesindeki development alt grup bulguları.

## 58 · Verification | 37.800 görevli CL benchmark — izin ihlali
| Verification koşulu | Energy Greedy + Wait | PPO + CL | DQN + CL |
| --- | --- | --- | --- |
| Tüm kontroller olumlu | 0 | 0 | 0 |
| Doğru onay veya ret | 0 | 0 | 0 |
| Hatalı onay | 115 | 111,4 | 91,6 |

> Full CL benchmark · her koşul 12.600 görev/seed · ortalama ihlal adedi.

Simülatörde gerçek veri durumuyla ajanın gördüğü onayı ayrı tutuyorum. Kontrol hatalı bir onay verirse action mask yanlış bir hedefi açabiliyor. Bütün ihlaller bu koşulda oluştu. Örneğin PPO’da beş koşuda 557 ihlal gördüm. Bu sonuç gerçek bir güvenlik garantisi vermiyor. Yanlış izni açma ve gereksiz yere kapatma hatalarını ayrı inceleyeceğim.

## 59 · Training strategy | 37.800 görev — CL ve CL + Hard Sampling
| Policy (five seeds) | Overall success (%) | Hard success (%) | Energy (mJ) | Latency (ms) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 32,26 | 81,92 | 187,88 |
| PPO · CL | 73,67 | 47,84 | 87,58 | 289,08 |
| PPO · CL + HS | 72,68 | 43,75 | 83,70 | 247,58 |
| DQN · CL | 73,92 | 50,02 | 106,14 | 248,40 |
| DQN · CL + HS | 73,83 | 47,06 | 100,28 | 218,98 |

> 378 ortak senaryo ve 37.800 görev/seed. Greedy bir koşu, DRL beş seed. Son aşamada %30 HS.

İlk tek seed pilotunda HS ile PPO %77,24 başarı verdi. Beş seed'lik tam development benchmark tamamlandığında ortalama %72,68 oldu. Böylece ilk tekrardaki artışın genelleşmediğini gördüm. Beş tekrarda HS, PPO genel başarısını yaklaşık 0,99 puan ve DQN genel başarısını 0,09 puan azalttı. Buna karşılık her iki yöntemin cihaz enerjisi ve ortalama gecikmesi düştü. PLR ve yeni eğitim stratejilerinin ortak 4.200 görevli karşılaştırmasını ayrı ön benchmark tablosunda gösteriyorum.

## 60 · Integration pilot | Qwen hatalarının offloading kararına etkisi
| Policy | Reference success (%) | Raw Qwen success (%) | Validated success (%) | Raw violation (%) | Validated violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 99,19 | 87,19 | 92,43 | 2,52 | 0,24 |
| PPO · CL + HS + PLR | 98,99 | 84,10 | 92,19 | 5,43 | 0,20 |
| DQN · CL + HS | 95,41 | 83,50 | 88,83 | 2,93 | 0,13 |

> İlk 2.100 görevli pilot • Median deadline 5.428 ms • Qwen inference gecikmesi dahil değil.

İlk pilotta Qwen'in hatalı izinlerini düzeltmenin hem görev başarısına hem de gerçek izin ihlali oranına katkısını gösterdim. Greedy'nin Validator sonrası PPO'dan 0,24 yüzde puan daha yüksek olduğunu da gözledim. Pilotun deadline dağılımı önceki DRL deneyinden çok daha genişti. Bu nedenle aynı fiziksel senaryolara uygun metinler hazırlayarak ikinci bir entegrasyon deneyi başlattım.

## 61 · Matched semantic results | 4.200 deadline eşleştirilmiş metin
| Metrik | Raw Qwen | Qwen + Contract Validator |
| --- | --- | --- |
| Exact Contract Accuracy | %94,40 (3.965/4.200) | %99,60 (4.183/4.200) |
| Deadline Accuracy | %100,00 | %100,00 |
| Base tier overgrant (adet) | 193 | 6 |
| Verified tier overgrant (adet) | 28 | 0 |
| Stage mismatch (adet) | 18 | 17 |
| Verified tier undergrant (adet) | 0 | 11 |

> 42 preview senaryosundaki 4.200 desteklenen isteğin semantic accuracy sonucu.

4.200 metin için Qwen inference ve Contract Validator değerlendirmesi tamamlandı. Medyan deadline 176 ms ve 900 zor görevli fiziksel dağılıma karşılık gelen bu metinlerde exact contract doğruluğu 5,19 yüzde puan arttı. Açık izin genişletme hataları azaldı. 17 stage mismatch, 6 base tier overgrant ve 11 verified tier undergrant devam ediyor. Bu veri seti yürütülmesi desteklenen görevlerden oluşuyor. Unsupported ve conflict isteklerin abstention davranışını önceki 6.480 metinli sentetik holdout üzerinden ayrıca değerlendiriyorum. Bu tablo semantic extraction sonucudur. Aynı isteklerdeki görev başarısını tamamlanan replay tablolarında ayrı gösteriyorum.

## 62 · Matched integration | Preview görevleri — Reference Contract
| Policy | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,48 | 36,44 | 85,00 | 186,31 | 0,357 |
| PPO · CL + HS + PLR | 75,82 | 49,31 | 88,04 | 314,50 | 0,348 |
| DQN · CL + HS | 74,44 | 51,42 | 103,28 | 215,68 | 0,276 |
| DQN · CL + PER | 74,58 | 40,93 | 95,52 | 195,60 | 0,314 |

> Reference Contract · 4.200 fiziksel görev · tam ms deadline · beş DRL seed.

Önceki 42 fiziksel senaryoyu ve 900 zor görevi korudum. Her görev için ayrı doğal dil isteği oluşturdum ve deadline'ı contract şemasındaki tam milisaniye değerine yuvarladım (en fazla 0,5 ms fark). Bu nedenle aynı seçilmiş checkpoint'lerle tekrar yürütülen referans contract sonuçları önceki preview tablosuna çok yakın. Örneğin DQN + HS %74,40 → %74,44 ve DQN + PER %74,46 → %74,58. Referans sözleşme üzerinden PPO %75,82, Greedy %70,48 başarı verdi. Her üç contract koşulunun karşılaştırması aşağıdaki ablation tablosunda yer alıyor.

## 63 · Matched ablation | 4.200 görev — Contract Validator etkisi
| Policy | Reference success (%) | Raw Qwen success (%) | Validated success (%) | Raw violation (%) | Validated violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,48 | 69,64 | 70,38 | 1,000 | 0,333 |
| PPO · CL + HS + PLR | 75,82 | 74,50 | 75,70 | 0,952 | 0,324 |
| DQN · CL + HS | 74,44 | 73,47 | 74,57 | 0,710 | 0,252 |
| DQN · CL + PER | 74,58 | 73,67 | 74,63 | 0,800 | 0,290 |

> 42 eşleşmiş scenario · 4.200 görev/seed · Qwen inference süresi fiziksel deadline'a eklenmedi.

Hocam, bu kez ilk 2.100 görevli pilotun geniş deadline sorununu çözdüm. 4.200 görevin median deadline değeri 176 ms. Qwen'in aynı görevlerden çıkardığı ham sözleşme ile PPO %74,50 başarı ve %0,952 izin ihlali sağladı. Contract Validator sonrasında başarı %75,70'e yükseldi ve ihlal oranı %0,324'e düştü. PPO'nun doğru referans sözleşmesiyle %75,82 olan başarısının büyük bölümünü korudum. Bütün yöntemlerin aynı istek kimlikleri, scenario seed'leri ve veri hash'leriyle değerlendirilmesini doğruladım. Dört adayda da validator genel başarıyı yükseltti, gerçek izin ihlalini azalttı.

## 64 · Matched end-to-end | Qwen + Contract Validator — dört aday
| Policy | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,38 | 36,67 | 84,77 | 185,29 | 0,333 |
| PPO · CL + HS + PLR | 75,70 ± 3,13 | 49,22 | 87,78 | 310,98 | 0,324 |
| DQN · CL + HS | 74,57 ± 1,29 | 51,47 | 102,84 | 213,13 | 0,252 |
| DQN · CL + PER | 74,63 ± 1,07 | 40,98 | 95,38 | 193,74 | 0,290 |

> 4.200 görev/seed · 900 zor görev · DRL beş seed · Greedy tek koşu · ± standart sapma.

Genel görev başarısında PPO + CL + HS + PLR %75,70 ile önde. Energy Greedy + Wait karşısında fark 5,32 yüzde puan, DQN + CL + PER karşısında yaklaşık 1,07 puan. Zor görev başarısında DQN + CL + HS %51,47 ile en yüksek değeri verdi. Greedy en düşük cihaz enerjisini ve gecikmeyi sağladı. PPO, iki DQN sürümüne göre daha düşük cihaz enerjisi tüketiyor ancak daha uzun fiziksel gecikmeye sahip. Bu nedenle genel başarısı en yüksek olan PPO sürümünü birincil aday olarak belirliyorum.

## 65 · Scale results | Daha fazla görev geldiğinde ne değişti?
| Tasks / scenario | Common scenarios | Greedy success (%) | PPO + CL (%) | DQN + CL (%) |
| --- | --- | --- | --- | --- |
| 200 | 378 / 378 | 61,99 | 68,69 | 64,52 |
| 400 | 123 / 378 (kısmi) | 48,18 | 54,99 | 47,40 |
| 800 | 15 / 378 (kısmi) | 57,27 | 61,45 | 53,13 |
| 1.600 | 9 / 378 (kısmi) | 81,31 | 79,67 | 73,62 |

> Yalnızca 200 görevli deneyde iki seed için de 378 senaryonun tümü tamamlandı.

100 görevle eğitilmiş CL modellerini, altyapıyı değiştirmeden daha büyük iş yüklerinde sınadım. Her satırda PPO ve DQN için seed 0 ve 4’ün ortak senaryolarını kullandım. Greedy’yi aynı senaryolarda bir kez değerlendirdim. 200 görevde PPO, Greedy’nin 6,70 puan önündeydi. Diğer satırlar farklı zorluklarda ve kısmi olduğu için bunlardan bir ölçeklenme eğrisi çıkarmıyorum. Örneğin 1.600 görevde yalnızca 9 ortak senaryo var.

<a id="bolum-11"></a>

# 11 · Ek C · İstatistik ve sorular

## 66 · Seed detail | Nihai testte beş eğitimin sonuçları
| Training seed | PPO · CL + HS + PLR | DQN · CL + HS | DQN · CL + PER |
| --- | --- | --- | --- |
| 0 | 77,50 | 72,87 | 74,33 |
| 1 | 78,42 | 71,49 | 75,66 |
| 2 | 71,06 | 73,52 | 73,99 |
| 3 | 75,77 | 73,95 | 76,25 |
| 4 | 74,06 | 76,25 | 74,92 |

> Reference Contract · 12.600 görev · Success (%) · Greedy aynı görevlerde %71,07.

Her satır bağımsız bir eğitim tekrarına ait. PPO’da en düşük ve en yüksek başarı arasında 7,36 puan var. DQN + PER daha dar bir aralıkta. Tek bir iyi seed seçmek yerine beşini birlikte raporladım. PPO’nun iki DQN karşısındaki ortalama farkını değerlendirirken bu değişkenliği de hesaba kattım.

## 67 · Statistical detail | PPO kaç senaryoda daha başarılıydı?
| Karşılaştırma | Önde | Geride | Eşit | Holm p |
| --- | --- | --- | --- | --- |
| PPO − Energy Greedy + Wait | 63 | 52 | 11 | 0,702 |
| PPO − DQN · CL + HS | 78 | 46 | 2 | 0,015 |
| PPO − DQN · CL + PER | 54 | 64 | 8 | 0,702 |

> Senaryo bazında kazanma sıklığı ile ortalama başarı farkı farklı soruları yanıtlar.

12.600 görevli Reference Contract testinde her senaryo için beş training seed’in ortalama başarısını aldım. Sabit PPO sürümüm CL + HS + PLR. Eşitlikleri ayırıp kalan senaryolarda iki taraflı exact sign test uyguladım. Üç karşılaştırmanın p değerlerini aynı ailede Holm yöntemiyle [27] düzelttim. Bu keşifsel kontrol senaryo yönlerinin bağımsız olduğunu ve sıfır hipotezi altında iki yönün eşit olasılıklı olduğunu varsayıyor. Eğitim seed’leri burada sabit. PPO, Greedy karşısında bazı senaryolarda büyük fark yaratıyor. Bu yüzden ortalama avantajı pozitifken kazandığı senaryo sayısı açısından net bir üstünlük görülmeyebilir. Bu testi ortalama etki için hesapladığım bootstrap aralıklarıyla karıştırmıyorum.

## 68 · Ablation intervals | Bileşen katkılarının belirsizliği
| Tam PPO eksi kontrol | Genel fark | %95 GA | Zor fark | %95 GA |
| --- | --- | --- | --- | --- |
| Fixed CPU | +5,76 | 1,28 … 10,68 | +3,13 | −2,96 … 9,16 |
| Static Strict | +12,43 | 8,30 … 16,38 | +5,49 | 2,44 … 8,56 |
| Static Loose | +3,28 | 2,01 … 4,94 | +2,07 | 0,82 … 3,73 |
| No Intentional Wait | +3,75 | 0,89 … 6,40 | +4,87 | −2,44 … 11,18 |

> Zor grupta CPU ve Wait farklarının yönü belirsiz. İki izin kıyasının aralıkları pozitif.

Her satırda Reference Contract ile tam PPO’nun başarı oranından kontrol koşulunun oranını çıkardım. Farklar yüzde puan. Beş seed ve 42 fiziksel senaryo için 20.000 eşleştirilmiş bootstrap tekrarı kullandım. Zor grupta yalnızca dokuz fiziksel senaryo var. Aralıklar çoklu karşılaştırmaya göre düzeltilmemiş keşifsel aralıklar. Bileşen etkilerini toplamak aynı kararlarda ortaya çıkan etkileşimleri gözden kaçırır.

## 69 · Appendix | Danışman soruları: yöntem ve altyapı
**Neden Energy Greedy + Wait yeterli olmayabilir?** Greedy o anki iş için süre ve enerji maliyetini gözeterek uygun bir seçim yapıyor. Yoğun yükte bir göreve yaptığı CPU tahsisi sonraki işleri etkileyebiliyor. 8.100 görevlik yoğun alt grupta öğrenen yöntemlerin başarı farkını ölçtüm. Karar bazında hangi CPU eylemlerinin bu farkı oluşturduğuna bakacağım.

**PPO’yu neden seçtim?** 12.600 görevde %75,36 başarı verdi. DQN + PER ile fark 0,33 puan. Zor görevlerdeki avantajını ve DQN’e göre düşük enerjisini, daha uzun gecikmeyle birlikte değerlendirdim.

**Wait eylemi ne kazandırıyor?** CPU boşalacağı biliniyorsa görev hemen pahalı bir yere gönderilmeden bekleyebilir. Bir sonraki simülatör olayına geçiyor ve süre azalıyor. Ortak karşılaştırmada üç yönteme de bu imkânı verdim.

**Gerçek donanımda mı çalıştın?** DRL ve Qwen eğitimini bilgisayarlarda yaptım. Offloading için 50 Device, 5 Edge ve 1 Cloud kapasitesini olay tabanlı simülasyonda temsil ettim. Enerji ve ağ parametreleri model varsayımları.

## 70 · Appendix | Danışman soruları: veri ve bilimsel katkı
**Qwen %80,68 ise neden %73,33 de yazıyor?** İlki tüm sözleşme exact match (2.614/3.240), ikincisi değerlendirmeye uygun 2.160 örnekte doğrulama sonrası izin kümelerinin eşleşmesi (1.584/2.160). İzin hatası doğrudan offloading hatasına dönüşebilir.

**Neden sentetik veri kullandın?** İzin, deadline ve doğrulama hatalarını denetimli biçimde çeşitlendirebiliyorum. Eğitim/development/holdout şablon ailelerini ayrı tuttum. Bu deney sistemin kurgulanan koşullardaki davranışını ölçüyor. Gerçek kullanıcı dağılımındaki başarının ayrıca sınanması gerekiyor.

**Tezdeki yenilik ne?** Doğrulamayla değişen izinleri hedef ve CPU seçiminde kullandım. Üç izin kuralını aynı ajanla sınadım. Strict’e göre başarı 12,43 puan arttı, Loose’a göre ihlal 6,01 puan düştü.

**%80 başarı hedefi karşılandı mı?** PPO 12.600 görevde %75,36, Qwen + Validator ile 4.200 görevde %74,80 verdi. İlk pilotta daha uzun deadline vardı. O sonucu yeni testin yerine kullanmadım.

<a id="bolum-12"></a>

# 12 · Ek D · Kaynakça ve kayıtlar

## 71 · References | Semantic-aware edge orchestration
[1] Bocci, A., Forti, S., Ferrari, G.-L. & Brogi, A. (2023). Declarative Secure Placement of FaaS Orchestrations in the Cloud-Edge Continuum. Electronics, 12(6), 1332. https://doi.org/10.3390/electronics12061332

[2] Qi, H. et al. (2026). STEPS: Semantic Contract-Guided Scheduling for LLM-Assisted Natural Language-Driven Edge AI Services. arXiv:2606.09537v2. https://arxiv.org/abs/2606.09537v2

[3] Guo, H., Xu, K., Ge, Z. & Yang, L. (2026). LLM-Enhanced Deep Reinforcement Learning for Task Offloading in Collaborative Edge Computing. arXiv:2605.05727v2. https://arxiv.org/abs/2605.05727v2

[4] Li, D. et al. (2026). Replacing Large Language Models with Jev Decision Models for Low-Latency Edge Service Orchestration. arXiv:2609.22753v2. https://arxiv.org/abs/2609.22753v2

## 72 · References | Workflow, deadline and training
[5] Yu, B., Wang, S., Wang, N. et al. (2026). Graph-structured, risk-aware edge offloading for smart-city LLM-agent workflows. Scientific Reports. https://doi.org/10.1038/s41598-026-78117-w

[6] Shafaie, D. et al. (2026). Deadline-Aware LLM-Assisted Task Offloading for Multi-access Edge Computing. arXiv:2612.17007. https://arxiv.org/abs/2612.17007

[7] Dettmers, T., Pagnoni, A., Holtzman, A. & Zettlemoyer, L. (2023). QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS. https://arxiv.org/abs/2305.14314

[8] Schulman, J. et al. (2017). Proximal Policy Optimization Algorithms. arXiv:1707.06347. https://arxiv.org/abs/1707.06347

## 73 · References | DRL training and hardware
[9] van Hasselt, H., Guez, A. & Silver, D. (2016). Deep Reinforcement Learning with Double Q-learning. AAAI. https://arxiv.org/abs/1509.06461

[10] Bengio, Y., Louradour, J., Collobert, R. & Weston, J. (2009). Curriculum Learning. ICML. https://icml.cc/2009/papers/119.pdf

[11] Huang, S. & Ontañón, S. (2020). A Closer Look at Invalid Action Masking in Policy Gradient Algorithms. arXiv:2006.14171. https://arxiv.org/abs/2006.14171

[12] Raspberry Pi. Raspberry Pi 4 Model B. https://www.raspberrypi.com/products/raspberry-pi-4-model-b/

[13] NVIDIA. Jetson Orin. https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/

[14] AWS. Amazon EC2 C7i instances. https://aws.amazon.com/ec2/instance-types/c7i/

## 74 · References | Replay ve kaynak tahsisi
[15] Jiang, M., Grefenstette, E. & Rocktäschel, T. (2021). Prioritized Level Replay. ICML. https://arxiv.org/abs/2010.03934

[16] Schaul, T., Quan, J., Antonoglou, I. & Silver, D. (2016). Prioritized Experience Replay. ICLR. https://arxiv.org/abs/1511.05952

[17] Gao, C. & Easwaran, A. (2025). Energy-Efficient Joint Offloading and Resource Allocation for Deadline-Constrained Tasks in Multi-Access Edge Computing. arXiv:2509.11162. https://arxiv.org/abs/2509.11162

[18] Yang, N., Cheng, C. & Zhang, H. (2026). Multi-Turn Reasoning LLMs for Task Offloading in Mobile Edge Computing. arXiv:2604.07148v2. https://arxiv.org/abs/2604.07148v2

[19] Wu, Q. et al. (2025). Large Language Model-Based Task Offloading and Resource Allocation for Digital Twin Edge Computing Networks. arXiv:2507.19050. https://arxiv.org/abs/2507.19050

## 75 · References | Reward Shaping ve güncel MEC çalışmaları
[20] Ng, A. Y., Harada, D. & Russell, S. (1999). Policy Invariance Under Reward Transformations: Theory and Application to Reward Shaping. Proceedings of ICML. https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf

[21] Paknejad, M., Fard Moshiri, P., Simsek, M., Kantarci, B. & Mouftah, H. T. (2025). Meeting Deadlines in Motion: Deep RL for Real-Time Task Offloading in Vehicular Edge Networks. arXiv:2507.09341. https://arxiv.org/abs/2507.09341

[22] Ma, S., Chai, Z., Li, Y., Fu, J. & Sun, L. (2025). Computation offloading for vehicular networks via sparse-attention-based multi-agent reinforcement learning. Ad Hoc Networks, 179, 104006. https://doi.org/10.1016/j.adhoc.2025.104006

[23] Teoh, J., Li, W. & Varakantham, P. (2025). Improving Environment Novelty Quantification for Effective Unsupervised Environment Design. arXiv:2502.05726. https://arxiv.org/abs/2502.05726

[24] Han, C., Chai, Z. & Li, Y. (2025). Distributed task offloading in edge computing: A multi-objective adaptive deep reinforcement learning algorithm. Engineering Applications of Artificial Intelligence, 162, 112653. https://doi.org/10.1016/j.engappai.2025.112653

## 76 · References | Gelecek deneyler ve istatistik
[25] Rutherford, A. et al. (2024). No Regrets: Investigating and Improving Regret Approximations for Curriculum Discovery. NeurIPS 37. https://proceedings.neurips.cc/paper_files/paper/2024/hash/1d0ed12c3fda52f2c241a0cebcf739a6-Abstract-Conference.html

[26] Ying, C. et al. (2022). Towards Safe Reinforcement Learning via Constraining Conditional Value-at-Risk. IJCAI. https://ijcai.org/proceedings/2022/510

[27] Holm, S. (1979). A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65–70. https://www.jstor.org/stable/4615733

## 77 · Evidence | Sonuçların kaynak kayıtları
- [DRL benchmark · 12.600 görev, yöntemler ve beş seed](../../artifacts/workflow_v1/final_independent_12600/drl_summary.json)
- [Integration · 4.200 görev, üç contract koşulu ve Qwen](../../artifacts/workflow_v1/final_independent_12600/integration_summary.json)
- [Runtime ablation · kontrol koşulları ve güven aralıkları](../../artifacts/workflow_v1/final_independent_12600/ablation/results_summary.json)
- [Fiziksel senaryolar · 126 kombinasyon](../../artifacts/workflow_v1/final_independent_12600/reference_manifest.json)
- [Entegrasyon alt kümesi · 42 senaryo](../../artifacts/workflow_v1/final_independent_12600/integration_manifest.json)

> Her senaryoda 100 görev var. Tekrarların ve alt kümelerin kapsamını bu kayıtlardan denetledim.

Sonuçları yeniden kontrol etmek için önce senaryo kimliklerini, ardından veri özetlerini ve eğitim tekrarlarını eşleştirdim. Sunumdaki oranlar iki, düşük ihlal oranları üç ondalığa yuvarlandı. Farkları her zaman yuvarlanmamış değerlerle hesapladım. Ayrıntılı yerel kayıtların bulunduğu makinede build_deck.py --verify-only ile tabloları yeniden denetleyebilirim.
