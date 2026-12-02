# Küçük insan etiketleme denemesi ve ortak verili model karşılaştırması

Tarih: 02.12.2026. Durum: dört yöntemin tam eğitim ve insan referanslı geliştirme ölçümü tamamlandı.

Bu çalışma, büyük etiketlemeye geçmeden önce etiketlerin uygulanabilirliğini ve
modellerin insan kararlarına ne kadar yaklaştığını kontrol eden geliştirme
denemesidir. Önceden tamamlanan PPO/yayın çekirdeğinden ayrı, keşif amaçlı bir
semantik deneydir. Son bağımsız test sonucu değildir.

## İnsan etiketlemesi ne sağladı?

İlk 40 görevlik pilotu iki ayrı nitelikli kişi bağımsız doldurdu; ayrı üçüncü
hakemin düzeltilmiş teslimi 17 alan farkını çözdü. Ham A/B uyumu değiştirilmedi:
303/320 alan, 26/40 tam görev aynıydı. Hakem seçimi ilk pilotun kappa kalite
kapısını geriye dönük geçmiş yapmaz.

Sonraki küçük pakette iki kişi **aynı 96 görevi** farklı sıralarda etiketledi.
Bunların 64'ü değerlendirme için, 32'si eğitim verisini denetlemek içindi.
761/768 alan kararı aynıydı (%99,09); 89/96 görevde bütün alanlar aynıydı.
Kalan 7 alan farkı ayrı hakemle çözüldü: 5 sektör, 1 güvenilirlik, 1 enerji
önceliği. Hakem 6 kez A'yı, 1 kez B'yi seçti. Yazılı gerekçe verilmedi.

İki kişinin de doğal bulmadığı 5 doğal değerlendirme metni, model sonuçlarına
bakılmadan belirlenen kuralla dışlandı. Ham teslimler ve bu metinler silinmedi.
Ölçümde **59 metin (32 kalıp, 27 doğal ifade), 32 cihaz** kaldı. Birleştirilmiş
96 kayıt, 59 ölçüm / 32 eğitim denetimi / 5 dışlanan kayıt rollerini korur.

%99,09 etiketleyici uyumudur; model başarısı değildir. Eğitimden örneklenen 32
kaydın semantik değerleri inşa etiketleriyle tamamen uyuştu; bu küçük örneklem
4.311 kaydın tamamının insan tarafından doğrulandığı anlamına gelmez.

## Modeller hangi verilerle eğitildi?

Expanded-v2 toplam 6.539 metindir: 4.311 eğitim, 1.088 validation ve 1.140 test.
Bu denemenin dört öğrenen yöntemi aynı **4.311 eğitim metnini ve aynı etiketleri**
kullanır: 1.512 kanonik metin, 1.512 kalıp paraphrase ve 1.287 doğal yeniden yazım.
Eğitim etiketleri makine/inşa etiketleridir; insan denetimi örneklem üzerindedir.
Hiçbir yöntem bu denemenin 59 insan değerlendirme etiketinden öğrenmedi.

| Yöntem | Eğitimde değişen kısım |
|---|---|
| TF-IDF + lojistik regresyon | Kelime özellikleri ve sınıflandırıcı |
| Frozen E5 + lojistik regresyon | E5 sabit; üstteki sınıflandırıcı öğrenir |
| Fine-tuned E5 | E5 metin modeli ve sınıflandırma başlıkları güncellenir; 4 epoch |
| Qwen3-8B QLoRA | 4-bit taban sabit; küçük LoRA katmanları öğrenir; 2 epoch |

Qwen için rank 8, alpha 16, dropout 0,05, öğrenme oranı 0,0002, gradient
accumulation 8 ve seed 20261202 kullanıldı. 4.311 metin iki kez görüldüğünde
8.622 örnek geçişi ve 1.078 optimizer güncellemesi oluşur. Prompt ve cevaplar
kesilmedi: Qwen en fazla 315/320 token, E5 girişi en fazla 111/128 token.

Sabit profil ve kural tabanlı yöntemler ek referanslardır. Eski eğitimsiz Qwen
0/4/8-shot sonuçları bu öğrenen yöntemler tablosuyla birleştirilmez. Aynı eğitim
verisi kullanmak, aynı parametre veya hesaplama bütçesi kullanmak anlamına gelmez.

Modeller yalnız görev metni ve kullanıcı politikasını görür. NEP/BUPT/EUA ağ,
işlem veya konum izleri bu semantik eğitim girdisi değildir. Cihaz grupları
eğitim ve değerlendirme arasında ayrıdır; test bu denemede kullanılmadı.

## Sonuçlar

Macro-F1, sekiz gereksinim alanındaki sınıf başarısını dengeli ortalar; yüksek
olması iyidir. Tam doğru görev, sekiz alanın ve gerekli sayısal değerlerin
hepsinin insan referansıyla uyuşmasıdır. Dolayısıyla bu iki sayı farklıdır.

| Yöntem | Macro-F1 | Bütün alanları doğru görev | Ortalama tahmin süresi |
|---|---:|---:|---:|
| TF-IDF | %94,60 | 54/59 (%91,53) | 2,70 ms |
| Frozen E5 | %87,62 | 41/59 (%69,49) | 31,22 ms |
| Fine-tuned E5 | %96,06 | 56/59 (%94,92) | 29,61 ms |
| Qwen3-8B QLoRA | %94,82 | 51/59 (%86,44) | 7,50 saniye |

Qwen tam eğitimi 6.959 saniye (yaklaşık 116 dakika), tepe ayrılan GPU belleği
6,39 GiB idi. Fine-tuned E5 eğitimi CPU'da yaklaşık 26 dakika sürdü. Qwen 59
çıktının hepsinde ayrıştırılabilir ve sözlük içinde kod üretti; bu, bütün
semantik kararlarının doğru olduğu anlamına gelmez.

Qwen'in TF-IDF üzerindeki Macro-F1 farkı yalnız **+0,22 puan**. Cihaz bazlı
bootstrap fark aralığı **−1,88 ile +2,48 puan** arasında; sıfırı içeriyor.
Bu denemede Qwen için belirgin üstünlük gösterilemedi. Tam doğru görev sayısı
Qwen'de 51, TF-IDF'de 54, fine-tuned E5'te 56'dır. Macro-F1 alan ve sınıfları
dengeli ağırlıklandırdığı için sıralaması tam görev doğruluğundan farklı olabilir.
Tahmin süreleri farklı donanımlarda ölçüldü; eşit donanım yarışı değildir.

Sabit profil Macro-F1 %20,13, kural tabanlı yöntem %84,52 aldı. Fine-tuned E5'in
TF-IDF üzerindeki +1,46 puanlık farkı bu küçük örneklemde kesin üstünlük kanıtı
değildir: cihaz üzerinden eşleştirilmiş bootstrap fark aralığı sıfıra değiyor.
Sayısal eşik çıkarımı bütün yöntemlerde aynı deterministik ayrıştırıcıdır;
bu deney uçtan uca serbest JSON/sayısal üretim karşılaştırması değildir.

## Daha büyük veri havuzu fayda sağladı mı?

Aynı 59 insan referansında ek CPU denemesi yapıldı. Ana dört yöntemin ortak
4.311 eğitim verisi kuralı değişmedi; bu ayrı bir ek analizdir.

| Yöntem | Eski 1.924 eğitim metni | Yeni 4.311 eğitim metni |
|---|---:|---:|
| TF-IDF Macro-F1 | %94,84 | %94,60 |
| Frozen E5 Macro-F1 | %83,87 | %87,62 |

Yeni havuzda hem metin sayısı hem bağlam/ifade çeşitliliği değişti; farkı yalnız
veri miktarına bağlayamayız. TF-IDF'de belirgin artış görülmedi. Frozen E5'te
+3,75 puan var; bu keşif amaçlı, küçük geliştirme örneklemine ait bir bulgudur.
Daha çok insan etiketinin otomatik olarak başarı artırdığı iddia edilmez.

Bu deney, yeni insan eğitim etiketi eklemenin etkisini ayrı olarak ölçmez.
Yeni insan kararları değerlendirme referansı ve eğitim örnekleminin denetimi
içindir; 32 denetim örneği eğitim hedeflerini değiştirmedi. Dolayısıyla veri
havuzu karşılaştırmasındaki fark, insan etiketlemesinin nedensel katkısı diye
sunulamaz. Böyle bir iddia için ortak, ayrı değerlendirme verisi üzerinde
düzeltilmiş insan eğitim etiketleriyle ayrıca karşılaştırma gerekir.

## Hatalar bize ne söylüyor?

İnsan referansı ile otomatik inşa etiketleri 59 görevde toplam 4 alanda
farklıdır: enerji önceliği, sektör, doğruluk ve gecikme. Bu sonradan yapılan
inceleme hiçbir insan referansını veya eğitim etiketini değiştirmedi.

TF-IDF, fine-tuned E5 ve Qwen'in ortak 3 hatası bu farklılıklara denk geliyor:
çelişen enerji önceliği cümlesi, belediye/ulaşım sınırındaki sektör seçimi ve
"dört saniye" diye yazılmış gecikmenin sınıfı. Bu örtüşme tek başına hatanın
nedenini kanıtlamaz; eğitim hedefleri, kılavuz ve metin açıklığı birlikte
incelenmelidir. Dördüncü fark olan doğruluk alanında bu üç yöntem insan
referansını yakaladı.

Qwen'in 8 yanlış alanından diğer 5'i tüketici alanını "diğer" seçmesidir:
akıllı kapı zili ve kişisel finans için iki ifade biçimi, görme destek gözlüğü
için bir doğal ifade. Eğitimde tüketici sınıfı vardır; sınıfın tamamen eksik
olduğu bir durum değildir. Fine-tuned E5'te 3, TF-IDF'de 5, frozen E5'te 20
hatalı alan vardır. Bu ölçümde hataların hiçbiri yalnız sayısal değerin farklı
çıkarılması olarak işaretlenmedi.

**Öneri:** Şimdi büyük eğitim etiketlemesini açmak için yeterli gelişme kanıtı
yok. Önce bu az sayıdaki ortak sınır durumunu inceleyip kılavuz/veri hedefi
uyumunu netleştirmek, ardından önceden dondurulmuş daha küçük bir bağımsız test
paketiyle doğrulamak daha uygundur. Böylece büyük ana pakete geçmeden önce
hangi hatayı, hangi yeni etiketin giderebileceği belirlenebilir. Bu çalışmada
yeni form veya büyük etiketleme işi başlatılmadı; tamamlanan 96 görev korunur.

## Kanıtın sınırları ve sonraki adım

- Bu 59 metin geliştirme verisidir; sonuçlara bakarak karar verildikten sonra
  aynı veriye son bağımsız test denemez. Doğal validation metinleri Qwen ile
  yazılmıştır; ayrı test metinleri başka model ailesinden gelir.
- Tek eğitim seed'i kullanıldı. 1.000 bootstrap yeniden örneklemesi 32 cihaz
  grubunu birlikte örnekler; eğitim seed'leri arasındaki değişkenliği kapsamaz.
  Bu deneme çok seed'li nihai bilimsel karşılaştırmanın yerine geçmez.
- Çalışma süresi ve tahmin gecikmesi CPU/GPU farkıyla birlikte okunmalıdır.
  Qwen GPU, diğer yöntemler CPU kullandı. Enerji tüketimi ölçülmedi.
- Yeni QLoRA modelinin PPO/offloading başarısına katkısı bu deneyde ölçülmedi.
  Metinden gereksinim çıkarma puanı, uçtan uca sistem iyileşmesi yerine geçmez.
- Şema geçerliliği dönüştürülmüş çıktıya aittir. Qwen'in ayrıştırılamayan çıktı
  ve sözlük dışı alan sayıları ayrıca JSON sonucunda verilir.
- Büyük etiketleme başlamadan önce tamamlanmış dört yöntem tablosu ve hata
  örnekleri birlikte değerlendirilir. Mevcut 96 görev tekrar etiketlenmez.
  Ayrı test üzerindeki insan referansı ve gerekli eğitim seed'leri, nihai
  üstünlük iddiasından önce planlanır; tam ana paket kendiliğinden başlatılmaz.

Özgün teslimler, kaynak özetleri, ortak veri sözleşmesi, tahminler, belirsizlik
aralıkları ve hata örnekleri
`data/semantic_benchmark/expanded_v2/annotation/preflight/` altındadır.
Evde devam için `docs/HOME_PC_RESUME.md` kullanılır. Model ağırlıkları ve loglar
Git dışında kalır; küçük sonuç/tahmin dosyaları repo ile taşınır.

Doğrulama: 37 odak test geçti; değişen 11 Python kaynak dosyasında Ruff ve
strict mypy kontrolleri geçti. Sonuç puanları kaydedilen tahminlerden yeniden
hesaplanarak doğrulandı; ham insan teslimlerinin özetleri korundu.
