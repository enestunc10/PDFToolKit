"""
Localization/Translation Manager
"""

import json
import os

class Translator:
    def __init__(self):
        self.current_lang = "tr"
        self.strings = {
            "tr": {
                # ── Sidebar ──
                "nav_merge": "📄 PDF Birleştir",
                "nav_split": "✂ PDF Böl",
                "nav_table": "📊 Tablo Çıkarma",
                "nav_summary": "📝 AI Özet",
                "nav_img2pdf": "🖼 Görüntüyü PDF Yap",
                "nav_compress": "📉 PDF Sıkıştır",
                "nav_watermark": "💧 Filigran (Watermark)",
                "nav_lock": "🔒 PDF Şifrele",
                "nav_unlock": "🔓 PDF Şifre Çöz",
                "nav_metadata": "📋 Meta Veri",
                "nav_page_editor": "📑 Sayfa Düzenleyici",
                "toggle_theme": "🌓 Tema Değiştir",

                # ── Common ──
                "warning": "Uyarı",
                "error": "Hata",
                "success": "Başarılı",
                "info": "Bilgi",
                "processing": "İşleniyor...",
                "select_file_first": "Lütfen önce bir dosya seçin.",
                "error_occurred": "Bir hata oluştu:\n{}",
                "pdf_files": "PDF dosyaları (.pdf)",
                "confirmation": "Onay",

                # ── Drop Zone ──
                "dz_drag_drop": "Dosyayı sürükleyip bırakın",
                "dz_or_click": "veya tıklayın / gözat",
                "dz_browse": "Gözat",
                "dz_accepted": "Kabul edilen: {}",
                "dz_close_file": "❌ Dosyayı Kapat",
                "dz_drop_here": "Dosyayı bırakın!",
                "dz_invalid_type": "⚠️ Geçersiz dosya türü!",
                "dz_files_selected": "{} dosya seçildi",
                "dz_select_file": "Dosya Seç",

                # ── Merge ──
                "merge_title": "📄 PDF Birleştir",
                "merge_selected_files": "Seçilen Dosyalar:",
                "merge_remove_selected": "🗑️ Seçileni Kaldır",
                "merge_clear_all": "🧹 Tümünü Temizle",
                "merge_btn": "📄 PDF'leri Birleştir",
                "merge_warning_min2": "Birleştirmek için en az 2 dosya seçmelisiniz.",
                "merge_save_title": "Birleştirilmiş PDF'i Kaydet",
                "merge_success": "PDF'ler başarıyla birleştirildi!\n\nKaydedilen: {}",
                "merge_failed": "PDF birleştirme işlemi başarısız oldu.",

                # ── Split ──
                "split_title": "✂️ PDF Böl",
                "split_close_file": "✖ Dosyayı Kapat",
                "split_loading": "Sayfalar Yükleniyor...",
                "split_extract_all": "Tüm sayfaları çıkar",
                "split_select_ranges": "Aralık seç",
                "split_range_placeholder": "örn: 1-5, 8, 11-13",
                "split_btn": "✂️ PDF'i Böl",
                "split_select_page": "Lütfen işlem için en az bir sayfa seçin.",
                "split_output_folder": "Çıktı Klasörünü Seçin",
                "split_success": "PDF başarıyla bölündü!\n\nÇıktı klasörü: {}",
                "split_failed": "PDF bölme işlemi başarısız oldu.",
                "split_page_load_error": "PDF yüklenirken hata oluştu: {}",

                # ── Table ──
                "table_title": "📊 Tablo Çıkarma (Excel'e)",
                "table_pages": "Sayfalar:",
                "table_pages_placeholder": "örn: 1, 3-5, all",
                "table_extract_btn": "📊 Tabloları Çıkar",
                "table_extracting": "Çıkarılıyor...",
                "table_in_progress": "Tablolar çıkarılıyor, lütfen bekleyin...",
                "table_success": "{} tablo başarıyla çıkarıldı!",
                "table_no_tables": "PDF'de tablo bulunamadı.",
                "table_output_folder": "Çıktı Klasörünü Seçin",

                # ── Summary ──
                "summary_title": "📝 AI Özet",
                "summary_length": "Özet Uzunluğu:",
                "summary_generate": "📝 Özet Oluştur",
                "summary_save": "💾 Kaydet",
                "summary_output": "Özet Çıktısı:",
                "summary_generating": "Özet oluşturuluyor, lütfen bekleyin...\n(İlk seferde kaynaklar indiriliyor olabilir)",
                "summary_save_title": "Özeti Kaydet",
                "summary_saved": "Özet kaydedildi:\n{}",
                "summary_save_error": "Kaydetme hatası:\n{}",

                # ── Image to PDF ──
                "img2pdf_title": "🖼️ Görüntüyü PDF Yap",
                "img2pdf_file_types": "Resim dosyaları (.jpg, .png, .webp)",
                "img2pdf_selected": "Seçilen Resimler:",
                "img2pdf_page_size": "Sayfa Boyutu:",
                "img2pdf_up": "⬆️ Yukarı",
                "img2pdf_down": "⬇️ Aşağı",
                "img2pdf_remove": "🗑️ Kaldır",
                "img2pdf_clear": "🧹 Temizle",
                "img2pdf_convert": "🖼️ PDF'e Dönüştür",
                "img2pdf_warning": "Lütfen en az bir resim seçin.",
                "img2pdf_save_title": "PDF'i Kaydet",
                "img2pdf_converting": "Dönüştürülüyor...",
                "img2pdf_success": "Resimler PDF'e dönüştürüldü!\n\nKaydedilen: {}",
                "img2pdf_failed": "Dönüştürme başarısız oldu.",

                # ── Compress ──
                "compress_title": "📉 PDF Sıkıştırma",
                "compress_drop": "PDF dosyaları (.pdf)",
                "compress_btn": "📉 Sıkıştır ve Kaydet",
                "compress_low": "Düşük (Daha küçük dosya)",
                "compress_mid": "Orta (Önerilen)",
                "compress_high": "Yüksek (Daha yüksek kalite)",
                "compress_gray": "Siyah Beyaz (Daha Fazla Sıkıştırma)",
                "compressing": "Sıkıştırılıyor...",
                "compress_success": "PDF sıkıştırıldı!\n\nKaydedilen: {}",
                "compress_save_title": "Sıkıştırılmış PDF'i Kaydet",
                "compress_failed": "Sıkıştırma başarısız oldu.",

                # ── Watermark ──
                "wm_title": "💧 PDF Filigran Ekle",
                "wm_text_tab": "Metin Filigranı",
                "wm_text_label": "Filigran Metni:",
                "wm_default_text": "GİZLİ",
                "wm_font_size": "Yazı Boyutu:",
                "wm_color": "Renk:",
                "wm_image_tab": "Resim Filigranı",
                "wm_select_image": "📁 Resim Seç...",
                "wm_no_image": "Resim seçilmedi",
                "wm_opacity": "Şeffaflık:",
                "wm_rotation": "Döndürme:",
                "wm_apply_btn": "💧 Filigran Ekle ve Kaydet",
                "wm_pick_color": "Renk Seç",
                "wm_select_image_title": "Resim Seç",
                "wm_save_title": "Filigranlı PDF'i Kaydet",
                "wm_success": "Filigran eklendi!\n\nKaydedilen: {}",
                "wm_select_image_warning": "Lütfen bir resim seçin.",

                # ── Lock ──
                "lock_title": "🔒 PDF Şifrele (Parola Koruması)",
                "lock_password": "Şifre:",
                "lock_password_placeholder": "Şifre girin...",
                "lock_show_password": "Şifreyi Göster",
                "lock_btn": "🔒 PDF'i Kilitle",
                "lock_enter_password": "Lütfen bir şifre girin.",
                "lock_success": "PDF başarıyla şifrelendi!\n\nKaydedilen: {}",

                # ── Unlock ──
                "unlock_title": "🔓 PDF Şifre Çöz (Parola Kaldır)",
                "unlock_file_type": "Kilitli PDF (.pdf)",
                "unlock_current_password": "Mevcut Şifre:",
                "unlock_password_placeholder": "Mevcut şifreyi girin...",
                "unlock_show_password": "Şifreyi Göster",
                "unlock_btn": "🔓 PDF Kilidini Aç",
                "unlock_enter_password": "Lütfen mevcut şifreyi girin.",
                "unlock_success": "PDF kilidi kaldırıldı!\n\nKaydedilen: {}",

                # ── Metadata ──
                "meta_title": "📋 PDF Metadata",
                "meta_pdf_info": "PDF Bilgileri",
                "meta_page_count": "Sayfa Sayısı:",
                "meta_file_size": "Dosya Boyutu:",
                "meta_encrypted": "Şifreli:",
                "meta_yes": "Evet",
                "meta_no": "Hayır",
                "meta_edit": "Metadata Düzenle",
                "meta_doc_title": "Başlık:",
                "meta_doc_title_placeholder": "Belge başlığı...",
                "meta_author": "Yazar:",
                "meta_author_placeholder": "Yazar adı...",
                "meta_subject": "Konu:",
                "meta_subject_placeholder": "Konu...",
                "meta_keywords": "Anahtar Kelimeler:",
                "meta_keywords_placeholder": "Virgülle ayırın...",
                "meta_creator_placeholder": "Oluşturan uygulama...",
                "meta_creation_date": "Oluşturma Tarihi:",
                "meta_mod_date": "Değiştirme Tarihi:",
                "meta_refresh": "🔄 Yenile",
                "meta_clear": "🗑️ Metadata Temizle",
                "meta_save_changes": "💾 Değişiklikleri Kaydet",
                "meta_load_error": "Metadata yükleme hatası:\n{}",
                "meta_refreshed": "Metadata yenilendi!",
                "meta_updated": "Metadata başarıyla güncellendi!",
                "meta_save_error": "Metadata kaydetme hatası:\n{}",
                "meta_clear_confirm": "Tüm metadata'yı silmek istediğinizden emin misiniz?",
                "meta_cleared": "Metadata temizlendi!",
                "meta_clear_error": "Metadata temizleme hatası:\n{}",

                # ── Page Editor ──
                "pe_title": "📑 Sayfa Düzenleyici",
                "pe_close_file": "✖ Dosyayı Kapat",
                "pe_all_pages": "Tüm Sayfalar",
                "pe_save": "💾 Kaydet",
                "pe_reset": "🔄 Sıfırla",
                "pe_extract": "📤 Seçilenleri Çıkar",
                "pe_loading": "Sayfalar yükleniyor...",
                "pe_loaded": "Durum: Toplam {} sayfa yüklendi",
                "pe_rotated": "{} sayfa döndürüldü",
                "pe_to_delete": "{} sayfa silinecek",
                "pe_no_changes": "Kaydedilecek değişiklik yok.",
                "pe_save_title": "Düzenlenmiş PDF'i Kaydet",
                "pe_saving": "Kaydediliyor...",
                "pe_success": "PDF düzenlendi!\n\nKaydedilen: {}",
                "pe_select_pages": "Lütfen çıkarmak istediğiniz sayfaları seçin.",
                "pe_extract_title": "Çıkarılan Sayfaları Kaydet",
                "pe_extracted": "{} sayfa çıkarıldı!\n\nKaydedilen: {}",
                "pe_page": "Sayfa {}",
                "pe_load_error": "PDF yüklenirken hata oluştu: {}",
            },
            "en": {
                # ── Sidebar ──
                "nav_merge": "📄 Merge PDF",
                "nav_split": "✂ Split PDF",
                "nav_table": "📊 Extract Table",
                "nav_summary": "📝 AI Summary",
                "nav_img2pdf": "🖼 Image to PDF",
                "nav_compress": "📉 Compress PDF",
                "nav_watermark": "💧 Watermark",
                "nav_lock": "🔒 Lock PDF",
                "nav_unlock": "🔓 Unlock PDF",
                "nav_metadata": "📋 Metadata",
                "nav_page_editor": "📑 Page Editor",
                "toggle_theme": "🌓 Toggle Theme",

                # ── Common ──
                "warning": "Warning",
                "error": "Error",
                "success": "Success",
                "info": "Info",
                "processing": "Processing...",
                "select_file_first": "Please select a file first.",
                "error_occurred": "An error occurred:\n{}",
                "pdf_files": "PDF files (.pdf)",
                "confirmation": "Confirmation",

                # ── Drop Zone ──
                "dz_drag_drop": "Drag and drop file here",
                "dz_or_click": "or click / browse",
                "dz_browse": "Browse",
                "dz_accepted": "Accepted: {}",
                "dz_close_file": "❌ Close File",
                "dz_drop_here": "Drop file here!",
                "dz_invalid_type": "⚠️ Invalid file type!",
                "dz_files_selected": "{} files selected",
                "dz_select_file": "Select File",

                # ── Merge ──
                "merge_title": "📄 Merge PDFs",
                "merge_selected_files": "Selected Files:",
                "merge_remove_selected": "🗑️ Remove Selected",
                "merge_clear_all": "🧹 Clear All",
                "merge_btn": "📄 Merge PDFs",
                "merge_warning_min2": "Select at least 2 files to merge.",
                "merge_save_title": "Save Merged PDF",
                "merge_success": "PDFs merged successfully!\n\nSaved to: {}",
                "merge_failed": "PDF merge operation failed.",

                # ── Split ──
                "split_title": "✂️ Split PDF",
                "split_close_file": "✖ Close File",
                "split_loading": "Loading Pages...",
                "split_extract_all": "Extract all pages",
                "split_select_ranges": "Select ranges",
                "split_range_placeholder": "e.g., 1-5, 8, 11-13",
                "split_btn": "✂️ Split PDF",
                "split_select_page": "Please select at least one page.",
                "split_output_folder": "Select Output Folder",
                "split_success": "PDF split successfully!\n\nOutput folder: {}",
                "split_failed": "PDF split operation failed.",
                "split_page_load_error": "Error loading PDF: {}",

                # ── Table ──
                "table_title": "📊 Table Extraction (to Excel)",
                "table_pages": "Pages:",
                "table_pages_placeholder": "e.g., 1, 3-5, all",
                "table_extract_btn": "📊 Extract Tables",
                "table_extracting": "Extracting...",
                "table_in_progress": "Extracting tables, please wait...",
                "table_success": "{} tables extracted successfully!",
                "table_no_tables": "No tables found in PDF.",
                "table_output_folder": "Select Output Folder",

                # ── Summary ──
                "summary_title": "📝 AI Summary",
                "summary_length": "Summary Length:",
                "summary_generate": "📝 Generate Summary",
                "summary_save": "💾 Save",
                "summary_output": "Summary Output:",
                "summary_generating": "Generating summary, please wait...\n(Resources may be downloading on first run)",
                "summary_save_title": "Save Summary",
                "summary_saved": "Summary saved:\n{}",
                "summary_save_error": "Save error:\n{}",

                # ── Image to PDF ──
                "img2pdf_title": "🖼️ Image to PDF",
                "img2pdf_file_types": "Image files (.jpg, .png, .webp)",
                "img2pdf_selected": "Selected Images:",
                "img2pdf_page_size": "Page Size:",
                "img2pdf_up": "⬆️ Up",
                "img2pdf_down": "⬇️ Down",
                "img2pdf_remove": "🗑️ Remove",
                "img2pdf_clear": "🧹 Clear",
                "img2pdf_convert": "🖼️ Convert to PDF",
                "img2pdf_warning": "Please select at least one image.",
                "img2pdf_save_title": "Save PDF",
                "img2pdf_converting": "Converting...",
                "img2pdf_success": "Images converted to PDF!\n\nSaved to: {}",
                "img2pdf_failed": "Conversion failed.",

                # ── Compress ──
                "compress_title": "📉 Compress PDF",
                "compress_drop": "PDF files (.pdf)",
                "compress_btn": "📉 Compress and Save",
                "compress_low": "Low (Smaller file)",
                "compress_mid": "Medium (Recommended)",
                "compress_high": "High (Higher quality)",
                "compress_gray": "Grayscale (More compression)",
                "compressing": "Compressing...",
                "compress_success": "PDF compressed successfully!\n\nSaved to: {}",
                "compress_save_title": "Save Compressed PDF",
                "compress_failed": "Compression failed.",

                # ── Watermark ──
                "wm_title": "💧 Add PDF Watermark",
                "wm_text_tab": "Text Watermark",
                "wm_text_label": "Watermark Text:",
                "wm_default_text": "CONFIDENTIAL",
                "wm_font_size": "Font Size:",
                "wm_color": "Color:",
                "wm_image_tab": "Image Watermark",
                "wm_select_image": "📁 Select Image...",
                "wm_no_image": "No image selected",
                "wm_opacity": "Opacity:",
                "wm_rotation": "Rotation:",
                "wm_apply_btn": "💧 Add Watermark and Save",
                "wm_pick_color": "Pick Color",
                "wm_select_image_title": "Select Image",
                "wm_save_title": "Save Watermarked PDF",
                "wm_success": "Watermark added!\n\nSaved to: {}",
                "wm_select_image_warning": "Please select an image.",

                # ── Lock ──
                "lock_title": "🔒 Lock PDF (Password Protection)",
                "lock_password": "Password:",
                "lock_password_placeholder": "Enter password...",
                "lock_show_password": "Show Password",
                "lock_btn": "🔒 Lock PDF",
                "lock_enter_password": "Please enter a password.",
                "lock_success": "PDF encrypted successfully!\n\nSaved to: {}",

                # ── Unlock ──
                "unlock_title": "🔓 Unlock PDF (Remove Password)",
                "unlock_file_type": "Locked PDF (.pdf)",
                "unlock_current_password": "Current Password:",
                "unlock_password_placeholder": "Enter current password...",
                "unlock_show_password": "Show Password",
                "unlock_btn": "🔓 Unlock PDF",
                "unlock_enter_password": "Please enter the current password.",
                "unlock_success": "PDF unlocked!\n\nSaved to: {}",

                # ── Metadata ──
                "meta_title": "📋 PDF Metadata",
                "meta_pdf_info": "PDF Information",
                "meta_page_count": "Page Count:",
                "meta_file_size": "File Size:",
                "meta_encrypted": "Encrypted:",
                "meta_yes": "Yes",
                "meta_no": "No",
                "meta_edit": "Edit Metadata",
                "meta_doc_title": "Title:",
                "meta_doc_title_placeholder": "Document title...",
                "meta_author": "Author:",
                "meta_author_placeholder": "Author name...",
                "meta_subject": "Subject:",
                "meta_subject_placeholder": "Subject...",
                "meta_keywords": "Keywords:",
                "meta_keywords_placeholder": "Separate with commas...",
                "meta_creator_placeholder": "Creating application...",
                "meta_creation_date": "Creation Date:",
                "meta_mod_date": "Modification Date:",
                "meta_refresh": "🔄 Refresh",
                "meta_clear": "🗑️ Clear Metadata",
                "meta_save_changes": "💾 Save Changes",
                "meta_load_error": "Metadata loading error:\n{}",
                "meta_refreshed": "Metadata refreshed!",
                "meta_updated": "Metadata updated successfully!",
                "meta_save_error": "Metadata save error:\n{}",
                "meta_clear_confirm": "Are you sure you want to delete all metadata?",
                "meta_cleared": "Metadata cleared!",
                "meta_clear_error": "Metadata clearing error:\n{}",

                # ── Page Editor ──
                "pe_title": "📑 PDF Page Editor",
                "pe_close_file": "✖ Close File",
                "pe_all_pages": "All Pages",
                "pe_save": "💾 Save",
                "pe_reset": "🔄 Reset",
                "pe_extract": "📤 Extract Selected",
                "pe_loading": "Loading pages...",
                "pe_loaded": "Status: {} pages loaded",
                "pe_rotated": "{} pages rotated",
                "pe_to_delete": "{} pages to be deleted",
                "pe_no_changes": "No changes to save.",
                "pe_save_title": "Save Edited PDF",
                "pe_saving": "Saving...",
                "pe_success": "PDF edited!\n\nSaved to: {}",
                "pe_select_pages": "Please select the pages you want to extract.",
                "pe_extract_title": "Save Extracted Pages",
                "pe_extracted": "{} pages extracted!\n\nSaved to: {}",
                "pe_page": "Page {}",
                "pe_load_error": "Error loading PDF: {}",
            }
        }
        self.subscribers = []

    def set_language(self, lang):
        if lang in self.strings:
            self.current_lang = lang
            self.notify_subscribers()

    def get_text(self, key, default=None):
        return self.strings.get(self.current_lang, {}).get(key, default or key)

    def subscribe(self, callback):
        if callback not in self.subscribers:
            self.subscribers.append(callback)

    def notify_subscribers(self):
        for callback in self.subscribers:
            try:
                callback()
            except Exception as e:
                print(f"Error notifying subscriber: {e}")

# Global translator instance
_translator = Translator()

def get_translator():
    return _translator

def _(key, default=None):
    return _translator.get_text(key, default)
