# ruff: noqa: E501, RUF001
"""Update the canonical advisor report from verified December development results."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from task_offloading.semantic.experiment import (
    load_json_object,
    sha256,
    write_json_atomic,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/semantic_benchmark/expanded_v2/annotation/preflight"
SOURCE = ROOT / "TEZ_DANISMANI_MEVCUT_DURUM_VE_LITERATUR_OZETI.md"
LABELS = {
    "reference": "Referans gereksinimler",
    "constant": "Sabit profil",
    "rule": "Kural",
    "tfidf": "TF-IDF",
    "e5_frozen": "Frozen E5",
    "e5_finetuned": "Fine-tuned E5",
    "qwen3_8b_qlora": "Qwen3-8B QLoRA",
}

INTRO = """## 1. Güncel yönetici özeti — 02.12.2026

Çalışmanın hedefi, kullanıcının doğal dilde söylediği görev gereksinimlerini doğru çıkarıp cihaz/edge/cloud kararında kullanmanın faydasını ölçmektir. Örneğin “buluta gönderme, 50 ms içinde bitir” ifadesini önce yapılandırılmış gereksinimlere çeviriyorum; son hedefi ağ ve sunucu durumuna bakan karar yöntemi seçiyor. Dil modeli ağ durumunu veya doğru hedefi görmüyor.

Başlangıçtaki güçlü beklenti, LLM ile gereksinimleri daha iyi anlayıp PPO ile daha iyi offloading kararı verebilmekti. Bu beklentiyi iki ayrı soruya ayırmak gerekiyor: (1) LLM küçük modellerden daha iyi anlıyor mu? (2) Öğrenen karar yöntemi güçlü bir sezgisel kuraldan daha iyi karar veriyor mu? Gereksinim bilgisinin faydalı olması, bu iki üstünlüğü kendiliğinden kanıtlamaz.

### 1.1 Hedefimiz neydi, bugün hangi kanıt var?

| Hedef / soru | Güncel durum | İddianın sınırı |
|---|---|---|
| Metinden gereksinim çıkarıp offloading'e bağlamak | Tam Qwen QLoRA ve diğer beş çıkarıcı aynı yeni zincirde değerlendirildi | Önceden üretilmiş tahminlerle yapılan geliştirme deneyi |
| Qwen'i eğitimsiz bırakmadan adil karşılaştırmak | Dört öğrenen yöntem aynı 4.311 metin/etiketle eğitildi | Eğitim süresi ve parametre bütçeleri eşit değil; her çıkarıcı bir eğitim tohumu |
| Gereksinim bilgisinin karar başarısına katkısı | Yeni deneyde referansla PPO temiz/gürültülü koşulda +9,79/+9,59 puan | Referans koşulu LLM'nin ölçülen kazancı değildir; eski NEP-v2 ayrı veri sürümüdür |
| LLM'nin küçük çıkarıcılardan üstünlüğü | Yeni 59 görevde belirgin avantaj gösterilmedi | TF-IDF, fine-tuned E5 ve Qwen'in etkin karar girdileri aynı |
| PPO'nun greedy'den üstünlüğü | Yeni deneyde aynı referansla +0,39/+0,48 puan; Holm sonrası anlamlı değil | Küçük ortalama farkı genel üstünlük diye yorumlanmaz |
| İnsan doğrulamalı bağımsız son test | Henüz tamamlanmadı | 59 görev validation/geliştirme verisidir |
| Gerçek sistemde canlı LLM maliyeti ve başarı | Henüz doğrulanmadı | Simülasyon ve kayıtlı çıkarım süreleri, fiziksel testbed yerine geçmez |
| Literatürdeki tam sistemleri aynı benchmark'ta geçmek | Gösterilmedi | Makaleler yöntem/veri bakımından incelendi; tam uygulamaları yeniden çalıştırılmadı |

“Deney fazı tamamlandı” ifadesi kodun çalıştırılıp sonucunun kaydedildiğini anlatır; beklenen üstünlüğün çıktığı anlamına gelmez. Önceki çekirdek deneyler ve yeni Aralık geliştirme turu ayrı kanıtlardır.

### 1.2 Verimiz nedir, hangi etiket ne anlama geliyor?

| Veri katmanı | Miktar / içerik | Deneydeki rolü |
|---|---|---|
| Tarihsel semantik çekirdek | 180 zayıf etiketli geliştirme + 60 tek-insan referansı; artırılmış eğitim D1924 ve aktarılmış etiketli Independent-188 | Önceki raporların ayrı veri sürümü |
| Güncel Expanded-v2 | 6.539 Türkçe metin: 4.311 train, 1.088 validation, 1.140 test | Güncel dört öğrenen çıkarıcının ortak eğitim havuzu |
| Güncel eğitim metinleri | 1.512 kanonik, 1.512 kalıp paraphrase, 1.287 doğal yeniden yazım | Etiketleri inşa/makine etiketidir; tamamı insan etiketli değildir |
| İlk insan pilotu | A/B kişi başı 40 görev, ayrı hakem | Kılavuz ve anlaşmazlık incelemesi; yeni 59 görevle karıştırılmaz |
| Son küçük insan paketi | A/B aynı 96 görev; 64 değerlendirme + 32 eğitim denetimi | 761/768 alan uyumu; 7 fark ayrı hakemle çözüldü |
| Güncel ölçüm referansı | İki kişinin de doğal bulmadığı 5 metin dışlandı; 59 görev / 32 cihaz kaldı | 32 kanonik + 27 doğal ifade; hem NLP hem yeni offloading ölçümü burada |

Eğitimden denetlenen 32 örnekte semantik hedefler inşa etiketleriyle uyuştu. Bu, 4.311 kaydın tümünün insan tarafından doğrulandığı anlamına gelmez. İnsan kararları esas olarak ölçümü güvenilir kıldı; bu tur yeni insan eğitim etiketleri eklemenin kazancını izole etmedi. A/B ve hakem teslimleri özgün baytlarıyla ve kaynak özetleriyle saklanır.

Train/validation/test cihaz ve bağlam ayrımları korunuyor. Yeni 59 validation etiketi çıkarıcı veya PPO eğitimine verilmedi. Validation doğal ifadeleri Qwen ile üretildi; ayrı testte başka model ailesinin doğal ifadeleri bulunuyor. Son bağımsız test yapılmadan Qwen üslubuna duyarlılık gibi dış geçerlilik sorunları kapanmış sayılmaz.

Fiziksel veri ise metin verisinden ayrıdır:

| Kaynak | Gerçekte içerdiği veri | Bizde nasıl kullanılıyor? |
|---|---|---|
| UCI MEC 859 | Dört bilgisayarda 4.000 görüntü tanıma turnaround ölçümü | İşlem hızı heterojenliği ve iş yükü değişkenliği; turnaround saf CPU süresi değildir |
| BUPT | 476.419 kabul edilmiş mobil oturum kaydı; zaman ve byte bilgisi | Geliş aralıkları ve giriş/çıkış büyüklükleri; 6.179 train / 1.219 test penceresi, gün <24 / ≥24 |
| EUA | Kullanıcı ve edge koordinatları | Seçilen 4.269 konumdan üç yakın edge'e uzaklık; her bölümde tek kaynak cihaz |
| NEP | Doğrulanmış gerçek CPU yükü ve site RTT dağılımlarının özetleri | Edge arka plan yükü ve cloud RTT dağılımı; tam ham zaman ilişkileri replay edilmiyor |

Bu kaynaklar aynı gerçek olaya ait ortak kayıtlar değildir. Görev metni ile fiziksel iş yükü kontrollü biçimde eşlenir; işlem ölçeği, enerji katsayıları ve başarı/doğruluk seviyelerinde simülasyon varsayımları vardır. Doğru adlandırma **gerçek izlerden beslenen hibrit simülasyon**dur. Kaynak ayrıntıları [UCI](https://archive.ics.uci.edu/dataset/859/image+recognition+task+execution+times+in+mobile+edge+computing), [BUPT](https://github.com/BuptMecMigration/Edge-Computing-Dataset), [EUA](https://github.com/PhuLai/eua-dataset) ve [NEP](https://github.com/xumengwei/EdgeWorkloadsTraces) üzerinden doğrulanabilir.

### 1.3 Göreve özel eğitilmiş Qwen ne sonuç verdi?

Dört yöntem aynı 4.311 eğitim metnini ve aynı hedefleri gördü. TF-IDF ve frozen E5'in sınıflandırıcıları öğrenildi; fine-tuned E5 dört tur, Qwen iki tur eğitildi. Qwen 8 GB kartta 4-bit NF4 taban üzerinde rank-8 LoRA ile çalıştı; 8.622 örnek geçişi ve 1.078 güncelleme tamamlandı. Çıkarıcılarda tek eğitim tohumu kullanıldı.

@@SEMANTIC_TABLE@@

Macro-F1 alan ve sınıfları dengeli ortalar; “tam doğru görev” sekiz alanın ve gerekli sayısal değerlerin birlikte doğru olmasını ister. Qwen'in TF-IDF üzerindeki F1 farkı +0,22 puan; %95 fark aralığı −1,88 ile +2,48 puan arasında. Bu örneklemde belirgin üstünlük yok. Eski prompt-only Qwen sonuçları farklı veri sürümündedir; buradan “eğitim şu kadar puan kazandırdı” sonucu çıkarmıyorum. Bu etkinin büyüklüğü için eğitimsiz ve eğitimli Qwen'i aynı görevlerde ayrıca karşılaştırmak gerekir.

![Güncel insan referanslı semantik geliştirme karşılaştırması](docs/advisor_assets/preflight_semantic_20261202.png)

*Şekil: 59 görevlik geliştirme ölçümü; nihai test veya beş çıkarıcı eğitim tekrarı sonucu değildir. Qwen GPU, diğer süreler CPU üzerinde ölçüldü; donanım ve hesaplama bütçesi eşit bir hız yarışı değildir.*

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

@@EFFECTIVE_TABLE@@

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

@@SYSTEM_TABLES@@

@@FINDINGS@@

![Güncel eşleştirilmiş offloading geliştirme ölçümü](docs/advisor_assets/preflight_offloading_20261202.png)

*Şekil: Çubuklar bölüm ortalamaları, aralıklar sabit 59 metin koşullu %95 bootstrap aralıklarıdır. PPO beş kez eğitildi; çıkarıcıların kendisi birer kez eğitildi.*

### 1.6 Canlı LLM süresini hesaba kattık mı?

Ana sistem tablosu önceden üretilmiş tahminlerle karar kalitesini karşılaştırır. Qwen'in yaklaşık 7,50 saniyelik çıkarımını fiziksel gecikmeye eklenmiş gibi göstermiyorum. Buna ek olarak kayıtlı çıkarım sürelerini gerçek son tarihlerle karşılaştıran şu maliyet kontrolünü raporluyorum:

@@LATENCY_TABLE@@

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

### 1.8 Danışmana sunulacak durum ve sonraki karar

Uçtan uca bağlantı ve ortak koşulların denetimi tamamlanmıştır; bunu sınırlı bir geliştirme karşılaştırması olarak sunuyorum. Deponun tamamında 321 test geçti; yeni kodun Ruff ve strict mypy kontrolleri tamamlandı. Eski NEP-v2 bulguları aşağıdaki tarihsel bölümlerde korunur. Yeni tur ayrı veri, ayrı deney tohumu ve ayrı PPO eğitimidir; eski ve yeni yüzde farkları doğrudan model gelişmesi diye yorumlanmaz.

Sonraki bilimsel kararlar: (1) dört etkin karar alanı mı, sekiz alanın tamamını kullanan daha geniş model mi hedeflenecek; (2) bağımsız küçük test nasıl dondurulacak; (3) canlı çıkarım mı sözleşme cache'i mi değerlendirilecek; (4) hangi yakın literatür sistemi gerçekten ortak ortamda yeniden üretilecek. Büyük etiketleme bu kararların ve somut hata ihtiyacının ardından gerekçelendirilmelidir.

Güncel kanıtlar `annotation/preflight/offloading/` ve `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md` içindedir. Aşağıdaki 2–11. bölümlerdeki eski Human-60/v3.2/NEP-v2 tabloları kendi tarihsel veri sürümlerine aittir; güncel 59 görev tablosunun yerine kullanılmaz.

"""

LITERATURE = """## 12. Güncel literatürde konum, veri setleri ve gerçek karşılaştırmanın sınırı

**Aşağıdaki makalelerle yöntem ve veri tasarımı karşılaştırması yapıldı; tam sistemlerinin bizim ortamımızda yeniden üretilip çalıştırıldığı iddia edilmiyor.** Gerçekte çalıştırılan rakipler constant/rule/TF-IDF/frozen E5/fine-tuned E5/Qwen çıkarıcıları ve fixed/random/greedy/PPO karar yöntemleridir. Dolayısıyla farklı makalelerdeki başarı yüzdeleri bizim yüzdelerimizle doğrudan sıralanamaz.

| Çalışma | Onların problemi / yöntemi | Onların verisi | Bizim farkımız ve açık sınır |
|---|---|---|---|
| [STEPS](https://arxiv.org/html/2606.09537), §V ve Ek A | Dört boyutlu semantik sözleşme, oyun tabanlı zamanlama ve geri bildirim | LLM yardımlı/incelemeden geçmiş 120 kalibrasyon + 180 açık test isteği; ek belirsiz/çelişen/OOD örnekleri, OOD için CLINC150. Melbourne deneyi dört gerçek coğrafi edge noktasıyla, diğer iş/ağ koşulları sentetik | Biz Türkçe sekiz alan, dört ortak eğitimli çıkarıcı, insan A/B+hakem ve PPO/greedy hata yayılımı ölçüyoruz. Semantik sözleşme ve cache fikri ortak; yalnız “sekiz alan” özgünlük kanıtı değil |
| [AgentVNE](https://arxiv.org/html/2601.02021), §IV-A | Çok ajanlı iş akışlarının affinity kısıtlı graf yerleştirmesi; Qwen3-30B + graf ağı/PPO | Waxman sentetik topolojiler, 10–600 altyapı düğümü; 5–7 ajanlı dört sentezlenmiş iş akışı, Poisson gelişler | Biz tek parçalı görevin local/üç edge/cloud seçimini yapıyoruz. Graf yerleştirme, değişken topoloji ve aynı ölçek iddiamız yok |
| [LeDRL](https://arxiv.org/html/2605.05727v2), §V-A ve §VI-A | LLM ağ/görev/link durumundan karar yönlendirmesi üretir, attention ile DRL'ye birleşir | 10–20 düğümlü sentezlenmiş ağ ve işler; ayrıca COCO görüntüleri/YOLOv8 ile 10 Jetson düğümlü CoEdgeSys, Qwen3-4B sunucusu | Bizim LLM ağ durumunu görmez, gereksinim çıkarır. Onların fiziksel donanım doğrulamasını bizim hibrit simülasyon karşılamaz |
| [COMLLM](https://arxiv.org/html/2604.07148v2), §IV-C ve §V-A | LLM doğrudan eylem üretir; oracle SFT, GRPO ve ileriye bakışlı simülasyon ödülü | Sentetik MEC durum/eylem verisi: 1.000 SFT, 2.000 GRPO, 1.000 test; varsayılan altı edge sunucusu | Bizim 4.311 eğitim örneği eylem değil metin-gereksinim çiftidir. LLM doğrudan karar vermez; bu sayıların büyüklüğü aynı veri türünü karşılaştırmaz |
| [Jev](https://arxiv.org/html/2609.22753v2), §IV-B–C | Sınırlı karar sözleşmelerinde küçük modeller ile LLM'lerin doğruluk/gecikme karşılaştırması | EdgeIntent v1: 23 üretilmiş koşulda 8.280 test+dev örneği ve ek türetilmiş koşullar; ayrı LLM kör doğrulaması; üç düğümlü OCR uygulaması | Biz insan A/B+hakem referansı kullanıyoruz ancak yeni ölçüm yalnız 59 metin. Model doğruluğunun PPO/greedy'ye yayılımını ayrıca ölçüyoruz; küçük model maliyet sorusu ortak |
| [IoT-Brain](https://arxiv.org/html/2604.08033), §5.1 ve §6 | Dil sorgusundan fiziksel kamera/sensör yolu planlama ve deterministik doğrulama | OSM tabanlı TopoSense-Bench: 5.250 uzman doğrulamalı sorgu, 2.510 kamera; ayrıca 587 gerçek rota üzerinde değerlendirme | Bizim hedefimiz sensör yolu değil offloading'dir. Onların gerçek fiziksel topoloji ve rota anotasyonu düzeyinde veri kanıtımız yok |
| [MAS-DecStream](https://arxiv.org/html/2608.12371), §V-A | Çok ajanlı Contract Net görüşmesi ve LLM destekli stream iş yerleştirme | Alibaba ASI Trace 2026'dan 1.000 iş kaydı; MEC/stream nitelikleriyle zenginleştirme; beş küme snapshot'ı ile 5.000 iş-küme çifti | Biz farklı iz kaynaklarını kontrollü eşliyor, çıkarıcıyı sabitleyip ortak karar vericiye etkisini ayırıyoruz. İkisinde de zenginleştirme gerçek kaydın kendisi diye sunulamaz |
| [Privacy-aware MARL](https://arxiv.org/html/2611.25800), §IV | Kullanıcıya özgü sayısal gizlilik tercihiyle AWAC/PPO ve parçalı offloading | 10–45 kullanıcı, random-walk hareket, sentezlenmiş 0,8–1,2 MB işler; sayısal gereksinimler | Biz dilde açık izinleri çıkarıyor, atomik hedef seçiyoruz. Onların kısmi oran kontrolü bizim mevcut eylem uzayımızda bulunmuyor |
| [When Do LLM Agents Help?](https://arxiv.org/html/2608.19557), §V | Karma kritiklikli zamanlamada güçlü sezgisel ve LLM kontrol düzlemi katkısının ayrıştırılması | Sayısal referans benchmark marjinallerinden yeniden örneklenmiş 200 görev/örnek; üç topoloji ve 20 tohumla 60 örnek | Biz doğal dil gereksinim çıkarımını ayrıca etiketliyoruz. Güçlü heuristic varken LLM'ye kalan faydanın ölçülmesi iki çalışmada ortak bir soru |

Bu tablo bir literatür üstünlüğü sıralaması değildir. Savunulabilir mevcut katkı; Türkçe etiketleme kanıtı, ortak öğrenme verisi, bileşenler arası bilgi izolasyonu, fiziksel olayların eşleştirilmesi ve semantik puanın gerçek karar girdisine kadar izlenmesidir. Güncel denetim ayrıca yüksek F1 farklarının mevcut karar dönüşümünde etkisiz kalabildiğini gösteriyor. Bunun yeterli yayın özgünlüğü sağlayıp sağlamadığı, en yakın çalışmalarla açık tartışma ve gerekirse aynı ortamda doğrudan bir uyarlama deneyi gerektirir.

"""

LIMITS = """## 13. Güncel sınırlamalar ve eksikler

1. Yeni insan referansı 59 validation metni/32 cihazdır; bağımsız son test değildir. Tarihsel Human-60 ise tek-insan referansı olarak ayrı kalır.
2. Yeni çıkarıcıların her biri bir eğitim tohumu ile eğitildi. Beş PPO tekrarı, beş LLM/E5 eğitimi anlamına gelmez.
3. Eğitim etiketleri inşa/makine etiketidir; yalnız 32 örneği insan denetledi. Gerçek üretim kullanıcı dili geniş ölçekte toplanmadı.
4. Validation doğal metinlerinin üslubu Qwen kaynaklıdır; ayrı model ailesinden test metinleriyle son doğrulama açık.
5. Sektör, enerji önceliği ve bölünebilirlik mevcut sayısal karar vektöründe etkili değil. Privacy sınıfı ana raw izde tek başına izin yasağı üretmez.
6. Ana karşılaştırma güven puanını sabitler ve fallback kullanmaz. Yeni modeller için ortak, bağımsız confidence calibration tamamlanmış değildir.
7. Qwen'in per-request canlı çıkarım süresi fiziksel başarı tablosuna eklenmedi; verilen alt sınır tanısı tam canlı kuyruk veya donanım deneyi değildir.
8. BUPT/NEP/UCI/EUA aynı gerçek olayın birlikte ölçümleri değildir; sonuç iz güdümlü hibrit simülasyondur. NEP yalnız aggregate dağılımlar olarak kullanılır.
9. Her bölümde tek kaynak cihaz vardır; kullanıcı adaleti iddiası kurulmaz. Sabit üç edge ve cloud ile atomik offloading değerlendirilir.
10. Gerçek testbed, GNN-PPO, çok ajanlı kontrol, parçalı offloading veya doğrudan CPU/bant genişliği tahsisi uygulanmış gibi sunulmaz.
11. Eski domain holdout, referans gereksinimlerle politika genellemesidir; yeni Qwen'in domain dışı yeniden eğitilme kanıtı değildir.
12. Eski source-layer ve reward sensitivity tabloları frozen-policy karşı olgularıdır; her kaynak/ağırlık için yeniden eğitim değildir.
13. Yeni sabit 59 metin üzerinde bölüm bootstrap'ı, yeni metin örnekleminin belirsizliğini kapsamaz. Tekrarlı 3.840 kararı bağımsız 3.840 anotasyon saymıyorum.
14. Yakın literatürün tam sistemleri bu ortamda yeniden uygulanmadı. Karşılaştırmalı inceleme, doğrudan aynı-benchmark yeniden üretiminden ayrıdır.
15. Şema geçerliliği dönüştürülmüş çıktıya aittir; modelin bütün anlam kararlarının doğruluğu veya serbest JSON üretim güvencesi değildir.
16. Eski publication evidence tarihsel sürümü doğrular; güncellenen danışman dosyaları yeni deney manifestiyle ayrıca bağlanır. Ham trace'ler ve model checkpoint'leri Git dışında tutulur.

"""


def replace_section(text: str, start: str, end: str, content: str) -> str:
    first = re.search(r"(?m)^" + re.escape(start), text)
    if first is None:
        raise ValueError(f"missing section: {start}")
    left = first.start()
    last = re.search(r"(?m)^" + re.escape(end), text[first.end() :])
    if last is None:
        raise ValueError(f"missing following section: {end}")
    right = first.end() + last.start()
    return text[:left] + content + text[right:]


def number(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def effect(item: dict[str, Any]) -> str:
    p_value = "Holm p<0.001" if item["p_holm"] == 0 else f"Holm p={item['p_holm']:.3f}"
    return (
        f"{100 * item['difference']:+.2f} puan; %95 aralık "
        f"[{100 * item['ci95'][0]:+.2f}; {100 * item['ci95'][1]:+.2f}]; "
        f"{p_value}"
    ).replace(".", ",")


def main() -> None:
    semantic = load_json_object(BASE / "model_results/comparison.preflight.v1.json")
    system_path = BASE / "offloading/comparison.paired_20261202.json"
    system = load_json_object(system_path)
    if system["status"] != "complete_development_offloading":
        raise ValueError("advisor results require the complete paired comparison")
    semantic_lines = [
        "| Yöntem | Macro-F1 | Tam doğru görev | Ortalama çıkarım |",
        "|---|---:|---:|---:|",
    ]
    for name in ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora"):
        m = semantic["methods"][name]["metrics"]
        semantic_lines.append(
            f"| {LABELS[name]} | %{number(100 * m['macro_f1_across_fields'])} | {round(59 * m['exact_record_accuracy'])}/59 | {number(m['inference_latency_ms']['mean'])} ms |"
        )
    effective = ["| Yöntem | Etkin sayısal gereksinimi farklı görev |", "|---|---:|"]
    for name, info in system["bridge"]["sources"].items():
        effective.append(
            f"| {LABELS[name]} | {info['effective_requirement_errors']}/59 |"
        )
    system_lines = []
    findings = []
    for noise, label in (("0.0", "Temiz önizleme"), ("0.5", "Gürültülü önizleme")):
        rows = system["regimes"][noise]["rows"]
        system_lines += [
            f"**{label}**",
            "",
            "| Kaynak | Greedy başarı | Greedy kesin ihlal | PPO başarı | PPO kesin ihlal |",
            "|---|---:|---:|---:|---:|",
        ]
        for name in LABELS:
            g = rows[f"greedy[{name}]"]
            p = rows[f"ppo_semantic[{name}]"]
            system_lines.append(
                f"| {LABELS[name]} | %{number(100 * g['success_rate']['mean'])} | %{number(100 * g['hard_violation_rate']['mean'])} | %{number(100 * p['success_rate']['mean'])} | %{number(100 * p['hard_violation_rate']['mean'])} |"
            )
        g = rows["greedy_no_semantic"]
        p = rows["ppo_no_semantic[reference]"]
        system_lines += [
            f"| Semantiksiz kontrol | %{number(100 * g['success_rate']['mean'])} | %{number(100 * g['hard_violation_rate']['mean'])} | %{number(100 * p['success_rate']['mean'])} | %{number(100 * p['hard_violation_rate']['mean'])} |",
            "",
        ]
        comparisons = system["regimes"][noise]["paired_contrasts"]
        for left, right, description in (
            (
                "ppo_semantic[reference]",
                "ppo_no_semantic[reference]",
                "PPO referans − semantiksiz",
            ),
            (
                "ppo_semantic[reference]",
                "greedy[reference]",
                "PPO − greedy, aynı referans",
            ),
            (
                "ppo_semantic[qwen3_8b_qlora]",
                "ppo_semantic[tfidf]",
                "Qwen − TF-IDF, aynı PPO",
            ),
            (
                "ppo_semantic[reference]",
                "ppo_semantic_penalty[reference]",
                "Maskeli − ceza tabanlı PPO, aynı referans",
            ),
        ):
            c = next(
                item
                for item in comparisons
                if item["left"] == left
                and item["right"] == right
                and item["metric"] == "success_rate"
            )
            findings.append(f"- {label}, {description}: **{effect(c)}**.")
    latency = [
        "| Çıkarıcı | Son tarihi olan metin | Çıkarım tek başına son tarihi aşan |",
        "|---|---:|---:|",
    ]
    for name in ("tfidf", "e5_frozen", "e5_finetuned", "qwen3_8b_qlora"):
        d = system["cached_latency_diagnostic"][name]
        latency.append(
            f"| {LABELS[name]} | {d['bounded_texts']} | {d['extractor_alone_exceeds_deadline_texts']} |"
        )
    intro = (
        INTRO.replace("@@SEMANTIC_TABLE@@", "\n".join(semantic_lines))
        .replace("@@EFFECTIVE_TABLE@@", "\n".join(effective))
        .replace("@@SYSTEM_TABLES@@", "\n".join(system_lines))
        .replace("@@FINDINGS@@", "\n".join(findings))
        .replace("@@LATENCY_TABLE@@", "\n".join(latency))
    )
    text = SOURCE.read_text(encoding="utf-8")
    text = re.sub(
        r"\*\*Güncellik tarihi:\*\* .*",
        "**Güncellik tarihi:** 04 Aralık 2026 (son deney ölçümleri: 02 Aralık 2026)",
        text,
        count=1,
    )
    text = re.sub(
        r"(?m)^> \*\*Kanıt durumu:\*\* .*$",
        "> **Kanıt durumu:** Önceki NEP-v2 çekirdek sonuçları tarihsel olarak korunuyor. Güncel turda tam Qwen3-8B QLoRA ve diğer çıkarıcılar aynı 59 insan referanslı geliştirme görevinde offloading zincirine bağlandı; beş PPO tohumu, temiz/gürültülü bilgi ve ortak karar ağırlıkları denetlendi. Bağımsız final test, canlı LLM gecikmesinin tam sistem doğrulaması ve doğrudan literatür yeniden üretimi açık kalıyor.",
        text,
        count=1,
    )
    text = replace_section(text, "## 1.", "## 2.", intro)
    architecture_path = ROOT / "docs/OFFLOADING_ARCHITECTURE.md"
    architecture = architecture_path.read_text(encoding="utf-8")
    architecture = re.sub(r"(?m)^## ([1-3])\. ", r"### 3.\1 ", architecture)
    architecture = architecture.replace(
        "# Uçtan uca mimari", "## 3. Güncel uçtan uca mimari", 1
    )
    architecture = architecture.replace("(advisor_assets/", "(docs/advisor_assets/")
    text = replace_section(text, "## 3.", "## 4.", architecture + "\n\n")
    text = replace_section(text, "## 12.", "## 13.", LITERATURE)
    text = replace_section(text, "## 13.", "## 14.", LIMITS)
    text = replace_section(
        text,
        "### 7.7",
        "## 8.",
        "### 7.7 Qwen3-8B task-specific eğitim: güncel durum\n\nTam QLoRA eğitimi 02.12.2026 tarihinde 4.311 satır × 2 turla tamamlandı. Bu bölümün önceki eğitim planı uygulanmıştır. Yeni insan referanslı sonuçlar ve offloading bağlantısı Bölüm 1.3–1.6 içinde birlikte verilir. Eski 16 örneklik teknik adaptör tam eğitim yerine kullanılmaz.\n\n",
    )
    text = text.replace(
        "### 7.6 Eşit supervision ile genişletilmiş karşılaştırma (geçici, Expanded-v2)",
        "### 7.6 Tarihsel 27 Kasım karşılaştırması (construction-label sürümü)",
    )
    text = text.replace("### 4.1 Semantic corpus", "### 4.1 Tarihsel semantic corpus")
    text = text.replace(
        "### 4.1.1 Genişletilmiş ortak benchmark:",
        "### 4.1.1 Tarihsel genişletilmiş ortak benchmark:",
    )
    text = replace_section(
        text,
        "### 14.4",
        "### 14.5",
        "### 14.4 Aktif genişletmede tamamlananlar ve kalanlar\n\nTam Qwen QLoRA, 96 görevlik A/B-hakem süreci, 59 uygun insan referansı ve dört öğrenen yöntemin ortak offloading değerlendirmesi tamamlandı. Güncel karar, tekrar büyük etiketleme başlatmak değil; etkin gereksinimlerde gerçek hata/karar farkını, bağımsız test kapsamını ve maliyetli canlı çıkarımın çalışma biçimini belirlemektir. Eski görevlerin etiketleri korunur.\n\n",
    )
    text = replace_section(
        text,
        "### 14.5",
        "## 15.",
        "### 14.5 Danışmanımla netleştirilecek kararlar\n\n1. Ana araştırma iddiası dört etkin karar alanı üzerine mi kurulacak, enerji önceliği ve diğer alanlar ayrıca modellenerek mi genişletilecek?\n2. En yakın literatürden hangi uygulanabilir yöntem ortak ortamda doğrudan karşılaştırılacak?\n3. Yeni bağımsız testte hangi gerçekçi/çelişen gereksinimler bulunacak ve insan bütçesi nasıl sınırlandırılacak?\n4. Hedef canlı istek başına LLM mi, niyet başına önceden çıkarılmış/cache edilmiş sözleşme mi olacak?\n5. LLM üstünlüğü çıkmadığında makale mesajı, hangi bileşenin ne zaman fayda sağladığının kontrollü analizi olarak mı kurulacak?\n\n",
    )
    conclusion = """## 15. Sonuç

Ortak fizik ve veri kökeni altyapısı, önceki offloading deneyleri ve güncel tam Qwen QLoRA bağlantısı çalışır durumdadır. Güncel karşılaştırma, yalnız NLP puanlarını değil karar sisteminin gerçekten tükettiği girdileri de denetlemiştir. Bu 59 görevde TF-IDF, fine-tuned E5 ve Qwen aynı etkin sayısal gereksinimleri üretmiş ve ortak karar vericide aynı fiziksel sonuçları vermiştir.

Bu bulgu LLM'nin genel olarak faydasız olduğunu veya bütün hedeflere ulaşıldığını söylemez. Mevcut sınır, bağımsız ve gerçekçi yeni görevlerde etkin gereksinim farkı, maliyet ve karar faydasının birlikte gösterilmesidir. Literatüre karşı üstünlük, gerçek testbed, sekiz alanın tamamının karar etkisi veya büyük etiketlemenin otomatik faydası kanıtlanmış gibi sunulmuyor. Sonraki iş kapsamı bu açık sorulara göre seçilmelidir.

"""
    text = replace_section(text, "## 15.", "## Kaynaklar", conclusion)
    text = text.replace(
        "> Natural-language semantics improves MEC task offloading only when the extractor is paraphrase-robust, confidence is evaluated without test leakage, and hard permissions are deterministically verified; otherwise semantic assistance may create more hard violations than a semantics-free policy.",
        "> Çalışma, semantik gereksinim kalitesinin ve kullanılan karar sözleşmesinin offloading başarısı ve ihlallerle ilişkisini kontrollü biçimde ölçer. LLM veya PPO üstünlüğü, önceden kabul edilmez; her veri/bilgi koşulunda ayrıca sınanır.",
    )
    evidence_heading = "## Ek A — Doğrudan kanıt dosyaları\n\n"
    if "Güncel 02.12.2026 geliştirme kanıtları:" not in text:
        text = text.replace(
            evidence_heading,
            evidence_heading
            + "Güncel 02.12.2026 geliştirme kanıtları:\n\n"
            + "- `phase_reports/SEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md`\n"
            + "- `phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md`\n"
            + "- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/comparison.paired_20261202.json`\n"
            + "- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/projection_audit.paired_20261202.json`\n"
            + "- `data/semantic_benchmark/expanded_v2/annotation/preflight/offloading/advisor_evidence.v1.json`\n\n"
            + "Tarihsel yayın çekirdeği kanıtları:\n\n",
        )
    text = text.replace(
        "- Final repository-wide sonuç: `264 passed`;",
        "- Tarihsel yayın çekirdeği kapanışında repository-wide sonuç: `264 passed`;",
    )
    verification_heading = "## Ek B — Reproducibility ve software verification\n\n"
    if "Güncel 02.12.2026 doğrulaması:" not in text:
        text = text.replace(
            verification_heading,
            verification_heading
            + "Güncel 02.12.2026 doğrulaması: `321 passed`; dokuz yeni kaynak/test dosyasında Ruff temiz; yedi üretim dosyasında strict mypy temiz. Mypy mevcut Python 3.12 ortamına uygun `--python-version 3.12 --follow-imports=silent` ile çalıştırıldı. Bu, bütün deponun strict mypy sonucunun temiz olduğu iddiası değildir. Güncel DOCX metin eşliği ve yedi gömülü şekil denetimi geçti. Beş tohum × üç PPO koşulu × iki önizleme düzeyinde 30 eğitim tamamlandı; aynı fiziksel olaylar ve kaynak/tohum başına aynı politika ağırlıkları doğrulandı. Aşağıdaki eski sayılar kendi tarihsel sürümlerini anlatır.\n\n",
        )
    SOURCE.write_bytes(text.encode("utf-8"))
    phase = ROOT / "phase_reports/OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md"
    phase_text = (
        "# Göreve özel Qwen ile ortak offloading geliştirme karşılaştırması\n\n"
        + intro[intro.index("### 1.4") : intro.index("### 1.8")]
        + "\nAyrıntılı hedef/veri/literatür değerlendirmesi kanonik danışman raporunun Bölüm 1 ve 12 içindedir.\n"
    )
    phase.write_bytes(phase_text.encode("utf-8"))
    write_json_atomic(
        BASE / "offloading/advisor_evidence.v1.json",
        {
            **load_json_object(BASE / "offloading/advisor_evidence.v1.json"),
            "date": "2026-12-04",
            "measurements_date": "2026-12-02",
            "architecture_document_sha256": sha256(architecture_path),
            "architecture_source_sha256": sha256(
                ROOT / "scripts/build_current_architecture.py"
            ),
            "semantic_results_sha256": sha256(
                BASE / "model_results/comparison.preflight.v1.json"
            ),
            "offloading_summary_sha256": sha256(system_path),
            "advisor_markdown_sha256": sha256(SOURCE),
            "phase_report_sha256": sha256(phase),
            "historical_publication_evidence_left_as_a_versioned_snapshot": True,
        },
    )
    print(
        "Updated advisor targets/status/gaps/literature and the new offloading report."
    )


if __name__ == "__main__":
    main()
