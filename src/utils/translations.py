"""
Localization/Translation Manager (TR / EN Full Coverage)
"""

import logging

logger = logging.getLogger(__name__)

class Translator:
    def __init__(self):
        self.current_lang = "tr"
        self.strings = {
            "tr": {
                # ── Categories ──
                "cat_pages": "Sayfa & Düzen",
                "cat_convert": "Dönüştür & Çıkar",
                "cat_tools": "İyileştir & Araçlar",

                # ── Sidebar ──
                "nav_merge": "PDF Birleştir",
                "nav_split": "PDF Böl",
                "nav_table": "Tablo Çıkarma",
                "nav_summary": "AI Özet",
                "nav_img2pdf": "Görüntüyü PDF Yap",
                "nav_compress": "PDF Sıkıştır",
                "nav_watermark": "Filigran (Watermark)",
                "nav_metadata": "Meta Veri",
                "nav_page_editor": "Sayfa Düzenleyici",

                # ── Common UI ──
                "btn_clear": "Temizle",
                "btn_change": "Değiştir",
                "btn_remove": "Kaldır",
                "btn_add_file": "+ Dosya Ekle",
                "dz_drag_drop": "PDF Dosyalarını Sürükleyip Bırakın",
                "dz_or_click": "veya göz atmak için tıklayın",
                "dz_sub_drag": "Sürükleyip bırakın veya tıklayın",

                # ── Merge ──
                "dz_merge_title": "PDF Dosyalarını Sürükleyip Bırakın",
                "merge_selected_files": "Seçilen PDF Dosyaları",
                "btn_merge": "PDF'leri Birleştir",

                # ── Split ──
                "dz_split_title": "Bölmek İstediğiniz PDF Dosyasını Seçin",
                "label_split_mode": "Bölme Yöntemi",
                "opt_split_range": "Belirli Sayfa Aralığı (Tek Dosya)",
                "opt_split_chunk": "Sayfa Bloklarına Böl (Örn: 5'er Sayfalık Parçalar)",
                "opt_split_multi_range": "Farklı Aralıkları Ayrı Dosya Yap (Örn: 1-3; 5-8)",
                "opt_split_equal": "Eşit Dosya Sayısına Böl (Örn: 4 Parça)",
                "opt_split_all": "Tüm Sayfaları Tek Tek Böl",
                "label_split_range": "Sayfa Aralığı (Örn: 1-3, 5, 7-10)",
                "label_split_chunk": "Her Blok Kaç Sayfa Olsun?",
                "label_split_multi_range": "Sayfa Aralıkları (Noktalı virgül ';' ile ayırın)",
                "label_split_equal": "Hedef Dosya Sayısı",
                "split_range_empty": "Lütfen bir sayfa aralığı girin (örn. 1-3, 5).",
                "split_chunk_empty": "Lütfen blok başına geçerli bir sayfa sayısı girin.",
                "split_multi_empty": "Lütfen noktalı virgülle ayrılmış aralıklar girin (örn. 1-3; 5-8).",
                "split_equal_empty": "Lütfen geçerli bir hedef dosya sayısı girin.",
                "btn_split": "PDF'i Böl",

                # ── Page Editor ──
                "dz_editor_title": "Düzenlemek İstediğiniz PDF Dosyasını Seçin",
                "dz_editor_sub": "Sayfaları sürükleyip sıralayın, döndürün veya silin",
                "editor_pages_title": "PDF Sayfaları",
                "editor_hint": "İpucu: Kartları sürükleyerek sayfa sırasını değiştirebilirsiniz.",
                "btn_save_pages": "Sayfa Düzenini Kaydet",

                # ── Image to PDF ──
                "dz_img_title": "Görselleri (JPG, PNG, WebP) Seçin",
                "btn_convert_img": "Görüntüleri PDF Yap",

                # ── Table ──
                "dz_table_title": "Tablo Çıkarılacak PDF Dosyasını Seçin",
                "dz_table_sub": "Verileri Excel (.xlsx) formatında dışa aktarın",
                "label_extract_pages": "Çıkarılacak Sayfalar",
                "btn_extract_tables": "Tabloları Excel'e Çıkar",

                # ── Summary ──
                "dz_summary_title": "Özetlenecek PDF Dosyasını Seçin",
                "dz_summary_sub": "LSA doğal dil algoritması ile otomatik özet çıkarın",
                "label_sentence_count": "Cümle Sayısı",
                "label_language": "Dil",
                "btn_generate_summary": "Özet Oluştur",
                "label_summary_output": "Özet Çıktısı:",
                "btn_save_summary": "Özeti Kaydet (.txt)",

                # ── Compress ──
                "dz_compress_title": "Sıkıştırılacak PDF Dosyasını Seçin",
                "label_compress_level": "Sıkıştırma Seviyesi",
                "opt_compress_low": "Hafif Sıkıştırma (Yüksek Kalite)",
                "opt_compress_medium": "Dengeli Sıkıştırma (Önerilen)",
                "opt_compress_high": "Yüksek Sıkıştırma (Küçük Boyut)",
                "btn_compress": "PDF'i Sıkıştır",

                # ── Metadata ──
                "dz_metadata_title": "Meta Verisi Düzenlenecek PDF'i Seçin",
                "label_meta_title": "Başlık (Title)",
                "label_meta_author": "Yazar (Author)",
                "label_meta_subject": "Konu (Subject)",
                "label_meta_keywords": "Anahtar Kelimeler (Keywords)",
                "label_meta_creator": "Oluşturan Uygulama (Creator)",
                "label_meta_producer": "Üretici / Yazılım:",
                "label_meta_created": "Oluşturulma:",
                "label_meta_mod": "Son Düzenleme:",
                "btn_update_meta": "Meta Veriyi Güncelle",
                "btn_clear_meta": "Meta Verileri Temizle",
                "meta_updated": "Meta veriler başarıyla güncellendi!",
                "meta_cleared": "Meta veriler başarıyla temizlendi!",

                # ── Watermark ──
                "dz_watermark_title": "Filigran Eklemek İstediğiniz PDF'i Seçin",
                "label_wm_type": "Filigran Türü",
                "opt_wm_type_text": "Metin Filigranı",
                "opt_wm_type_image": "Görsel / Logo Filigranı",
                "label_wm_mode": "Yerleşim Düzeni",
                "opt_wm_mode_center": "Sayfa Ortasında (Ortalanmış)",
                "opt_wm_mode_tile": "Tüm Sayfaya Döşe (Izgara)",
                "label_wm_text": "Filigran Metni",
                "label_wm_image": "Filigran Görseli",
                "btn_browse": "Gözat",
                "label_wm_font_size": "Yazı Boyutu",
                "label_wm_color": "Metin Rengi",
                "label_wm_opacity": "Saydamlık (0.1 - 1.0)",
                "label_wm_angle": "Açı (Derece)",
                "btn_watermark": "Filigran Ekle",
                "wm_text_empty": "Lütfen filigran metni girin.",
                "wm_image_empty": "Lütfen bir filigran görseli seçin.",
                "wm_success": "Filigran başarıyla uygulandı!",

                # ── Descriptions ──
                "desc_merge": "Birden fazla PDF dosyasını sıralayıp tek bir belgede birleştirin.",
                "desc_split": "PDF dosyasını sayfa aralıklarına göre bölün, parçalara ayırın veya her sayfayı ayrı dosya yapın.",
                "desc_page_editor": "Sayfaları görsel olarak sıralayın, döndürün, silin veya ayırın.",
                "desc_img2pdf": "JPG, PNG ve WebP görsellerinizi tek bir PDF belgesine dönüştürün.",
                "desc_table": "PDF içindeki tabloları otomatik tespit edip Excel (.xlsx) dosyasına aktarın.",
                "desc_summary": "Yapay zeka destekli LSA algoritması ile PDF içeriğini otomatik özetleyin.",
                "desc_compress": "Kaliteden ödün vermeden PDF dosya boyutunu küçültün.",
                "desc_watermark": "Belgelerinize metin veya görsel filigranı ekleyin.",
                "desc_metadata": "Başlık, Yazar ve Konu gibi belge meta verilerini görüntüleyin ve güncelleyin.",
            },

            "en": {
                # ── Categories ──
                "cat_pages": "Page & Layout",
                "cat_convert": "Convert & Extract",
                "cat_tools": "Optimize & Tools",

                # ── Sidebar ──
                "nav_merge": "Merge PDF",
                "nav_split": "Split PDF",
                "nav_table": "Extract Table",
                "nav_summary": "AI Summary",
                "nav_img2pdf": "Image to PDF",
                "nav_compress": "Compress PDF",
                "nav_watermark": "Watermark",
                "nav_metadata": "Metadata",
                "nav_page_editor": "Page Editor",

                # ── Common UI ──
                "btn_clear": "Clear",
                "btn_change": "Change",
                "btn_remove": "Remove",
                "btn_add_file": "+ Add Files",
                "dz_drag_drop": "Drag & Drop PDF Files Here",
                "dz_or_click": "or click to browse",
                "dz_sub_drag": "Drag & drop or click to browse",

                # ── Merge ──
                "dz_merge_title": "Drag & Drop PDF Files Here",
                "merge_selected_files": "Selected PDF Files",
                "btn_merge": "Merge PDFs",

                # ── Split ──
                "dz_split_title": "Select PDF File to Split",
                "label_split_mode": "Split Mode",
                "opt_split_range": "Specific Page Range (Single Output)",
                "opt_split_chunk": "Split into Page Blocks (e.g. 5 Pages/File)",
                "opt_split_multi_range": "Extract Multiple Ranges (e.g. 1-3; 5-8)",
                "opt_split_equal": "Split into Equal Files (e.g. 4 Files)",
                "opt_split_all": "Split All Pages into Individual PDFs",
                "label_split_range": "Page Range (e.g. 1-3, 5, 7-10)",
                "label_split_chunk": "Pages per Block",
                "label_split_multi_range": "Page Ranges (Separate by ';')",
                "label_split_equal": "Target File Count",
                "split_range_empty": "Please enter a page range (e.g. 1-3, 5).",
                "split_chunk_empty": "Please enter a valid page count per block.",
                "split_multi_empty": "Please enter semicolon-separated ranges (e.g. 1-3; 5-8).",
                "split_equal_empty": "Please enter a valid target file count.",
                "btn_split": "Split PDF",

                # ── Page Editor ──
                "dz_editor_title": "Select PDF File to Edit",
                "dz_editor_sub": "Reorder, rotate, or delete pages visually",
                "editor_pages_title": "PDF Pages",
                "editor_hint": "Hint: Drag cards to change page order.",
                "btn_save_pages": "Save Page Order",

                # ── Image to PDF ──
                "dz_img_title": "Select Images (JPG, PNG, WebP)",
                "btn_convert_img": "Convert Images to PDF",

                # ── Table ──
                "dz_table_title": "Select PDF File for Table Extraction",
                "dz_table_sub": "Export table data into Excel (.xlsx) format",
                "label_extract_pages": "Pages to Extract",
                "btn_extract_tables": "Extract Tables to Excel",

                # ── Summary ──
                "dz_summary_title": "Select PDF File to Summarize",
                "dz_summary_sub": "Automatically summarize text with LSA algorithm",
                "label_sentence_count": "Sentence Count",
                "label_language": "Language",
                "btn_generate_summary": "Generate Summary",
                "label_summary_output": "Summary Output:",
                "btn_save_summary": "Save Summary (.txt)",

                # ── Compress ──
                "dz_compress_title": "Select PDF File to Compress",
                "label_compress_level": "Compression Level",
                "opt_compress_low": "Light Compression (High Quality)",
                "opt_compress_medium": "Balanced Compression (Recommended)",
                "opt_compress_high": "High Compression (Small Size)",
                "btn_compress": "Compress PDF",

                # ── Metadata ──
                "dz_metadata_title": "Select PDF File to Edit Metadata",
                "label_meta_title": "Title",
                "label_meta_author": "Author",
                "label_meta_subject": "Subject",
                "label_meta_keywords": "Keywords",
                "label_meta_creator": "Creator Application",
                "label_meta_producer": "Producer / Software:",
                "label_meta_created": "Creation Date:",
                "label_meta_mod": "Modification Date:",
                "btn_update_meta": "Update Metadata",
                "btn_clear_meta": "Clear All Metadata",
                "meta_updated": "Metadata updated successfully!",
                "meta_cleared": "Metadata cleared successfully!",

                # ── Watermark ──
                "dz_watermark_title": "Select PDF File to Add Watermark",
                "label_wm_type": "Watermark Type",
                "opt_wm_type_text": "Text Watermark",
                "opt_wm_type_image": "Image / Logo Watermark",
                "label_wm_mode": "Layout Position",
                "opt_wm_mode_center": "Centered",
                "opt_wm_mode_tile": "Tiled Across Page",
                "label_wm_text": "Watermark Text",
                "label_wm_image": "Watermark Image",
                "btn_browse": "Browse",
                "label_wm_font_size": "Font Size",
                "label_wm_color": "Text Color",
                "label_wm_opacity": "Opacity (0.1 - 1.0)",
                "label_wm_angle": "Angle (Degrees)",
                "btn_watermark": "Apply Watermark",
                "wm_text_empty": "Please enter watermark text.",
                "wm_image_empty": "Please select a watermark image.",
                "wm_success": "Watermark applied successfully!",

                # ── Descriptions ──
                "desc_merge": "Combine multiple PDF files into a single document.",
                "desc_split": "Split a PDF file into separate pages, chunks, or custom ranges.",
                "desc_page_editor": "Reorder, rotate, delete, or extract PDF pages visually.",
                "desc_img2pdf": "Convert JPG, PNG, and WebP images into a PDF document.",
                "desc_table": "Automatically extract tables from PDF into an Excel (.xlsx) spreadsheet.",
                "desc_summary": "Generate automatic text summaries using AI-powered LSA algorithms.",
                "desc_compress": "Reduce PDF file size without sacrificing quality.",
                "desc_watermark": "Add text or image watermarks to your PDF documents.",
                "desc_metadata": "View and update document metadata such as Title, Author, and Subject.",
            }
        }
