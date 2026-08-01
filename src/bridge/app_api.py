"""
PyWebView Bridge API
Connects PyWebView JS Frontend to Python src/core backend services.
"""

import os
import base64
import logging
from io import BytesIO
from typing import List, Dict, Any, Optional

import webview
import pypdfium2 as pdfium

# Core Services & Safety
from src.core.safety import normalize_path
from src.core.pdf_merge import merge_pdfs
from src.core.pdf_split import split_pdf
from src.core.pdf_page_editor import apply_all_edits, extract_pages, delete_pages
from src.core.table_extractor import extract_tables
from src.core.summarize import summarize_pdf
from src.core.img_to_pdf import convert_images_to_pdf
from src.core.pdf_compressor import compress_pdf
from src.core.pdf_watermark import add_watermark
from src.core.pdf_metadata import get_metadata, update_metadata, clear_metadata
from src.utils.translations import Translator

logger = logging.getLogger(__name__)


class BridgeAPI:
    def __init__(self):
        self._window = None
        self.translator = Translator()

    def set_window(self, window):
        self._window = window

    # ── Native File Dialogs ──
    def select_files(self, file_types: str = "pdf") -> List[str]:
        """Open native file dialog for selecting files."""
        if not self._window:
            return []
        
        if file_types == "pdf":
            file_types_arg = ('PDF Files (*.pdf)', 'All Files (*.*)')
        elif file_types in ("image", "img"):
            file_types_arg = ('Image Files (*.jpg;*.jpeg;*.png;*.webp)', 'All Files (*.*)')
        else:
            file_types_arg = ('All Files (*.*)',)
            
        try:
            result = self._window.create_file_dialog(
                dialog_type=webview.FileDialog.OPEN,
                allow_multiple=True,
                file_types=file_types_arg
            )
            return [normalize_path(p) for p in result] if result else []
        except Exception as e:
            logger.error(f"Error opening file dialog with filters ({e}), trying without filters...")
            try:
                result = self._window.create_file_dialog(
                    dialog_type=webview.FileDialog.OPEN,
                    allow_multiple=True
                )
                return [normalize_path(p) for p in result] if result else []
            except Exception as ex:
                logger.error(f"Error opening file dialog: {ex}")
                return []

    def select_save_file(self, default_name: str = "output.pdf", file_types: str = "pdf") -> Optional[str]:
        """Open native save file dialog."""
        if not self._window:
            return None
            
        if file_types == "pdf":
            file_types_arg = ('PDF Files (*.pdf)',)
        elif file_types == "excel":
            file_types_arg = ('Excel Files (*.xlsx)',)
        elif file_types == "txt":
            file_types_arg = ('Text Files (*.txt)',)
        else:
            file_types_arg = ('All Files (*.*)',)

        try:
            result = self._window.create_file_dialog(
                dialog_type=webview.FileDialog.SAVE,
                save_filename=default_name,
                file_types=file_types_arg
            )
            return normalize_path(result[0]) if result and len(result) > 0 else None
        except Exception as e:
            logger.error(f"Error opening save dialog with filters ({e}), trying default...")
            try:
                result = self._window.create_file_dialog(
                    dialog_type=webview.FileDialog.SAVE,
                    save_filename=default_name
                )
                return normalize_path(result[0]) if result and len(result) > 0 else None
            except Exception as ex:
                logger.error(f"Error opening save dialog: {ex}")
                return None

    def select_folder(self) -> Optional[str]:
        """Open native folder selector dialog."""
        if not self._window:
            return None
        try:
            result = self._window.create_file_dialog(
                dialog_type=webview.FileDialog.FOLDER
            )
            return normalize_path(result[0]) if result and len(result) > 0 else None
        except Exception as e:
            logger.error(f"Error opening folder dialog: {e}")
            return None

    def save_dropped_file(self, filename: str, data_url: str) -> Dict[str, Any]:
        """
        Saves a file dropped in JS (base64 data URL) into a temporary directory
        and returns its local absolute path.
        """
        try:
            import tempfile
            drop_dir = os.path.join(tempfile.gettempdir(), "pdftoolkit_drops")
            os.makedirs(drop_dir, exist_ok=True)

            clean_name = os.path.basename(filename) or "dropped_file.pdf"
            target_path = os.path.join(drop_dir, clean_name)

            if "," in data_url:
                _, encoded = data_url.split(",", 1)
            else:
                encoded = data_url

            file_bytes = base64.b64decode(encoded)

            with open(target_path, "wb") as f:
                f.write(file_bytes)

            return {"success": True, "file_path": normalize_path(target_path)}
        except Exception as e:
            logger.error(f"Error saving dropped file: {e}")
            return {"success": False, "error": str(e)}

    # ── PDF Information & Page Thumbnail Renderer ──
    def get_pdf_info(self, file_path: str) -> Dict[str, Any]:
        """Returns page count, title, size, and metadata for a PDF file."""
        file_path = normalize_path(file_path)
        if not os.path.isfile(file_path):
            return {"success": False, "error": f"Dosya bulunamadı: {file_path}"}
        
        try:
            pdf = pdfium.PdfDocument(file_path)
            page_count = len(pdf)
            pdf.close()
            
            file_size_bytes = os.path.getsize(file_path)
            meta = get_metadata(file_path)
            
            return {
                "success": True,
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
                "file_size": file_size_bytes,
                "page_count": page_count,
                "metadata": meta
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def render_pdf_thumbnails(self, file_path: str, max_pages: int = 150, scale: float = 0.5) -> Dict[str, Any]:
        """
        Renders PDF pages into base64 PNG data URLs using pypdfium2
        for interactive thumbnail viewing in JS.
        """
        file_path = normalize_path(file_path)
        if not os.path.isfile(file_path):
            return {"success": False, "error": f"Dosya bulunamadı: {file_path}"}

        try:
            pdf = pdfium.PdfDocument(file_path)
            total_pages = len(pdf)
            render_count = min(total_pages, max_pages)
            thumbnails = []

            for i in range(render_count):
                page = pdf[i]
                image = page.render(scale=scale).to_pil()
                page.close()
                
                buffered = BytesIO()
                image.save(buffered, format="PNG")
                img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
                
                thumbnails.append({
                    "page_index": i,
                    "page_number": i + 1,
                    "width": image.width,
                    "height": image.height,
                    "data_url": f"data:image/png;base64,{img_str}"
                })

            pdf.close()
            return {
                "success": True,
                "file_path": file_path,
                "total_pages": total_pages,
                "thumbnails": thumbnails
            }
        except Exception as e:
            logger.error(f"Error rendering thumbnails: {e}")
            return {"success": False, "error": str(e)}

    # ── PDF Operations Bridge ──
    def merge_pdfs(self, file_paths: List[str], output_path: str) -> Dict[str, Any]:
        """Merge multiple PDF files."""
        try:
            clean_inputs = [normalize_path(p) for p in file_paths if p]
            clean_output = normalize_path(output_path)

            missing_files = [p for p in clean_inputs if not os.path.isfile(p)]
            if missing_files:
                file_names = ", ".join([os.path.basename(p) for p in missing_files])
                return {"success": False, "error": f"Seçilen dosyalardan bazıları diskte bulunamadı ({file_names}). Lütfen buton ile tekrar seçin."}

            if len(clean_inputs) < 2:
                return {"success": False, "error": "En az 2 PDF dosyası gereklidir."}
            
            res = merge_pdfs(clean_inputs, clean_output)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Birleştirme başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def split_pdf(self, file_path: str, output_dir: str, mode: str = "range", range_str: str = "") -> Dict[str, Any]:
        """Split PDF into multiple files."""
        try:
            clean_file = normalize_path(file_path)
            clean_dir = normalize_path(output_dir)
            
            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            output_param = f"{clean_dir}|{range_str}"
            res = split_pdf(clean_file, mode, output_param)
            if res:
                return {"success": True, "output_dir": clean_dir}
            return {"success": False, "error": "Bölme işlemi başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reorder_pdf_pages(self, file_path: str, page_orders: List[int], page_rotations: Optional[Dict[str, int]] = None, output_path: str = "") -> Dict[str, Any]:
        """Reorder and rotate pages in a PDF file."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            rotations = {}
            if page_rotations:
                for k, v in page_rotations.items():
                    rotations[int(k)] = int(v)

            edits = {
                'new_order': page_orders,
                'rotations': rotations
            }
            res = apply_all_edits(clean_file, clean_output, edits)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Sayfa düzenleme başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def compress_pdf(self, file_path: str, output_path: str, quality_level: str = "medium") -> Dict[str, Any]:
        """Compress PDF file size."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            original_size = os.path.getsize(clean_file)
            
            quality_map = {
                "low": 85,
                "medium": 65,
                "high": 45
            }
            quality_val = quality_map.get(quality_level, 65)
            
            res = compress_pdf(clean_file, clean_output, quality=quality_val)
            new_size = os.path.getsize(clean_output) if os.path.exists(clean_output) else original_size
            
            savings_pct = round((1 - (new_size / original_size)) * 100, 1) if original_size > 0 else 0
            
            return {
                "success": True,
                "output_path": clean_output,
                "original_size": original_size,
                "new_size": new_size,
                "savings_pct": savings_pct
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def add_text_watermark(self, file_path: str, output_path: str, text: str, font_size: int = 48, opacity: float = 0.3, angle: int = 45, color: str = "#888888", mode: str = "center") -> Dict[str, Any]:
        """Add text watermark to PDF."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            config = {
                'text': text,
                'font_size': int(font_size),
                'opacity': float(opacity),
                'rotation': int(angle),
                'color': color,
                'mode': mode
            }
            res = add_watermark(clean_file, clean_output, config)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Filigran eklenemedi."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def add_image_watermark(self, file_path: str, output_path: str, image_path: str, opacity: float = 0.3, angle: int = 0) -> Dict[str, Any]:
        """Add image watermark to PDF."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)
            clean_img = normalize_path(image_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"PDF dosyası bulunamadı: {os.path.basename(clean_file)}"}
            if not os.path.isfile(clean_img):
                return {"success": False, "error": f"Görsel dosyası bulunamadı: {os.path.basename(clean_img)}"}

            config = {
                'image_path': clean_img,
                'opacity': float(opacity),
                'rotation': int(angle)
            }
            res = add_watermark(clean_file, clean_output, config)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Görsel filigranı eklenemedi."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def extract_tables(self, file_path: str, output_path: str, pages_str: str = "all") -> Dict[str, Any]:
        """Extract tables from PDF to Excel."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            output_dir = os.path.dirname(clean_output)
            extracted_count = extract_tables(clean_file, pages_str, output_dir)
            return {"success": True, "extracted_count": extracted_count, "output_path": clean_output}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def summarize_pdf(self, file_path: str, sentence_count: int = 5, language: str = "turkish") -> Dict[str, Any]:
        """Generate AI text summary of PDF."""
        try:
            clean_file = normalize_path(file_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            summary_text = summarize_pdf(clean_file, sentence_count=sentence_count, language=language)
            return {"success": True, "summary": summary_text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def images_to_pdf(self, image_paths: List[str], output_path: str, page_size: str = 'A4') -> Dict[str, Any]:
        """Convert images to single PDF."""
        try:
            clean_inputs = [normalize_path(p) for p in image_paths if p]
            clean_output = normalize_path(output_path)

            missing_files = [p for p in clean_inputs if not os.path.isfile(p)]
            if missing_files:
                file_names = ", ".join([os.path.basename(p) for p in missing_files])
                return {"success": False, "error": f"Seçilen görsellerden bazıları bulunamadı: {file_names}"}

            res = convert_images_to_pdf(clean_inputs, page_size, clean_output)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Görseller PDF'e dönüştürülemedi."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Get metadata of PDF."""
        try:
            clean_file = normalize_path(file_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            meta = get_metadata(clean_file)
            return {"success": True, "metadata": meta}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def update_metadata(self, file_path: str, metadata: Dict[str, str], output_path: str) -> Dict[str, Any]:
        """Update metadata of PDF."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            res = update_metadata(clean_file, clean_output, metadata)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Meta veri güncellenemedi."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def clear_metadata(self, file_path: str, output_path: str) -> Dict[str, Any]:
        """Strip all metadata from PDF."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            res = clear_metadata(clean_file, clean_output)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Meta veri temizlenemedi."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_translations(self, lang: str = "tr") -> Dict[str, str]:
        """Get all localization strings for specified language."""
        return self.translator.strings.get(lang, self.translator.strings["tr"])
