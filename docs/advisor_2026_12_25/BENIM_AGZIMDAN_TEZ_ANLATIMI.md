# Danışman görüşmesi • 29 Aralık 2026

Sunumu ilk 24 slaytta anlatıyorum. Eklerde deney ayrıntıları, olası sorular ve bağlantılı kaynakça var. Sayılar 29 Aralık’ta tamamlanmış synthetic development deneylerine ait. [25 Aralık çalışma geçmişi](CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md) önceki sürümleri anlatıyor.

## Tez ilerleme görüşmesi | Yüksek lisans tezi
Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi

> Aynı görev, hangi koşul sağlandığında cihazın dışına çıkabilir?

Hocam, bu soruyu bir kamera görüntüsü üzerinden anlatmak istiyorum. Görüntüyü işleyecek en hızlı sunucuyu bulabilirim. Ancak görüntüdeki kişilerin kimlikleri görünüyorsa kullanıcı verinin cihazdan çıkmasını sınırlandırabilir. Tezimde önce bu koşulu metinden çıkarmayı, ardından koşulun sağlandığı anda işlem yerini ve CPU payını seçmeyi araştırıyorum.

## Problem | Bir kamera kaydı ne zaman Edge’e gönderilebilir?
“Yüzleri cihazda gizle. Kontrol başarılı olursa görüntüyü Edge’e gönderebilirsin. Sonucu 500 ms içinde istiyorum.”

| Aşama | Verinin durumu | İzin verilen hedef |
| --- | --- | --- |
| Transform | Yüzleri cihazda gizliyorum. | Local |
| Verify | İşlemin sonucunu kontrol ediyorum. | Local |
| Compute | Kontrol başarılıysa iki seçenek açılıyor. | Local veya Edge |
| Compute | Kontrol başarısızsa görüntü cihazda kalıyor. | Local |

> Kontrol için geçen süre de 500 ms’lik bütçeden düşüyor.

Bu, karar mantığını göstermek için kurduğum bir örnek. İki Compute satırı aynı aşamanın olası iki sonucunu gösteriyor. Cloud izni verilmediği için iki durumda da kapalı. Kontrol başarılı olsa bile veri aktarımı uzun sürecekse Local daha iyi olabilir. Simülasyonda görüntü üzerinde gerçek bir yüz gizleme işlemi yapmıyorum. İşlem maliyetini ve doğrulama sonucunu modelliyorum.

## Araştırma sorusu | Aynı iş için izin değişince kararı nasıl güncellerim?
İlk deneylerimde metinden sabit kurallar çıkardım. Bir işlemden sonra değişen izni temsil etmek için görevi aşamalara ayırdım.

| Karar | Kullandığım bilgi | Çıktı |
| --- | --- | --- |
| Semantic extraction | Türkçe istek ve süre sınırı | Workflow contract |
| Permission control | Sözleşme ve gözlenen kontrol sonucu | Action mask |
| Task offloading | İzinler, bağlantı ve kuyruk durumu | Hedef veya bekleme |
| CPU allocation | Hedefteki boş kapasite ve kalan süre | CPU payı |

> Hipotezim, doğrulama sonrası izin değişimini izlemenin güvenli ve zamanında tamamlanan görev sayısını artırabileceği.

Sürekli Local seçmek bazı görevlerin süresini aşmasına yol açabilir. İzni en başta genişletmek ise hassas veriyi erken gönderebilir. Bu iki hatayı ayrı ayrı sayıyorum. Dinamik izinlerin katkısını göstermek için aynı görevlerde sabit ve koşullu izinleri ayrıca karşılaştırmam gerekiyor. Bugünkü üç yöntem karşılaştırması, karar algoritmasının etkisini ölçüyor.

## Related work | Doğal dil ve kaynak seçimi literatürde nasıl birleşiyor?
| Çalışma | Yazarların çözümü | Benim çalışmama etkisi |
| --- | --- | --- |
| SecFaaS2Fog [1] | Bilgi akışı ve güvenlik kurallarıyla her işlev için uygun hedefleri belirliyor. | Birden çok aşama boyunca verinin nerede işlenebildiğini izliyorum. |
| STEPS [2] | İstekten bir contract çıkarıyor. Hedef, CPU ve bandwidth seçimini birlikte ele alıyor. | En yakın örnek. Ben kontrol sonucunda hedef izinlerinin değişmesini inceliyorum. |
| LeDRL [3] | LLM, görev ve ağ durumuna göre DRL’ye strateji öneriyor. | Qwen’e verdiğim rol, metindeki izinleri ve aşamaları çıkarmak. |

> [1] Electronics, 2023. [2] ve [3] 2026 tarihli arXiv sürümleri. Tam künyeler ve bağlantılar ekte.

Hocam, doğal dilden contract üretme fikrinin güçlü bir öncülü var. Qi ve arkadaşları STEPS’te kaynak kararını bir potential game ile çözüyor. Guo ve arkadaşları LeDRL’de karar politikasına yön veriyor. Bu nedenle katkımı, kontrol sonucu değiştiğinde hangi eylemlerin açıldığı ve yanlış onayın neye mal olduğu üzerinden sınayacağım.

## Related work | Güncel çalışmalar hangi ölçümleri gerektiriyor?
| Çalışma | Çözüm | Deneyime yansıması |
| --- | --- | --- |
| Li ve ark. [4] | Aynı validator ve scheduler ile farklı dil modellerinin karar süresini karşılaştırıyor. | Aynı isteklerle küçük bir model ve Qwen’i karşılaştırmalıyım. |
| UGQP [5] | Workflow bağımlılıklarını, kuyrukları ve riski birlikte izleyerek PPO ile hedef seçiyor. | Sadece ortalamaya bakarsam yoğun yükteki farkı kaçırabilirim. |
| Shafaie ve ark. [6] | LLM karar süresini izliyor. Yanıt geç kalırsa yedek yöntemi çalıştırıyor. | Qwen’in metni yorumladığı süreyi de deadline hesabına katmalıyım. |

> [4] Eylül 2026, arXiv. [5] Scientific Reports, 2026. [6] 10 Aralık 2026, arXiv.

Bu çalışmalardaki başarı yüzdelerini kendi tablomun yanına koymadım. Örneğin UGQP bir LLM-agent workflow için kaliteyi bir proxy ile ölçüyor. Benim başarı tanımımda izin ihlali olan görev başarısız sayılıyor. Ortak bir deney için aynı iş yükünü, yetkileri, CPU seçeneklerini ve süre bütçesini kullanmam gerekiyor.

## System design | Qwen ne çıkarıyor, karar ajanı ne seçiyor?
![Architecture — dashed line: planned integration](../advisor_assets/mec_semantik_mimari.png)

> Bugünkü simülasyonda karar ajanına senaryonun referans sözleşmesini verdim.

Qwen3-8B’yi 4-bit QLoRA (rank 8, 1 epoch) ile Türkçe istekten yapılandırılmış alanlar çıkaracak şekilde eğittim [7]. Simülatör izinlere ve kaynak durumuna göre kullanılabilir eylemleri belirliyor. Maskable PPO veya Double DQN bu seçeneklerden birini seçiyor [8, 9]. Henüz Qwen’in hatasının görev başarısına etkisini ölçmedim. İki bileşeni ayrı ölçmem, hatanın kaynağını bulmamı kolaylaştırıyor.

## Simulation topology | 50 cihaz, 5 Edge server ve 1 Cloud instance
![Device / Edge / Cloud topology](../advisor_assets/mec_topoloji_50_5_1.png)

> Şekilde yakın bağlantılar çizildi. Her cihaz diğer dört Edge server’a da erişebiliyor.

Her on cihazın yakın olduğu bir Edge var. Yakın bağlantıyı 50–200, diğerlerini 10–100 Mbit/s aralığından örnekliyorum. Cloud yolunda ayrıca 100–1.000 Mbit/s backhaul ve tek yönde 5–25 ms ek gecikme var. Bu değerler simülasyon varsayımları. GHz işlemci saat hızını, Mbit/s veri aktarım hızını gösteriyor. Radyo taşıyıcı frekansı bu modelde yer almıyor.

## Experiment design | Üç yöntemi ortak koşullarda karşılaştırdım
| Policy | Kararı nasıl veriyor? |
| --- | --- |
| Energy Greedy + Wait | Süresi en yakın işe öncelik veriyor. Deadline’a uygun daha düşük cihaz enerjili seçeneği tercih ediyor ve bekleyebiliyor. |
| Maskable PPO | Geçerli eylemler için bir olasılık dağılımı öğreniyor. |
| Double DQN | Geçerli eylemlerin gelecekte sağlayacağı toplam ödülü tahmin ediyor. |

> 6 deadline katsayısı × 7 yük seviyesi × 3 verification koşulu × 3 tekrar = 378 senaryo.

Her senaryoda 100 görev var. Toplam 37.800 farklı görev örneğini bütün yöntemlere aynı senaryo seed’leriyle sundum. İki öğrenen yöntemde beş ayrı training seed kullandım. Energy Greedy + Wait'i aynı senaryolarda bir kez çalıştırdım. Wait seçeneği bir sonraki olaya kadar kararı erteleyebiliyor. Süre bu sırada ilerliyor. Eğitimde iki ajana da örnek kararlar gösterdim. Ödülde başarı, izin ihlali, tamamlanamayan işler, bekleme, gecikme ve cihaz enerjisi yer alıyor.

Hocam, PPO ve DQN'e Wait seçeneği verdim ve cihaz enerjisini reward function'a dahil ettim. Bu nedenle ana karşılaştırma için enerjiye duyarlı ve bekleme yeteneği olan Greedy'yi seçtim. Üç yöntem aynı senaryoları, izinleri, CPU paylarını, ağ ve enerji modelini kullanıyor. Greedy süreye uyabilecek seçenekler arasında daha düşük cihaz enerjisini önceliklendiriyor. PPO ve DQN ise başarı, enerji, gecikme ve ihlal maliyetini birlikte içeren reward function üzerinden policy öğreniyor.

## Curriculum Learning | Neden ve nasıl aşamalı eğitim uyguladım?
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

**Görev sayısını artırmak aşamalı eğitim mi?** Bu deneyde episode başına 100 görev kullandım. 200, 400, 800 ve 1.600 görevli deneyler ise 100 görevle eğitilmiş policy’nin daha büyük iş yüklerindeki davranışını ölçtüğüm scale transfer çalışması.

## Curriculum results | Aşamalı eğitim başarıyı nasıl etkiledi?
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

## DRL algorithms | Maskable PPO ve Double DQN ne anlama geliyor?
| Policy | Algoritmanın özelliği | Offloading kararındaki karşılığı |
| --- | --- | --- |
| Maskable PPO | Action mask, geçersiz eylemleri policy seçiminden çıkarır. | İzin verilmeyen Edge veya Cloud ve tahsis edilemeyen CPU payları seçilemez. |
| Double DQN | Online network en iyi eylemi seçer, target network seçilen eylemin değerini hesaplar. | Offloading ve CPU kararlarının beklenen ödülünü daha dengeli tahmin etmeyi amaçlar. |

> Action mask her iki DRL ajanında da uygulanıyor. İzin kontrolü ajanın gözlediği verification sonucuna dayanıyor.

Hocam, Proximal Policy Optimization (PPO), hangi geçerli eylemin hangi olasılıkla seçileceğini öğrenen bir policy gradient algoritmasıdır. Maskable PPO’da o anda izin dışı veya fiziksel olarak uygulanamayan kararlar action mask ile eleniyor [8, 11]. Örneğin ham kamera verisine yalnızca Local izni verilmişse Edge ve Cloud seçimleri maskeleniyor. Verification onayından sonra sözleşmenin izin verdiği hedefler açılabiliyor. Hatalı onay varsa gerçek veri durumuna göre ihlal ortaya çıkabileceği için bu durumu ayrıca ölçüyorum.

Double DQN ise Deep Q-Network'ün bir geliştirmesi. Gelecekteki eylemi seçmek ve o eylemin beklenen ödül değerini hesaplamak için online network ve target network ayrı roller üstleniyor. Bu ayrım klasik Q-learning’de ortaya çıkabilen sistematik fazla değer tahminlerini azaltmayı amaçlıyor [9]. Benim DQN uygulamamda da yalnızca action mask ile izin verilen eylemler seçilebiliyor. Her iki ajan, aynı fiziksel simülasyon ve reward function üzerinde eğitiliyor.

## Training variants | Eğitim stratejilerini nasıl birleştirdim?
| Training strategy | Uygulama | Amaç |
| --- | --- | --- |
| Curriculum Learning (CL) | Üç aşamada düşük yükten tüm koşullara geçiş. | Erken öğrenmeyi kolaylaştırmak. |
| CL + Hard Sampling (HS) | Son aşamada %30 olasılıkla yüksek yük ve kısa deadline seçmek. | Ajanın zor koşullarla daha sık karşılaşmasını sağlamak. |
| CL + HS + Prioritized Level Replay (PLR) | Son aşamada %50 olasılıkla önceden görülen senaryolara dönmek. Öğrenme hatası yüksek ve uzun süredir görülmeyen senaryolara öncelik vermek. | Öğrenme potansiyeli yüksek senaryolardan tekrar deneyim kazanmak. |

> Her konfigürasyonda Maskable PPO ve Double DQN kullanıyorum. Eğitim bütçesi 65.536 step.

Hard Sampling, Curriculum Learning’in üçüncü aşamasındaki senaryo dağılımını değiştiriyor. Prioritized Level Replay ise ajan tarafından daha önce görülen örnekleri öğrenme sinyaline göre yeniden seçiyor [15]. Bu çalışmada PPO için rollout advantage büyüklüğünü, DQN için TD error büyüklüğünü öncelik hesabında kullandım. Yeni senaryolar Hard Sampling dağılımından geliyor, replay seçildiğinde daha önce karşılaşılan bir eğitim senaryosu tekrar oluşturuluyor. Her iki ajan için de aynı aşamalar ve öğrenme bütçesi kullanılıyor.

## PPO training results | PPO eğitim yöntemlerinin seed bazında karşılaştırması
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) |
| --- | --- | --- | --- |
| 0 | 72,95 | 77,38 | 77,98 |
| 1 | 73,07 | 71,26 | 78,40 |
| 2 | 78,12 | 70,64 | 71,43 |
| 3 | 71,74 | 73,21 | 75,83 |
| 4 | 75,55 | 76,10 | 75,12 |
| Ortalama | 74,29 | 73,72 | 75,75 |

> 4.200 ortak validation görevi, 65.536 step sonundaki başarı. Her sütun beş seed.

Hocam, tablodaki CL sütunu beş seed’lik Curriculum Learning eğitimim. Hard Sampling ile CL'ye zor koşul örneklemesi, PLR ile de ikisine öğrenme potansiyeline göre yeniden örnekleme ekledim. Validation ortalamam CL’de %74,29, CL + HS’de %73,72, CL + HS + PLR’de %75,75 oldu. PLR ile önceki Hard Sampling konfigürasyonuma göre 2,03 yüzde puanlık yükseliş görüyorum. Beş PPO eğitiminin tamamı bitti ve seed bazındaki sonuçları checkpoint history dosyalarından doğruladım. Bu değerler eğitim sonu validation sonuçları.

Curriculum Learning’in kendi etkisini ise önceki slaytta aynı budget ve seed ile baştan tüm koşulları gören Mixed Training kontrol grubuyla ölçtüm. Bu kontrollü deney tek seed üzerindeydi. Beş seed’lik CL/HS/PLR tablosundan ayrı yorumluyorum.

## DQN training results | Double DQN eğitim yöntemlerinin seed bazında karşılaştırması
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) |
| --- | --- | --- | --- |
| 0 | 64,05 | 68,33 | 75,69 |
| 1 | 64,79 | 72,62 | 58,60 |
| 2 | 75,33 | 65,64 | 72,52 |
| 3 | 64,81 | 76,71 | 71,83 |
| 4 | 76,60 | 72,29 | 70,74 |
| Ortalama | 69,11 | 71,12 | 69,88 |

> 4.200 ortak validation görevi, 65.536 step sonundaki başarı. Her sütun beş seed.

Double DQN’de CL + HS uygulandığında eğitim sonu validation ortalaması %69,11’den %71,12’ye yükseldi. Bu artış 2,00 yüzde puan. CL + HS + PLR’de ortalama %69,88 oldu. PLR bu doğrulamada Hard Sampling'e göre 1,24 yüzde puan düşüş gösterdi. Özellikle seed 1'de %58,60 olan başarı ortalamayı aşağı çekti. DQN için Prioritized Experience Replay ayrı bir yöntem. Mevcut deneyde TD error değerlerini senaryoları önceliklendirmek için kullanıyorum. Experience Replay'deki tekil geçişleri önceliklendirme ayrı bir deney adayı.

## Validation comparison | Eğitim stratejileri Greedy’ye göre ne kazandırdı?
| Training strategy | PPO success (%) | PPO Δ (pp) | DQN success (%) | DQN Δ (pp) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 71,55 | — | 71,55 | — |
| Curriculum Learning | 74,29 | +2,74 | 69,11 | −2,43 |
| CL + Hard Sampling | 73,72 | +2,17 | 71,12 | −0,43 |
| CL + HS + PLR | 75,75 | +4,20 | 69,88 | −1,67 |

> 4.200 validation görevi. Farklar Energy Greedy + Wait’e karşı yüzde puan cinsinden.

Bu tablo eğitim stratejilerinin aynı validation koşullarındaki etkisini gösteriyor. PPO, PLR ile Greedy’nin 4,20 yüzde puan önüne çıkıyor ve DQN'in aynı eğitim konfigürasyonundan 5,88 yüzde puan daha yüksek sonuç veriyor. DQN + PLR, Greedy’nin 1,67 yüzde puan gerisinde kaldı. Bu nedenle PPO + PLR ön adayım. Eğitim sonu model seçiminde kullanılan validation setinden sonra ayrı geliştirme görevlerinde ortak ön benchmark ile karşılaştırıyorum.

Ön benchmark için 6 deadline seviyesi × 7 load seviyesi üzerinden dengeli 42 senaryo seçtim (4.200 görev/seed). Üç verification koşulu da bu sette yer alıyor. Yoğun yük ve kısa deadline grubu 9 senaryo (900 görev), diğer koşullar 33 senaryo (3.300 görev) içeriyor. Bu görevler 37.800 görevli development benchmark'ın başarı sonuçlarından bağımsız seçilmiş bir alt kümesi. Eğitim sırasında ölçülen önceki 4.200 validation göreviyle farklı senaryo seed’lerine sahip. Tam benchmark 378 senaryo üzerinden yürütülecek. Ön benchmark'ta Energy Greedy + Wait ile Maskable PPO ve Double DQN'in CL, CL + HS, CL + HS + PLR sürümlerini aynı görevlerde karşılaştırdım. Geriye kalan bağımsız holdout deneyinde policy seçiminin genellenebilirliğini sınayacağım.

Makaleye eğitim stratejilerinin validation tablosunu, 4.200 görevli ön karşılaştırmayı ve 37.800 görevli tam karşılaştırmayı ayrı deney tabloları olarak aktarmayı planlıyorum. Policy seçimini başarı, cihaz enerjisi, gecikme ve izin ihlali kanıtları üzerinden savunacağım.

## Preview results | 4.200 karma görevde bütün eğitim sürümleri
| Policy & training | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,40 | 36,22 | 85,01 | 186,61 | 0,357 |
| PPO · CL | 74,33 ± 2,87 | 50,02 | 90,53 | 278,94 | 0,348 |
| PPO · CL + HS | 73,31 ± 3,46 | 46,16 | 86,69 | 243,24 | 0,357 |
| PPO · CL + HS + PLR | 75,80 ± 3,18 | 49,42 | 88,05 | 313,17 | 0,348 |
| DQN · CL | 74,30 ± 3,71 | 53,67 | 109,84 | 245,91 | 0,262 |
| DQN · CL + HS | 74,40 ± 1,25 | 51,00 | 103,34 | 216,58 | 0,276 |
| DQN · CL + HS + PLR | 71,67 ± 6,42 | 46,20 | 108,93 | 225,91 | 0,257 |

> 42 karma senaryo ve 4.200 görev/seed. Her DRL sürümü beş seed. ± başarı standart sapması.

Hocam, ajan seçiminden önce her iki DRL algoritmasının bütün eğitim sürümlerini aynı 4.200 development görevinde ölçtüm. Her sürüm için beş seed, yani 21.000 görev değerlendirmesi var. Önceden tamamlanan benchmark'lardan aynı senaryoları aldım ve eksik senaryoları ayrıca değerlendirdim.

PPO + CL + HS + PLR genel başarıda %75,80 ile en yüksek sonucu verdi. Greedy’ye göre fark 5,39 yüzde puan. Aynı konfigürasyon DQN’de %71,67 başarı sağladı. DQN’in genel başarı açısından en iyi sürümü CL + HS (%74,40), zor koşullarda en yüksek başarıyı sağlayan sürümü ise CL (%53,67). PPO + PLR, DQN + HS’ye göre cihaz başına görev enerjisini yaklaşık %14,8 azaltırken ortalama görev gecikmesi 313,17 ms; DQN + HS’de bu değer 216,58 ms. DQN + HS’nin beş seed’deki başarı standart sapması da daha düşük (1,25 yüzde puan). PPO + PLR en yüksek genel başarı ve DQN'e göre enerji avantajıyla ön adayım. DQN + HS, gecikme ve eğitim tekrarları arasındaki istikrar açısından güçlü bir aday. Bu değerlendirmeyi 37.800 görevli tam benchmark ile doğrulayacağım.

Tam veri tablosu ve seed sonuçları [variant comparison](../../artifacts/workflow_v1/hardware_network_100_plr_preview/variant_comparison.csv) dosyasında yer alıyor.

## Semantic extraction | Qwen hangi alanları doğru çıkarıyor?
| Qwen3-8B · QLoRA v4 | Doğru / Ölçülen | Accuracy |
| --- | --- | --- |
| Deadline | 3.240 / 3.240 | %100,00 |
| Başlangıç izinleri | 1.782 / 2.160 | %82,50 |
| Doğrulama sonrası izinler | 1.584 / 2.160 | %73,33 |
| Tüm sözleşme (Exact match) | 2.614 / 3.240 | %80,68 |

> 37.216 training örneği • 3.240 development örneği • 6.480 ayrılmış holdout örneği

Bu Qwen eğitiminde 37.216 metin, bir epoch ve 4.652 optimizer update kullandım. Burada iki farklı soruyu yanıtlıyorum. Tüm sözleşme 3.240 isteğin 2.614’ünde doğru. İzin alanını değerlendirebildiğim 2.160 isteğin 576’sında doğrulama sonrasındaki hedef kümesi hatalı. Kalan 1.080 metinde bu alanı puanlamıyorum. Bu nedenle iki yüzdeyi aynı payda üzerinden okuyamam. Development bölümünde 12 alan ve 18 şablon ailesi var. Train bölümünde 12 alan ve 84 aile, holdout bölümünde 16 alan ve 27 aile bulunuyor. Sentetik isteklerin insan dilini ne ölçüde temsil ettiğini ayrıca sınamam gerekiyor.

Qwen v3 ve Qwen v4'ü aynı 3.240 development metni üzerinde de karşılaştırdım. Tam contract exact match v3'te %36,23, v4'te %80,68 oldu. QLoRA eğitimi ve veri sürümünü birlikte yenilediğim bu karşılaştırmada yuvarlanmamış değerlerle 44,44 yüzde puan artış ölçtüm.

## Scheduling results | Hangi yöntem kaç görevi başarıyla tamamladı?
| Policy | Success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 81,92 | 187,88 | 0,304 |
| Maskable PPO | 73,67 ± 2,77 | 87,58 | 289,08 | 0,295 |
| Double DQN | 73,92 ± 3,84 | 106,14 | 248,40 | 0,242 |

> Success için ± değeri beş training seed’in standart sapmasıdır. Enerji ve gecikme görev başına ortalamadır.

Bir görev tamamlandığında deadline, reliability ve accuracy koşullarına bakıyorum. İzin ihlali varsa görevi başarısız sayıyorum. Energy Greedy + Wait’e göre PPO 3,62 yüzde puan, DQN 3,87 yüzde puan önde. DQN’in başarı ortalaması PPO’dan 0,25 puan yüksek. PPO ise DQN’e göre görev başına yaklaşık %17,5 daha az cihaz enerjisi tüketiyor. Energy Greedy + Wait en düşük ortalama cihaz enerjisini ve gecikmeyi verdi. Bunlar referans sözleşmeli development sonuçları.

## Workload analysis | PPO ve DQN yoğun yükte daha fazla görevi tamamladı
| Policy | High load / short deadline (%) | Other scenarios (%) |
| --- | --- | --- |
| Energy Greedy + Wait | 32,26 | 80,35 |
| Maskable PPO | 47,84 | 80,71 |
| Double DQN | 50,02 | 80,44 |

> Yoğun ve kısa süreli grupta yük ≥ 2,5 ve deadline katsayısı ≤ 1,4. Her iki koşul birlikte aranıyor.

Hocam, benim için önemli bulgulardan biri genel başarı oranının yanında ağın zorlandığı durumdaki performans. Aynı 100 görevli episode’ları, offered load ve deadline factor bakımından iki grupta inceledim. Load değeri 2,5, 3,0 veya 4,0 olduğunda ve deadline factor 1,0, 1,15 veya 1,4 olduğunda görevler birbirine daha yakın zamanlarda geliyor ve tamamlanmaları için süre daha kısıtlı. Üç verification koşulu ve her hücre için üç episode ile bu grup 81 senaryo ve 8.100 görev içeriyor.

Energy Greedy + Wait bu grupta görevlerin %32,26’sını başarıyla tamamladı. PPO %47,84, DQN %50,02 başarı sağladı. Bu, PPO için +15,58 ve DQN için +17,76 yüzde puanlık fark demek. Geri kalan 297 senaryoda üç yöntemin başarı oranı %80,35 ile %80,71 arasında. Bu koşullarda PPO'nun farkı 0,36, DQN'in farkı 0,08 yüzde puan.

Sonuç, öğrenen yöntemlerin avantajının kaynak rekabetinin daha yoğun olduğu ve karar için zamanın kısıtlı kaldığı koşullarda büyüdüğünü gösteriyor. Greedy seçili görevin anlık maliyetini değerlendiriyor. DRL ajanları, kararların sonraki durum ve ödüllere etkisini de öğrenebiliyor. Bu mekanizmanın katkısını hangi eylemler aracılığıyla sağladıklarını ayrıca karar bazında incelemem gerekiyor. Zor alt grubu development sonuçlarını incelerken belirledim. Bir sonraki bağımsız deneyde tanımını önceden sabitleyeceğim.

## Hard scenario results | Zor koşullardaki kazanım beş seed’de de görüldü
| Policy | Success range (%) | Seeds above Greedy | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 32,26 | — | 82,72 | 240,05 | 0,346 |
| Maskable PPO | 39,84–56,52 | 5/5 | 80,32 | 484,97 | 0,363 |
| Double DQN | 43,65–54,02 | 5/5 | 103,14 | 346,66 | 0,306 |

> 81 ortak senaryo, 8.100 görev. PPO ve DQN için beş training seed; Greedy için bir kural tabanlı koşu.

Hocam, bu avantajı yalnızca ortalama başarıya bakarak değerlendirmedim. Aynı 8.100 görevi beş PPO ve beş DQN training seed’i ile ayrı ayrı ölçtüm. PPO’nun seed bazında en düşük başarısı %39,84 ve en yüksek başarısı %56,52. DQN için bu aralık %43,65–54,02. Her iki model de beş tekrarın tamamında Energy Greedy + Wait’in %32,26 başarısını geçti. Beş eğitim tekrarı başına aynı 8.100 görev ölçüldüğünden ajan başına 40.500 görev değerlendirmesi mevcut.

Zor koşullarda PPO, görev başına 80,32 mJ enerji harcadı. Bu, Greedy’nin 82,72 mJ değerinden yaklaşık %2,9 ve DQN’in 103,14 mJ değerinden yaklaşık %22,1 düşük. DQN daha yüksek başarı ortalaması ve daha düşük gecikme sağlıyor. PPO’nun gecikmesi 484,97 ms ve izin ihlali oranı %0,363. Dolayısıyla PPO’nun enerji avantajıyla birlikte gecikme ve güvenlik maliyetlerini de göz önünde tutuyorum. Bu sonuçlar bağımsız nihai test öncesindeki development alt grup bulguları.

## Verification | İzin ihlalleri hangi durumda ortaya çıktı?
| Verification koşulu | Energy Greedy + Wait | PPO | DQN |
| --- | --- | --- | --- |
| Tüm kontroller olumlu | 0 | 0 | 0 |
| Doğru onay veya ret | 0 | 0 | 0 |
| Hatalı onay | 115 | 111,4 | 91,6 |

> Her satırda 12.600 görev var. Tabloda bir koşu başına ortalama ihlal sayısını gösteriyorum.

Simülatörde gerçek veri durumuyla ajanın gördüğü onayı ayrı tutuyorum. Kontrol hatalı bir onay verirse action mask yanlış bir hedefi açabiliyor. Bütün ihlaller bu koşulda oluştu. Örneğin PPO’da beş koşuda 557 ihlal gördüm. Bu sonuç gerçek bir güvenlik garantisi vermiyor. Yanlış izni açma ve gereksiz yere kapatma hatalarını ayrı inceleyeceğim.

## Training strategy | Yoğun senaryoları daha sık gösterince ne değişti?
| Tek eşleşmiş seed | Overall success (%) | Hard success (%) | Energy (mJ) | Latency (ms) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 32,26 | 81,92 | 187,88 |
| PPO · ana eğitim | 73,40 | 47,07 | 111,18 | 210,51 |
| PPO · hard sampling | 77,24 | 54,20 | 86,85 | 429,04 |
| DQN · ana eğitim | 67,33 | 43,65 | 111,27 | 234,80 |
| DQN · hard sampling | 73,54 | 49,64 | 103,69 | 219,71 |

> Son aşama: %30 hard sampling • Energy ve latency bütün 37.800 görev üzerinden.

Aynı seed ve aynı 378 senaryo için PPO 3,84 puan, DQN 6,21 puan kazandı. Özellikle 8.100 görevlik zor grupta hard sampling sonrasında PPO %47,07’den %54,20’ye, DQN %43,65’ten %49,64’e yükseldi. Yuvarlanmamış oranlarla artışlar sırasıyla 7,12 ve 5,99 yüzde puan. Bu tek eşleşmiş seed’de hard sampling uygulanan PPO, zor grupta Greedy’nin 21,94 ve DQN’in 4,56 yüzde puan önünde. Bütün 37.800 görev üzerinden ölçülen enerji ve gecikme sonuçlarında PPO’nun cihaz enerjisi 111,18 mJ’den 86,85 mJ’ye indi. Ortalama gecikmesi 210,51 ms’den 429,04 ms’ye yükseldi. Tekrarlarda kazanç korunursa yeni eğitim düzenini bağımsız deney öncesinde sabitleyeceğim.

## Araştırma planı | Uçtan uca değerlendirmeyi nasıl tamamlayacağım?
| Adım | Ölçeceğim etki |
| --- | --- |
| 1   Tekrarlar ve ölçek | Aynı kazanım farklı seed’lerde ve 200, 400, 800, 1.600 görevde sürüyor mu? |
| 2   Semantic ablation | Aynı göreve referans sözleşme, kural tabanlı çıkarım ve Qwen çıktısı verirsem ne değişiyor? |
| 3   End-to-end evaluation | Qwen’in karar süresi ve hataları başarıya, enerjiye ve izin ihlallerine nasıl yansıyor? |
| 4   Independent test | Yöntemleri sabitledikten sonra ayrılmış veride eşleştirilmiş farklar ve güven aralıkları ne gösteriyor? |

> Ölçek deneyinde cihaz ve sunucu sayıları sabit. Görev sayısı artıyor.

Tez başlığındaki LLM yönlendirmesinin değerini ikinci ve üçüncü adımla ölçeceğim. Aynı istek için kurallarla ve Qwen ile elde ettiğim sözleşmeleri aynı scheduler’a vereceğim. Geçersiz veya çelişkili bir istek gelirse hangi durumda işlemi durduracağımı ve bunu nasıl puanlayacağımı da önceden belirlemeliyim. Metin ve simülasyon için ayrı holdout kullanacağım.

## Danışman görüşmesi | Tezde hangi iddiayı sınamak istiyorum?
| Danışmanımla netleştireceğim konu | Benim önerim |
| --- | --- |
| Ana katkı | Türkçe istekteki koşulu doğrulama sonucuna bağlayıp izin verilen hedefleri çalışma sırasında güncellemek. |
| Model seçimi | Önce izin ihlali sınırını belirlemek. Ardından başarı, cihaz enerjisi ve gecikmeyi birlikte değerlendirmek. |
| Kanıt düzeyi | Ayrılmış sentetik testte karar süresini de ölçmek, insan verisiyle dış geçerliliği daha sonra sınamak. |

> En büyük açık, yanlış bir iznin gerçek karar hattında kaç görevi etkilediğini ölçmek.

Hocam, şu aşamada PPO’nun yoğun koşullarda Greedy’ye karşı avantajını ve DQN’e göre enerji kazancını gösterebiliyorum. Danışmak istediğim konu, ihlal için hangi toleransı kabul edeceğimiz. Eğer sıfır ihlal şartsa hatalı onay durumunda nasıl davranacağımızı önce çözmemiz gerekiyor. Son yöntem seçimini bu ölçüte göre yapmayı öneriyorum.

## Appendix | Hardware-informed simulation parameters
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

## Appendix | State, action and reward
| Bileşen | Deneyde kullandığım bilgi veya karar |
| --- | --- |
| State | Kalan süre, işlem ve transfer maliyeti, izinler, boş CPU payı, kuyruk, cihaz enerji bütçesi |
| Action | Workflow + hedef + CPU payı veya Wait; kullanılabilir eylemlere action mask |
| Device energy | CPU 0,9 W; Tx 0,5 W; Rx 0,3 W; idle 0,05 W (model varsayımı) |
| Terminal reward | S − 2V − I − 0,05(E/0,05) − 0,1(T/0,5) |

> S: success, V: violation, I: incomplete, E: device energy (J), T: latency (s).

Bu terminal ödülüne gözlenen ilerlemeye bağlı dispatch shaping ve kaynak/bekleme cezaları ekleniyor. Ana konfigürasyonda gamma 0,999, her eğitim için 65.536 adım, her yöntem için 5 seed, 32 teacher episode, 3 teacher epoch var. PPO imitation weight 0,1 ve DQN 3-step return kullanıyor. Buradaki formül terminal bileşenini gösteriyor. Tam uygulama `src/task_offloading/env/workflow.py` dosyasında. Eğitim verisi ayrı bir sabit metin tablosu yerine episode sırasında üretilen simülasyon durumları ve geçişlerden oluşuyor.

## Appendix | İlk CPU tahsisi deneyinde ne öğrendim?
| Scheduler | Success (%) | Latency (ms) | Energy (mJ) |
| --- | --- | --- | --- |
| EDF · Fixed share | 26,91 | 316,03 | 7,32 |
| EDF · Dynamic (full) | 39,59 | 277,93 | 3,83 |
| EDF · Adaptive share | 35,87 | 296,53 | 5,44 |
| FIFO · Fixed share | 25,54 | 346,33 | 7,32 |
| FIFO · Dynamic (full) | 36,57 | 315,46 | 3,83 |

> 8.100 episode, yöntem başına 113.400 görev • Önceki prototip

İlk EDF deneyinde sabit CPU payından daha fazla pay verebilen yönteme geçince başarı 12,68 puan arttı. Bu deneyde dynamic (full) bütün dispatch’lerde iki payı da kullandı. Adaptive ise yarım veya tam pay arasında seçim yaptı. Bu nedenle ilk sonuç, daha büyük CPU tahsisinin faydasını gösteriyor. Birden fazla görevin aynı anda kaynak kullanmasının avantajını yeni topolojide ayrıca ölçmem gerekiyor. Geçmiş deneyin kapasite ve iş yükü bugünkü 50/5/1 benchmark’tan farklı.

## Appendix | Koşullu izin mekanizmasının ilk sonuçları
| Policy · dynamic CPU + wait | Success · stress (%) | Success · relaxed (%) | Violation · relaxed (%) |
| --- | --- | --- | --- |
| Strict | 19,71 | 35,70 | 0,000 |
| Loose | 41,79 | 66,58 | 16,332 |
| Conditional | 48,59 | 77,00 | 0,834 |

> Her süre koşulunda 8.100 episode ve yöntem başına 113.400 görev • Önceki prototip

Bu deneyde Strict başlangıçtaki izinleri korudu. Loose doğrulama sonucunu beklemeden sonraki izinleri açtı. Conditional doğrulama sonucunu kullandı. Üç yöntemde aynı CPU ve Wait stratejisiyle izin modelini karşılaştırdım. Geniş deadline koşulunda Conditional, Loose’a göre hem daha fazla görevi başarıyla tamamlıyor hem de daha düşük ihlal oranına sahip. Sıkı izinlerin sıfır ihlal avantajı var fakat başarı oranı düşük. Hatalı onay nedeniyle Conditional’da hâlâ ihlal oluşuyor. Bu sonuçların yeni topolojideki ablation ile doğrulanması gerekiyor.

## Appendix | Literature-based improvements
| Yöntem | Projedeki durum |
| --- | --- |
| Curriculum Learning [10] | Uygulandı; eşleşmiş kontrol ölçüldü. |
| Hard sampling | Son aşamada %30 zor koşul; tek seed pilot tamamlandı. |
| Maskable PPO [11] | Geçersiz eylemler için action mask kullanılıyor. |
| Prioritized Level Replay [15] | CL + HS ile birlikte uygulandı. PPO ve DQN eğitimleri tamamlandı. |
| Prioritized Experience Replay [16] | Aday; DQN önem skorlu replay henüz ayrı deneyle doğrulanmadı. |
| Risk-sensitive optimization | Zor alt grupları inceleme var. CVaR eğitimi henüz doğrulanmadı. |

> Yöntemi seçerken kazanımın bağımsız testte ve farklı seed’lerde sürmesini arıyorum.

Hard Sampling sabit bir örnekleme olasılığı kullanıyor. PLR uyarlamam ise geçmiş senaryolara öğrenme hatası ve yeniden görülme süresine göre dinamik öncelik atıyor. CVaR, kötü sonuçların kuyruğuna göre risk ölçüsü tanımlar. Prioritized Experience Replay ve CVaR ayrı araştırma adayları.

## Appendix | Danışman soruları: yöntem ve altyapı
**Neden Energy Greedy + Wait yeterli olmayabilir?** Greedy o anki iş için süre ve enerji maliyetini gözeterek uygun bir seçim yapıyor. Yoğun yükte bir göreve yaptığı CPU tahsisi sonraki işleri etkileyebiliyor. 8.100 görevlik yoğun alt grupta öğrenen yöntemlerin başarı farkını ölçtüm. Karar bazında hangi CPU eylemlerinin bu farkı oluşturduğuna bakacağım.

**PPO neden tercih edilecek?** DQN’in bugünkü genel başarı ortalaması biraz yüksek. PPO’nun düşük cihaz enerjisi ve zor örneklemedeki pilot kazanımı bir tercih gerekçesi olabilir. Beş eşleşmiş tekrar ve bağımsız testten sonra karar vereceğim.

**Wait eylemi ne kazandırıyor?** CPU boşalacağı biliniyorsa görev hemen pahalı bir yere gönderilmeden bekleyebilir. Bir sonraki simülatör olayına geçiyor ve süre azalıyor. Ortak karşılaştırmada üç yönteme de bu imkânı verdim.

**Gerçek donanımda mı çalıştın?** DRL ve Qwen eğitimini bilgisayarlarda yaptım. Offloading için 50 Device, 5 Edge ve 1 Cloud kapasitesini olay tabanlı simülasyonda temsil ettim. Enerji ve ağ parametreleri model varsayımları.

## Appendix | Danışman soruları: veri ve bilimsel katkı
**Qwen %80,68 ise neden %73,33 de yazıyor?** İlki tüm sözleşme exact match (2.614/3.240), ikincisi değerlendirmeye uygun 2.160 örnekte doğrulama sonrası izin kümelerinin eşleşmesi (1.584/2.160). İzin hatası doğrudan offloading hatasına dönüşebilir.

**Neden sentetik veri kullandın?** İzin, deadline ve doğrulama hatalarını denetimli biçimde çeşitlendirebiliyorum. Eğitim/development/holdout şablon ailelerini ayrı tuttum. Bu deney sistemin kurgulanan koşullardaki davranışını ölçüyor. Gerçek kullanıcı dağılımındaki başarının ayrıca sınanması gerekiyor.

**Tezdeki yenilik ne?** En yakın öncüllere göre incelenen özgül hipotez, doğal dilden çıkarılmış bir iş akışında verification ile değişen izinlerin dinamik CPU tahsisi ve offloading kararına etkisi. Ablation ve yakın yöntem benchmark’ları tamamlandığında katkının derecesi belirlenecek.

**%80 başarı hedefi karşılandı mı?** Ana geliştirme karşılaştırmasındaki genel ortalamalar hedefin altında. Tek seed hard sampling pilotunda PPO %77,24. Birden fazla seed ve bütün iş yüklerinde sağlam sonuç hedefliyorum.

## Appendix | Task list: 29 Aralık ilerleme durumu
| Task | Durum |
| --- | --- |
| Q0–Q4 · Prototip ve baseline | Mekanizmalar mevcut; yakın literatür yöntemi eşleştirme açık. |
| Q5–Q6 · Veri ve semantic extractor | Sentetik split ve Qwen v4 development tamamlandı. 6.480 holdout metni üzerinde bağımsız test sürüyor. |
| Q7 · DRL benchmark | Ana benchmark ve 4.200 görevli tüm sürüm ön benchmark'ı tamamlandı. HS tam benchmark sürüyor. PLR tam benchmark duraklatıldı. Deadline-aware PPO ve PER-DQN eğitiliyor. |
| Q8 · Bağımsız sonuç | Qwen–DRL integration pilotu ve Contract Validator uygulanmış durumda. Policy seçimi, bağımsız end-to-end evaluation ve canlı inference maliyeti açık. |
| Q9–Q10 · Sunum ve makale | Güncel danışman sunumu hazır. Nihai makale deney kanıtlarını bekliyor. |

Qwen v4'ün development setindeki 3.240 metinde açık izin yasakları ve aşama koşullarını kontrol eden Contract Validator geliştirdim. Exact Contract Accuracy %80,68'den %89,54'e yükseldi. Base/verified tier overgrant 93/239'dan 0/0'a, stage mismatch sayısı 53'ten 0'a düştü. Bu sonuç geliştirme verisine aittir. Bazı desteklenen isteklerin reddedilmesi ve eksik izin çıkarımı devam ediyor. Aynı 2.100 görev üzerinde ham ve doğrulanmış sözleşmenin Greedy, PPO ve DQN'e etkisini ölçüyorum. Aynı state/action arayüzünü kullanan yeni policy checkpoint'lerini Qwen'i yeniden eğitmeden bağlayabiliyorum.

Ölçek aktarımında 200, 400, 800 ve 1.600 görev için kısmi kayıtlar var. Kesin karşılaştırma için bütün yöntemlerin ortak senaryo setini tamamlaması gerekiyor. Qwen v3’ün v4 development setindeki ölçümü ve PLR PPO/DQN eğitimleri tamamlandı. 4.200 görevli ortak ön benchmark sonrasında yeni eğitimleri başlattım; sonuçları aynı görevlerde değerlendireceğim.

## References | Semantic-aware edge orchestration
[1] Bocci, A., Forti, S., Ferrari, G.-L. & Brogi, A. (2023). Declarative Secure Placement of FaaS Orchestrations in the Cloud-Edge Continuum. Electronics, 12(6), 1332. https://doi.org/10.3390/electronics12061332

[2] Qi, H. et al. (2026). STEPS: Semantic Contract-Guided Scheduling for LLM-Assisted Natural Language-Driven Edge AI Services. arXiv:2606.09537v2. https://arxiv.org/abs/2606.09537v2

[3] Guo, H., Xu, K., Ge, Z. & Yang, L. (2026). LLM-Enhanced Deep Reinforcement Learning for Task Offloading in Collaborative Edge Computing. arXiv:2605.05727v2. https://arxiv.org/abs/2605.05727v2

[4] Li, D. et al. (2026). Replacing Large Language Models with Jev Decision Models for Low-Latency Edge Service Orchestration. arXiv:2609.22753v2. https://arxiv.org/abs/2609.22753v2

## References | Workflow, deadline and training
[5] Yu, B., Wang, S., Wang, N. et al. (2026). Graph-structured, risk-aware edge offloading for smart-city LLM-agent workflows. Scientific Reports. https://doi.org/10.1038/s41598-026-78117-w

[6] Shafaie, D. et al. (2026). Deadline-Aware LLM-Assisted Task Offloading for Multi-access Edge Computing. arXiv:2612.17007. https://arxiv.org/abs/2612.17007

[7] Dettmers, T., Pagnoni, A., Holtzman, A. & Zettlemoyer, L. (2023). QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS. https://arxiv.org/abs/2305.14314

[8] Schulman, J. et al. (2017). Proximal Policy Optimization Algorithms. arXiv:1707.06347. https://arxiv.org/abs/1707.06347

## References | DRL training and hardware
[9] van Hasselt, H., Guez, A. & Silver, D. (2016). Deep Reinforcement Learning with Double Q-learning. AAAI. https://arxiv.org/abs/1509.06461

[10] Bengio, Y., Louradour, J., Collobert, R. & Weston, J. (2009). Curriculum Learning. ICML. https://icml.cc/2009/papers/119.pdf

[11] Huang, S. & Ontañón, S. (2020). A Closer Look at Invalid Action Masking in Policy Gradient Algorithms. arXiv:2006.14171. https://arxiv.org/abs/2006.14171

[12] Raspberry Pi. Raspberry Pi 4 Model B. https://www.raspberrypi.com/products/raspberry-pi-4-model-b/

[13] NVIDIA. Jetson Orin. https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/

[14] AWS. Amazon EC2 C7i instances. https://aws.amazon.com/ec2/instance-types/c7i/

## References | Candidate methods and additional recent works
[15] Jiang, M., Grefenstette, E. & Rocktäschel, T. (2021). Prioritized Level Replay. ICML. https://arxiv.org/abs/2010.03934

[16] Schaul, T., Quan, J., Antonoglou, I. & Silver, D. (2016). Prioritized Experience Replay. ICLR. https://arxiv.org/abs/1511.05952

[17] Gao, C. & Easwaran, A. (2025). Energy-Efficient Joint Offloading and Resource Allocation for Deadline-Constrained Tasks in Multi-Access Edge Computing. arXiv:2509.11162. https://arxiv.org/abs/2509.11162

[18] Yang, N., Cheng, C. & Zhang, H. (2026). Multi-Turn Reasoning LLMs for Task Offloading in Mobile Edge Computing. arXiv:2604.07148v2. https://arxiv.org/abs/2604.07148v2

[19] Wu, Q. et al. (2025). Large Language Model-Based Task Offloading and Resource Allocation for Digital Twin Edge Computing Networks. arXiv:2507.19050. https://arxiv.org/abs/2507.19050

[17] enerji tasarrufunu deadline ve kaynak kısıtları altında birlikte ele alıyor. [18] görev boşaltma kararını LLM üzerinde çok turlu öğrenme ile geliştiriyor. [19] birden fazla araçtan gelen işleri Lyapunov optimization ile düzenliyor. Bu üç çalışma da kaynak ve gecikme dengesinin araştırma açısından önemini destekliyor.

## Evidence | Deney kayıtları ve devam durumu
- [Ana benchmark manifest](../../artifacts/workflow_v1/hardware_network_100_dev/manifest.json) ve [ham kayıt](../../artifacts/workflow_v1/hardware_network_100_dev/results.json)
- [Karşılaştırma tablosu](../../artifacts/workflow_v1/hardware_network_100_dev/model_karsilastirma_20261229.csv)
- [CPU benchmark](../../artifacts/workflow_v1/cpu_benchmark_verified/summary.json) ve [conditional permission benchmark](../../artifacts/workflow_v1/conditional_wait_relaxed/summary.json)
- [Hard sampling pilot](../../artifacts/workflow_v1/hardware_network_100_hard_pilot/results.json)
- [Hard Sampling tekrarları](../../artifacts/workflow_v1/hardware_network_100_hard_repeats/manifest.json) ve [PLR eğitim manifesti](../../artifacts/workflow_v1/hardware_network_100_plr/manifest.json)
- [Qwen v4 development](../../artifacts/workflow_v1/qwen_workflow_v4_development_eval/results.json) ve [veri ayrımı](../../artifacts/workflow_v1/synthetic_workflow_text_v4/summary.json)
- [Qwen v3’ün v4 development setindeki ölçümü](../../artifacts/workflow_v1/qwen_workflow_v3_on_v4_development_eval/results.json)
- [Önceki danışman görüşmesi notları](CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md)
- [Araştırma task list](../QUADRO_NIHAI_GOREV_LISTESI.md)

> 29.12.2026 itibarıyla yeni seed ve ölçek değerlendirmelerinden yalnızca tamamlanmış ortak sonuçları sunuma alacağım.

Q2 ve Q3 için kaynak tahsisi, koşullu izinler ve workflow simülatörünü geliştirdim. Q6 için yeni Qwen eğitimi, v3/v4 development karşılaştırması ve Contract Validator geliştirme ölçümü tamamlandı. Q7 için ana benchmark ve 4.200 görevli ön benchmark tamamlandı. HS tam benchmark, ölçek testi ve yeni deadline-aware PPO/PER-DQN eğitimleri sürüyor. Q8 için integration pilotu, bağımsız holdout, nihai policy seçimi, canlı inference ve kontrollü ablation çalışmaları açık. Q9 için danışman sunumunu hazırladım. Q10'da nihai kanıt doğrulandığında makale taslağını güncelleyeceğim.
