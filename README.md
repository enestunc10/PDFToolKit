# PDF Toolkit

Tamamen offline (internet bağlantısı gerektirmeyen) çalışan, masaüstü tabanlı kapsamlı bir PDF işleme aracı. Python ve PyWebView ile geliştirilmiş, minimalist web tabanlı bir arayüze sahiptir. Dosyaları sürükle-bırak yöntemiyle kolayca işleme alabilirsiniz. Uygulama, kullanıcı gizliliğini ön planda tutar ve tamamen yerel çalıştığı için hiçbir dosyayı dış sunuculara göndermez. Türkçe ve İngilizce dil desteğine sahiptir.

---

## Proje Hakkında

PDF Toolkit, günlük PDF işlemlerini tek bir uygulamada birleştirmeyi amaçlayan bir masaüstü uygulamasıdır. Birden fazla online araç veya farklı yazılım arasında geçiş yapmak yerine; PDF birleştirme, bölme, sayfa düzenleme, tablo çıkarma, sıkıştırma, filigran ekleme ve meta veri işlemlerini tek bir arayüzden gerçekleştirebilirsiniz.

## Özellikler

| Özellik | Açıklama |
|---|---|
| PDF Birleştirme | Birden fazla PDF dosyasını tek bir dosyada birleştirme. |
| PDF Bölme | Sayfa aralığına göre bölme, sayfa bloklarına ayırma, farklı aralıkları ayrı dosyalara çıkarma, eşit parçaya bölme veya her sayfayı ayrı dosya olarak çıkarma. |
| Sayfa Düzenleyici | Sayfaları sürükle-bırak ile yeniden sıralama, döndürme, silme ve seçili sayfaları ayrı PDF olarak çıkarma. |
| Tablo Çıkarma | PDF içindeki tabloları tespit edip Excel (.xlsx) formatında kaydetme. |
| Görüntüyü PDF Yap | JPG, PNG, WebP vb. görselleri tek bir PDF dosyasına dönüştürme. |
| PDF Sıkıştırma | Gereksiz nesneleri temizleyerek ve içeriği sıkıştırarak dosya boyutunu küçültme. |
| Filigran Ekleme | Metin veya görsel tabanlı filigran (watermark) ekleme; merkez/kiremit yerleşimi, boyut, renk, opaklık ve açı ayarı. |
| Meta Veri | PDF hakkındaki meta verileri (Başlık, Yazar, Konu, Anahtar Kelimeler, Oluşturan vb.) görüntüleme, düzenleme ve temizleme. |
| Çoklu Dil | Tek tıkla Türkçe ve İngilizce arayüz geçişi. |

---

## Teknik Yapı ve Mimari

Proje, iş mantığı ("core") ve arayüz ("web") olmak üzere modüler bir yapıyla kurgulanmıştır:

- `app.py` : Uygulamanın giriş noktası. PyWebView ile offline masaüstü penceresini oluşturur ve `web/index.html` arayüzünü yükler.
- `src/core/` : Tüm PDF işlemlerini yürüten arka plan katmanı. Çekirdek, tek geçişli işlem motoru `document_engine.py` (birleştirme, bölme, sayfa dönüşümleri, sıkıştırma, filigran, meta veri politikaları) ve tek amaca odaklanmış delegasyon modüllerini içerir (`pdf_merge.py`, `pdf_split.py`, `pdf_page_editor.py`, `pdf_compressor.py`, `pdf_watermark.py`, `pdf_metadata.py`, `table_extractor.py`, `img_to_pdf.py`).
- `src/core/safety.py` : Kullanıcı dosyaları için ortak güvenlik sınırları ve doğrulayıcılar (dosya boyutu, sayfa sayısı, görsel piksel limitleri, yol temizleme, şifreli/okunamayan PDF kontrolü, elektronik tablo formül enjeksiyonu koruması).
- `src/bridge/app_api.py` : `BridgeAPI` — JavaScript ile Python arasındaki yerel IPC köprüsü. Tarayıcı tarafından `window.pywebview.api` üzerinden çağrılır; bir REST sunucusu veya HTTP uç noktası değildir.
- `src/utils/translations.py` : Türkçe/İngilizce çeviri yöneticisi.
- `web/` : Zengin istemci arayüzü (`index.html`, `css/styles.css`, `js/api.js`, `js/i18n.js`, `js/app.js`).

### Kullanılan Teknolojiler

- **Python & PyWebView**: Temel dil ve masaüstü pencere/yerel arayüz motoru.
- **pypdf**: PDF yapısal işlemleri (birleştirme, bölme, meta veri, sıkıştırma vb.).
- **pypdfium2**: PDF sayfa önizleme (thumbnail) işleme.
- **pdfplumber + pandas + openpyxl**: Matematiksel tablo tespiti ve Excel (.xlsx) çıktısı.
- **Pillow**: Görsel yükleme/işleme (görüntüden PDF dönüşümü).
- **ReportLab**: Filigran ve PDF yazım/sketch katmanları.

### Güvenlik ve Tasarım Kararları

- **İzolasyon:** Hiçbir işlem için internet bağlantısı gerekmez; arayüz yalnızca yerel kaynakları kullanır (`src/core/fonts/` içindeki DejaVu fontu dahil) ve hiçbir dış istek yapmaz. Hiçbir dosya dış sunuculara gönderilmez.
- **Girdi Sınırları (`safety.py`):** Maksimum PDF boyutu (250 MB), sayfa sayısı (1000), önizleme sayfası (500), görsel sayısı/piksel limitleri gibi kısıtlar aşırı kaynak kullanımını engeller.
- **Şifreli/Okunamayan Dosyalar:** Parola korumalı veya bozuk PDF'ler, ham bir pypdf hatası sızdırılmadan güvenli ve anlaşılır bir mesajla reddedilir.
- **Elektronik Tablo Güvenliği:** Excel'e çıkarılan hücreler formül/CSV enjeksiyonuna (ör. `=`, `+`, `-` ile başlayan formüller) karşı temizlenir.
- **Atomik Yazma:** Çıktılar geçici bir dosyaya yazılıp başarı durumunda değiştirilir; başarısız bir yazma mevcut dosyayı asla bozmaz.

---

## Kurulum

1. Depoyu Klonlayın:
   ```bash
   git clone https://github.com/enestunc10/PDFToolKit.git
   cd PDFToolKit
   ```

2. Sanal Ortam Oluşturun (Önerilen):
   ```bash
   python -m venv venv
   # Windows için: venv\Scripts\activate
   # macOS/Linux için: source venv/bin/activate
   ```

3. Bağımlılıkları Yükleyin:
   ```bash
   pip install -r requirements.txt
   ```

4. Uygulamayı Başlatın:
   ```bash
   python app.py
   ```

---

## Kullanım

Dil Değiştirme:
- Sol kenar çubuğunun altındaki **TR / EN** butonları ile Türkçe/İngilizce arasında geçiş yapabilirsiniz.

PDF İşlemleri:
1. Sol kenar çubuğundan yapmak istediğiniz işlemi seçin (PDF Birleştir, Böl, Sayfa Düzenleyici, Görüntüyü PDF Yap, Tablo Çıkarma, Sıkıştır, Filigran, Meta Veri).
2. Dosyalarınızı ilgili alana sürükleyip bırakarak ekleyin veya "Gözat" butonuna tıklayarak dosya seçin.
3. İşlem parametrelerini ayarlayın (örneğin, sayfa aralığı, bölme yöntemi, sıkıştırma seviyesi, filigran metni/görseli).
4. İşlemi başlatın ve tamamlandıktan sonra çıktı konumunu seçin.

---

## Sorumluluk Reddi

Bu uygulama "olduğu gibi" sağlanmaktadır. Yazarlar, herhangi bir zararın (veri kaybı, işletme kesintisi vb.) sorumluluğunu kabul etmezler.

- **Yedek Alın:** Önemli PDF dosyalarının işlenmesinden önce mutlaka yedeklerini alın.
- **Test Edin:** Önemli belgelerle çalışmadan önce uygulama davranışını test edin.
- **Gizlilik:** Uygulama tamamen offline çalışır; hiçbir dosya dış sunuculara gönderilmez.
- **Hata Riski:** PDF işlemlerinde beklenmeyen sonuçlar oluşabilir; kritik belgeler için uzman tarafından kontrol ettirilmesini öneririz.

---

## Lisans

Bu proje [GNU Affero Genel Kamu Lisansı v3 (AGPL-3.0)](https://www.gnu.org/licenses/agpl-3.0.html) altında açık kaynak olarak dağıtılmaktadır. Uygulamayı "olduğu gibi", bir garanti beklenmeksizin kullanabilirsiniz. Detaylı bilgi için depodaki LICENSE dosyasını inceleyebilirsiniz.
