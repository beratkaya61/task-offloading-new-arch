# Makale taslağı — önceki atomik prototip (25.12.2026)

**30.12.2026 güncel makale girdisi:** [Danışman anlatımı ve deney tabloları](../BENIM_AGZIMDAN_TEZ_ANLATIMI.md), [güncel framework mimarisi (PDF)](../../advisor_assets/mec_semantik_mimari.pdf) ve [aktif görev listesi](../../QUADRO_NIHAI_GOREV_LISTESI.md). Bu klasördeki `main.tex`, `main.pdf` ve `figures/framework.pdf`, 2 Aralık atomik offloading sonuçları üzerinden oluşturulan tarihsel taslağa aittir. Yeni method ve results bölümleri nihai deney kanıtlarıyla güncellenecek.

`main.tex` mevcut çalışmanın İngilizce akademik makale taslağıdır. Hedef dergi henüz belirlenmediği için genel `article` sınıfı kullanılmıştır. Kaynakça `references.bib`, İngilizce mimari çizimi `figures/framework.pdf` içindedir. ZIP dosyası Overleaf'e tek proje olarak yüklenebilir. Yerel TeX ortamında `pdflatex main`, `bibtex main`, iki kez `pdflatex main` komutlarıyla derlenebilir.

2 Aralık 2026 sonuçları geliştirme bulgusu olarak yazıldı. 25 Aralık literatür taraması dahil edildi. Koşullu veri durumu ve dinamik CPU tahsisi önerisi gelecek çalışma bölümündedir. Yazar adları, kurum, etik/izin açıklamaları, veri erişim adresi ve hedef yayın biçimi gönderim öncesinde tamamlanmalıdır. Bağımsız insan referanslı test ve tez kapsamındaki kaynak tahsisi deneyleri tamamlanınca sonuç/method bölümleri güncellenmelidir.

Bu bilgisayarda Tectonic ile PDF derlemesi ve VS Code LaTeX Workshop önizlemesi doğrulanmıştır. `main.pdf` derlenmiş makaledir. VS Code'da `main.tex` açıkken `Ctrl+Alt+B` ile derleme, `Ctrl+Alt+V` ile PDF önizlemesi açılır. İlk kurulumdaki paketler yerel önbelleğe alınmıştır.

Quadro bilgisayarına geçerken VS Code'un yerel ayarları ve Tectonic kurulumu ayrıca kontrol edilir. Tectonic kuruluysa bu klasörde `tectonic --synctex --keep-logs main.tex` komutu kaynakçayı da işleyerek PDF üretir. LaTeX Workshop'un derleme tarifi `tectonic` olarak seçilir ve derleyicinin yolu o makinedeki kuruluma göre ayarlanır. Mevcut PDF doğrudan açılabilir.
