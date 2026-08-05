"""
PyWebView Bridge API
Connects PyWebView JS Frontend to Python src/core backend services.
"""

import os
import re
import base64
import binascii
import logging
import threading
from functools import lru_cache, wraps
from io import BytesIO
from typing import List, Dict, Any, Optional

import webview
import pypdfium2 as pdfium
from PIL import Image as PILImage

# Core Services & Safety
from src.core.safety import (
    ENCRYPTED_PDF_MESSAGE,
    IMAGE_EXTENSIONS,
    MAX_IMAGE_FILE_SIZE,
    MAX_PDF_FILE_SIZE,
    MAX_PDF_PAGES,
    MAX_PREVIEW_PAGES,
    PDF_EXTENSIONS,
    is_image_content,
    is_pdf_content,
    normalize_path,
    validate_pdf_input,
)
from src.core.pdf_merge import merge_pdfs
from src.core.pdf_split import split_pdf
from src.core.pdf_page_editor import apply_all_edits, extract_pages, delete_pages
from src.core.table_extractor import extract_tables
from src.core.img_to_pdf import convert_images_to_pdf
from src.core.pdf_compressor import compress_pdf
from src.core.pdf_watermark import add_watermark
from src.core.pdf_metadata import get_metadata, update_metadata, clear_metadata
from src.utils.translations import Translator

logger = logging.getLogger(__name__)

# PyWebView dispatches every bridge call on its own worker thread, so two
# concurrent calls (e.g. a double-triggered operation) would race on the same
# PDFs/temp files. Serialize file-processing operations with a single lock.
_OPERATION_LOCK = threading.Lock()
# Separate lock for drop operations so large base64 decode + disk write
# doesn't block PDF processing operations (merge/split/compress/etc.).
_DROP_LOCK = threading.Lock()

# Upper bound on simultaneously tracked active drops. The frontend releases
# files explicitly (see release_dropped_file); this cap only guards against a
# session where releases are never called, evicting the OLDEST entries first.
_MAX_ACTIVE_DROPS = 2048

_PLACEHOLDER_WIDTH = 240
_PLACEHOLDER_HEIGHT = 340

# Upper bound on pixels for a SINGLE thumbnail. Thumbnails are shown at ~150px
# in the page editor grid, so anything beyond ~250k pixels (≈500x500) is wasted
# resolution that bloats the base64 bridge response. This also bounds
# pathological /MediaBox sizes that would otherwise render a huge bitmap.
_MAX_THUMBNAIL_PIXELS = 250_000


@lru_cache(maxsize=1)
def _failed_page_placeholder() -> str:
    """Neutral gray PNG data URL for a single page that fails to render."""
    img = PILImage.new("RGB", (_PLACEHOLDER_WIDTH, _PLACEHOLDER_HEIGHT), (233, 236, 239))
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buffered.getvalue()).decode('utf-8')}"


def _serialized(method):
    """Decorator: run a bridge method under the shared operation lock."""
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with _OPERATION_LOCK:
            return method(self, *args, **kwargs)
    return wrapper


def _friendly_pdf_error(exc, fallback):
    """
    Map raw pypdf/pdfium errors to a consistent user-facing message so
    password-protected or corrupt PDFs don't surface raw English exceptions.
    Already-localized (Turkish) messages pass through unchanged.
    """
    low = str(exc).lower()

    # Raw exception messages embed the absolute file path (always quoted); a
    # path or filename that happens to contain a password-looking token (e.g. a
    # missing/corrupt "my_password_doc.pdf") must never be diagnosed as an
    # encrypted PDF. Drop the quoted segments and the errno prefix before
    # token-matching so only the actual library diagnostic is scanned.
    diagnostic = re.sub(r"'[^']*'", "", low)

    # 0) Password-protected PDFs. The core modules raise the localized
    #    ENCRYPTED_PDF_MESSAGE either directly or wrapped inside a Turkish
    #    "<op> hatası: <message>" string, so match BOTH the English tokens used
    #    by pypdf/pdfium ("password", "decrypt", ...) and the Turkish wording of
    #    our own message ("şifreli", "parola korumalı", plus ASCII-ified
    #    variants). Without the Turkish tokens, wrapped messages were collapsed
    #    into a generic "<op> hatası." by _map_localized_message below.
    _ENCRYPTED_TOKENS = (
        "password", "encrypted", "decrypt", "pdf_crypt",
        "şifreli", "parola korumalı", "sifreli", "parola korumali",
    )
    if any(tok in diagnostic for tok in _ENCRYPTED_TOKENS):
        return ENCRYPTED_PDF_MESSAGE

    # 1) Technical (English) messages, from here on.
    #    File-level corruption => the file itself cannot be read/open. These are
    #    checked on the FULL string (including any "<op> hatası: ..." wrapper) so
    #    a wrapped corrupt-file diagnostic is NOT collapsed into a generic
    #    "<op> hatası." by _map_localized_message below.
    _FILE_TOKENS = (
        "eof marker",
        "stream has ended",
        "failed to read file header",
        "invalid pdf",
        "startxref",
        "malformed pdf",
        # pdfium's own open-failure wording (get_pdf_info / thumbnails surface it
        # without any wrapper).
        "failed to load document",
        "data format error",
    )
    if any(tok in diagnostic for tok in _FILE_TOKENS):
        return "PDF dosyası okunamadı: dosya bozuk, eksik veya desteklenmeyen bir PDF olabilir."

    #    In-processing internal errors (pypdf merge/attribute resolution, e.g.
    #    a watermark on a page with dangling resources). These are NOT the same
    #    as "the file is unreadable": the file may open fine elsewhere, so we
    #    must not mislabel them like that.
    _PROCESS_TOKENS = ("nonetype", "has no attribute", "get_object")
    if any(tok in diagnostic for tok in _PROCESS_TOKENS):
        return ("PDF işlenirken bir iç hata oluştu. Dosya sağlam görünüyor, "
                "ancak iç yapısı (kaynaklar/nesneler) bozuk olabilir. "
                "Lütfen dosyayı başka bir araçla kaydedip tekrar deneyin.")

    # 2) Already-localized Turkish/app messages are NEVER relabeled: they are
    #    either returned unchanged (preserving e.g. the specific page-range a
    #    user typed) or, for known "<wrapper>: <raw>" pairs, the raw tail is
    #    replaced with a short human-friendly diagnostic.
    localized = _map_localized_message(fallback)
    if localized is not None:
        return localized

    # 3) Raw OS-level failures (OSError/PermissionError...). These reach here
    #    directly from e.g. save_text_file / save_dropped_file without a Turkish
    #    wrapper; previously the raw English traceback text (including the
    #    absolute temp path) leaked to the user. The errno classifier turns the
    #    common cases into a short, path-free Turkish message.
    os_diag = _classify_diagnostic(str(exc))
    if os_diag:
        return f"İşlem tamamlanamadı: {os_diag}."

    return fallback


def _map_localized_message(fallback):
    """
    If ``fallback`` is an already-localized Turkish/app message, return the
    user-facing form; otherwise return None so the caller handles it.
    """
    stripped = fallback.strip()
    _WRAPPER_PREFIXES = (
        # Turkish (with diacritics)
        "sıkıştırma hatası",
        "görselleştirerek sıkıştırma hatası",
        "metadata okuma hatası",
        "metadata güncelleme hatası",
        "metadata temizleme hatası",
        "tablo çıkarma hatası",
        "bölme hatası",
        "birleştirme hatası",
        "filigran hatası",
        "dönüştürme hatası",
        "sayfa sayısı okuma hatası",
        "pdf bilgisi okuma hatası",
        # ASCII-ified variants (no diacritics)
        "sikistirma hatasi",
        "tablo cikarma hatasi",
        "bolme hatasi",
        "birlestirme hatasi",
        "filigran hatasi",
        "donusturme hatasi",
        "meta veri hatasi",
    )

    # A Turkish diacritic present => clearly an app-localized message.
    has_turkish = any(ch in stripped for ch in "şğüöçıİŞĞÜÖÇ")

    if not has_turkish and not stripped.lower().startswith(_WRAPPER_PREFIXES):
        return None

    if ": " in stripped:
        wrapper, tail = stripped.split(": ", 1)
        if wrapper.lower().startswith(_WRAPPER_PREFIXES):
            diag = _classify_diagnostic(tail)
            if diag:
                return f"{wrapper}: {diag}"
            return wrapper + "."
    return stripped


def _classify_diagnostic(tail):
    """Map a raw exception tail to a concise Turkish diagnostic, or '' if none."""
    low_tail = tail.lower()
    if any(tok in low_tail for tok in ("permission denied", "access denied", "[errno 13]")):
        return "yazma izni yok (dosya kilidi veya klasör izni olabilir)"
    if any(tok in low_tail for tok in ("[errno 28]", "no space left", "disk full")):
        return "diskte yeterli alan yok"
    if any(tok in low_tail for tok in ("file not found", "no such file", "[errno 2]")):
        return "dosya bulunamadı"
    if any(tok in low_tail for tok in ("[errno", "oserror")):
        return "işletim sistemi hatası"
    return ""


class BridgeAPI:
    def __init__(self):
        self._window = None
        self.translator = Translator()
        # File names of dropped files that have been handed to the frontend.
        # The 24h cleanup must never delete a file the UI still references, so
        # these stay exempt until the frontend releases them explicitly (see
        # release_dropped_file). Implemented as an insertion-ordered dict (an
        # ordered set) so the oldest entries can be evicted when the cap is hit.
        self._active_drops = {}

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
        Uses a dedicated _DROP_LOCK (not the global _OPERATION_LOCK) so large
        file drops don't block PDF processing operations.
        """
        with _DROP_LOCK:
            try:
                import tempfile
                import uuid
                import time

                drop_dir = os.path.join(tempfile.gettempdir(), "pdftoolkit_drops")
                os.makedirs(drop_dir, exist_ok=True)

                # Clean up dropped files/folders older than 24 hours. Files the
                # frontend still references (in _active_drops) are NEVER
                # auto-deleted: the UI does not report when it is done with a
                # file, so a time-based exemption would risk deleting a file a
                # merge/editor list still holds. Released files (see
                # release_dropped_file) become eligible for this sweep.
                #
                # Each dropped file lives in its own subdirectory
                # (drop_dir/<uuid8>/<name>), so a subdirectory is protected
                # whenever any file inside it is still actively referenced.
                now = time.time()
                try:
                    for old_item in os.listdir(drop_dir):
                        old_path = os.path.join(drop_dir, old_item)
                        try:
                            stat = os.stat(old_path)
                        except (OSError, FileNotFoundError):
                            continue
                        if stat.st_mtime >= now - 86400:
                            continue
                        protected = any(
                            p == old_path or p.startswith(old_path + os.sep)
                            for p in self._active_drops
                        )
                        if protected:
                            continue
                        if os.path.isdir(old_path):
                            import shutil
                            shutil.rmtree(old_path, ignore_errors=True)
                        else:
                            os.remove(old_path)
                except OSError:
                    pass

                clean_name = os.path.basename(filename) or "dropped_file.pdf"
                ext = os.path.splitext(clean_name)[1].lower()
                allowed_exts = {e.lower() for e in (PDF_EXTENSIONS | IMAGE_EXTENSIONS)}
                if ext not in allowed_exts:
                    return {"success": False, "error": f"Geçersiz dosya türü ({ext}). Yalnızca PDF ve Görsel dosyaları desteklenir."}

                max_size = MAX_PDF_FILE_SIZE if ext in PDF_EXTENSIONS else MAX_IMAGE_FILE_SIZE
                if not isinstance(data_url, str):
                    return {"success": False, "error": "Dropped file data is invalid."}

                if "," in data_url:
                    _, encoded = data_url.split(",", 1)
                else:
                    encoded = data_url

                max_encoded_size = ((max_size + 2) // 3) * 4
                if len(encoded) > max_encoded_size:
                    return {"success": False, "error": "Dropped file is too large."}

                try:
                    file_bytes = base64.b64decode(encoded, validate=True)
                except (ValueError, binascii.Error):
                    return {"success": False, "error": "Dropped file data is not valid base64."}

                if len(file_bytes) > max_size:
                    return {"success": False, "error": "Dropped file is too large."}

                # Validate the actual byte content, not just the extension: a
                # file renamed to .pdf/.png (or a corrupt one) must not be
                # persisted to the temp drop directory. Content is checked
                # before any disk write.
                if ext in PDF_EXTENSIONS:
                    if not is_pdf_content(file_bytes):
                        return {"success": False, "error": "Dropped file içeriği geçersiz: bu bir PDF dosyası değil."}
                elif not is_image_content(file_bytes):
                    return {"success": False, "error": "Dropped file içeriği geçersiz: bu bir görsel dosyası değil."}

                sub_dir = os.path.join(drop_dir, uuid.uuid4().hex[:8])
                os.makedirs(sub_dir, exist_ok=True)
                target_path = os.path.join(sub_dir, clean_name)

                with open(target_path, "wb") as f:
                    f.write(file_bytes)

                norm_target = normalize_path(target_path)
                self._active_drops[norm_target] = None
                # Safety valve only: if releases are never called (crash/leak),
                # bound the tracking set by evicting the oldest entries.
                while len(self._active_drops) > _MAX_ACTIVE_DROPS:
                    self._active_drops.pop(next(iter(self._active_drops)), None)

                return {"success": True, "file_path": norm_target}
            except Exception as e:
                logger.error(f"Error saving dropped file: {e}")
                return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    def release_dropped_file(self, file_path: str) -> Dict[str, Any]:
        """Release a dropped file the frontend no longer references.

        Called when a file is removed from a UI list or the workspace is
        cleared. Once released, the file becomes eligible for the 24-hour temp
        cleanup on the next drop. Native (non-dropped) paths are no-ops.

        Runs under _DROP_LOCK: save_dropped_file iterates _active_drops during
        its cleanup sweep while holding that same lock, so an unlocked pop here
        would race it ("dictionary changed size during iteration") and abort the
        incoming drop save.
        """
        with _DROP_LOCK:
            try:
                clean_path = normalize_path(file_path)
                self._active_drops.pop(clean_path, None)
                return {"success": True}
            except Exception as e:
                logger.error(f"Error releasing dropped file: {e}")
                return {"success": False, "error": "Dosya serbest bırakılırken bir hata oluştu."}

    def save_text_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """Saves text content to specified file path."""
        # Serialize with the shared operation lock so two concurrent saves to the
        # same path cannot race on the same file (each bridge call runs on its own
        # worker thread). The write itself is small, so this lock is held only
        # momentarily.
        with _OPERATION_LOCK:
            try:
                clean_path = normalize_path(file_path)
                if not os.path.isabs(clean_path):
                    return {"success": False, "error": "Kayıt yolu mutlak (tam) bir yol olmalıdır."}
                parent_dir = os.path.dirname(clean_path)
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)
                with open(clean_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return {"success": True, "file_path": clean_path}
            except Exception as e:
                logger.error(f"Error saving text file: {e}")
                return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    # ── PDF Information & Page Thumbnail Renderer ──
    @_serialized
    def get_pdf_info(self, file_path: str) -> Dict[str, Any]:
        """Returns page count, title, size, and metadata for a PDF file."""
        try:
            file_path = validate_pdf_input(file_path)
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

        try:
            pdf = pdfium.PdfDocument(file_path)
            try:
                page_count = len(pdf)
            finally:
                pdf.close()

            if page_count > MAX_PDF_PAGES:
                return {"success": False, "error": f"PDF çok fazla sayfa içeriyor ({page_count}). Maksimum {MAX_PDF_PAGES} sayfa."}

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
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def render_pdf_thumbnails(self, file_path: str, max_pages: int = MAX_PREVIEW_PAGES, scale: float = 0.5) -> Dict[str, Any]:
        """
        Renders PDF pages into base64 PNG data URLs using pypdfium2
        for interactive thumbnail viewing in JS.
        """
        try:
            file_path = validate_pdf_input(file_path)
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

        try:
            try:
                max_pages = int(max_pages) if max_pages is not None else MAX_PREVIEW_PAGES
            except (ValueError, TypeError):
                max_pages = MAX_PREVIEW_PAGES
            max_pages = max(1, max_pages)

            try:
                scale = float(scale) if scale is not None else 0.5
            except (ValueError, TypeError):
                scale = 0.5
            scale = max(0.05, min(scale, 4.0))

            pdf = pdfium.PdfDocument(file_path)
            try:
                total_pages = len(pdf)
                if total_pages > MAX_PDF_PAGES:
                    return {"success": False, "error": f"PDF çok fazla sayfa içeriyor ({total_pages}). Maksimum {MAX_PDF_PAGES} sayfa."}
                if total_pages > max_pages:
                    return {"success": False, "error": f"PDF {total_pages} sayfa içeriyor ancak düzenleyici en fazla {max_pages} sayfayı önizleyebilir. Daha küçük bir belge kullanın."}
                thumbnails = []

                for i in range(total_pages):
                    page = None
                    image = None
                    page_error = None
                    try:
                        page = pdf[i]
                        # Cap rendered pixels BEFORE rendering: a malicious/huge
                        # /MediaBox at a high scale would otherwise allocate a
                        # massive bitmap. Compute the largest scale that stays
                        # under the thumbnail pixel budget.
                        page_w, page_h = page.get_size()
                        max_pixels = _MAX_THUMBNAIL_PIXELS
                        effective_scale = scale
                        total_pixels = float(page_w * page_h) * (scale * scale)
                        if total_pixels > max_pixels:
                            effective_scale = scale * (max_pixels / total_pixels) ** 0.5
                        image = page.render(scale=effective_scale).to_pil()

                        # Belt-and-suspenders: re-check the decoded size in case
                        # get_size() returned a stale value.
                        if image.width * image.height > max_pixels:
                            ratio = (max_pixels / (image.width * image.height)) ** 0.5
                            image = image.resize(
                                (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
                                PILImage.Resampling.LANCZOS
                            )
                    except Exception as e:
                        # A single broken page must not take down the whole
                        # preview: keep its slot so page indices stay aligned.
                        # The user-facing error stays generic; the raw exception
                        # is only logged, never surfaced in the response.
                        page_error = "Bu sayfa önizlenemedi."
                        logger.warning(f"Error rendering page {i} of {file_path}: {e}")
                        image = None
                    finally:
                        if page is not None:
                            page.close()

                    if image is None:
                        thumbnails.append({
                            "page_index": i,
                            "page_number": i + 1,
                            "width": _PLACEHOLDER_WIDTH,
                            "height": _PLACEHOLDER_HEIGHT,
                            "data_url": _failed_page_placeholder(),
                            "error": page_error,
                        })
                        continue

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

                return {
                    "success": True,
                    "file_path": file_path,
                    "total_pages": total_pages,
                    "thumbnails": thumbnails
                }
            finally:
                pdf.close()
        except Exception as e:
            logger.error(f"Error rendering thumbnails: {e}")
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    # ── PDF Operations Bridge ──
    @_serialized
    def merge_pdfs(self, file_paths: List[str], output_path: str) -> Dict[str, Any]:
        """Merge multiple PDF files."""
        try:
            file_paths = file_paths or []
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
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def split_pdf(self, file_path: str, output_dir: str, mode: str = "range", range_str: str = "") -> Dict[str, Any]:
        """Split PDF into multiple files."""
        try:
            clean_file = normalize_path(file_path)
            clean_dir = normalize_path(output_dir)
            
            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            res = split_pdf(clean_file, mode, clean_dir, range_str)
            if res:
                return {"success": True, "output_dir": clean_dir}
            return {"success": False, "error": "Bölme işlemi başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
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
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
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
            if not res or not os.path.exists(clean_output):
                return {"success": False, "error": "Sıkıştırma işlemi başarısız oldu."}

            new_size = os.path.getsize(clean_output)
            raw_savings = (1 - (new_size / original_size)) * 100 if original_size > 0 else 0
            # Report the TRUE figure: a "successful" run may still produce a
            # larger file (e.g. an already-optimized or image-heavy PDF). The
            # frontend warns the user when this value is negative instead of
            # pretending the compression saved space.
            savings_pct = round(raw_savings, 1)

            return {
                "success": True,
                "output_path": clean_output,
                "original_size": original_size,
                "new_size": new_size,
                "savings_pct": savings_pct,
                "grew": savings_pct < 0
            }
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def add_text_watermark(self, file_path: str, output_path: str, text: str, font_size: int = 48, opacity: float = 0.3, angle: int = 45, color: str = "#888888", mode: str = "center") -> Dict[str, Any]:
        """Add text watermark to PDF."""
        wm_warnings = []
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            font_size_val = int(font_size) if font_size is not None else 48
            opacity_val = float(opacity) if opacity is not None else 0.3
            angle_val = int(angle) if angle is not None else 45
            color_val = str(color) if color else "#888888"
            mode_val = str(mode) if mode else "center"

            config = {
                'text': text or "",
                'font_size': font_size_val,
                'opacity': opacity_val,
                'rotation': angle_val,
                'color': color_val,
                'mode': mode_val
            }
            res = add_watermark(clean_file, clean_output, config, warnings=wm_warnings)
            if res:
                response = {"success": True, "output_path": clean_output}
                if wm_warnings:
                    response["warnings"] = wm_warnings
                return response
            return {"success": False, "error": "Filigran eklenemedi."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def add_image_watermark(self, file_path: str, output_path: str, image_path: str, opacity: float = 0.3, angle: int = 0) -> Dict[str, Any]:
        """Add image watermark to PDF."""
        wm_warnings = []
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)
            clean_img = normalize_path(image_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"PDF dosyası bulunamadı: {os.path.basename(clean_file)}"}
            if not os.path.isfile(clean_img):
                return {"success": False, "error": f"Görsel dosyası bulunamadı: {os.path.basename(clean_img)}"}

            opacity_val = float(opacity) if opacity is not None else 0.3
            angle_val = int(angle) if angle is not None else 0

            config = {
                'image_path': clean_img,
                'opacity': opacity_val,
                'rotation': angle_val
            }
            res = add_watermark(clean_file, clean_output, config, warnings=wm_warnings)
            if res:
                response = {"success": True, "output_path": clean_output}
                if wm_warnings:
                    response["warnings"] = wm_warnings
                return response
            return {"success": False, "error": "Görsel filigranı eklenemedi."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def extract_pdf_pages(self, file_path: str, page_numbers: List[int], output_path: str) -> Dict[str, Any]:
        """Extract specific pages from a PDF file."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            res = extract_pages(clean_file, clean_output, page_numbers)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Sayfa çıkarma başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def delete_pdf_pages(self, file_path: str, page_numbers: List[int], output_path: str) -> Dict[str, Any]:
        """Delete specific pages from a PDF file."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            res = delete_pages(clean_file, clean_output, page_numbers)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Sayfa silme başarısız oldu."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def extract_tables(self, file_path: str, output_path: str, pages_str: str = "all") -> Dict[str, Any]:
        """Extract tables from PDF to Excel."""
        try:
            clean_file = normalize_path(file_path)
            clean_output = normalize_path(output_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            extracted_count = extract_tables(clean_file, pages_str, clean_output)
            if extracted_count == 0:
                return {"success": False, "error": "Belgede tablo bulunamadı.", "extracted_count": 0}
            return {"success": True, "extracted_count": extracted_count, "output_path": clean_output}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def images_to_pdf(self, image_paths: List[str], output_path: str, page_size: Any = 'A4') -> Dict[str, Any]:
        """Convert images to single PDF."""
        try:
            image_paths = image_paths or []
            clean_inputs = [normalize_path(p) for p in image_paths if p]
            clean_output = normalize_path(output_path)

            missing_files = [p for p in clean_inputs if not os.path.isfile(p)]
            if missing_files:
                file_names = ", ".join([os.path.basename(p) for p in missing_files])
                return {"success": False, "error": f"Seçilen görsellerden bazıları bulunamadı: {file_names}"}

            if isinstance(page_size, bool):
                page_size_str = 'A4' if page_size else 'Fit to Image'
            elif isinstance(page_size, str) and page_size:
                page_size_str = page_size
            else:
                page_size_str = 'A4'

            res = convert_images_to_pdf(clean_inputs, page_size_str, clean_output)
            if res:
                return {"success": True, "output_path": clean_output}
            return {"success": False, "error": "Görseller PDF'e dönüştürülemedi."}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Get metadata of PDF."""
        try:
            clean_file = normalize_path(file_path)

            if not os.path.isfile(clean_file):
                return {"success": False, "error": f"Dosya bulunamadı: {os.path.basename(clean_file)}"}

            meta = get_metadata(clean_file)
            return {"success": True, "metadata": meta}
        except Exception as e:
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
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
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    @_serialized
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
            return {"success": False, "error": _friendly_pdf_error(e, str(e))}

    def get_translations(self, lang: str = "tr") -> Dict[str, str]:
        """Get all localization strings for specified language."""
        return self.translator.strings.get(lang, self.translator.strings["tr"])
