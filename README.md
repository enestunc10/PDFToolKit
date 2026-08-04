# PDF Toolkit

Tamamen offline (internet baglantisi gerektirmeyen) calisan, masaustu tabanli kapsamli bir PDF islem araci. Python ve CustomTkinter ile gelistirilmis modern bir grafik arayuze sahiptir. Dosyalari surukle-birak yontemiyle kolayca isleme alabilirsiniz. Uygulama, kullanici gizliligini on planda tutar ve tamamen yerel calistigi icin hiçbir dosyayi dis sunuculara gondermez. Coklu dil (Turkce/Ingilizce) destegine sahiptir.

---

## Proje Hakkinda

PDF Toolkit, gunluk PDF islemlerini tek bir uygulamada birlestirmeyi amaclayan bir masaustu uygulamasidir. Birden fazla online arac veya farkli yazilim arasinda gecis yapmak yerine, PDF birlestirme, bolme, tablo cikarma, yapay zeka destekli ozetleme ve daha bircok islemi tek bir arayuzden gerceklestirebilirsiniz.

## Ozellikler

| Ozellik | Aciklama |
|---|---|
| PDF Birlestirme | Birden fazla PDF dosyasini tek bir dosyada birlestirme. |
| PDF Bolme | Sayfa araligina gore bolme veya her sayfayi ayri dosya olarak cikarma. |
| Sayfa Duzenleyici | PDF icindeki sayfalari manuel secme, dondurme, silme ve ayri PDF yapma. |
| Tablo Cikarma | PDF icindeki tablolari tespit edip Excel (.xlsx) formatinda kaydetme. |
| AI Ozetleme | LSA algoritmasi ile NLTK uzerinden PDF icerigini otomatik ozetleme. |
| Gorsel -> PDF | JPG, PNG, WebP vb. gorselleri tek bir PDF dosyasina donusturme. |
| PDF Sikistirma | Gereksiz nesneleri temizleyerek ve icerik sikistirarak dosya boyutunu kucultme. |
| Filigran Ekleme | Metin veya gorsel tabanli filigran (watermark) ekleme. |
| PDF Kilitleme | PDF dosyasina erisim icin parola belirleme. |
| PDF Kilit Acma | Parolasi bilinen bir PDF dosyasinin kilidini kalici olarak kaldirma. |
| Metadata | PDF hakkindaki meta verilerini (Yazar, Baslik vb.) goruntuleme ve duzenleme. |
| Coklu Dil | Tek tikla Turkce ve Ingilizce arayuz gecisi. |

---

## Teknik Yapi ve Mimari

Proje "Core" (Is mantigi) ve "UI" (Kullanici arayuzu) dahi olmak uzere moduler bir yapiyla kurgulanmistir:

- src/core/ : Her PDF islemi icin bagimsiz, tek amaca odaklanmis arka plan servislerini tutar. (Orn: pdf_merge.py, pdf_compressor.py)
- src/ui/ : Her modulum kendi ozel CustomTkinter bilesenini icerir. Uygulamanin sekme yonetimini saglar.
- src/utils/ : Uygulamanin geneline hizmet eden ceviriler (translations.py) gibi yardimci araclari barindirir.

### Kullanilan Teknolojiler

- Python & CustomTkinter: Temel dil ve modern arayuz motoru.
- TkinterDnD2: Ileri seviye surukle-birak olaylari.
- PyPDF2: PDF yapisal islemleri (birlestirme, kilit, bolme, metadata vb).
- pypdf: PDF sikistirma islemleri icin optimize edilmis islevler.
- pypdfium2: PDF sayfa onizleme rander islemleri.
- pdfplumber: Matematiksel tablo tespit ve veri cikarma.
- sumy & NLTK: Dogal dil isleme, metin tokenizasyon ve LSA algoritmasi.
- ReportLab & Pillow: Sifirdan PDF yazma, cizim katmanlari (filigran) ve gorsel rander.

### Guvenlik ve Tasarim Kararlari

- İzolasyon: Hicbir islem icin internet baglantisi gerekmez.
- Threading: Tum uzun veya kararli islemler (Worker sinifi) ayri task olarak asenkron sekilde kosar, UI kilitlenmez.
- Bellek Yonetimi: Gecici (temp) dosyalar context manager kullanilarak olusturulur ve islem sonrasi kalinti birakmadan RAM'den dusurulur.

---

## Kurulum

1. Depoyu Klonlayin:
   git clone https://github.com/enestunc10/PDFToolKit.git
   cd PDFToolKit

2. Sanal Ortam Olusturun (Onerilen):
   python -m venv venv
   # Windows icin: venv\Scripts\activate
   # macOS/Linux icin: source venv/bin/activate

3. Bagimliliklari Yukleyin:
   pip install -r requirements.txt

4. Uygulamayi Baslatin:
   python app.py

---

## Kullanim

Ayarlar:
- **Dil Degistirme**: Sol alt kosede "TR" ve "EN" butonlari ile Turkce/Ingilizce arasinda gecis yapabilirsiniz.
- **Tema Degistirme**: Tema butonu (Ay/Gunes simgesi) ile Koyu, Acik ve Sistem Temasi arasinda gecis yapabilirsiniz. Sistem Temasi varsayilan olarak gelir.

PDF Islemleri:
1. Sol kenar cubugundan yapmak istediginiz islemi secin (PDF Birlestir, Bol, vb.)
2. Sag taraftaki "Drop Zone" alanina PDF dosyanizi sureklin birakarak ekleyin veya "Gozat" butonuna tiklayarak dosya secin
3. Islem parametrelerini ayarlayin (ornegin, sayfa araligi, sikistirma orani, vb.)
4. "Islemi Baslat" veya ilgili islemi baslatma butonu ile islemi baslatın
5. Islem tamamlandiktan sonra dosyayi kaydetmek icin cikti konumunu secin

---

## Sorumluluk Reddi

### Türkçe

Bu uygulama "oldugu gibi" saglanmaktadir. Yazarlar, herhangi bir zararin (veri kaybi, isletme kesintisi, vb.) icin sorumluluk kabul etmezler.

- **Yedek Alın:** Onemli PDF dosyalarinin islenmesi oncesinde mutlaka yedeklerini alin.
- **Test Edin:** Onemli belgelerle calisma oncesinde uygulama davranisini test edin.
- **Gizlilik:** Uygulama tamamen offline calisir - hicbir dosya dis sunuculara gonderilmez.
- **Hata Riski:** PDF islemlerinde beklenmeyen sonuclar olusabilir - kritik belgeler icin uzman tarafından kontrol ettirilmesini oneririz.

### English

This application is provided "as is". Authors accept no responsibility for any damages (data loss, service interruption, etc.).

- **Backup Your Files:** Always backup important PDF files before processing.
- **Test First:** Test application behavior on non-critical documents before working with important ones.
- **Privacy:** Application runs completely offline - no files are sent to external servers.
- **Error Risk:** Unexpected results may occur during PDF processing - we recommend expert review for critical documents.

---

## Lisans

### Türkçe

Bu proje GNU AGPL v3 lisansi altinda acik kaynakli olarak dagitilmaktadir. Uygulamayi "oldugu gibi", bir guvence beklenmeksizin kullanabilirsiniz. Detayli bilgi icin repositordaki LICENSE dosyasini inceleyebilirsiniz.

### English

This project is distributed under the GNU Affero General Public License v3 (AGPL-3.0) as open source software. You can use the application "as is" without any warranty. For detailed information, please check the LICENSE file in the repository.
