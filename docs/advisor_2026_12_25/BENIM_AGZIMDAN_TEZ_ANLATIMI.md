# Tez çalışmamı baştan sona nasıl anlatırım?

25 Aralık 2026 • Hazırlık metni • Deney sonuçları 2 Aralık 2026 • Yeni yöntem 25 Aralıkta seçilen araştırma yönü

Bu metni kendi çalışmamı yeniden hatırlamak, danışmanımla görüşürken anlaşılır bir şekilde konuşmak ve final sonuçlar ortaya çıktığında sunumuma temel oluşturmak için kullanıyorum.

## 1. Hocam, benim çalışmamın problemi ne?

Benim çalışmam yeni nesil kenar ağlarında görev boşaltma ve dinamik kaynak tahsisi üzerine. Bu başlık ilk duyulduğunda karmaşık gelebilir. Aslında günlük hayatta çok basit bir problemle karşılaşıyoruz.

Akıllı kameramız olduğunu düşünelim. Kamera bir görüntü alıyor ve görüntüde bir insan olup olmadığını tespit etmek istiyor. Bunu kameranın kendi işlemcisiyle yapabiliriz. Kameranın işlemcisi yavaş olabilir, bataryası sınırlı olabilir. İşlemi yakındaki bir edge sunucusuna gönderebiliriz. Bu sunucunun kapasitesi daha yüksek olabilir fakat ağ üzerinden görüntü göndermemiz ve sırada beklememiz gerekebilir. Uzak bir bulut sunucusunda işlem yapmayı da seçebiliriz. Bulutun işlem kapasitesi iyi olabilir, bağlantı gecikmesi ve veri aktarımı gibi maliyetleri vardır.

Bu üç seçenek arasında seçim yapmak **task offloading**, Türkçe görev boşaltma veya görev aktarımı dediğimiz işlemdir. Bir hesaplama işinin hangi cihazda veya sunucuda yürütüleceğine karar veririz. **MEC**, Multi-access Edge Computing, hizmeti ağın kenarına ve kullanıcıya yakın sunuculara taşıyan hesaplama yaklaşımıdır.

Benim araştırdığım durum şu. Kamera sahibi “Sonuç en geç 100 milisaniyede gelsin ve görüntüm buluta gönderilmesin” diyebilir. Başka biri görüntüsünün bulutta işlenmesine izin verir ama yüksek doğruluk isteyebilir. İki görev fiziksel olarak benzer görünse de kullanıcı gereksinimleri farklıdır. Birinci kullanıcı için en hızlı sunucu bulutta olsa bile bulut seçilemez. İkinci kullanıcı için bir kalite sınırı seçimi değiştirebilir.

Bu nedenle sistemin hem ağın fiziksel durumunu hem de kullanıcının ifade ettiği anlamı bilmesini istiyorum. “Semantik” kelimesini burada metindeki görev anlamı ve gereksinimleri için kullanıyorum. Kullanıcının doğal dilinden gecikme sınırı, izin, kalite ve güvenilirlik gibi karar verilebilir bilgiler elde etmek istiyorum. Görüntüyü sıkıştırarak semantik iletişim yapma problemi bu deneylerin konusu dışında kalıyor.

Tezimin okula bildirilmiş tam başlığı şudur.

**Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi.**

## 2. Görev boşaltma ile kaynak tahsisi arasındaki fark ne?

Bir edge sunucusunu seçmek ilk karardır. O sunucuda göreve ne kadar işlem kapasitesi ayrıldığı ikinci karardır. Örneğin aynı sunucuya iki kamera görevi geldiğini düşünelim. Sunucu toplam 4 GHz kullanılabilir işlem hızı sağlayabiliyorsa, bir işe 3 GHz ve diğerine 1 GHz ayırabilirim. İki işe de 3 GHz tahsis etmeye kalkarsam 4 GHz kapasitesini aşarım.

Basitleştirilmiş bir hesapta 1 milyar işlem çevrimi gerektiren iş, 2 GHz ayrılmış işlem hızıyla yaklaşık yarım saniyede tamamlanır. 1 GHz ayrıldığında yaklaşık bir saniye sürer. Buna gönderim ve kuyruk gecikmesi de eklenir. Bu sayılar öğretici örnektir, deneylerimde ölçtüğüm değerler değildir.

**Dinamik kaynak tahsisi**, bu miktarların iş yükü ve durum değiştikçe belirlenmesidir. Benim mevcut kodum hedef seçimi yapıyor. CPU veya bant genişliği miktarını henüz politika eylemi olarak belirlemiyor. Bu nedenle tez başlığımın en önemli açık teknik parçasını önce tamamlamak istiyorum. İlk aşamada paylaşılan CPU miktarını gerçek karar değişkeni yapacağım. Birden fazla işin aynı kaynağa eriştiği ve toplam kapasitenin korunması gereken bir ortam kuracağım.

## 3. LLM'yi neden kullandım, pekiştirmeli öğrenme ne yapıyor?

Dil modeli, kullanıcının metnini okuyup yapılandırılmış bir görev sözleşmesine dönüştürüyor. Burada LLM büyük dil modeli, örneğin Qwen3-8B. Sözleşme sistemin okuyabildiği alanlardan oluşuyor. Kullanıcı “Buluta gönderme, 500 ms içinde bitir” derse, çıktı izinli hedefleri ve son tarih sınırını içerebiliyor. Büyük dil modelinin yerine kelime/ifade kuralı, TF-IDF veya E5 gibi daha küçük yöntemleri de bağladım.

Pekiştirmeli öğrenme (RL), bir karar vericinin simülasyonda deneyim toplayarak sonuçlarından öğrenmesi. Örneğin yanlış bir yere görev gönderirse gecikme, enerji veya izin ihlali nedeniyle ödülü düşüyor. Tekrar tekrar farklı durumlarda karar verdikçe hangi seçeneklerin uzun vadede daha iyi olduğunu öğrenmeye çalışıyor. Derin pekiştirmeli öğrenmede (DRL) karar verici bir sinir ağı kullanıyor. PPO, bu politikanın eğitim algoritmasının adı. MaskablePPO sürümünde açıkça yasak veya fiziksel olarak uygun olmayan seçenekleri maske ile seçimden çıkarabiliyoruz.

Ben bu iki bileşenin işini ayırdım. Çıkarıcı doğal dil görevini görüyor. Karar verici, çıkarılan gereksinimlerin yanında ağ ve cihaz durumunu görüyor. Bu sayede dili doğru anlayıp anlamadığını ve verilen doğru/yanlış anlamın kararı ne kadar etkilediğini ayrı inceleyebiliyorum. Greedy adını verdiğimiz daha basit rakip de mevcut durumdaki en iyi görünen seçeneği hesaplayarak karar veriyor. Onu aynı bilgi ve fizik ile karşılaştırıyorum.

## 4. Framework'üm bugün nasıl çalışıyor?

![Mevcut mimari](../advisor_assets/offloading_architecture_simple.png)

Sistemi dört bölüm halinde düşünmek kolay.

1. Görev metni doğal dil çıkarıcısına giriyor. Kural, TF-IDF, E5 veya Qwen aynı arayüzde kullanılabiliyor.
2. Çıkarılan bilgi, doğrulanabilir bir yapıya çevriliyor. Metindeki açık sayı ve birimleri bütün yöntemler ortak deterministik ayrıştırıcıyla okuyor. Böylece modelleri sınıf/durum bilgisinde eşit yöntemle kıyaslıyorum.
3. Karar motoru işlem yükünü, kuyrukları, bağlantıyı, hedef kapasitesini ve semantik gereksinimleri değerlendirip cihaz/üç edge/cloud seçeneklerinden birini seçiyor.
4. Simülasyon aynı fiziksel koşullarda seçimin gerçek bedelini hesaplıyor. Tahminle verilen kararın başarı ve ihlalini bağımsız insan gereksinimlerine göre ölçüyorum. İnsan referansıyla doğrudan verdiğim karar ayrı ideal bilgi kontrolü.

Ben sekiz gereksinim alanı tanımladım.

| Alan | Basit örnek | Şu an karara etkisi |
|---|---|---|
| Sektör | Sağlık, ulaşım, akıllı şehir | Veri çeşitliliği ve hata analizi |
| Gecikme | En geç 100 ms | Son tarih |
| Gizlilik | Kişisel/duyarlı veri | Sınıflandırma, açık izinlerden ayrı |
| Yürütme izinleri | Buluta gönderme | Doğrudan hedef maskesi |
| Güvenilirlik | En az %99 başarı olasılığı | Alt eşik |
| Doğruluk | En az %95 kalite | Alt eşik |
| Enerji önceliği | Bataryayı koru | Çıkarılıyor, şu an göreve özel ağırlık yok |
| Bölünebilirlik | Ön işlemi ayrı yapabilirim | Çıkarılıyor, mevcut görev bütünüyle tek yerde çalışıyor |

Bugünkü fiziksel karar yalnız izin, son tarih, güvenilirlik ve doğruluğu etkin kullanıyor. Genel enerji cezam var ama her görev için çıkarılan enerji önceliğini ona bağlamadım. Gizlilik etiketi tek başına otomatik yasak üretmiyor, açık yürütme izinleri yasak belirliyor. Sektörü karar motoruna koymadım çünkü sektörün kendisi hangi sunucuyu seçmek gerektiğini fiziksel veya açık gereksinim kadar anlatmayabilir. Bölünebilirlik ve koşullu iş akışlarını da bugünkü eylem uzayına bağlamadım. Bu açık noktaları bilerek yeni yöntemimizi tasarlıyoruz.

PPO'ya bir ödül fonksiyonu tanımladım. Gecikme ve enerji maliyeti artarsa ödül azalıyor. Deadline, güvenilirlik, doğruluk ve izin ihlallerine ayrıca ceza veriyorum. Görev tamamlanmazsa ceza var. Bu ödül bütün görevlerde ortak ağırlıklı. Bir politikayı değerlendirirken birincil başarı ölçütüm görevin tamamlanması ve gerçek gereksinimlerin birlikte sağlanması. Bu iki ölçütün tüm yönleri aynı olmadığından, Greedy ile PPO arasındaki farkı açıklarken ödül formülünü de inceliyorum.

## 5. Veriyi nereden buldum ve ne kadar veriyle çalıştım?

Bu araştırmada iki farklı veri türüne ihtiyacım oldu. Birincisi kullanıcının doğal dilde yazdığı görev. İkincisi işlemin fiziksel dünyada ne kadar süreceği, ne kadar enerji harcayacağı, ağın ve sunucunun durumunun ne olduğu.

Fizik tarafında dört kaynak kullandım.

| Kaynak | Bana verdiği bilgi | Nasıl kullanıyorum? |
|---|---|---|
| UCI MEC | 4.000 görüntü tanıma işinin turnaround süresi | Farklı sunucuların hesaplama heterojenliği |
| BUPT | 476.419 kabul edilen mobil oturum, geliş ve trafik miktarları | İş boyutu ve gelişlerin çeşitliliği, zaman ayrımı |
| EUA | 4.269 konum | Kullanıcı ve yakın edge topolojisi |
| NEP | CPU yükü ve gecikme izlerinin yüzdelikleri | Arka plan yükü ve cloud RTT |

Bu kaynaklar aynı anda aynı görev için doğal dil ve fiziksel özellikleri ölçmüş değil. Ben ayrı kaynakların istatistiklerini ve izlerini ortak fizik çekirdeğinde, açık varsayımlarla bir araya getiriyorum. Kuyruklar, arızalar, cihaz enerji hesabı, metin ile fiziksel görev eşlemesi gibi parçalar simüle ediliyor. Bu deney biçimine gerçek izlerden beslenen hibrit simülasyon diyorum. Gerçek sistem üzerinde uygulama doğrulaması ayrı bir deney aşaması olacak.

Semantik tarafı için Türkçe görev gereksinimleri veri setini oluşturdum. Tarım, tüketici, sağlık, endüstri, kamu güvenliği, akıllı şehir, ulaşım ve diğer olmak üzere sekiz uygulama bağlamı belirledim. Cihaz ve yaptığı işi bir senaryo olarak aldım. Bir senaryodan farklı bağlam, gereksinim profili ve ifade biçimleri ürettim. Bazı cümleleri belirli kalıplarla, bazılarını farklı kelimelerle, bazılarını LLM ile daha doğal ifade edecek şekilde oluşturdum. Eğitim/geliştirme doğal metinlerinde Qwen3-8B, test doğal metinlerinde Turkish-Llama-8B kullandım. Testin ayrı model üslubu kullanması çeşitliliğe yardımcı oluyor. Veri hâlâ kontrollü üretim içeriyor.

| Expanded-v2 bölümü | Metin | Cihaz/konu grubu | Kullanım |
|---|---:|---:|---|
| Eğitim | 4.311 | 186 | Modelleri eğitme |
| Geliştirme | 1.088 | 32 | Ayar ve hata incelemesi |
| Test | 1.140 | 32 | Bağımsız nihai ölçüm için ayrılan aday |
| Toplam | 6.539 | 250 | 570 farklı senaryo ailesinin ilişkili ifadeleri |

Bir ara Expanded-v1 hazırlamıştım fakat denetim sırasında cihaz/işlem bağlamlarının eğitim ve teste karıştığını gördüm. 600 ailenin 244'ü eski kilitli değerlendirme bağlamlarına değiyordu, 120 cihazın 98'i split'ler arasında geçiyordu. Bu bir veri sızıntısı riskiydi. Bu yüzden Expanded-v1'i geri çektim. Expanded-v2'de aynı cihaz/işlem ailesini birlikte tutup eğitim, geliştirme ve test arasında ayırdım. Bir model, aynı görevi bir ifade biçiminde eğitimde görüp başka ifade biçiminde testte gördüğünde başarı yapay olarak yüksek çıkabileceğinden bu ayrım çok önemli.

İnsan etiketlemesi de yaptık. Pilot 40 metinde iki bağımsız kişinin 303/320 alanı aynı çıktı. 17 farkı ayrı hakem çözdü. Sonraki 96 görevin 64'ü geliştirme, 32'si eğitim denetimiydi. İki kişi 761/768 alan kararında anlaştı, 89 görevin tüm alanları aynıydı. Yedi alan farkı hakemle çözüldü. İki kişinin de doğal bulmadığı 5 geliştirme metni değerlendirmeden çıkarıldı. Böylece geliştirme ölçümüm 59 metinde yapıldı. 32 eğitim denetimi örneği otomatik etiketle uyumluydu ve eğitim hedeflerini değiştirmedi. 4.311 eğitim etiketinin çoğu otomatik inşa etiketidir; bunları insan referansı gibi sunamam. 960 ana kayıtlık planın (384 geliştirme, 384 test ve 192 eğitim denetimi) tamamı bitmedi. Yeni koşullu şemada bunun ne kadarının işe yeniden katılabileceğini insan pilotuyla belirleyeceğim.

## 6. Neleri denedim, neden farklı yöntemler kullandım?

İlk amacım LLM kullanmanın gerçekten değerli olup olmadığını göstermekti. Bir yöntemi yalnız semantik bilgi olmadan çalışan bir sistemle karşılaştırsaydım, elde ettiğim iyileşmenin LLM'den mi, doğru gereksinim bilgisinden mi geldiğini bilemezdim. Bunun için kural, klasik makine öğrenmesi, encoder ve büyük dil modeli rakiplerini aynı veriyle kıyasladım.

| Yöntem | Çalışma prensibi | Neden denedim? |
|---|---|---|
| Sabit profil | Bütün görevlere benzer varsayılan gereksinim | Semantik ayrıntı eksik olduğunda sonuç |
| Kural/anahtar kelime | Açık kalıp, kelime ve sayı eşleştirmesi | Hızlı ve şeffaf bir rakip |
| TF-IDF + lojistik regresyon | Karakter/sözcük parçalarının istatistikleriyle sınıflandırır | Küçük, hızlı, eğitim verisiyle öğrenen rakip |
| Frozen E5 | Çok dilli metin temsilini sabit tutup alanları sınıflandırır | Önceden öğrenilmiş anlamsal bilgiyi ölçmek |
| Fine-tuned E5 | Metin encoder'ını görevimize uyarlayarak eğitir | Küçük özel modelin ulaşabileceği kalite |
| Qwen zero/few-shot | Prompt ve örneklerle çıktı ister | Eğitim olmadan LLM performansı |
| Qwen3-8B QLoRA | Kuantize edilmiş modelin küçük adaptör ağını eğitir | Görevimize özel büyük dil modeli denemesi |
| Greedy | Anlık tahmini maliyete göre hedef seçer | Güçlü öğrenmesiz karar rakibi |
| MaskablePPO | Deneyimden öğrenip izin dışı seçimleri maskeler | Uzun vadede değişken koşullarda politika öğrenme |

QLoRA sayesinde 8 milyar parametreli modelin tamamını yeniden eğitmek yerine küçük adaptör ağırlıklarını güncelledim. Quadro RTX 4000 8 GB ekran kartında 4-bit modeli kullanarak yaklaşık 116 dakikalık tam eğitimi tamamladım. Tepe ayrılmış GPU bellek 6,39 GiB idi. Eski QLoRA adaptörü yeni sekiz alanı öğreniyor. Sonraki koşullu iş akışı şemasını öğrendiğini varsayamam; yeni şema çalıştıktan sonra yeniden kontrollü deneyeceğim.

İlk eski çalışmalarda daha az eğitim metnim vardı. 180 geliştirme etiketinden oluşturulan 1.924 eğitim satırıyla TF-IDF'nin Human-60 yeniden ifade F1'i %48,1'den %67,9'a yükseldi. Eski bağımsız makine paraphrase ölçümünde %44,0'dan %80,9'a yükseldi. Yani veri çeşitliliği önemliydi. Qwen3-8B 0/4/8-shot ile Human-60 original %50,2/%55,4/%54,8 F1 gördüm. Bunlar önceki veri sürümleriyle yapılmış ayrı deneyler. Bugünkü geliştime sonucu ile doğrudan yüzde farkı hesaplayamam. Yeni veri sürümündeki model karşılaştırması aynı 4.311 eğitim ve aynı 59 insan geliştirme metninde yapıldı.

## 7. Metrikler ne anlama geliyor ve sonuçlarım ne?

### NLP, yani doğal dili anlama başarısı

Bir alanın sınıfı için precision modelin verdiği olumlu kararların ne kadarının doğru olduğunu, recall gerçekten olumlu olanların ne kadarını yakaladığını gösterir. F1 bu ikisini birlikte değerlendirir. Macro-F1 sınıfların skorlarına eşit ağırlık verir, böylece çok görülen sınıflara bakarak küçük sınıfların hatasını gizleme riskini azaltır. Tam doğru görev ölçütüm sekiz alanın ve gerekli değerlerin tamamının doğru çıkmasını gerektirir. Gecikme ölçümü yorumlama işleminin kaç milisaniye sürdüğüdür.

| Model | Macro-F1 | Tam doğru görev | Ortalama çıkarım |
|---|---:|---:|---:|
| Sabit profil | %20,13 | 0/59 | 0,03 ms |
| Kural | %84,52 | 34/59 | 0,22 ms |
| TF-IDF | %94,60 | 54/59 | 2,70 ms |
| Frozen E5 | %87,62 | 41/59 | 31,22 ms |
| Eğitilmiş E5 | **%96,06** | **56/59** | 29,61 ms |
| Qwen3-8B QLoRA | %94,82 | 51/59 | 7.500,79 ms |

![Geliştirme aşamasındaki semantik sonuçlar](../advisor_assets/preflight_semantic_20261202.png)

Bu tabloda E5 en yüksek F1 nokta tahminine sahip. TF-IDF de çok iyi ve hızlı. Qwen'i 4-bit QLoRA ile görevimize özel eğitmiş olmama rağmen küçük modellere belirgin üstünlük gösteremedim. Çıkarıcıları birer eğitim tohumu ile eğittim, aynı 59 development metni üzerinde ölçtüm. Örneğin fine-tuned E5'in 95% bootstrap aralığı %94,64–100, Qwen'in %93,05–98,94. 32 cihaz grubunu birlikte örnekleyen 1.000 bootstrap tekrarı kullanıldı. Aralıkların sınırları küçük örnekleme ait. E5 ve TF-IDF CPU, Qwen Quadro GPU üzerinde ölçüldüğü için sürelerin donanım koşullarını açıkça veriyorum.

### Karar verme başarısı

Benim sistem başarısı ölçümüm, bir görevin tamamlanmasının yanında insanın gerçek gereksinimlerinin tümünün yerine getirilmesini istiyor. Örneğin görüntü zamanında döndü ama kullanıcının açık yasağına rağmen buluta gönderildiyse başarısız sayıyorum. Kesin yürütme izni ihlalini ayrıca ölçüyorum. Ortalama gecikme tüm görevler için ortalama süre, p95 gecikme daha yavaş uçtaki görevlerin davranışını görmem sağlıyor. Cihaz enerjisi iş başına cihaz tüketimini gösteriyor. Enerji/başarılı iş, başarısız işler için boşa tüketilen enerjiyi de görünür kılar.

Üç PPO koşulunu (semantik maskeli, semantik ceza tabanlı, semantiksiz), iki gözlem önizleme koşulunu (temiz ve gürültülü) ve beş bağımsız eğitim seed'ini kullandım. Böylece toplam 30 ayrı PPO politikası eğitildi. Her biri 151.552 gerçek eğitim adımı yaptı. Değerlendirmede 60 bölüm, her birine 64 görev koydum: koşul/seed başına 3.840 karar. Metinleri fiziksel olaylarda tekrar kullanıyorum, bunlar 3.840 ayrı insan etiketli metin değildir. Bütün model kaynakları aynı seed ve koşulda aynı PPO ağırlıklarıyla, aynı fiziksel olaylarla değerlendiriliyor. Beş seed öğrenen politikanın tesadüfi başlangıç farkını görmemi sağlıyor.

| Gereksinim kaynağı | Greedy temiz başarı | PPO temiz başarı | PPO temiz kesin ihlal | PPO gürültülü başarı |
|---|---:|---:|---:|---:|
| İnsan referansı | %90,70 | %91,09 | %0,00 | %90,88 |
| Sabit profil | %75,60 | %63,22 | %30,05 | %62,84 |
| Kural | %85,36 | %79,13 | %13,11 | %78,15 |
| TF-IDF | %90,70 | %91,10 | %0,00 | %90,88 |
| Frozen E5 | %90,70 | %91,10 | %0,00 | %90,88 |
| Fine-tuned E5 | %90,70 | %91,10 | %0,00 | %90,88 |
| Qwen QLoRA | %90,70 | %91,10 | %0,00 | %90,88 |
| Semantiksiz | %75,60 | %81,30 | %0,06 | %81,28 |

![Güncel offloading geliştirme sonuçları](../advisor_assets/preflight_offloading_20261202.png)

Hocama burada en güçlü bulgumu şöyle söyleyebilirim. Gerçek gereksinimleri PPO'ya verdiğimde, gereksinimsiz PPO'ya göre temiz koşulda %81,30'dan %91,09'a yükseldim. Bu 9,79 yüzde puan farktır. Gürültülü koşulda fark 9,59 yüzde puan. 2.000 eşleştirilmiş bölüm bootstrap ile temiz koşul için %95 güven aralığı +8,93 ile +10,67 puan arasında. Holm-düzeltilmiş p değeri 0,001'in altında. Burada semantik bilgiye erişimin etkisini destekleyen geliştirme kanıtım var.

PPO ile Greedy'yi doğru gereksinimler üzerinden kıyaslayınca avantaj +0,39 puan. %95 aralığım yaklaşık 0 ile +0,78 arasında ve çoklu karşılaştırma sonrası Holm p değeri 0,748. Gürültüde +0,48 puan, Holm p=0,738. Bu küçük farkın PPO üstünlüğü olduğunu kanıtlayamadım. İstatistiksel belirsizlik, kullanılan 59 metin sabitken fiziksel episode'lara ilişkin. Daha önce hiç görülmemiş kullanıcı dilindeki belirsizliği veya birden çok LLM eğitimini kapsamıyor. Holm düzeltmesi birden çok kıyas denediğimizde tesadüfi anlamlılık riskini yönetmek için kullanılır.

| Doğru gereksinim ve temiz önizleme | Greedy | PPO | Semantiksiz PPO |
|---|---:|---:|---:|
| Görev başarısı | %90,70 | %91,09 | %81,30 |
| Ortalama gecikme | 74,79 ms | 92,01 ms | 279,52 ms |
| p95 gecikme | 133,30 ms | 186,09 ms | 564,57 ms |
| Ortalama cihaz enerjisi | 6,68 mJ | 7,59 mJ | 18,01 mJ |
| Son tarih ihlali | %5,08 | %4,76 | %10,02 |
| Güvenilirlik ihlali | %3,88 | %3,92 | %10,16 |
| Doğruluk ihlali | %0,03 | %0,01 | %2,09 |

Greedy'nin ortalama süre ve enerji açısından çok güçlü olduğunu da görüyorum. Bu nedenle PPO'ya yalnız karmaşık bir algoritma diye daha iyi sonuç atfetmek bilimsel olmaz. Daha anlamlı kaynak çekişmesi ve uzun vadeli aşama bağımlılığı olan işlerde, aynı bilgiyle PPO'nun hangi değeri sağladığını görmek istiyorum.

### Geçmiş deneylerden ne öğrendim?

Eski NEP-v2 protokolünde de semantik bilginin faydası desteklendi. Referanslı PPO, semantiksiz PPO'ya göre EUA konum/entity holdout'ta +15,03 puan, iki görülmemiş sektörün policy holdout'unda +13,41 puan başarı farkı verdi. Aynı sektör holdout'unda doğru gereksinimli Greedy %93,45, PPO %92,93'tü. Ön kayıtlı eski H1/H2/H6 desteklendi; kalibrasyonlu fallback, maskenin ceza PPO'ya üstünlüğü ve gürültülü PPO non-inferiority hedeflerini içeren H3/H4/H5 desteklenmedi. UCI heterojenliği kaldırılınca eski sabit PPO'nun başarısı 8,92 puan düştü. Bunlar önceki veri ve politika protokolünün sonuçları. Son Qwen'in bağımsız final testini ölçmüş sayılmıyorum. Eski raporlardaki değerleri kaybettirmeden, yeni tabloyla karıştırmadan korudum.

## 8. Neden Qwen ve PPO'dan daha yüksek sonuç alamadım?

Burada önemli bir bilimsel farkı gördüm. Benim NLP katmanımda iki modelin F1 değeri farklı olabilir, fakat bu fark karar motorunun kullandığı alanlara ulaşmayabilir. Kayıtlı akıllı kapı zili örneğinde TF-IDF ve E5 sektörü tüketici, Qwen diğer sınıfı olarak belirledi. Üçü de 500 ms son tarih ve aynı cihaz/edge/cloud izinlerini çıkardı. Sektör alanı fiziksel karara girmediğinden üç model aynı karar girdisini üretti. Bir modelin metin anlama hatası fiziksel sonuçları etkilemeyebilir. Bir başka modelin doğrudan bulut yasağını yanlış çıkarması ise ciddi bir sonuç üretebilir.

Bu durum tek örneğe özgü kalmadı. 59 metnin tamamında TF-IDF, fine-tuned E5 ve Qwen aynı etkin sözleşme girdilerini oluşturdu. Üçünün de aynı bir gerçek son tarih hatası var. Aynı fizik ve politika girdisiyle aynı sonuç çıkması doğaldır. Frozen E5'in dört görevde etkin girdisi farklı olsa da bu senaryolarda başarı seviyesini değiştirmedi. Bu tespit, aynı veri ve mevcut karar dönüşümü için geçerli.

Ayrıca 4.311 metnin yalnız 176 farklı etkin sözleşme ürettiğini ve izin desenlerinin iki türde kaldığını saydım. Çok sayıda farklı cümlem var, fakat karar probleminin çeşitliliği o kadar geniş değil. Resmî kapsamımıza ekleyeceğimiz koşullu izinler, aşama bağımlılığı ve CPU paylaşımı, etkin karar gücünü gerçekten sınayabileceğimiz daha zor durumlar oluşturacak.

PPO'da da benzer bir mesele var. Greedy karar verirken aynı zengin önizleme ve gereksinim bilgisine erişiyor. Mevcut atomik hedef probleminde anlık iyi seçimin çoğu zaman yeterli olma ihtimali var. Bu bir açıklama hipotezi, henüz kontrollü olarak kanıtlanmış nedenlerden biri sayılmıyor. Küçük exact çözüm, daha uzun ufukta değişken yük ve ortak CPU kararlarıyla PPO'nun gerçekten hangi boşluğu kapatabileceğini ölçmek istiyorum.

Bir de LLM maliyeti var. Qwen çıkarımı ortalama 7,50 saniye sürdü. Bizde açık son tarihi olan 19 metnin 19'unda bu çıkarım tek başına süreyi aştı. TF-IDF'de 0/19, iki E5'te 2/19. Bugünkü sistem tablom önceden oluşturulmuş tahmin cache'i ile hesaplandı. Kullanımdan önce sözleşmenin hazırlanması ile her istek geldiğinde LLM'nin canlı çalışması iki ayrı zaman çizelgesi. Bu yüzden canlı çıkarımı ölçüp bütün sistem maliyetine katmamız gerekiyor.

## 9. Literatürde diğer çalışmalar hangi noktada?

25 Aralık 2026'da güncel literatüre tekrar baktım. Yakın çalışmaların bir kısmı bizim ilk planımızın önemli parçalarını zaten uygulamış durumda. Bunları bilerek akademik katkımı daha dar ve sınanabilir ifade ediyorum.

| Çalışma | Onlar ne yapıyor? | Benim çalışmama etkisi |
|---|---|---|
| STEPS (Haziran 2026) | Doğal dilden gecikme, enerji, maliyet/güven sözleşmesi çıkarıp hedef, CPU ve bandwidth miktarını oyun teorisi ile seçiyor. | LLM + semantik sözleşme + kaynak seçimi geniş fikrinin öncülü. Bizim gerçek kaynak tahsisimiz henüz yok; yeni mekanizma farkı gerekiyor. [Makale](https://arxiv.org/abs/2606.09537) |
| LeDRL (Mayıs/Haziran 2026) | Ağ durumuna bakan LLM'den DRL'ye guidance, attention ve Jetson prototipi. Kendi deneyinde %17'den fazla başarı artışı rapor ediyor. | Benim çıkarıcım doğal dili görüyor; karar ağı fiziksel durumu alıyor. Gerçek donanım deneyi ve aynı şartlarda literatür rakibi açık. [Makale](https://arxiv.org/abs/2605.05727v2) |
| Jev / EdgeIntent (Eylül 2026) | 8.280 İngilizce üretilmiş ve modelce kör doğrulanmış istek, 4–8 alan, küçük karar modeli/LLM ve OCR hizmeti; medyan karar gecikmesinde kendi koşullarında %22,7–64,5 düşüş. | Küçük modelin değerini ve canlı yorumlama maliyetinin önemini gösteriyor. Bizim Türkçe insanlı referansımız küçük, final kapsam gerektiriyor. [Makale](https://arxiv.org/html/2609.22753v2) |
| COMLLM (Nisan/Ağustos) | Sayısal MEC durumundan doğrudan eylem üreten LLM'yi SFT/GRPO ile geliştiriyor. | LLM'nin offloading geri bildirimiyle öğrenmesi üzerine yakın öncül. [Makale](https://arxiv.org/html/2604.07148v2) |
| UGQP (28 Ekim 2026, Scientific Reports) | Çok aşamalı LLM-agent workflow'unu DAG ile gösteriyor. GNN, MaskablePPO, risk ve kuyruk durumunu kullanıyor. Kendi proxy joint başarı %51,75 ± 0,90 ve DTODRL-joint'e +4,60 puan. | Grafik, kuyruk, maskeli PPO ve risk farkındalığı zaten birlikte çalışılmış. Benim veri-durumu geçişim ve kaynak miktarı mekanizmamın tam yöntem karşılaştırmasını yapmak gerekiyor. [Yayıncı](https://doi.org/10.1038/s41598-026-78117-w) |
| Privacy-aware MARL (19 Kasım) | Kişiye göre gizlilik, AWAC/PPO, parçalı oran ve hedef optimizasyonu. | Gizlilik ve PPO'nun birleşimi geniş anlamda mevcut. Benim koşula bağlı değişen izinlere odaklanmam gerekiyor. [Makale](https://arxiv.org/abs/2611.25800) |
| Deadline-Aware LLM-Assisted Offloading (10 Aralık 2026) | Qwen3-4B doğrudan hedef seçiyor, geç kalan LLM cevabında Greedy fallback. Seçilmiş durumda ortalama kontrol 303,79 ms ve p95 408,54 ms. | Çok güncel öncül. Canlı karar süresi ve zaman aşımı da bilinen bir sorun. Bizde doğal dil gereksinim çıkarıcısı ayrı. [Makale](https://arxiv.org/html/2612.17007v1) |
| SecFaaS2Fog (2023), bilgi güvenlik bağlamı (2016), anonimleştirmeli hybrid-cloud scheduling (2019) | Bilgi akışı güvenliğiyle yerleşim, başarılı dönüşüm sonrası güvenlik bağlamı değişimi, özel ve açık cloud arasına anonimleştirme yerleştirme. | Koşullu gizlilik ve veri dönüştürmenin öncülleri var. Bizim farkımızı doğal dilden derlenen izin, doğrulama sonucuyla runtime durum değişimi ve ortak CPU kararı bağlamında sınamam gerekiyor. [SecFaaS2Fog](https://doi.org/10.3390/electronics12061332) · [Information Flow Audit](https://tfjmp.org/publications/2016/ic2e.pdf) · [Patent](https://patents.google.com/patent/US10242209B2/en) |

Ben bugün bu yayınların bütün kodlarını kendi simülatörümde birebir çalıştırmadım. O nedenle onların kendi başarı oranlarını bizim %91,09 ile doğrudan sıralamam. Birinin başarısı proxy workflow kalite-risk-deadline başarısı, diğerinin başarısı hizmet tamamlama veya doğrudan hedef kararı olabilir. Çalıştıkları ağ, kullanıcı sayısı, veri, son tarih, donanım ve kaynak kısıtı farklı. Gerçek sayısal benchmark için aynı problem ve ölçütlerde literatürdeki uygulanabilir yöntemlerden en az bir öğrenen rakibi ve uygun tahsis çözümünü kendi ortak ortamıma bağlamak istiyorum. Greedy ve küçük exact/DP çözümü de güçlü kontroller olacak.

25 Aralık taraması bazı yeni ön baskılar ve hakemli bir yakın workflow yayını buldu. Erişilebilir tam metni ve sürümü ayrıca belgelemek önemli. STEPS'in önceki 4 Aralık v4 incelemesi bu oturumda yeniden açılamadı; UGQP'nin yayınevi özeti görüldü fakat yöntem detayları için tam metin kontrolü açık. Natural-language koşullu kaynak tahsisi birleşiminin dünyada ilk kez yapıldığına dair kesin bir iddiam yok. Yöntemimizi somut bir mekanizma ve ölçülebilir kıyasla farklılaştıracağız.

## 10. Şu ana kadar katkım ne, neyi bundan sonra katkı olarak vermek istiyorum?

Şu ana kadar farklı Türkçe doğal dil çıkarıcılarını aynı gereksinim arayüzüne bağlayıp aynı fiziksel olaylar altında değerlendiren yeniden üretilebilir bir deney framework'ü geliştirdim. Veri üretim/split/insan etiketi ayrımını kontrol ettim, model ve politika etkisini ayrı ölçtüm. Semantik bilgiye erişimin faydasını iki fizik koşulunda gördüm. Büyük dil modelinin F1 avantajı veya farklılığı fiziksel karar motorunda kullanılan bilgiye yansımadığında karar sonucunun değişmediğini gerçek denetimle gösterdim. Güçlü ve hızlı küçük modelleri ve Greedy'yi rakip olarak tutmamın önemini gördüm.

Bu, mevcut çalışmanın dürüst ve gösterilebilir teknik/deneysel katkısı. Tezin resmî başlığındaki dinamik kaynak tahsisi ve özgün yöntem mekanizması için çalışmaya devam etmem gerekiyor. İkinci danışmanımın söylediği makaleyi bu deneysel altyapıdan ve yeni sonuçlardan oluşturacağım.

**Seçtiğim yeni yöntem**, işin veri durumuna ve aşamalarına bağlı değişen izinlerin kaynak tahsisiyle birlikte kullanılmasına dayanıyor. Bunu en basit örnekle şöyle anlatıyorum.

> Ham görüntü cihazda kalsın. Yerelde görüntüden tanımlı kimlik bilgileri kaldırılırsa ve çıktı doğrulanırsa, yalnız doğrulanmış çıktı bulutta analiz edilebilir. İşlemlerin tümü 500 ms içinde bitsin.

Bu görevin üç aşaması var: veri dönüşümü, dönüşümün doğrulanması ve görüntü analizi. Ham görüntünün buluta gitmesine izin vermiyorum. İlk aşamanın tamamlandığını bilmek tek başına sonraki aşamaya izin vermeye yetmiyor, doğrulama da başarılı olmalı. Başarısız olursa kısıtlı durum korunuyor. Gelen doğrulama sonucunu doğru veri öğesi ve ilgili aşama ile ilişkilendiren bir çalışma zamanı durum modeli kuracağım.

Eskiden tek bir sabit izin listem vardı. Bu durumda tüm görevi cihazda çalıştırmayı seçersem uygulama deadline'ı kaçırabilir, sonraki izinli bulut aşamasını kullanamam. Baştan buluta izin verirsem ham veri yasağı ihlal edilebilir. İznin zamanla ve veri durumuyla değiştiğini temsil etmek gerekiyor. Aynı anda diğeriyle CPU için yarışan işler olduğunda yerel dönüşüme ayrılan işlem payı azalabilir veya artabilir. Bu seçim sonraki aşamanın zaman bütçesini etkiliyor.

Yeni framework'ümde şu akışı kuracağım.

```mermaid
flowchart TD
    A["Türkçe görev metni ve politika"] --> B["Kural / küçük model / Qwen"]
    B --> C["Aşama + koşul + izin + deadline sözleşmesi"]
    C --> D["Sözleşme doğrulayıcı"]
    D --> E["Çalışma zamanı veri ve aşama durumu"]
    F["Ağ, kuyruk ve boş CPU"] --> G["Uygun eylemler + karar politikası"]
    E --> G
    G --> H["Hazır aşama, hedef ve CPU payı"]
    H --> I["Ortak simülasyon / fizik"]
    I --> E
    I --> J["Gerçek iş akışı başarısı ve ihlal ölçümü"]
    K["Bağımsız insan referansı"] --> J
```

Bu yeni mimariyi CPU üzerinde küçük testlerle uygulayacağım. İlk hedefim bir doğrulama olumlu/olumsuz geldiğinde, bir sonraki aşamanın izin maskesinin beklendiği gibi değiştiğini ve CPU miktarının iş süresini gerçekten değiştirdiğini göstermek. Sonra iki veya daha fazla işin aynı kapasiteyi paylaşması, son tarih baskısı ve ağ gürültüsü altında güçlü rakiplerle karşılaştıracağım.

Önerdiğim mekanizmada bir eylem, hazır işi/aşamayı, hedefi ve CPU miktarını seçecek. Hedefte ayrılan kaynakların toplamı kapasiteyi geçemeyecek. Önce koşulu doğrulayan durum ve kapasite kontrolü uygun eylemleri belirleyecek, ardından Greedy veya PPO gibi politika seçimi yapacak. İnsan referansını değerlendirme aşamasında kullanmaya devam edeceğim. Böylece çıkarıcı koşulu yanlış anlarsa gerçek ihlal veya fırsat kaybını görebileceğim. Doğrulama mekanizmasının hatalı çalışabileceği koşulların ayrıca deneylenmesi gerekiyor. Simülasyonun veri mahremiyeti varsayımlarını gerçek bir güvenlik sertifikası gibi sunmayacağım.

Bu yöntem uygulanmış ve üstünlüğü gösterilmiş bir sonuç henüz değil. Deneyle kanıtlamam gereken fark, koşullu izinleri koruyan gerçek iş akışı başarısı ve kaynak paylaşımı altında ölçülen ek karar faydası. Başarı çıkmazsa hangi değişkenin fayda sağlamadığını da araştırma sonucu olarak raporlayacağım.

## 11. Şu anda tam olarak nerede takılı kaldım? Nasıl bitireceğim?

| Eksik / açık soru | İlk yapacağım iş |
|---|---|
| Kaynak tahsisi eksik | Birden çok eşzamanlı iş, CPU payı, kapasite ve işlem süresi fiziksel doğrulaması |
| Yeni koşullu sözleşme henüz yok | Aşamalı izin ve veri durumu, schema, durum makinesi, maskeleme ve bağımsız referansla ihlal |
| Küçük modeller ile LLM arasında karar farkı görülmedi | Yeni karar açısından zengin sözleşmeleri oluştur, yeni şemada model eğitim ve karşılaştırma |
| PPO, Greedy'yi belirgin geçemedi | Aynı koşullu bilgiyi gören Greedy, küçük exact/DP, maskesiz ceza PPO; kaynak rekabeti ve geleceğe etkili iş akışlarında test |
| İnsanlı nihai veri eksik | Yeni şema pilotu, iki insan/hakem, önceden görülmemiş kilitli test, anlaşma ve kritik alanlar |
| Çıkarım maliyeti yüksek | GPU ve CPU'da runtime/kuyruk dahil cold/warm/cache ölç, gerçek sistem bütçesine ekle |
| Doğrudan literatür benchmarking eksik | En yakın uygun yöntemi eşit bilgi/eylem/fizik ve seed ile yeniden üret |
| Genelleme ve gerçekçi koşullar | Grup/domain/iş akışı/yük shift, doğrulama başarısızlığı, çok sayıda kaynak; simülasyon ve varsa gerçek mini prototip sınırı |

Ben Quadro makinesinde çalışmaya devam etmek istiyorum çünkü önceki GPU ortamım ve Qwen adaptörüm oradaydı. Oraya geçer geçmez her şeyi sıfırdan eğitmeyeceğim. Geçmiş veriyi, adaptörleri ve sonuçları doğrulayacağım, ardından CPU'da küçük tahsis/koşul prototipini kuracağım. Yeni sözleşme çalışıp etiketi hazır olduktan sonra küçük modeller ve Qwen eğitimine geçeceğim. Böylelikle GPU saatlerini gerçekten yeni araştırma sorusunda kullanacağım. NN politika eğitimi ve simülasyonun çoğu CPU'da yapılabilir.

Sonra aynı koşullardaki yöntemleri beş bağımsız PPO eğitim seed'iyle ve yeterli fiziksel senaryoyla çalıştıracağım. Nihai insan testini ayar için kullanmadan bütün metrikleri üreteceğim. Sebebini açıklayabildiğim pozitif veya negatif sonuçları makaleme koyacağım. Çıkarıcı ile karar motorunun katkısını ayrı, ikisinin uçtan uca sonucunu birlikte raporlayacağım.

## 12. Danışmanımdan hangi konularda görüş alabilirim?

Ana araştırma yönümü kendi literatür ve deney değerlendirmemle belirledim. Danışmanımla teknik sonuca ilişkin görüş alışverişi yapmak için şu konuları somut biçimde sorabilirim.

- Hocam, bu koşullu veri-durumu ve kaynak tahsisi mekanizmasını tezimin ana hipotezi olarak ifade ediyorum. Öncelikli olarak hangi yakın öncülleri daha derin karşılaştırmamızı ve hangi kabul ölçütüne odaklanmamızı uygun görürsünüz?
- CPU tahsisi ile resmî dinamik kaynak tahsisi kapsamını karşılayan bir prototip kuruyorum. Bilimsel kapsam açısından bant genişliğinin de dinamik tahsis edilmesi bekleniyor mu?
- Farklı kullanıcı ve iş akışı yüklerinde, Greedy/optimizasyon ve PPO kıyasıyla yöntemin katkısını göstermek istiyorum. Deney ölçeği, gerçek sistem doğrulamasının seviyesi ve bağımsız test kapsamı için görüşleriniz nelerdir?
- Etiketleme iki insan ve hakem ile yapılacak. Koşullu şartnamelerde etiketleme kılavuzunu, insan katılımı/veri paylaşımı şartlarını ve görev gruplarını nasıl netleştirebiliriz?
- İkinci danışmanımla makale taslağını oluşturuyorum. Araştırma sonucu netleştiğinde tek yöntem/deney makalesi ya da insan referanslı veri ve değerlendirme odaklı makale için uygun yayın biçimi ve dergi hangisi olabilir?

Bu sorular danışmanın tez kalitesini değerlendirmesi için. Teknik testleri başlatmak üzere ana yönteme karar verdik. Görüşme sırasında çalışan küçük yeni prototipi, final deneyler hazırsa onların tablolarını ve literatürle sınırını göstermek istiyorum.

## 13. Sunum ve makaleyi nasıl tamamlayacağım?

Sunumda önce problem ve motivasyon, sonra mevcut ve yeni mimari, veri seti, denenen modeller, metrikler, sonuçlar ve yakın literatürü anlatacağım. Ardından özgünlük adayının hangi mekanizmayla ölçüldüğünü, hangi hipotezin desteklendiğini, başarısız deneylerden ne öğrendiğimi ve hangi noktaların açık kaldığını göstereceğim. Danışman sorularımı sona bırakacağım. Böylelikle konuyu ilk defa duyan hoca önce günlük örneği anlayacak, ardından teknik ayrıntıya ulaşacak.

Makale taslağının İngilizce LaTeX biçimi şimdiden mevcut. Yeni deneyler tamamlandığında abstract ve katkı cümleleri, related work, problem formülasyonu, gerçek dinamik kaynak tahsisi/koşullu yöntem, insan veri seti ve yöntem ayarları, final tablolar/grafikler, istatistiksel testler ve limitations bölümleri güncellenecek. Daha sonra hedef yayın şablonuna taşıyacağım. Bugünkü sonuçlar 59 development görevindeki ön kanıtlar. Bilimsel makalenin son iddiası nihai bağımsız deneylerimizin gerçekten gösterdiği şey olacak.

## 14. Görüşmede kısa giriş ve muhtemel sorular

**Giriş konuşmam:** “Hocam, benim amacım bir edge ağında gelen hesaplama görevini, kullanıcının doğal dille anlattığı istekleri kullanarak en uygun yerde çalıştırmak ve kaynakları dinamik yönetmek. Şimdiye kadar Türkçe görev gereksinimlerinin çıkarılması için veri seti ve insan referansı hazırladım. Birçok küçük modeli ve görevimize özel eğittiğim Qwen'i aynı karar framework'üne bağladım. Semantik bilgiye erişimin güvenilirlik, gecikme ve başarıya katkısını ölçtüm. Önemli bir sonuç gördüm: doğru gereksinim bilgisi başarıyı artırıyor, ancak güçlü küçük modeller ve Qwen aynı etkin karar bilgisini ürettiği için büyük modelin ek avantajını henüz gösteremedim. PPO da güçlü Greedy karşısında net avantaj göstermedi. Yeni yönüm koşullu veri izinleri ve paylaşılan CPU tahsisiyle daha anlamlı, çok aşamalı karar problemi kurmak. Bunu mevcut altyapıda uygulayıp kontrol deneyleriyle test edeceğim.”

**Hocam “Senin özgün katkın tam olarak ne?” derse:** “Bugün ölçülen katkım, farklı Türkçe çıkarıcıları ve karar yöntemlerini aynı fizik ve insan referansıyla bağlantılı değerlendirmem, semantik bilginin etkisini ayrıştırmam ve aynı karar girdilerinin neden aynı sistem sonucunu verdiğini göstermem. Ana yöntem katkısı olarak doğal dilden çıkarılan, doğrulanmış veri durumuyla değişen izinleri ortak CPU tahsisi ve aşama/hedef kararıyla birlikte değerlendireceğim. En yakın workflow ve bilgi akışı yöntemleri ile aynı şartlarda karşılaştırarak farkı kanıtlamak istiyorum.”

**“Qwen'i niye kullanıyorsun, küçük model daha hızlı?”** “Bunu deneyle araştırıyorum. Basit sekiz alanlı mevcut görevde küçük model çok güçlü çıktı. Yeni koşul ve aşama ilişkilerini çıkaran yapıda Qwen'in daha iyi karar bilgisi üretebilmesi ihtimalini sınayacağım. Büyük modelin süre ve enerji maliyeti dahil ek değer sağlamadığı durumları da raporlayacağım.”

**“Dinamik kaynak tahsisi yaptın mı?”** “Mevcut kodda hedef seçimi tamamlandı. CPU kapasitesi paylaşımı ve tahsis miktarının eylem olarak seçilmesi yeni uygulama işim. Bu, resmî başlığımın kapanması için birinci önceliğim.”

**“Gerçek veri mi kullandın?”** “Dört fiziksel veri kaynağı gerçek iz ve ölçümler içeriyor. Türkçe görev metinlerim kontrollü üretim ve yeniden yazımdan oluşuyor. İnsanlar seçilmiş kayıtları bağımsız olarak etiketledi, 59 geliştirme metni bugün hakemli değerlendirme kanıtı. Fiziksel eşleme ve kuyruk/enerji/arıza modeli simülasyondur. Final test ve canlı sistem ölçümünü tamamlamak için yöntem planım var.”

**“Literatürü geçtin mi?”** “Ortak kendi deney ortamımda güçlü yöntem karşılaştırmalarını yaptım. Güncel yayınların veri/method sonuçlarını inceledim. Sayısal üstünlük iddiası için literatür algoritmalarının ortak eylem ve ölçütler altında uyarlanmış kıyasını yapmam gerekiyor. Yeni çalışmada bunu deney planına ekledim.”

**“Ne zaman makaleye dönüşecek?”** “İlk LaTeX taslağı hazır. Final insan testi, dinamik kaynak tahsisi ve seçtiğim yeni mekanizmanın karşılaştırmalarını tamamladığımda aynı taslağa gerçek sonuçları ekleyip hem sunumu hem de makaleyi yayın düzeyine getireceğim.”

## 15. Kaldığım yerin dosyaları ve devam planı

- [Quadro'da adım adım görev listesi](../QUADRO_NIHAI_GOREV_LISTESI.md)
- [Ayrıntılı teknik kanıtlar ve güncel literatür](CALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md)
- [Güncel semantik deney](../../phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md) ve [offloading deney raporu](../../phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md)
- [20 slayt ön sunum](Tez_Danisman_Sunumu_2026-12-25.pptx)
- [Makale LaTeX dosyası](makale/main.tex) ve [derlenmiş taslak PDF](makale/main.pdf)

Bu anlatımdaki sayılar kayıtlı deneylerden alınmıştır. Q2–Q8 yeni araştırma işleri tamamlanınca metin, sunum ve makale birlikte güncellenecek.
