# PDF Toolkit

Tamamen offline (internet bağlantısı gerektirmeyen) calisan, masaustu tabanli kapsamli bir PDF islem araci. Python ve CustomTkinter ile gelistirilmis modern bir grafik arayuze sahiptir. Dosyalari surekle-birak yontemiyle kolayca isleme alabilirsiniz.

---

## Proje Hakkinda

PDF Toolkit, gunluk PDF islemlerini tek bir uygulamada birlestirmeyi amaclayan bir masaustu uygulamasidir. Birden fazla online arac veya farkli yazilim arasinda gecis yapmak yerine, PDF birlestirme, bolme, OCR, tablo cikarma, yapay zeka destekli ozetleme ve daha bircok islemi tek bir arayuzden gerceklestirebilirsiniz.

Uygulama tamamen yerel calisir; dosyalariniz hicbir sunucuya gonderilmez.

---

## Ozellikler

| Ozellik | Aciklama |
|---|---|
| **PDF Birlestirme** | Birden fazla PDF dosyasini tek bir dosyada birlestirme |
| **PDF Bolme** | Sayfa araligina gore bolme veya her sayfayi ayri dosya olarak cikarma |
| **OCR (Metin Tanima)** | PDF ve gorsel dosyalardan metin cikarma. Turkce, Ingilizce ve coklu dil destegi |
| **Tablo Cikarma** | PDF icindeki tablolari tespit edip Excel (.xlsx) formatinda kaydetme |
| **Yapay Zeka Ozet** | LSA algoritmasi ile PDF iceriginin otomatik ozetlenmesi (kisa / orta / detayli) |
| **Gorsel -> PDF** | JPG, PNG, WebP, BMP, TIFF formatindaki gorselleri tek bir PDF dosyasina donusturme |
| **PDF Sikistirma** | Kullanilmayan nesneleri temizleyerek dosya boyutunu kucultme |
| **Filigran Ekleme** | Metin veya gorsel tabanli filigran ekleme. Renk, boyut, saydamlik ve aci ayarlari |
| **PDF Kilitleme** | PDF dosyasini sifre ile sifreleme |
| **PDF Kilit Acma** | Sifreli PDF dosyasinin kilidini acma |
| **Metadata Goruntuleme** | PDF dosyasinin meta verilerini inceleme |
| **Sayfa Duzenleyici** | Sayfalari dondurme, silme, secme ve ayri bir PDF olarak cikarma |

---

## Teknik Yapi

### Mimari

Proje iki ana katmandan olusur:

- **`src/core/`** -- Is mantigi katmani. Her PDF islemi icin bagimsiz bir modul icerir:
  - `pdf_merge.py` -- Birlestirme
  - `pdf_split.py` -- Bolme
  - `summarize.py` -- LSA tabanli ozetleme (sumy kutuphanesi)
  - `table_extractor.py` -- Tablo cikarma (pdfplumber)
  - `img_to_pdf.py` -- Gorsel donusturme
  - `pdf_compressor.py` -- Sikistirma
  - `pdf_watermark.py` -- Filigran olusturma (ReportLab)
  - `pdf_lock.py` / `pdf_unlock.py` -- Sifreleme / sifre kaldirma
  - `pdf_page_editor.py` -- Sayfa dondurme, silme, cikarma
  - `worker.py` -- Arka plan is parcacigi yonetimi (threading)

- **`src/ui/`** -- Kullanici arayuzu katmani. Her ozellik icin ayri bir UI modulu:
  - `main_window.py` -- Ana pencere, kenar cubugu navigasyonu, tema degistirme
  - `merge_ui.py`, `split_ui.py`, `ocr_ui.py`, `table_ui.py`, `summary_ui.py`, `img2pdf_ui.py`, `watermark_ui.py`, `lock_ui.py`, `unlock_ui.py`, `page_editor_ui.py`
  - `drop_zone_widget.py` -- Yeniden kullanilabilir surekle-birak bileseni

### Kullanilan Teknolojiler

| Teknoloji | Kullanim Alani |
|---|---|
| **Python** | Ana programlama dili |
| **CustomTkinter** | Modern gorunumlu masaustu arayuz |
| **TkinterDnD2** | Surekle-birak (drag & drop) destegi |
| **PyPDF2** | PDF okuma, yazma, birlestirme, bolme, sifreleme |
| **pypdfium2** | PDF sayfa goruntuleme |
| **pdfplumber** | Tablo tespit ve cikarma |
| **Tesseract OCR (pytesseract)** | Optik karakter tanima |
| **sumy + NLTK** | Dogal dil isleme ve metin ozetleme (LSA) |
| **ReportLab** | Filigran PDF olusturma |
| **Pillow** | Gorsel isleme ve donusturme |
| **pandas + openpyxl** | Tablo verilerini Excel formatinda kaydetme |

### Tasarim Kararlari

- **Tamamen Offline:** Hicbir islem icin internet baglantisi gerekmez. Kullanici verileri yerel makinede kalir.
- **Modular Yapi:** Is mantigi (`core`) ve arayuz (`ui`) katmanlari birbirinden ayrilmistir. Her ozellik bagimsiz bir modul olarak gelistirilmistir.
- **Lazy Loading:** Arayuz sayfalari yalnizca kullanici ilgili sekmeye tikladiginda yuklenir. Bu sayede uygulama hizli baslar.
- **Arka Plan Is Parcaciklari:** Uzun suren islemler (OCR, ozetleme vb.) `Worker` sinifi araciligiyla ayri thread'lerde calisir. Arayuz donmaz.
- **Surekle-Birak:** Dosya secimi icin ortak bir `DropZoneWidget` bileseni kullanilir. Tum modullerde tutarli bir kullanici deneyimi saglar.

---

## Kurulum

### Gereksinimler

- Python 3.8 veya ustu
- Tesseract OCR (yalnizca OCR ozelligi icin)

### Adimlar

1. **Depoyu klonlayin:**

```bash
git clone https://github.com/enestunc10/PDFToolKit.git
cd PDFToolKit
```

2. **Sanal ortam olusturun (onerilen):**

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

3. **Bagimliliklari yukleyin:**

```bash
pip install -r requirements.txt
```

4. **Tesseract OCR yukleyin (istege bagli -- yalnizca OCR icin):**

- **Windows:** [Tesseract indirme sayfasi](https://github.com/UB-Mannheim/tesseract/wiki) uzerinden yukleyip PATH'e ekleyin.
- **macOS:** `brew install tesseract`
- **Linux (Debian/Ubuntu):** `sudo apt install tesseract-ocr`

   Turkce dil paketi icin ek olarak:
   ```bash
   # Linux
   sudo apt install tesseract-ocr-tur

   # macOS
   brew install tesseract-lang
   ```

5. **Uygulamayi calistirin:**

```bash
python app.py
```

---

## Kullanim

Uygulama baslatildiginda koyu temali bir arayuz acilir. Sol kenar cubugundaki navigasyon menusunden istediginiz islemi secin:

1. Ilgili sekmeye tiklayin (ornegin "Merge PDF").
2. Dosyanizi surekle-birak alani uzerine birakin veya tiklayarak secin.
3. Gerekli ayarlari yapin (sayfa araligi, dil, ozet uzunlugu vb.).
4. Islem butonuna tiklayin.
5. Cikti dosyasinin kaydedilecegi konumu secin.

Tema degistirmek icin kenar cubugundaki "Toggle Theme" butonunu kullanabilirsiniz.

---

## Proje Yapisi

```
PDFToolKit/
├── app.py                   # Uygulama giris noktasi
├── requirements.txt         # Python bagimliliklari
├── src/
│   ├── core/                # Is mantigi modulleri
│   │   ├── pdf_merge.py
│   │   ├── pdf_split.py
│   │   ├── summarize.py
│   │   ├── table_extractor.py
│   │   ├── img_to_pdf.py
│   │   ├── pdf_compressor.py
│   │   ├── pdf_watermark.py
│   │   ├── pdf_lock.py
│   │   ├── pdf_unlock.py
│   │   ├── pdf_page_editor.py
│   │   └── worker.py
│   └── ui/                  # Arayuz modulleri
│       ├── main_window.py
│       ├── merge_ui.py
│       ├── split_ui.py
│       ├── ocr_ui.py
│       ├── table_ui.py
│       ├── summary_ui.py
│       ├── img2pdf_ui.py
│       ├── watermark_ui.py
│       ├── lock_ui.py
│       ├── unlock_ui.py
│       ├── page_editor_ui.py
│       └── drop_zone_widget.py
├── test_all_modules.py      # Modul import testleri
├── test_functional.py       # Fonksiyonel testler
└── test_watermark.py        # Filigran testleri
```

---

## Testler

Proje iki test dosyasi icerir:

```bash
# Tum modullerin import edilebilirligini test eder
python test_all_modules.py

# Fonksiyonel testleri calistirir (gercek PDF islemleri)
python test_functional.py
```

---
