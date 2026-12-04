# Çalışmanın basit mimarisi ve eksik kapsamı

**Güncel tarih:** 04 Aralık 2026. Resmî tez başlığı, görev boşaltmanın yanında **dinamik kaynak tahsisini** de içeriyor. Mevcut uygulama hedef seçiyor; kaynak miktarı seçmiyor. Bu nedenle resmî kapsam kısmen uygulanmış durumda.

![Mevcut basit görev boşaltma mimarisi](advisor_assets/offloading_architecture_simple.png)

Sistemde iki farklı karar var:

1. **Gereksinim çıkarıcı:** Qwen3-8B veya karşılaştırılan küçük model metni okur. “100 ms içinde bitir”, “buluta gönderme” gibi gereksinimleri çıkarır. Ağ durumunu ve insanın doğru cevabını görmez.
2. **Offloading karar vericisi:** MaskablePPO gereksinimlerle ağ/cihaz durumunu birlikte değerlendirir. Görevin cihazda, üç edge sunucusundan birinde veya cloud'da çalışmasını seçer. Greedy aynı bilgiyle ayrı karşılaştırılır.

Ortak simülasyon fiziksel sonucu hesaplar. Modelin tahminiyle verilen karar insanın doğru gereksinimlerine göre puanlanır. Doğru gereksinimlerin doğrudan verildiği ve gereksinimlerin kaldırıldığı kontroller ayrıca değerlendirilir.

**Mevcut karar girdileri:** yürütme izinleri, son tarih, güvenilirlik ve doğruluk. Enerji önceliği görev bazında ödüle bağlanmadı; sektör ve bölünebilirlik karar girdisi değil. Gizlilik sınıfı tek başına hedef yasağı üretmez; açık yasaklar yürütme izinleriyle uygulanır. Güven puanı ana karşılaştırmada ortak sabit değerdedir.

**Resmî hedef için eksik parça:** “Hangi hedef?” sorusuna ek olarak “Ne kadar CPU veya bant genişliği?” sorusunu cevaplayan kaynak tahsis kararı. Bu değişkenin kapasite ve paylaşım kısıtlarıyla fizik çekirdeğine bağlanması gerekiyor. Bir göreve kaynak ayırmak, görevi parçalara bölmek değildir; parçalı offloading eklemek zorunlu değil.

Eğitim ve ölçüm aynı şey değildir. Çıkarıcılar aynı 4.311 eğitim metnini gördü; PPO ayrı fiziksel eğitim bölümlerinde inşa referanslarıyla eğitildi. Sonra ağırlıklar donduruldu. Güncel insan referanslı karşılaştırma geliştirme bölümündeki 59 metinde yapıldı; bu nihai test değil. Bütün güncel yöntemler aynı 59 metni ve aynı fiziksel olayları kullandı.

Ana sonuçlar kayıtlı gereksinim tahminleriyle elde edildi. Canlı Qwen çıkarım süresi fiziksel gecikmeye eklenmedi. Kaynaklar UCI/BUPT/EUA/NEP olan, gerçek izlerden beslenen hibrit simülasyon kullanılıyor; gerçek dağıtık donanım doğrulaması tamamlanmış değil.

**Güncel tek ana açıklama ve sonuç tablosu:** [Danışman raporu](../TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.md). Resmî başlık kaydı: `configs/registered_thesis_scope.v1.json`. Şekli üretmek için `python scripts/build_current_architecture.py` kullanılır. PNG Word/Markdown'a, SVG sunuma uygundur.
