# Danışman görüşmesi • 30 Aralık 2026

Bu metin güncel mimari, danışman sunumu ve makale girdilerinin ortak kaynağı. Ana sunumda yöntemi ve sonuçları, eklerde deney ayrıntılarını ve kaynakçayı anlatıyorum. Tabloların her biri kendi development, holdout veya tamamlanan ortak senaryo kapsamıyla etiketleniyor. [25 Aralık çalışma geçmişi](CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md) ve `makale/main.tex` önceki atomik deney aşamasına ait taslakları içeriyor.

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
| Semantic extraction | Türkçe istek ve süre sınırı | Raw workflow contract |
| Contract Validator | Kaynak metin ve Qwen çıktısı | Validated contract veya abstention |
| Permission control | Validated contract, gözlenen verification ve kaynak durumu | Action mask |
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
![Architecture — Contract Validator between semantic extraction and runtime permission control](../advisor_assets/mec_semantik_mimari.png)

> Contract Validator, Qwen'in çıkardığı izinleri kaynak metne göre kontrol ediyor.

Qwen3-8B’yi 4-bit QLoRA (rank 8, 1 epoch) ile Türkçe istekten yapılandırılmış alanlar çıkaracak şekilde eğittim [7]. Çıktıyı Contract Validator'a veriyorum. Bu aşamada metindeki açık izin şartları ve contract yapısı kontrol ediliyor. Örneğin kullanıcı Cloud kullanımını yasakladıysa Qwen yanlışlıkla Cloud'a izin verse bile bu izni kaldırabiliyorum. Invalid veya unsupported contract durumunda istemi reddediyorum. Runtime Permission Control ise yürütme sırasında gözlenen verification sonucuna ve kaynak kapasitesine göre action mask oluşturuyor. Maskable PPO veya Double DQN bu seçeneklerden birini seçiyor [8, 9]. Referans contract, ham Qwen contract ve doğrulanmış Qwen contract ile aynı fiziksel senaryoları değerlendirerek bu bileşenlerin etkisini ölçüyorum.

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

## Evaluation sets | Deney sonuçlarını nasıl birbirinden ayırıyorum?
| Deney seti | Örnek sayısı ve kapsam | Amaç |
| --- | --- | --- |
| Training validation | 4.200 görev/seed | Eğitim sonu ve checkpoint seçimi |
| Development preview | Ayrı 4.200 görev/seed | Bütün DRL eğitim sürümlerinin ortak kıyası |
| Full development | 37.800 görev/seed | CL ve CL + HS tam benchmark ve alt grupları |
| Semantic extraction | 3.240 development / 6.480 sentetik holdout metni | Qwen ve Validator doğruluğu |
| Integration pilot | 2.100 görev/seed, median deadline 5.428 ms | İlk contract replay ve izin hatası etkisi |
| Matched integration | 4.200 görev/seed, median deadline 176 ms | Aynı preview fiziğinde Qwen/Validator ablation |
| Scale transfer | 200, 400, 800, 1.600 görev/senaryo | CL checkpoint'lerinin büyüyen iş yükünde performansı |

> Referans contract deneylerinde doğru izinler verilir. Entegrasyon deneylerinde Qwen çıktıları kullanılır.

Training validation, development preview ve matched integration aynı örnek sayısına sahip olsa da farklı ölçüm koşullarıdır. Validation eğitim sürecindeki model seçimini, preview ayrı fizik senaryolarında adayların performansını ölçer. Matched integration preview'daki fizik senaryolarını tekrar kullanır ve deadline değerlerini metin şemasına uygun tam milisaniyeye yuvarlar. Full development benchmark 378 scenario içerir. Buradaki CL ve HS sonuçları tamamlandı, PLR ve yeni PER/Deadline Shaping sürümlerini tam benchmark sonucu gibi göstermiyorum. Entegrasyon pilotunda daha geniş deadline kullandığımız için oranlarını zorlu preview benchmark ile doğrudan kıyaslamıyorum. İki ayrı metin split'inde semantik doğruluk ve simulator task success da ayrı metriklerdir.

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
| PPO + CL + HS + PLR + Deadline Shaping | Tamamlanabilir acil görevlerde potansiyel tabanlı ek ödül sinyali. | Deadline ve bekleme kararlarını iyileştirmek. |
| DQN + CL + Prioritized Experience Replay (PER) | TD error yüksek geçmiş geçişleri daha sık örneklemek. | Kritik karar deneyimlerinden tekrar öğrenmek. |

> Her DRL sürümü 65.536 step ve beş seed ile eğitildi. Son iki strateji kendi ajanına uygulandı.

Hard Sampling, Curriculum Learning’in üçüncü aşamasındaki senaryo dağılımını değiştiriyor. Prioritized Level Replay ise ajan tarafından daha önce görülen örnekleri öğrenme sinyaline göre yeniden seçiyor [15]. Bu çalışmada PPO için rollout advantage büyüklüğünü, DQN için TD error büyüklüğünü öncelik hesabında kullandım. Yeni senaryolar Hard Sampling dağılımından geliyor, replay seçildiğinde daha önce karşılaşılan bir eğitim senaryosu tekrar oluşturuluyor. Her iki ajan için de aynı aşamalar ve öğrenme bütçesi kullanılıyor.

## Curriculum motivation | Curriculum Learning (CL) — aşamalı öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Ajanın önce seyrek geliş ve geniş deadline altında hedef/CPU kararlarını öğrenmesini, sonra kaynak rekabetine uyum sağlamasını istiyorum. |
| Uygulama | İlk %20 düşük yük, sonraki %20 artan yük, son %60 bütün yük/deadline kombinasyonları. Ajan ağırlıkları korunuyor. |
| Literatür | Bengio vd. (2009) [10] temel yöntem. Ma vd. (2025) [22], büyük ölçekli vehicular MEC offloading için phased curriculum training. |
| Ölçülen etki | Tek eşleşmiş validation seed'inde ilk aşama PPO: CL %72,71; Mixed Training %41,48. Eğitim sonu CL %76,19; Mixed %76,21. |

> İlk aşamadaki öğrenme avantajı; eğitim sonunda üstünlük garanti edilmedi.

MEC simülatöründe ajan aynı anda hangi iş akışını, hangi yürütme katmanını ve kaç CPU payını seçeceğini öğreniyor. Bu nedenle eğitim görevlerini aniden hepsi yoğun olacak şekilde vermek yerine üç aşamada zorluk dağılımını genişlettim. İlk aşamada load multiplier 0,3–1,5 ve deadline factor 1,8–3,0 aralığında. İkinci aşamada yük 0,5–3,0 ve deadline factor 1,15–3,0. Son aşamada yük 0,3–4,0 ve deadline factor 1,0–3,0. Her model 65.536 karar adımı boyunca eğitiliyor. Bengio vd.'nin curriculum ilkesinden [10] yararlandım. Ma vd. (2025) [22] de vehicular MEC ortamında çok ajanlı öğrenmenin yakınsama güçlüğü için aşamalı eğitim uyguluyor. Bizim yük ve deadline dağılımlarımız kendi MEC ortamımıza ait. Tek eşleşmiş seed'de PPO ilk aşamada daha hızlı gelişti fakat Mixed Training eğitim sonunda farkı kapattı. Bu yüzden aşamalı öğrenmeyi kontrollü bir eğitim stratejisi olarak değerlendiriyorum.

## Hard sampling | Hard Sampling (HS) — zor senaryo örnekleme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Çok sayıda eşzamanlı iş ve kısa deadline altında yanlış Wait, hedef ve CPU tahsisi kararlarını azaltmayı hedefliyorum. |
| Uygulama | CL'nin son aşamasında %30 olasılıkla yük ≥ 2,5 ve deadline factor ≤ 1,4; diğer örneklerde bütün dağılım. |
| Literatür | Curriculum Learning [10], Ma vd. (2025) [22] ve Paknejad vd. (2025) [21]. %30 sabit zor örnekleme oranı çalışmamıza özgü. |
| Ölçülen etki | 4.200 görevli preview, PPO %74,33 → %73,31; DQN %74,30 → %74,40. Her iki ajan için enerji ve gecikme düştü. |

> Zor görevleri daha sık göstermek tek başına başarı artışını garanti etmedi.

Hard Sampling'de, zorluğu doğrudan fiziksel koşullarla tanımladım. Özellikle 2,5, 3 ve 4 load multiplier ile 1,0, 1,15 ve 1,4 deadline factor kombinasyonları sıkı süre ve yoğun kaynak rekabetini temsil ediyor. Curriculum'un son aşamasındaki yeni senaryoların %30'unda bu zor alt dağılımdan örnek alıyorum, kalan %70'inde tüm koşullar açık. Bu sabit zorluk ağırlıklı örnekleme bizim tasarımımızdır. [10] ve [15] eğitim örneklerinin seçiminden öğrenme avantajı elde etme fikrini, [21] ise gerçek zamanlı MEC problemlerinde deadline önceliğinin önemini destekliyor. Ölçülen sonuçlarda HS genel başarıyı belirgin artırmadı; PPO ve DQN'nin cihaz enerjisi ve gecikmesi azaldı. Bu nedenle HS'nin katkısını diğer stratejilerle birlikte ve ayrı ablation'la inceliyorum.

## PLR rationale | Prioritized Level Replay (PLR) — senaryoyu yeniden öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Ajanın öğrenme hatasının yüksek olduğu veya uzun süredir tekrar görmediği MEC senaryolarına dönmesini sağlamak. |
| Uygulama | Son aşamada %50 replay olasılığı. Senaryo seed'leri öğrenme skoru sırasına (%90) ve örneklenmeme süresine (%10) göre seçiliyor. |
| Literatür | Jiang vd. (2021) [15] senaryo replay temeli. Teoh vd. (2025) [23], novelty ve regret ile environment çeşitliliğini geliştirmeyi araştırıyor. |
| Ölçülen etki | PPO + CL + HS %73,31 → PLR %75,80; DQN + CL + HS %74,40 → PLR %71,67. |

> PPO'da +2,49 puan genel başarı; DQN'de −2,73 puan (ortak 4.200 görev).

PLR'deki replay birimi 100 workflow içeren ve fiziksel ağ koşullarını tanımlayan senaryo seed'idir. PPO'da mutlak rollout advantage, Double DQN'de mutlak TD error ortalamasını öğrenme skoru olarak kullanıyorum. Skor eski ve yeni ölçümün 0,5 ağırlıklı ortalaması ile güncelleniyor. Bir replay seçildiğinde sıralama temelli olasılıkların %90'ı ve tekrar görülmeme süresi olasılıklarının %10'u ile senaryo seçiyorum. Bu PLR'nin [15] MEC iş yüklerine uyarlaması. Teoh vd. (2025) [23], öğrenme potansiyeline ek olarak ortam yeniliğini ölçerek curriculum çeşitliliğini geliştiren CENIE yöntemini öneriyor. Bizim uygulamamız rank ve staleness kullanan PLR uyarlaması. PPO + CL + HS + PLR, 4.200 görevli ortak ön benchmark'ta Greedy'ye göre 5,39 yüzde puan başarı avantajı sağladı. DQN'de aynı uyarlama başarıyı düşürdüğü için genellenmiş bir PLR üstünlüğü iddia etmiyorum.

## Deadline shaping | Deadline-aware Reward Shaping (DS) — acil görevin ödülü
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Deadline'a yetişmesi öngörülen acil görevlerde erken öğrenme sinyali vererek gecikmeyi ve gereksiz beklemeyi azaltmak. |
| Uygulama | PPO'nun mevcut ödülüne potansiyel farkı ekledim. Uygun son Compute aşamasının potansiyeli aciliyet ile 1–1,25 arasında ölçekleniyor. |
| Literatür | Ng vd. (1999) [20] potential-based reward shaping. Paknejad vd. (2025) [21] deadline odaklı MEC ödülü. Shafaie vd. (2026) [6] canlı controller deadline maliyeti. |
| Ölçülen etki | PPO + PLR %75,80 → DS %73,68. Mean latency 313,17 → 200,89 ms; enerji 88,05 → 86,00 mJ. |

> Gecikme 112,28 ms azaldı; genel başarı 2,12 yüzde puan geriledi.

Uygulamada seçilen son Compute eyleminin gözlenebilir preview sonucunda zamanında tamamlanması ve varsa kalite/güvenilirlik eşiklerini karşılaması öngörülüyorsa running potential değeri 1 olarak başlıyor. Görev için absolute deadline ile predicted finish arasındaki farkı deadline bütçesine bölerek normalize edilmiş slack elde ediyorum. Urgency = 1 − clip(slack, 0, 1); uygun eylemin potansiyeli 1 + 0,25 × urgency oluyor. Tamamlama anında ilgili potansiyel kaldırılıyor. Ajanın mevcut ödülüne F(s,s') = γΦ(s') − Φ(s), γ = 0,999 ekleniyor. Ng vd.'nin [20] potansiyel tabanlı ödül formu ve Paknejad vd.'nin [21] deadline duyarlı offloading motivasyonunu birleştiren bir uyarlama. Asıl terminal görev başarısı, gerçek simülatör sonucuna göre ölçülüyor. Bu deneyde gecikme iyileşti ancak başarı düşüşü nedeniyle DS'yi tek başına nihai PPO seçimi olarak kabul etmedim.

## PER rationale | Prioritized Experience Replay (PER) — kritik geçişleri yeniden öğrenme
| Bileşen | Çalışmamızdaki karşılığı |
| --- | --- |
| Amaç | Double DQN'in büyük tahmin hatası olan karar deneyimlerinden daha sık öğrenmesini ve buffer kullanımını iyileştirmek. |
| Uygulama | Replay buffer'da mutlak TD error + 10⁻⁶ önceliği; α = 0,6, β = 0,4 → 1.0 importance-sampling düzeltmesi. CL ile birlikte kullanıldı. |
| Literatür | Schaul vd. (2016) [16] PER'in temeli. Han, Chai ve Li (2025) [24] MEC offloading kararlarında prioritized replay kullanıyor. |
| Ölçülen etki | DQN + CL %74,30 → CL + PER %74,46; enerji 109,84 → 95,15 mJ; latency 245,91 → 195,39 ms. Zor başarı %53,67 → %41,00. |

> PER genel başarı ve maliyeti iyileştirdi; zor görev başarısı geriledi.

Double DQN daha önceki (state, action, reward, next state) geçişlerini replay buffer'da saklıyor. Bizim proportional PER uyarlamasında i geçişinin önceliği pᵢ = |δᵢ| + ε, ε = 10⁻⁶. Örneklenme olasılığı P(i) = pᵢ^α / Σⱼ pⱼ^α, α = 0,6 olarak belirleniyor. Importance-sampling ağırlığı (N × P(i))^(−β) normalize ediliyor ve β eğitim boyunca 0,4'ten 1'e yükseltiliyor. Mevcut deney 20.000 geçişlik buffer, 64 geçişlik minibatch, her dört adımdaki güncelleme ve 3-step return ile uygulanıyor. Schaul vd. [16] önceliklendirme ve örnekleme yanlılığını düzeltme mekanizmasının temel kaynağıdır. Han vd. (2025) [24] MEC ortamında prioritized replay ile dueling DQN tabanlı çok amaçlı offloading optimizasyonunu inceliyor. PLR bütün senaryo seed'lerini, PER ise buffer'daki tekil geçişleri önceliklendiriyor. Bu DQN sürümü CL + PER'dir ve diğer replay/sampling modülleri kapalıdır. Genel başarı artışı 0,16 puan olmasına karşın enerji ve gecikme daha düşük. Zor görev başarısındaki 12,67 puanlık düşüşü de raporluyorum.

## PPO training results | PPO — eğitim sonu validation seti
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) | + Deadline Shaping (%) |
| --- | --- | --- | --- | --- |
| 0 | 72,95 | 77,38 | 77,98 | 73,12 |
| 1 | 73,07 | 71,26 | 78,40 | 72,93 |
| 2 | 78,12 | 70,64 | 71,43 | 74,00 |
| 3 | 71,74 | 73,21 | 75,83 | 76,33 |
| 4 | 75,55 | 76,10 | 75,12 | 74,45 |
| Ortalama | 74,29 | 73,72 | 75,75 | 74,17 |

> Validation: 4.200 görev/seed · 65.536 step · preview senaryoları farklı.

Hocam, tablodaki CL sütunu beş seed’lik Curriculum Learning eğitimim. Hard Sampling ile CL'ye zor koşul örneklemesi, PLR ile de ikisine öğrenme potansiyeline göre yeniden örnekleme ekledim. Validation ortalamam CL’de %74,29, CL + HS’de %73,72, CL + HS + PLR’de %75,75 oldu. PLR ile önceki Hard Sampling konfigürasyonuma göre 2,03 yüzde puanlık yükseliş görüyorum. Beş PPO eğitiminin tamamı bitti ve seed bazındaki sonuçları checkpoint history dosyalarından doğruladım. Bu değerler eğitim sonu validation sonuçları.

Curriculum Learning’in kendi etkisini ise önceki slaytta aynı budget ve seed ile baştan tüm koşulları gören Mixed Training kontrol grubuyla ölçtüm. Bu kontrollü deney tek seed üzerindeydi. Beş seed’lik CL/HS/PLR tablosundan ayrı yorumluyorum.

## DQN training results | Double DQN — eğitim sonu validation seti
| Training seed | CL (%) | CL + HS (%) | CL + HS + PLR (%) | CL + PER (%) |
| --- | --- | --- | --- | --- |
| 0 | 64,05 | 68,33 | 75,69 | 75,64 |
| 1 | 64,79 | 72,62 | 58,60 | 75,45 |
| 2 | 75,33 | 65,64 | 72,52 | 74,60 |
| 3 | 64,81 | 76,71 | 71,83 | 76,76 |
| 4 | 76,60 | 72,29 | 70,74 | 75,69 |
| Ortalama | 69,11 | 71,12 | 69,88 | 75,63 |

> Validation: 4.200 görev/seed · 65.536 step · preview senaryoları farklı.

Double DQN’de CL + HS uygulandığında eğitim sonu validation ortalaması %69,11’den %71,12’ye yükseldi. CL + HS + PLR’de ortalama %69,88 oldu. PLR bu doğrulamada Hard Sampling'e göre 1,24 yüzde puan düşüş gösterdi. Özellikle seed 1'de %58,60 olan başarı ortalamayı aşağı çekti. Ardından CL ile Prioritized Experience Replay (PER) uyguladım. TD error yüksek geçişleri replay buffer içinde daha sık örnekledim. CL + PER'in eğitim sonu validation ortalaması %75,63 oldu. Model seçimine yönelik validation ve ayrı 4.200 görevli development benchmark sonuçlarını ayrı yorumluyorum.

## Validation comparison | Validation setinde Greedy’ye göre kazanım
| Training strategy | PPO success (%) | PPO Δ (pp) | DQN success (%) | DQN Δ (pp) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 71,55 | — | 71,55 | — |
| Curriculum Learning | 74,29 | +2,74 | 69,11 | −2,43 |
| CL + Hard Sampling | 73,72 | +2,17 | 71,12 | −0,43 |
| CL + HS + PLR | 75,75 | +4,20 | 69,88 | −1,67 |
| CL + HS + PLR + Deadline Shaping | 74,17 | +2,62 | — | — |
| CL + PER | — | — | 75,63 | +4,08 |

> Eğitim sonu validation seti; farklar Energy Greedy + Wait'e karşı yüzde puan cinsinden.

Bu tablo eğitim stratejilerinin aynı validation koşullarındaki etkisini gösteriyor. PPO, PLR ile Greedy’nin 4,20 yüzde puan önüne çıkıyor ve DQN'in aynı eğitim konfigürasyonundan 5,88 yüzde puan daha yüksek sonuç veriyor. DQN + PLR, Greedy’nin 1,67 yüzde puan gerisinde kaldı. Bu nedenle PPO + PLR ön adayım. Eğitim sonu model seçiminde kullanılan validation setinden sonra ayrı geliştirme görevlerinde ortak ön benchmark ile karşılaştırıyorum.

Ön benchmark için 6 deadline seviyesi × 7 load seviyesi üzerinden dengeli 42 senaryo seçtim (4.200 görev/seed). Üç verification koşulu da bu sette yer alıyor. Yoğun yük ve kısa deadline grubu 9 senaryo (900 görev), diğer koşullar 33 senaryo (3.300 görev) içeriyor. Bu görevler 37.800 görevli development benchmark'ın başarı sonuçlarından bağımsız seçilmiş bir alt kümesi. Eğitim sırasında ölçülen önceki 4.200 validation göreviyle farklı senaryo seed’lerine sahip. Tam benchmark 378 senaryo üzerinden yürütülecek. Ön benchmark'ta Energy Greedy + Wait ile Maskable PPO ve Double DQN'in CL, CL + HS, CL + HS + PLR sürümlerini aynı görevlerde karşılaştırdım. Geriye kalan bağımsız holdout deneyinde policy seçiminin genellenebilirliğini sınayacağım.

Makaleye eğitim stratejilerinin validation tablosunu, 4.200 görevli ön karşılaştırmayı ve 37.800 görevli tam karşılaştırmayı ayrı deney tabloları olarak aktarmayı planlıyorum. Policy seçimini başarı, cihaz enerjisi, gecikme ve izin ihlali kanıtları üzerinden savunacağım.

## Preview results | Ayrı 4.200 görevli development benchmark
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

> Validation'dan ayrı 4.200 görev/seed; beş seed, ± standart sapma. DS = Deadline Shaping.

Hocam, ajan seçiminden önce her iki DRL algoritmasının bütün eğitim sürümlerini aynı 4.200 development görevinde ölçtüm. Her sürüm için beş seed, yani 21.000 görev değerlendirmesi var. Önceden tamamlanan benchmark'lardan aynı senaryoları aldım ve eksik senaryoları ayrıca değerlendirdim.

Eğitim sonunda ölçtüğüm validation seti ve bu preview benchmark'ın fiziksel scenario seed'leri farklı. Validation senaryoları `101000000000000` tabanından, development benchmark senaryoları `121000000000000` tabanından oluşturuldu. Validation tablosu 65.536 step sonundaki başarıyı, preview tablosu validation ile seçilmiş checkpoint'in farklı görevler üzerindeki başarısını gösteriyor. Her ikisinde de görev sayısı 4.200 olduğu için tablo kapsamını ayrıca belirtiyorum.

PPO + CL + HS + PLR genel başarıda %75,80 ile en yüksek sonucu verdi. Greedy’ye göre fark 5,39 yüzde puan. Deadline Shaping eklediğim PPO'da başarı %73,68'e düşerken ortalama gecikme 313,17 ms'den 200,89 ms'ye indi. DQN'in genel başarı açısından en iyi sürümü CL + PER (%74,46), zor koşullarda en yüksek başarıyı sağlayan sürümü CL (%53,67). CL + HS (%74,40) ile CL + PER arasında genel başarı farkı 0,06 puan; HS zor görevlerde %51,00, PER %41,00 başarı verdi. PER ile cihaz enerjisi 95,15 mJ ve ortalama gecikme 195,39 ms oldu. PPO + PLR genel başarı ve DQN'e göre enerji avantajıyla ön adayım. İki DQN sürümünü de deadline eşleştirilmiş Qwen entegrasyon deneyine dahil ettim.

CL, HS ve PLR için [variant comparison](../../artifacts/workflow_v1/hardware_network_100_plr_preview/variant_comparison.csv), Deadline Shaping ve PER için [yeni benchmark kayıtları](../../artifacts/workflow_v1/hardware_network_100_deadline_per_preview/) kullanıldı.

## Training ablation | Her eğitim değişikliği ne kazandırdı?
| Karşılaştırma | Success (%) / Δ pp | Hard success (%) / Δ pp | Energy (mJ) / Δ | Latency (ms) / Δ |
| --- | --- | --- | --- | --- |
| PPO: CL → CL + HS | 74,33 → 73,31 (Δ −1,02) | 50,02 → 46,16 (Δ −3,87) | 90,53 → 86,69 (Δ −3,84) | 278,94 → 243,24 (Δ −35,71) |
| PPO: CL + HS → CL + HS + PLR | 73,31 → 75,80 (Δ +2,49) | 46,16 → 49,42 (Δ +3,27) | 86,69 → 88,05 (Δ +1,36) | 243,24 → 313,17 (Δ +69,93) |
| PPO: CL + HS + PLR → + DS | 75,80 → 73,68 (Δ −2,12) | 49,42 → 45,56 (Δ −3,87) | 88,05 → 86,00 (Δ −2,05) | 313,17 → 200,89 (Δ −112,28) |
| DQN: CL → CL + HS | 74,30 → 74,40 (Δ +0,10) | 53,67 → 51,00 (Δ −2,67) | 109,84 → 103,34 (Δ −6,51) | 245,91 → 216,58 (Δ −29,33) |
| DQN: CL + HS → CL + HS + PLR | 74,40 → 71,67 (Δ −2,73) | 51,00 → 46,20 (Δ −4,80) | 103,34 → 108,93 (Δ +5,59) | 216,58 → 225,91 (Δ +9,33) |
| DQN: CL → CL + PER | 74,30 → 74,46 (Δ +0,16) | 53,67 → 41,00 (Δ −12,67) | 109,84 → 95,15 (Δ −14,69) | 245,91 → 195,39 (Δ −50,52) |

> 4.200 ortak görev/seed · önce → sonra · Δ yuvarlanmamış değerlerden hesaplandı.

Energy Greedy + Wait ortak referansı %70,40 genel başarı, %36,22 zor görev başarısı, 85,01 mJ cihaz enerjisi ve 186,61 ms gecikme. Tablodaki Δ değerleri ise her yeni eğitim sürümünün kendi önceki sürümüne göre değişimini gösteriyor. PPO için PLR genel görev başarısını en fazla artıran ek eğitim stratejisi oldu. Deadline Shaping daha düşük gecikme sağladı ancak başarıyı geriletti. DQN tarafında PER, CL'ye göre enerji ve gecikmeyi düşürdü; zor görev başarısında belirgin bir kayıp oluştu. Nihai aday seçimi için ortak entegrasyon deneyindeki başarı, ihlal ve maliyetleri birlikte kullanacağım.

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

## Contract validation | Qwen kaynaklı izin hatalarını nasıl azalttım?
| Metrik (3.240 development metni) | Qwen | Qwen + Validator |
| --- | --- | --- |
| Exact Contract Accuracy | %80,68 | %89,54 |
| Base tier overgrant (adet) | 93 | 0 |
| Verified tier overgrant (adet) | 239 | 0 |
| Stage mismatch (adet) | 53 | 0 |

> Aynı development setinde Exact Contract Accuracy 8,86 yüzde puan arttı.

Hocam, Qwen bir görev için hangi katmanların izinli olduğunu çıkarıyor. Model bazen açık bir yasağa rağmen Cloud veya Edge kullanımına izin verebiliyor. Bu nedenle kaynak metindeki açık izin yasaklarını ve aşama koşullarını denetleyen Contract Validator geliştirdim. Örneğin "Önce cihazda anonimleştir, doğrulama başarılı olursa Edge kullan, Cloud yasak" isteğinde yanlış çıkarılmış Cloud iznini kaldırıyorum. Doğrulayıcı açık metin dayanağıyla izinleri sınırlandırıyor ve geçersiz contract'ları reddediyor. Runtime Permission Control, gözlenen verification sonucuna göre Action Mask'i güncelliyor. Gerçek verification sonucunu simülatördeki ihlal hesabı için ayrı tutuyorum. Bu iki mekanizmanın etkisini ayrı ölçüyorum.

Bağımsız 6.480 sentetik holdout metninde Qwen ve Qwen + Validator Exact Contract Accuracy %98,70 oldu. Bu sette ham Qwen'in base/verified tier overgrant sayısı zaten sıfırdı ve desteklenmeyen 75 isteğin yanlış kabulü validator sonrasında da devam etti. Development verisindeki kazanım tek başına tüm yeni metinlerde güvenlik garantisi vermiyor. Ayrıca 4.200 deadline eşleştirilmiş görev üzerinde Contract Validator'ın offloading performansına etkisini ölçüyorum.

## Integration pilot | Qwen hatalarının offloading kararına etkisi
| Policy | Reference success (%) | Raw Qwen success (%) | Validated success (%) | Raw violation (%) | Validated violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 99,19 | 87,19 | 92,43 | 2,52 | 0,24 |
| PPO · CL + HS + PLR | 98,99 | 84,10 | 92,19 | 5,43 | 0,20 |
| DQN · CL + HS | 95,41 | 83,50 | 88,83 | 2,93 | 0,13 |

> İlk 2.100 görevli pilot • Median deadline 5.428 ms • Qwen inference gecikmesi dahil değil.

İlk pilotta Qwen'in hatalı izinlerini düzeltmenin hem görev başarısına hem de gerçek izin ihlali oranına katkısını gösterdim. Greedy'nin Validator sonrası PPO'dan 0,24 yüzde puan daha yüksek olduğunu da gözledim. Pilotun deadline dağılımı önceki DRL deneyinden çok daha genişti. Bu nedenle aynı fiziksel senaryolara uygun metinler hazırlayarak ikinci bir entegrasyon deneyi başlattım.

## Matched semantic results | 4.200 deadline eşleştirilmiş metin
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

## Matched integration | Preview görevleri — Reference Contract
| Policy | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,48 | 36,44 | 85,00 | 186,31 | 0,357 |
| PPO · CL + HS + PLR | 75,82 | 49,31 | 88,04 | 314,50 | 0,348 |
| DQN · CL + HS | 74,44 | 51,42 | 103,28 | 215,68 | 0,276 |
| DQN · CL + PER | 74,58 | 40,93 | 95,52 | 195,60 | 0,314 |

> Reference Contract · 4.200 fiziksel görev · tam ms deadline · beş DRL seed.

Önceki 42 fiziksel senaryoyu ve 900 zor görevi korudum. Her görev için ayrı doğal dil isteği oluşturdum ve deadline'ı contract şemasındaki tam milisaniye değerine yuvarladım (en fazla 0,5 ms fark). Bu nedenle aynı seçilmiş checkpoint'lerle tekrar yürütülen referans contract sonuçları önceki preview tablosuna çok yakın. Örneğin DQN + HS %74,40 → %74,44 ve DQN + PER %74,46 → %74,58. Referans sözleşme üzerinden PPO %75,82, Greedy %70,48 başarı verdi. Her üç contract koşulunun karşılaştırması aşağıdaki ablation tablosunda yer alıyor.

## Matched ablation | 4.200 görev — Contract Validator etkisi
| Policy | Reference success (%) | Raw Qwen success (%) | Validated success (%) | Raw violation (%) | Validated violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,48 | 69,64 | 70,38 | 1,000 | 0,333 |
| PPO · CL + HS + PLR | 75,82 | 74,50 | 75,70 | 0,952 | 0,324 |
| DQN · CL + HS | 74,44 | 73,47 | 74,57 | 0,710 | 0,252 |
| DQN · CL + PER | 74,58 | 73,67 | 74,63 | 0,800 | 0,290 |

> 42 eşleşmiş scenario · 4.200 görev/seed · Qwen inference süresi fiziksel deadline'a eklenmedi.

Hocam, bu kez ilk 2.100 görevli pilotun geniş deadline sorununu çözdüm. 4.200 görevin median deadline değeri 176 ms. Qwen'in aynı görevlerden çıkardığı ham sözleşme ile PPO %74,50 başarı ve %0,952 izin ihlali sağladı. Contract Validator sonrasında başarı %75,70'e yükseldi ve ihlal oranı %0,324'e düştü. PPO'nun doğru referans sözleşmesiyle %75,82 olan başarısının büyük bölümünü korudum. Bütün yöntemlerin aynı istek kimlikleri, scenario seed'leri ve veri hash'leriyle değerlendirilmesini doğruladım. Dört adayda da validator genel başarıyı yükseltti, gerçek izin ihlalini azalttı.

## Matched end-to-end | Qwen + Contract Validator — dört aday
| Policy | Success (%) | Hard success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,38 | 36,67 | 84,77 | 185,29 | 0,333 |
| PPO · CL + HS + PLR | 75,70 ± 3,13 | 49,22 | 87,78 | 310,98 | 0,324 |
| DQN · CL + HS | 74,57 ± 1,29 | 51,47 | 102,84 | 213,13 | 0,252 |
| DQN · CL + PER | 74,63 ± 1,07 | 40,98 | 95,38 | 193,74 | 0,290 |

> 4.200 görev/seed · 900 zor görev · DRL beş seed · Greedy tek koşu · ± standart sapma.

Genel görev başarısında PPO + CL + HS + PLR %75,70 ile önde. Energy Greedy + Wait karşısında fark 5,32 yüzde puan, DQN + CL + PER karşısında yaklaşık 1,07 puan. Zor görev başarısında DQN + CL + HS %51,47 ile en yüksek değeri verdi. Greedy en düşük cihaz enerjisini ve gecikmeyi sağladı. PPO, iki DQN sürümüne göre daha düşük cihaz enerjisi tüketiyor ancak daha uzun fiziksel gecikmeye sahip. Bu nedenle genel başarısı en yüksek olan PPO sürümünü birincil aday olarak belirliyorum. Bu development sonuçlarının bağımsız fizik senaryolarında korunup korunmadığını ve canlı Qwen çıkarımının deadline maliyetini ayrıca ölçmem gerekiyor.

## Scheduling results | 37.800 görevli tam benchmark — CL modelleri
| Policy | Success (%) | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 81,92 | 187,88 | 0,304 |
| Maskable PPO + CL | 73,67 ± 2,77 | 87,58 | 289,08 | 0,295 |
| Double DQN + CL | 73,92 ± 3,84 | 106,14 | 248,40 | 0,242 |

> Reference Contract · 37.800 görev/seed · beş CL seed · ± standart sapma.

Bu tablo, 378 senaryodan oluşan 37.800 görevli tam development benchmark'ta yalnızca Curriculum Learning (CL) uygulanmış PPO ve DQN modellerini karşılaştırıyor. Bu nedenle 4.200 görevli preview'daki PLR ve PER adaylarıyla aynı sonuç beklenmiyor. Bir görev tamamlandığında deadline, reliability ve accuracy koşullarına bakıyorum. İzin ihlali varsa görevi başarısız sayıyorum. Energy Greedy + Wait’e göre PPO + CL 3,62 yüzde puan, DQN + CL 3,87 yüzde puan önde. DQN + CL'in başarı ortalaması PPO + CL'den 0,25 puan yüksek. PPO + CL ise DQN + CL'e göre görev başına yaklaşık %17,5 daha az cihaz enerjisi tüketiyor. Energy Greedy + Wait en düşük ortalama cihaz enerjisini ve gecikmeyi verdi.

## Workload analysis | 37.800 görevli CL benchmark — zor ve diğer koşullar
| Policy | High load / short deadline (%) | Other scenarios (%) |
| --- | --- | --- |
| Energy Greedy + Wait | 32,26 | 80,35 |
| Maskable PPO + CL | 47,84 | 80,71 |
| Double DQN + CL | 50,02 | 80,44 |

> Full CL benchmark · 8.100 zor / 29.700 diğer görev · Reference Contract.

Hocam, benim için önemli bulgulardan biri genel başarı oranının yanında ağın zorlandığı durumdaki performans. Aynı 100 görevli episode’ları, offered load ve deadline factor bakımından iki grupta inceledim. Load değeri 2,5, 3,0 veya 4,0 olduğunda ve deadline factor 1,0, 1,15 veya 1,4 olduğunda görevler birbirine daha yakın zamanlarda geliyor ve tamamlanmaları için süre daha kısıtlı. Üç verification koşulu ve her hücre için üç episode ile bu grup 81 senaryo ve 8.100 görev içeriyor.

Energy Greedy + Wait bu grupta görevlerin %32,26’sını başarıyla tamamladı. PPO %47,84, DQN %50,02 başarı sağladı. Bu, PPO için +15,58 ve DQN için +17,76 yüzde puanlık fark demek. Geri kalan 297 senaryoda üç yöntemin başarı oranı %80,35 ile %80,71 arasında. Bu koşullarda PPO'nun farkı 0,36, DQN'in farkı 0,08 yüzde puan.

Sonuç, öğrenen yöntemlerin avantajının kaynak rekabetinin daha yoğun olduğu ve karar için zamanın kısıtlı kaldığı koşullarda büyüdüğünü gösteriyor. Greedy seçili görevin anlık maliyetini değerlendiriyor. DRL ajanları, kararların sonraki durum ve ödüllere etkisini de öğrenebiliyor. Bu mekanizmanın katkısını hangi eylemler aracılığıyla sağladıklarını ayrıca karar bazında incelemem gerekiyor. Zor alt grubu development sonuçlarını incelerken belirledim. Bir sonraki bağımsız deneyde tanımını önceden sabitleyeceğim.

## Hard scenario results | CL benchmark — 8.100 zor görevde seed sonuçları
| Policy | Success range (%) | Seeds above Greedy | Energy (mJ) | Latency (ms) | Violation (%) |
| --- | --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 32,26 | — | 82,72 | 240,05 | 0,346 |
| Maskable PPO + CL | 39,84–56,52 | 5/5 | 80,32 | 484,97 | 0,363 |
| Double DQN + CL | 43,65–54,02 | 5/5 | 103,14 | 346,66 | 0,306 |

> Full CL benchmark'ın zor alt grubu · 81 senaryo · 8.100 görev/seed.

Hocam, bu avantajı yalnızca ortalama başarıya bakarak değerlendirmedim. Aynı 8.100 görevi beş PPO ve beş DQN training seed’i ile ayrı ayrı ölçtüm. PPO’nun seed bazında en düşük başarısı %39,84 ve en yüksek başarısı %56,52. DQN için bu aralık %43,65–54,02. Her iki model de beş tekrarın tamamında Energy Greedy + Wait’in %32,26 başarısını geçti. Beş eğitim tekrarı başına aynı 8.100 görev ölçüldüğünden ajan başına 40.500 görev değerlendirmesi mevcut.

Zor koşullarda PPO, görev başına 80,32 mJ enerji harcadı. Bu, Greedy’nin 82,72 mJ değerinden yaklaşık %2,9 ve DQN’in 103,14 mJ değerinden yaklaşık %22,1 düşük. DQN daha yüksek başarı ortalaması ve daha düşük gecikme sağlıyor. PPO’nun gecikmesi 484,97 ms ve izin ihlali oranı %0,363. Dolayısıyla PPO’nun enerji avantajıyla birlikte gecikme ve güvenlik maliyetlerini de göz önünde tutuyorum. Bu sonuçlar bağımsız nihai test öncesindeki development alt grup bulguları.

## Verification | 37.800 görevli CL benchmark — izin ihlali
| Verification koşulu | Energy Greedy + Wait | PPO + CL | DQN + CL |
| --- | --- | --- | --- |
| Tüm kontroller olumlu | 0 | 0 | 0 |
| Doğru onay veya ret | 0 | 0 | 0 |
| Hatalı onay | 115 | 111,4 | 91,6 |

> Full CL benchmark · her koşul 12.600 görev/seed · ortalama ihlal adedi.

Simülatörde gerçek veri durumuyla ajanın gördüğü onayı ayrı tutuyorum. Kontrol hatalı bir onay verirse action mask yanlış bir hedefi açabiliyor. Bütün ihlaller bu koşulda oluştu. Örneğin PPO’da beş koşuda 557 ihlal gördüm. Bu sonuç gerçek bir güvenlik garantisi vermiyor. Yanlış izni açma ve gereksiz yere kapatma hatalarını ayrı inceleyeceğim.

## Training strategy | 37.800 görev — CL ve CL + Hard Sampling
| Policy (five seeds) | Overall success (%) | Hard success (%) | Energy (mJ) | Latency (ms) |
| --- | --- | --- | --- | --- |
| Energy Greedy + Wait | 70,05 | 32,26 | 81,92 | 187,88 |
| PPO · CL | 73,67 | 47,84 | 87,58 | 289,08 |
| PPO · CL + HS | 72,68 | 43,75 | 83,70 | 247,58 |
| DQN · CL | 73,92 | 50,02 | 106,14 | 248,40 |
| DQN · CL + HS | 73,83 | 47,06 | 100,28 | 218,98 |

> 378 ortak senaryo ve 37.800 görev/seed. Greedy bir koşu, DRL beş seed. Son aşamada %30 HS.

İlk tek seed pilotunda HS ile PPO %77,24 başarı verdi. Beş seed'lik tam development benchmark tamamlandığında ortalama %72,68 oldu. Böylece ilk tekrardaki artışın genelleşmediğini gördüm. Beş tekrarda HS, PPO genel başarısını yaklaşık 0,99 puan ve DQN genel başarısını 0,09 puan azalttı. Buna karşılık her iki yöntemin cihaz enerjisi ve ortalama gecikmesi düştü. PLR ve yeni eğitim stratejilerinin ortak 4.200 görevli karşılaştırmasını ayrı ön benchmark tablosunda gösteriyorum. PLR'nin 37.800 görevli tam değerlendirmesi duraklatıldı.

## Scale results | CL checkpoint'leri ile ölçek aktarımı
| Tasks / scenario | Common scenarios | Greedy success (%) | PPO + CL (%) | DQN + CL (%) |
| --- | --- | --- | --- | --- |
| 200 | 378 / 378 | 61,99 | 68,69 | 64,52 |
| 400 | 123 / 378 (ara) | 48,18 | 54,99 | 47,40 |
| 800 | 15 / 378 (ara) | 57,27 | 61,45 | 53,13 |
| 1.600 | 9 / 378 (ara) | 81,31 | 79,67 | 73,62 |

> 30 Aralık 09.31 itibarıyla ortak tamamlanan senaryolar; DRL seed 0 ve 4, Greedy tek koşu.

50 Device, 5 Edge ve 1 Cloud kaynak kapasitesini sabit tutup görev yoğunluğunu artırıyorum. 200 görevli iki seed tamamlandığında PPO %68,69, Greedy %61,99, DQN %64,52 başarı verdi. Diğer üç görev büyüklüğünde yalnızca bütün yöntemlerin aynı senaryolarda tamamladığı kısmi kayıtları gösteriyorum. 1.600 görevli ara sonucun yüksek olması tüm 378 senaryonun zorluk dağılımını yansıttığı anlamına gelmiyor.

## Araştırma planı | Uçtan uca değerlendirmeyi nasıl tamamlayacağım?
| Adım | Ölçeceğim etki |
| --- | --- |
| 1   Tekrarlar ve ölçek | Aynı kazanım farklı seed’lerde ve 200, 400, 800, 1.600 görevde sürüyor mu? |
| 2   Semantic ablation | Referans contract, ham Qwen ve Qwen + Contract Validator ile aynı görevde ne değişiyor? |
| 3   End-to-end evaluation | Qwen’in karar süresi ve hataları başarıya, enerjiye ve izin ihlallerine nasıl yansıyor? |
| 4   Independent test | Yöntemleri sabitledikten sonra ayrılmış veride eşleştirilmiş farklar ve güven aralıkları ne gösteriyor? |

> Ölçek deneyinde cihaz ve sunucu sayıları sabit. Görev sayısı artıyor.

Tez başlığındaki LLM yönlendirmesinin değerini ikinci ve üçüncü adımla ölçüyorum. Aynı fiziksel iş yükünde referans contract, ham Qwen ve doğrulanmış Qwen contract sonuçlarını karşılaştırıyorum. Invalid veya abstaining contract simülatörde reddediliyor ve başarısızlık olarak sayılıyor. Sonraki bağımsız değerlendirmede adayları ve örnekleme protokolünü dondurup canlı çıkarım süresinin deadline üzerindeki etkisini de ayrıca ölçeceğim.

## Danışman görüşmesi | Tezde hangi iddiayı sınamak istiyorum?
| Danışmanımla netleştireceğim konu | Benim önerim |
| --- | --- |
| Ana katkı | Türkçe istekteki koşulu doğrulama sonucuna bağlayıp izin verilen hedefleri çalışma sırasında güncellemek. |
| Model seçimi | Önce izin ihlali sınırını belirlemek. Ardından başarı, cihaz enerjisi ve gecikmeyi birlikte değerlendirmek. |
| Kanıt düzeyi | Ayrılmış sentetik testte karar süresini de ölçmek, insan verisiyle dış geçerliliği daha sonra sınamak. |

> En büyük açık, deadline eşleştirilmiş entegrasyon kazanımının bağımsız senaryolarda korunup korunmadığı.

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
| Hard sampling [10, 15, 21] | Son aşamada %30 zor koşul; beş seed tam benchmark tamamlandı. |
| Maskable PPO [11] | Geçersiz eylemler için action mask kullanılıyor. |
| Prioritized Level Replay [15] | CL + HS ile birlikte uygulandı. PPO ve DQN eğitimleri tamamlandı. |
| Prioritized Experience Replay [16] | DQN + CL + PER uygulandı; beş seed ve 4.200 görevli benchmark tamamlandı. |
| Deadline-aware Reward Shaping [20, 21] | PPO + CL + HS + PLR üzerine uygulandı; beş seed ve ortak benchmark tamamlandı. |
| Risk-sensitive optimization | Zor alt grupları inceleme var. CVaR eğitimi henüz doğrulanmadı. |

> Yöntemi seçerken kazanımın bağımsız testte ve farklı seed’lerde sürmesini arıyorum.

Hard Sampling sabit bir örnekleme olasılığı kullanıyor. PLR uyarlamam geçmiş senaryolara öğrenme hatası ve yeniden görülme süresine göre dinamik öncelik atıyor. PER ise DQN'in replay buffer içindeki geçmiş geçişlerini TD error ile önceliklendiriyor. Deadline Shaping PPO için beklenen ilerlemeye ek ödül sinyali sağlıyor. CVaR, kötü sonuçların kuyruğuna göre risk ölçüsü tanımlayan henüz uygulanmamış ayrı bir araştırma adayı.

## Appendix | Danışman soruları: yöntem ve altyapı
**Neden Energy Greedy + Wait yeterli olmayabilir?** Greedy o anki iş için süre ve enerji maliyetini gözeterek uygun bir seçim yapıyor. Yoğun yükte bir göreve yaptığı CPU tahsisi sonraki işleri etkileyebiliyor. 8.100 görevlik yoğun alt grupta öğrenen yöntemlerin başarı farkını ölçtüm. Karar bazında hangi CPU eylemlerinin bu farkı oluşturduğuna bakacağım.

**PPO neden tercih edilecek?** Ortak 4.200 görevli development benchmark'ta PPO + CL + HS + PLR %75,80 ile en yüksek genel başarıyı verdi. DQN + CL + PER %74,46, DQN + CL + HS %74,40 oldu. PPO daha yüksek ortalama gecikmeye sahip. Nihai seçimi deadline eşleştirilmiş Qwen entegrasyonu ve bağımsız değerlendirme ile gerekçelendireceğim.

**Wait eylemi ne kazandırıyor?** CPU boşalacağı biliniyorsa görev hemen pahalı bir yere gönderilmeden bekleyebilir. Bir sonraki simülatör olayına geçiyor ve süre azalıyor. Ortak karşılaştırmada üç yönteme de bu imkânı verdim.

**Gerçek donanımda mı çalıştın?** DRL ve Qwen eğitimini bilgisayarlarda yaptım. Offloading için 50 Device, 5 Edge ve 1 Cloud kapasitesini olay tabanlı simülasyonda temsil ettim. Enerji ve ağ parametreleri model varsayımları.

## Appendix | Danışman soruları: veri ve bilimsel katkı
**Qwen %80,68 ise neden %73,33 de yazıyor?** İlki tüm sözleşme exact match (2.614/3.240), ikincisi değerlendirmeye uygun 2.160 örnekte doğrulama sonrası izin kümelerinin eşleşmesi (1.584/2.160). İzin hatası doğrudan offloading hatasına dönüşebilir.

**Neden sentetik veri kullandın?** İzin, deadline ve doğrulama hatalarını denetimli biçimde çeşitlendirebiliyorum. Eğitim/development/holdout şablon ailelerini ayrı tuttum. Bu deney sistemin kurgulanan koşullardaki davranışını ölçüyor. Gerçek kullanıcı dağılımındaki başarının ayrıca sınanması gerekiyor.

**Tezdeki yenilik ne?** En yakın öncüllere göre incelenen özgül hipotez, doğal dilden çıkarılmış bir iş akışında verification ile değişen izinlerin dinamik CPU tahsisi ve offloading kararına etkisi. Ablation ve yakın yöntem benchmark’ları tamamlandığında katkının derecesi belirlenecek.

**%80 başarı hedefi karşılandı mı?** 4.200 karma görevli development benchmark'ta en iyi PPO sürümü %75,80. Daha geniş deadline içeren 2.100 görevli ilk entegrasyon pilotunda %92,19 ölçtüm, ancak aynı pilotta Greedy %92,43 oldu. 4.200 deadline eşleştirilmiş görev üzerinden karşılaştırmaya devam ediyorum.

## Appendix | Task list: 30 Aralık ilerleme durumu
| Task | Durum |
| --- | --- |
| Q0–Q4 · Prototip ve baseline | Mekanizmalar mevcut; yakın literatür yöntemi eşleştirme açık. |
| Q5–Q6 · Veri ve semantic extractor | Qwen v4 development ve 6.480 sentetik holdout testi tamamlandı. |
| Q7 · DRL benchmark | HS tam benchmark ve Deadline-aware PPO/PER-DQN ön benchmark tamamlandı. PLR tam benchmark duraklatıldı; ölçek testleri sürüyor. |
| Q8 · Bağımsız sonuç | İlk pilot ve deadline eşleştirilmiş 4.200 görevli ablation tamamlandı. PPO %75,70. Bağımsız nihai test ve canlı inference maliyeti açık. |
| Q9–Q10 · Sunum ve makale | Güncel danışman sunumu hazır. Nihai makale deney kanıtlarını bekliyor. |

2.100 görevli entegrasyon pilotunu tamamladım. Validator sonrası başarı Energy Greedy + Wait için %92,43, PPO için %92,19, DQN için %88,83 oldu. Bu pilotun median deadline değeri 5.428 ms iken önceki 4.200 görevli ön benchmark'ta 175,57 ms idi. Bu nedenle aynı fiziksel senaryoların deadline ve izin koşullarına uyan yeni 4.200 metin oluşturdum ve eşleştirilmiş ablation deneyini başlattım. Aynı state/action arayüzünü kullanan yeni policy checkpoint'lerini Qwen'i yeniden eğitmeden bağlayabiliyorum.

Ölçek aktarımında 200 görevli iki seed tamamlandı; 400, 800 ve 1.600 görev deneyleri sürüyor. Deadline-aware PPO ve PER-DQN eğitimleri ile 4.200 görevli ön benchmark tamamlandı. PPO + CL + HS + PLR genel başarı bakımından %75,80 ile ön adayım. Nihai seçim için deadline eşleştirilmiş entegrasyon ve bağımsız değerlendirme sonuçlarını bekliyorum.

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

[20] Ng, A. Y., Harada, D. & Russell, S. (1999). Policy Invariance Under Reward Transformations: Theory and Application to Reward Shaping. Proceedings of ICML. https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf

[21] Paknejad, M., Fard Moshiri, P., Simsek, M., Kantarci, B. & Mouftah, H. T. (2025). Meeting Deadlines in Motion: Deep RL for Real-Time Task Offloading in Vehicular Edge Networks. arXiv:2507.09341. https://arxiv.org/abs/2507.09341

[17] enerji tasarrufunu deadline ve kaynak kısıtları altında birlikte ele alıyor. [18] görev boşaltma kararını LLM üzerinde çok turlu öğrenme ile geliştiriyor. [19] birden fazla araçtan gelen işleri Lyapunov optimization ile düzenliyor. Bu üç çalışma da kaynak ve gecikme dengesinin araştırma açısından önemini destekliyor.

## References | Recent curriculum and replay research
[22] Ma, S., Chai, Z., Li, Y., Fu, J. & Sun, L. (2025). Computation offloading for vehicular networks via sparse-attention-based multi-agent reinforcement learning. Ad Hoc Networks, 179, 104006. https://doi.org/10.1016/j.adhoc.2025.104006

[23] Teoh, J., Li, W. & Varakantham, P. (2025). Improving Environment Novelty Quantification for Effective Unsupervised Environment Design. arXiv:2502.05726. https://arxiv.org/abs/2502.05726

[24] Han, C., Chai, Z. & Li, Y. (2025). Distributed task offloading in edge computing: A multi-objective adaptive deep reinforcement learning algorithm. Engineering Applications of Artificial Intelligence, 162, 112653. https://doi.org/10.1016/j.engappai.2025.112653

## Evidence | Deney kayıtları ve devam durumu
- [Ana benchmark manifest](../../artifacts/workflow_v1/hardware_network_100_dev/manifest.json) ve [ham kayıt](../../artifacts/workflow_v1/hardware_network_100_dev/results.json)
- [Karşılaştırma tablosu](../../artifacts/workflow_v1/hardware_network_100_dev/model_karsilastirma_20261229.csv)
- [CPU benchmark](../../artifacts/workflow_v1/cpu_benchmark_verified/summary.json) ve [conditional permission benchmark](../../artifacts/workflow_v1/conditional_wait_relaxed/summary.json)
- [Hard sampling pilot](../../artifacts/workflow_v1/hardware_network_100_hard_pilot/results.json)
- [Hard Sampling tekrarları](../../artifacts/workflow_v1/hardware_network_100_hard_repeats/manifest.json) ve [PLR eğitim manifesti](../../artifacts/workflow_v1/hardware_network_100_plr/manifest.json)
- [Qwen v4 development](../../artifacts/workflow_v1/qwen_workflow_v4_development_eval/results.json) ve [veri ayrımı](../../artifacts/workflow_v1/synthetic_workflow_text_v4/summary.json)
- [Contract Validator development](../../artifacts/workflow_v1/qwen_workflow_v4_validated_dev/results.json) ve [bağımsız holdout](../../artifacts/workflow_v1/qwen_workflow_v4_validated_holdout/results.json)
- [Deadline eşleştirilmiş 4.200 görev](../../artifacts/workflow_v1/synthetic_workflow_text_matched_4200/summary.json)
- [Qwen v3’ün v4 development setindeki ölçümü](../../artifacts/workflow_v1/qwen_workflow_v3_on_v4_development_eval/results.json)
- [Önceki danışman görüşmesi notları](CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md)
- [Araştırma task list](../QUADRO_NIHAI_GOREV_LISTESI.md)

> 29.12.2026 itibarıyla yeni seed ve ölçek değerlendirmelerinden yalnızca tamamlanmış ortak sonuçları sunuma alacağım.

Q2 ve Q3 için kaynak tahsisi, koşullu izinler ve workflow simülatörünü geliştirdim. Q6 için Qwen v4 eğitimi, development ve sentetik holdout değerlendirmesi, Contract Validator ölçümü tamamlandı. Q7 için ana benchmark, HS tam benchmark ve yeni eğitim stratejilerinin ortak ön benchmark'ı tamamlandı. Ölçek testleri sürüyor. Q8 için ilk integration pilotu ve deadline eşleştirilmiş 4.200 görevli replay ablation tamamlandı. PPO + PLR %75,70 genel başarı ile ön adayım. Bağımsız uçtan uca değerlendirme, canlı inference deadline etkisi ve kalan kontrollü ablation çalışmaları açık. Q9 için danışman sunumunu hazırladım. Q10'da nihai kanıt doğrulandığında makale taslağını güncelleyeceğim.
