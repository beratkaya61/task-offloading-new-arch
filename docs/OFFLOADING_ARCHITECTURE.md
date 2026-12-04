# Uçtan uca mimari

**Şema güncellemesi:** 04 Aralık 2026. **Gösterilen deney:** 02 Aralık 2026 geliştirme ölçümü. Bu ekleme yeni bir eğitim veya başarı ölçümü değildir.

Ana öğrenen offloading modelimiz **MaskablePPO**'dur: PPO, izin verilmeyen seçenekleri seçim sırasında maskeleyebilen biçimiyle kullanılır. `MultiInputPolicy`, görev, gereksinim, hedef ve cihaz özelliklerini birleştiren ileri beslemeli bir sinir ağına (MLP) dayanır. Karar modeli, bir görevin **cihaz / edge 0 / edge 1 / edge 2 / cloud** seçeneklerinden hangisinde yürütüleceğini seçer. Greedy, fixed ve random yöntemleri ayrı karşılaştırma yöntemleridir.

## 1. Bir görev sistemden nasıl geçiyor?

![Güncel uçtan uca offloading mimarisi](advisor_assets/offloading_architecture_current.png)

1. **Metin gelir.** Örneğin kullanıcı “Buluta gönderme; 50 ms içinde bitir” der.
2. **Gereksinimler çıkarılır.** Qwen3-8B QLoRA, TF-IDF, E5, kural veya sabit profil koşullarından biri denenir. Modeller seri bağlanmaz veya oylanmaz; her çıkarıcı ayrı değerlendirilir. Çıkarıcı ağ durumunu, doğru hedefi, ödülü veya insanın doğru cevabını görmez.
3. **Ortak karar girdisi oluşturulur.** Sekiz alanlı JSON aynı dönüştürücüden geçer. Güncel kararda izinler, son tarih, güvenilirlik ve doğruluk eşikleri kullanılır. Örnekte cloud seçeneği, çıkarıcı yasağı doğru yakaladıysa maskelenir. Güncel karşılaştırmada kalibre edilmemiş güven puanları ortak 1,0 değerine sabitlenir; bu kesin doğruluk iddiası değildir. Fallback kullanılmaz.
4. **Karar verici hedef seçer.** MaskablePPO gereksinimleri, görev boyutunu, işlem yükünü, bataryayı ve hedeflerin kullanılabilirlik/kuyruk/gecikme/enerji önizlemelerini alır. Gecikme ve enerji önizlemeleri temiz veya gürültülü verilir; gelecekteki sürpriz arızalar karar modeline açıklanmaz. Görev tek parça olarak tek hedefe atanır.
5. **Ortak simülasyon çekirdeği sonucu hesaplar.** Aktarım, hesaplama, bekleme, enerji ve arızalar aynı çekirdekle hesaplanır. Kuyruk ve batarya durumu güncellenir. Gerçek gereksinimlerle başarı ve ihlaller ölçülür; yanlış tahminin zararı böylece görünür kalır.

Bu, gerçek izlerden beslenen hibrit bir simülasyondur. Şemadaki cihaz ve sunucuların tamamının canlı bir dağıtık sistemde çalıştırıldığı iddiası yoktur. Ana başarı tablosu önceden kaydedilmiş JSON tahminleriyle üretilmiştir; her görevde canlı Qwen çıkarım süresi fiziksel gecikmeye eklenmemiştir. Referanslı kontrolde karar girdisi ayrıca doğru gereksinimlerle değiştirilir; semantiksiz kontrolde gereksinim özellikleri ve semantik izin maskesi kapatılır.

## 2. Sekiz etiket alanının mevcut karşılığı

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

## 3. Eğitim ve karşılaştırma nasıl ayrılıyor?

![Çıkarıcı eğitimi, PPO eğitimi ve eşleştirilmiş değerlendirme](advisor_assets/offloading_training_evaluation.png)

Dört öğrenen çıkarıcı aynı **4.311 metin ve inşa/makine etiketleriyle** eğitildi. Eğitim etiketlerinin 32 örneği insan denetiminden geçti; tamamı insan etiketli değildir. Frozen E5'in encoder'ı dondurulurken sınıflandırıcıları eğitilir. Qwen'in QLoRA eğitimi ile PPO'nun pekiştirmeli öğrenme eğitimi ayrı süreçlerdir; birlikte uçtan uca gradyan eğitimi yapılmaz.

PPO, ayrı fiziksel eğitim havuzundan üretilen **400 bölüm** üzerinde eğitim metinlerinin inşa referanslarını kullanarak eğitilir. Ödül, bu eğitim referansları üzerinden ortak fizik çekirdeğinden gelir. Beş tohum, üç PPO koşulu ve iki önizleme koşulunda **30 politika** eğitildi. Her politika için 150.000 adım istendi; rollout sınırı nedeniyle gerçekte 151.552 adım işlendi.

Değerlendirme sırasında çıkarıcılar ve PPO ağırlıkları dondurulur. **59 insan referanslı validation metni eğitimde kullanılmaz.** Her koşulda 60 bölüm × 64 görev çalıştırılır. Aynı koşul/tohum içinde çıkarıcılar aynı politika ağırlıkları ve fiziksel olaylarla karşılaştırılır. Model tahminiyle çalışan koşulda insan referansı gözlem/maskeye girmez; gerçek gereksinimler yalnız simülasyon sonucunun puanlanmasında kullanılır. İnsan referanslı kontrol bu kuralın açıkça adlandırılmış ayrı bilgi koşuludur.

Bu tasarım “aynı karar modeline farklı gereksinim çıkarıcıları bağlayınca ne değişiyor?” sorusunu ölçer. Her çıkarıcı için ayrı PPO eğitip tüm sistemi ayrıca optimize etmez. İnsan referansı ile NLP puanı ve offloading başarısı ölçülür. 59 metin farklı fiziksel olaylarda tekrar kullanılır; 3.840 karar ayrı ayrı etiketlenmiş 3.840 metin değildir. Bu geliştirme karşılaştırması, bağımsız final test yerine geçmez.

Uygulama bağlantıları: `src/task_offloading/semantic/offloading_preflight.py` (JSON → ortak gereksinimler), `scripts/run_preflight_offloading.py` (ortak deney), `src/task_offloading/env/__init__.py` (gözlem ve maske), `src/task_offloading/sim/core.py` (fizik, ödül ve sonuç), `src/task_offloading/experiment_config.py` (PPO ayarları). Şekilleri yeniden üretme: `python scripts/build_current_architecture.py`; PNG rapora gömülür, SVG sunumda ölçeklenebilir vektör sürümüdür.
