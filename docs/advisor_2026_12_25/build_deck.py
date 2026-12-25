"""Build the editable PowerPoint from the 25 December advisor briefing.

Uses standard PresentationML and the Python standard library; no Office automation.
"""

from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile


OUT = Path(__file__).with_name('Tez_Danisman_Sunumu_2026-12-25.pptx')
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
HEADER = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
NS = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'
INK, NAVY, TEAL, GRAY, BG, WHITE, AMBER = '172C40', '102740', '007B79', '526578', 'F2F5F7', 'FFFFFF', 'A45C14'
SLIDES = []


def emu(value):
    return round(value * 914400)


def color(value):
    return f'<a:solidFill><a:srgbClr val="{value}"/></a:solidFill>'


class Slide:
    def __init__(self, title, label='TEZ İLERLEME GÖRÜŞMESİ', source=''):
        self.shapes = []
        self.n = 1
        self.rect(0, 0, 13.333, 7.5, BG)
        self.rect(0, 0, 13.333, .115, TEAL)
        self.text(.5, .25, 12.3, .32, label, 11, TEAL, True)
        self.text(.5, .66, 12.3, .78, title, 30, NAVY, True)
        self.rect(.5, 7.05, 12.33, .015, 'C9D4DB')
        self.text(.5, 7.12, 11.7, .27, source or '25.12.2026  /  Son ölçüm: 02.12.2026', 9, GRAY)
        self.text(12.15, 7.10, .68, .30, str(len(SLIDES)+1).zfill(2), 11, GRAY, True, 'r')
        SLIDES.append(self)

    def _shape(self, x, y, w, h, body, fill=None, line=None, rounded=False):
        self.n += 1
        geometry = 'roundRect' if rounded else 'rect'
        self.shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.n}" name="Shape {self.n}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm><a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>{color(fill) if fill else "<a:noFill/>"}<a:ln>{color(line) if line else "<a:noFill/>"}</a:ln></p:spPr>{body}</p:sp>')

    def rect(self, x, y, w, h, fill, line=None, rounded=False):
        self._shape(x, y, w, h, '', fill, line, rounded)

    def text(self, x, y, w, h, value, size=18, fg=INK, bold=False, align='l', fill=None, margin=.02):
        paragraphs = []
        for line in value.split('\n'):
            paragraphs.append(f'<a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="tr-TR" sz="{round(size*100)}" b="{int(bold)}">{color(fg)}<a:latin typeface="Aptos"/></a:rPr><a:t>{escape(line)}</a:t></a:r><a:endParaRPr lang="tr-TR" sz="{round(size*100)}"/></a:p>')
        inset = emu(margin)
        body = f'<p:txBody><a:bodyPr wrap="square" anchor="ctr" lIns="{inset}" tIns="{inset}" rIns="{inset}" bIns="{inset}"/><a:lstStyle/>{"".join(paragraphs)}</p:txBody>'
        self._shape(x, y, w, h, body, fill)

    def card(self, x, y, w, h, heading, body, accent=TEAL, size=17):
        self.rect(x, y, w, h, WHITE, 'D6E0E5', True)
        self.rect(x+.02, y+.12, .055, h-.24, accent)
        self.text(x+.22, y+.14, w-.42, .48, heading, 19, accent, True)
        self.text(x+.22, y+.72, w-.44, h-.87, body, size)

    def table(self, x, y, widths, rows, row_h=.58, size=15):
        for i, row in enumerate(rows):
            xx = x
            for j, val in enumerate(row):
                bg = NAVY if i == 0 else (WHITE if i % 2 else 'E4EDF0')
                self.text(xx, y+i*row_h, widths[j]-.015, row_h-.016, val, size, WHITE if i == 0 else INK, i == 0 or j == 0, 'l' if j==0 else 'c', bg, .095)
                xx += widths[j]

    def footer(self, value):
        self.text(.62, 6.52, 12.1, .39, value, 13, TEAL, True)

    def xml(self):
        return HEADER + f'<p:sld {NS}><p:cSld><p:spTree>{group_root()}{"".join(self.shapes)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'


def group_root():
    return '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'


s = Slide('Semantik odaklı görev boşaltma ve dinamik kaynak tahsisi', 'YÜKSEK LİSANS TEZİ  /  GAZİ ÜNİVERSİTESİ', 'Danışman görüşmesi • 25 Aralık 2026')
s.rect(.5, 1.6, 12.33, 3.0, NAVY, rounded=True)
s.text(.85, 1.94, 11.55, 2.3, 'Yeni Nesil Kenar Ağlarında Büyük Dil Modeli Yönlendirmeli Derin Pekiştirmeli Öğrenme ile Semantik Odaklı Görev Boşaltma ve Dinamik Kaynak Tahsisi', 30, WHITE, True)
s.card(.5, 4.85, 4.0, 1.72, 'Araştırma', 'Doğal dil → gereksinim → MEC kararı', size=16)
s.card(4.67, 4.85, 4.0, 1.72, 'Ölçülen bulgu', 'Semantik bilgi: +9,79 yüzde puan', size=16)
s.card(8.84, 4.85, 3.99, 1.72, 'Sıradaki yöntem', 'Koşullu veri durumu + CPU tahsisi', AMBER, 16)

s = Slide('Problemimiz ve araştırma sorularımız')
s.text(.6, 1.55, 12.0, 1.05, '“Görüntüyü 100 ms içinde işle. Ham veriyi buluta gönderme.”', 26, WHITE, True, fill=NAVY, margin=.24)
s.card(.6, 2.86, 3.98, 2.9, 'RQ1  |  Anlama', 'Türkçe görev metninden doğru izin ve hizmet gereksinimi çıkarabiliyor muyuz?')
s.card(4.68, 2.86, 3.98, 2.9, 'RQ2  |  Sistem değeri', 'Gereksinim bilgisinin görev başarısı, ihlal, süre ve enerjiye katkısı nedir?')
s.card(8.76, 2.86, 3.98, 2.9, 'RQ3  |  Tez kapsamı', 'Koşullu izinler ve paylaşılan CPU ile hedef/tahsis kararının birlikte değeri nedir?', AMBER)
s.footer('RQ1 ve RQ2 geliştirme deneylerinde ölçüldü. RQ3 yeni yöntem hipotezidir.')

s = Slide('Çalışmanın geçmişi ve geldiğimiz nokta')
s.table(.6, 1.6, [2.5, 5.7, 4.0], [('Dönem','Yapılan','Öğrendiğimiz'),('Faz 0–3','Ortak fizik, veri manifestleri, split','Tek fizik / iz dürüstlüğü'),('Faz 4–7','Semantik modeller, NEP, 5-seed PPO','Semantik yararlı, Greedy güçlü'),('Expanded-v1','Cihaz ve bağlam sızıntısı bulundu','Veri geri çekildi'),('Expanded-v2','6.539 metin, grup ayrımı, yeni doğal ifadeler','59 insanlı geliştirme kaydı'),('02.12–04.12','QLoRA, ortak karar deneyi ve etkin girdi denetimi','Kaynak tahsisi ve yönteme özgü fayda açık')], .76, 15)
s.footer('Geçmiş deneyler ayrı veri/protokoldür. Güncel sonuçlar Expanded-v2 geliştirme ölçümüdür.')

s = Slide('Uygulanmış framework mimarisi')
for x, heading, body in [(0.65,'Görev metni','Türkçe istek ve politika'),(3.7,'Çıkarıcı','Kural / TF-IDF / E5 / Qwen'),(6.75,'Sözleşme','İzin + sayısal eşikler'),(9.8,'Karar','MaskablePPO / Greedy')]:
    s.card(x, 1.78, 2.85, 1.75, heading, body, size=15)
for x in (3.48,6.53,9.58): s.text(x,2.38,.24,.36,'→',21,TEAL,True,'c')
s.card(.65, 3.8, 4.04, 1.95, 'Fiziksel durum', 'İş yükü, kuyruk, cihaz ve ağ durumu • UCI/BUPT/EUA/NEP',size=16)
s.card(4.82, 3.8, 3.92, 1.95, 'Ortak simülasyon', 'Cihaz / 3 edge / cloud hedefi • gecikme, enerji, arıza', size=16)
s.card(8.87,3.8,3.79,1.95,'İnsan referansı','Gerçek gereksinimlerle başarı ve ihlal ölçümü',size=16)
s.footer('CPU/bant genişliği tahsisi mevcut eylem uzayında yok.')

s = Slide('Sekiz semantik alanın dördü karara giriyor')
s.table(.6, 1.58,[3.3,4.6,4.33],[('Alan','Bugünkü etkisi','Geliştirme ihtiyacı'),('Gecikme','Son tarih','Kullanılıyor'),('Yürütme izni','Eylem maskesi','Kullanılıyor'),('Güvenilirlik / doğruluk','Sayısal alt sınırlar','Kullanılıyor'),('Sektör','Veri/hata analizi','Karara girmesi şart değil'),('Gizlilik','İzin alanından ayrı sınıf','Açık politika eşlemesi'),('Enerji önceliği','Genel enerji cezası','Göreve özgü ödül'),('Bölünebilirlik','Atomik görev','Aşamalı iş akışı temsili')],.59,15)
s.footer('Ortak sayısal ayrıştırıcı kullanıldığı için F1, serbest sayısal LLM çıkarım ölçüsü değildir.')

s = Slide('Veri seti: Expanded-v2 ve insan referansı')
s.table(.6,1.58,[2.5,2.1,2.3,5.33],[('Split','Metin','Konu grubu','Etiket / rol'),('Eğitim','4.311','186','Otomatik inşa; 32 insan denetimi'),('Geliştirme','1.088','32','59 hakemli kullanılabilir metin'),('Test','1.140','32','Nihai insan referansı eksik'),('Toplam','6.539','250','570 senaryo ailesi')],.67,16)
s.card(.6,5.18,5.98,1.18,'96 → 59','64 geliştirme − 5 doğal olmayan + ayrı 32 train denetimi',size=13)
s.card(6.75,5.18,6.08,1.18,'960 kayıt planı','384 geliştirme + 384 test + 192 train denetimi',size=13)
s.footer('İki bağımsız etiketleyici + hakem; 761/768 alan anlaşması (96 görev).')

s = Slide('Fiziksel kaynaklar ve deney sözleşmesi')
s.table(.6,1.60,[2.2,5.1,4.93],[('Kaynak','Fiziksel içerik','Deneydeki rol'),('UCI','4.000 iş turnaround ölçümü','İşlem heterojenliği'),('BUPT','476.419 oturum, gün ayrımı','İş boyutu / geliş'),('EUA','4.269 konum','Yakın edge / topoloji'),('NEP','CPU / RTT yüzdelikleri','Arka plan yükü')],.69,16)
s.text(.6,5.35,12.23,.86,'Kontrol  |  Aynı fiziksel olaylar, gerçek gereksinimler ve seed; kuyruk, arıza ve enerji simüle edilir.',16,WHITE,True,fill=NAVY,margin=.16)
s.footer('Provenance-preserving trace-driven hybrid simulation; gerçek testbed doğrulaması bekliyor.')

s = Slide('Denenen çıkarıcılar ve güncel başarım',source='SEMANTIC_PREFLIGHT_RESULTS_2026_12_02 • 59 development görevi')
s.table(.6,1.56,[3.8,2.25,2.65,3.53],[('Model','Macro-F1 (%)','Tam doğru','Ort. çıkarım (ms)'),('Sabit profil','20,13','0/59','0,03'),('Kural','84,52','34/59','0,22'),('TF-IDF + LR','94,60','54/59','2,70'),('Frozen E5','87,62','41/59','31,22'),('Fine-tuned E5','96,06','56/59','29,61'),('Qwen3-8B QLoRA','94,82','51/59','7.500,79')],.63,16)
s.footer('4.311 eşit eğitim örneği; 1 eğitim seed’i. Qwen GPU, diğerleri CPU.')

s = Slide('Güncel offloading karşılaştırması',source='OFFLOADING_PREFLIGHT_RESULTS_2026_12_02 • Başarı ve gerçek izin ihlali (%)')
s.table(.6,1.55,[3.25,2.1,2.1,2.3,2.48],[('Girdi kaynağı','Greedy temiz','PPO temiz','PPO ihlal','PPO gürültü'),('İnsan referansı','90,70','91,09','0,00','90,88'),('Sabit profil','75,60','63,22','30,05','62,84'),('Kural','85,36','79,13','13,11','78,15'),('TF-IDF','90,70','91,10','0,00','90,88'),('Frozen E5','90,70','91,10','0,00','90,88'),('Fine-tuned E5','90,70','91,10','0,00','90,88'),('Qwen QLoRA','90,70','91,10','0,00','90,88'),('Gereksinimsiz','75,60','81,30','0,06','81,28')],.545,14)
s.footer('30 PPO eğitimi • 5 seed • 151.552 adım/politika • 3.840 eşleşmiş karar/koşul/seed')

s = Slide('Semantik bilgi faydalı. PPO üstünlüğü belirsiz.', source='Eşleştirilmiş 2.000 episode bootstrap • Holm düzeltmesi')
s.card(.6,1.64,5.98,1.82,'+9,79 puan','Referans PPO − semantiksiz PPO\n%95 GA [8,93;10,67], p<0,001',size=17)
s.card(6.75,1.64,6.08,1.82,'+0,39 puan','Referans PPO − referans Greedy\n%95 GA [−0,00;0,78], p=0,748',AMBER,17)
s.table(.6,3.72,[4.8,2.47,2.47,2.49],[('Temiz önizleme','Greedy','PPO','Semantiksiz PPO'),('Ort. gecikme (ms)','74,79','92,01','279,52'),('p95 gecikme (ms)','133,30','186,09','564,57'),('Cihaz enerjisi (mJ)','6,68','7,59','18,01')],.61,16)
s.footer('Gürültüde semantik fayda +9,59 puan; PPO–Greedy +0,48 puan (Holm p=0,738).')

s = Slide('Neden Qwen daha iyi offloading üretmedi?')
s.card(.6,1.58,5.98,2.45,'Etkin sözleşme eşdeğerliği','TF-IDF, eğitilmiş E5 ve Qwen 59 metinde aynı karar girdilerine dönüştü. Aynı bir son tarih hatası var.',size=18)
s.card(6.75,1.58,6.08,2.45,'Çıkarım maliyeti','Qwen 7,50 s ortalama. Son tarihi olan 19 metnin 19’unda çıkarım tek başına süreyi aşıyor. TF-IDF 0/19.',AMBER,18)
s.card(.6,4.26,12.23,1.8,'Karar çeşitliliği sorunu','4.311 eğitim metni → 176 etkin sözleşme, 2 izin deseni; üç sayısal sınır bir arada yalnız 60 metinde.',size=18)
s.footer('Canlı çıkarım süresi sistem gecikmesine katılmadı. Bu bir önbelleksiz alt sınır tanısıdır.')

s = Slide('Önceki deneyler: genelleme ve negatif sonuçlar',source='HYPOTHESIS_DECISIONS_V2 / PHASE_7_GENERALIZATION_RESULTS • ayrı tarihsel protokol')
s.table(.6,1.6,[5.0,3.3,3.93],[('Kontrol','Sonuç','Yorum'),('EUA entity holdout','+15,03 puan','Referans − semantiksiz PPO'),('Domain holdout','+13,41 puan','Referans − semantiksiz PPO'),('Domain PPO / Greedy','92,93 / 93,45%','Greedy güçlü'),('UCI katmanını kaldırma','−8,92 puan','Sabit politika duyarlılığı'),('Ön kayıtlı H1–H6','H1/H2/H6 desteklendi','H3/H4/H5 desteklenmedi')],.75,16)
s.footer('Güncel Qwen’in nihai dil genellemesi veya gerçek testbed sonucu olarak okunmaz.')

s = Slide('Literatür: semantik ve offloading yöntemleri',source='STEPS arXiv:2606.09537 • LeDRL 2605.05727 • Jev 2609.22753 • COMLLM 2604.07148')
s.table(.6,1.58,[2.2,5.0,5.03],[('Çalışma','Mevcut yöntem / ölçek','Bizde eksik ölçüm'),('STEPS','LLM sözleşmesi, hedef+CPU+bant','Gerçek kaynak tahsisi'),('LeDRL','LLM priors + DRL; 10 Jetson','Doğrudan rakip ve testbed'),('Jev / EdgeIntent','8.280 İngilizce sentetik istek; OCR','Canlı yorumlama + geniş insan referansı'),('COMLLM','Durumdan LLM eylemi, SFT + GRPO','Farklı LLM rolü / karar benchmark’ı'),('Privacy-aware MARL','AWAC-PPO, oransal offloading','Oran / kişisel gizlilik modeli')],.75,15)
s.footer('Yayın ölçekleri ve metrik tanımları farklı. Ortak ortamda doğrudan sayısal kıyas henüz yok.')

s = Slide('25 Aralık taraması: iki önemli yakın öncül',source='Yu vd. DOI:10.1038/s41598-026-78117-w • Shafaie vd. arXiv:2612.17007v1')
s.card(.6,1.62,5.98,3.92,'UGQP  |  28 Ekim 2026','DAG-GNN + MaskablePPO, risk/izin ve kuyruk durumu. 5 seed, 9 yöntem. Kendi joint başarı %51,75 ± 0,90.\n\nGrafik veya maskeli iş akışı başlı başına yenilik değil.',size=19)
s.card(6.75,1.62,6.08,3.92,'Deadline-Aware  |  10 Aralık 2026','Qwen3-4B, SFT, kontrol zaman aşımı + Greedy fallback. Seçilmiş durumda 303,79 ms ortalama, p95 408,54 ms.\n\nÇıkarım süresi ve fallback yakın öncülü var.',AMBER,19)
s.footer('Kaynaklar kendi senaryolarını raporluyor; değerler bizim deneylerle doğrudan karşılaştırılmaz.')

s = Slide('Seçilen tez yönü: koşullu veri durumuna bağlı offloading', 'YÖNTEM ÖNERİSİ  /  HENÜZ UYGULANMADI')
s.text(.6,1.48,12.23,.70,'Ham veri yerelde kalır. Dönüşüm doğrulanırsa izinli çıktı cloud’da işlenebilir.',20,WHITE,True,fill=NAVY,margin=.17)
s.card(.6,2.45,3.95,2.25,'1. Sözleşme','Aşama, koşul, izinli veri türü, ortak deadline',size=17)
s.card(4.69,2.45,3.95,2.25,'2. Durum + maskeler','Ham → doğrulanmış veya başarısız; maske güvenli duruma göre güncellenir',size=17)
s.card(8.78,2.45,4.05,2.25,'3. Ortak tahsis','Eylem: hazır aşama + hedef + CPU payı; ortak kapasite',size=17)
s.text(.7,5.0,12.0,1.18,'Sınanacak mekanizma: doğal dilden derlenen izin geçişi, doğrulama belirsizliği ve kaynak rekabeti altında çevrimiçi karar.',21,TEAL,True)
s.footer('DAG, anonymization/declassification ve bilgi akışı literatürde mevcut. Özgünlük dar mekanizmada sınanacak.')

s = Slide('Yeni yöntemi nasıl benchmark edeceğiz?', 'DENEY PLANI  /  ÖNERİ')
s.table(.6,1.57,[3.0,5.2,4.03],[('Kontrol','Değişen mekanizma','Başlıca ölçüt'),('Statik katı','Her aşama en sıkı izne bağlı','Fırsat kaybı'),('Statik gevşek','İzinler birleşik','Gerçek ihlal'),('Durumlu Greedy / DP','Aynı koşul + kapasite bilgisi','Optimalite / süre'),('PPO ceza / maske','Aynı gözlem, farklı denetim','Başarı / ihlal'),('Aşama + CPU yöntemi','Doğrulama, geçiş, kaynak rekabeti','Workflow başarısı, CPU, enerji'),('Çıkarıcı kontrolü','TF-IDF/E5/Qwen/insan referansı','Hata → yürütme etkisi')],.71,15)
s.footer('Aynı senaryolar, kaynaklar, seed ve gerçek gereksinimler; başarısız doğrulama ve yoğun yük dahil.')

s = Slide('Eksikler ve GPU gereksinimi')
s.table(.6,1.55,[5.7,2.4,4.13],[('İş','Makine','Tamamlama göstergesi'),('CPU tahsis fiziği + paylaşım','Ev / CPU','Kapasite korunumu'),('Koşullu sözleşme + durum makinesi','Ev / CPU','Geçiş ve maske testleri'),('Greedy / MILP-DP / küçük PPO','Ev / CPU','Ortak benchmark'),('İnsan referansı ve yeni veri pilotu','Ev / insan','A/B + hakem, bağımsız test'),('Yeni Qwen eğitimi ve inference','Quadro RTX 4000','Yeni şema ve maliyet ölçümü'),('Final deney ve makale','CPU + GPU','Çoklu seed / final sonuç')],.72,16)
s.footer('Mevcut Qwen tahminleri kayıtta. Yeni Qwen ağırlığına yalnız yeni şema ve canlı ölçüm aşamasında ihtiyaç var.')

s = Slide('Makale stratejisi ve danışman görüşmesi')
s.card(.6,1.62,6.02,3.7,'Bugünkü makale taslağı','İnsan referanslı Türkçe gereksinimler; ortak extractor/policy arayüzü; etkin karar girdisi eşdeğerliği; semantik fayda ve çıkarım maliyeti.\n\nBağımsız final test ile tamamlanacak.',size=18)
s.card(6.79,1.62,6.04,3.7,'Tezin seçilen ana yöntemi','Koşullu veri-durumu geçişi ve kaynak tahsisi prototipi. Ortak problemde güçlü yöntem kıyası.\n\nDanışmandan kapsam, etik/etiketleme, kabul ve yayın yeri görüşü.',AMBER,18)
s.footer('İlk prototip CPU’da; yeni LLM eğitimi fizik ve şema doğrulandıktan sonra.')

s = Slide('Kapanış: bugün hangi noktadayız?')
s.card(.6,1.7,3.98,3.35,'Kanıtlandı','Gereksinim bilgisi başarıyı artırıyor. Aynı etkin girdiler aynı karar sonuçlarına yol açıyor.',size=19)
s.card(4.73,1.7,3.98,3.35,'Açık','LLM ve PPO ek faydası; dinamik kaynak tahsisi; bağımsız insanlı test ve canlı maliyet.',AMBER,19)
s.card(8.86,1.7,3.97,3.35,'Yönümüz','Koşullu izinler + doğrulanmış veri durumu + dinamik CPU tahsisi. Güçlü rakipler ile sınama.',size=19)
s.text(.65,5.45,12.1,.7,'Hedef: tek savunulabilir tez hipotezi ve aynı deneylerden çıkan yayın.',24,NAVY,True)

s = Slide('Kaynaklar ve izlenebilir kanıtlar', 'EK  /  KAYNAKÇA')
s.text(.65,1.56,12.0,1.04,'Yakın literatür\nSTEPS 2606.09537 • LeDRL 2605.05727 • EdgeIntent 2609.22753 • COMLLM 2604.07148',17,NAVY,True)
s.text(.65,2.75,12.0,1.13,'Güncel yakın öncüller\nUGQP DOI: 10.1038/s41598-026-78117-w • Deadline-Aware 2612.17007 • Privacy-aware MARL 2611.25800',17,NAVY,True)
s.text(.65,4.04,12.0,1.03,'Yerel birincil kanıt\nSEMANTIC_PREFLIGHT_RESULTS_2026_12_02.md • OFFLOADING_PREFLIGHT_RESULTS_2026_12_02.md',16,NAVY,True)
s.text(.65,5.2,12.0,1.02,'Ayrıntılı çalışma notu\nCALISMAYI_HATIRLAMA_VE_DANISMAN_NOTU.md • veri manifestleri, CSV/JSON sonuçlar, literatür bağlantıları ve yöntem planı',16,NAVY,True)


def rels(items):
    return HEADER+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="{i}" Type="{t}" Target="{target}"/>' for i,t,target in items)+'</Relationships>'


def office_rel(name):
    return R+'/'+name


clr_map = 'accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"'
theme_colors = {'dk1':NAVY,'lt1':WHITE,'dk2':INK,'lt2':BG,'accent1':TEAL,'accent2':AMBER,'accent3':'527DA3','accent4':'7A919C','accent5':'A0C3C0','accent6':'DADFE4','hlink':'0067B0','folHlink':'6D4B8B'}
scheme = ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k,v in theme_colors.items())
font = '<a:latin typeface="Aptos"/><a:ea typeface=""/><a:cs typeface=""/>'
fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
line = '<a:ln w="9525" cap="flat" cmpd="sng" algn="ctr">'+fill+'<a:prstDash val="solid"/></a:ln>'
theme = HEADER+f'<a:theme xmlns:a="{A}" name="Thesis"><a:themeElements><a:clrScheme name="Thesis">{scheme}</a:clrScheme><a:fontScheme name="Aptos"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme><a:fmtScheme name="Thesis"><a:fillStyleLst>{fill*3}</a:fillStyleLst><a:lnStyleLst>{line*3}</a:lnStyleLst><a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>"*3}</a:effectStyleLst><a:bgFillStyleLst>{fill*3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>'
master = HEADER+f'<p:sldMaster {NS}><p:cSld name="Master"><p:spTree>{group_root()}</p:spTree></p:cSld><p:clrMap {clr_map}/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>'
layout = HEADER+f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{group_root()}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
slide_ids = ''.join(f'<p:sldId id="{256+i}" r:id="rId{i+2}"/>' for i in range(len(SLIDES)))
pres = HEADER+f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>{slide_ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="screen16x9"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle/></p:presentation>'
types = {'/ppt/presentation.xml':'presentation.main','/ppt/slideMasters/slideMaster1.xml':'slideMaster','/ppt/slideLayouts/slideLayout1.xml':'slideLayout'}
types.update({f'/ppt/slides/slide{i}.xml':'slide' for i in range(1,len(SLIDES)+1)})
ct = HEADER+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+''.join(f'<Override PartName="{part}" ContentType="application/vnd.openxmlformats-officedocument.presentationml.{kind}+xml"/>' for part,kind in types.items())+'<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>'
with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml',ct)
    z.writestr('_rels/.rels',rels([('rId1',office_rel('officeDocument'),'ppt/presentation.xml')]))
    z.writestr('ppt/presentation.xml',pres)
    z.writestr('ppt/_rels/presentation.xml.rels',rels([('rId1',office_rel('slideMaster'),'slideMasters/slideMaster1.xml')]+[(f'rId{i+1}',office_rel('slide'),f'slides/slide{i}.xml') for i in range(1,len(SLIDES)+1)]))
    z.writestr('ppt/slideMasters/slideMaster1.xml',master)
    z.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels',rels([('rId1',office_rel('slideLayout'),'../slideLayouts/slideLayout1.xml'),('rId2',office_rel('theme'),'../theme/theme1.xml')]))
    z.writestr('ppt/slideLayouts/slideLayout1.xml',layout)
    z.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels',rels([('rId1',office_rel('slideMaster'),'../slideMasters/slideMaster1.xml')]))
    z.writestr('ppt/theme/theme1.xml',theme)
    for i,slide in enumerate(SLIDES,1):
        z.writestr(f'ppt/slides/slide{i}.xml',slide.xml())
        z.writestr(f'ppt/slides/_rels/slide{i}.xml.rels',rels([('rId1',office_rel('slideLayout'),'../slideLayouts/slideLayout1.xml')]))

print(f'{OUT.name}: {len(SLIDES)} editable slides')
