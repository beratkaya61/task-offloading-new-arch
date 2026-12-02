# Göreve özel Qwen ile ortak offloading geliştirme karşılaştırması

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


Ayrıntılı hedef/veri/literatür değerlendirmesi kanonik danışman raporunun Bölüm 1 ve 12 içindedir.
