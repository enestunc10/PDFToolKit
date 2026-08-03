"""
PDF Watermark Module
Uses ReportLab (BSD License) and pypdf for watermark generation and application.
ReportLab supports transparency properly for watermarks.
"""

from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
import os
import io
import math
import logging
import threading
from src.core.safety import (
    validate_pdf_input,
    validate_image_input,
    MAX_IMAGE_PIXELS,
)

logger = logging.getLogger(__name__)


_cached_font_name = None
_font_lock = threading.Lock()

def register_fonts():
    """Register system fonts for use in watermarks (cached after first call)."""
    global _cached_font_name
    if _cached_font_name is not None:
        return _cached_font_name

    with _font_lock:
        if _cached_font_name is not None:
            return _cached_font_name

        font_registered = False
        
        # Try to register the bundled font
        font_paths = [
            ("BundledFont","fonts/bundled.ttf"),
            ("BundledFont","fonts/bundled.ttf"),
            ("DejaVuSans", "fonts/bundled.ttf"),
        ]
        
        for font_name, font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    font_registered = font_name
                    break
                except Exception as e:
                    logger.debug(f"Font registration skipped ({font_name}): {e}")
        
        _cached_font_name = font_registered or "DejaVuSans"
        return _cached_font_name


def _sanitize_text_for_standard_font(text):
    turkish_map = {
        'ş': 's', 'Ş': 'S',
        'ğ': 'g', 'Ğ': 'G',
        'ı': 'i', 'İ': 'I',
        'ç': 'c', 'Ç': 'C',
        'ö': 'o', 'Ö': 'O',
        'ü': 'u', 'Ü': 'U'
    }
    res = []
    for char in text:
        if char in turkish_map:
            res.append(turkish_map[char])
        else:
            try:
                char.encode('latin-1')
                res.append(char)
            except UnicodeEncodeError:
                res.append('?')
    return "".join(res)


def create_watermark_pdf(width, height, text=None, image_path=None,
                         opacity=0.3, rotation=45, font_size=50, color="#888888",
                         mode="center"):
    """
    Create a PDF with transparent watermark using ReportLab.
    
    Args:
        width (float): Page width in points
        height (float): Page height in points
        text (str): Text content for watermark
        image_path (str): Path to image for watermark
        opacity (float): 0.0 to 1.0
        rotation (int): Rotation angle in degrees
        font_size (int): Font size for text
        color (str): Hex color string
        mode (str): 'center' or 'tile'
        
    Returns:
        bytes: PDF content as bytes
    """
    has_text = text and str(text).strip()
    has_image = image_path and os.path.exists(str(image_path))
    if not has_text and not has_image:
        raise ValueError("Filigran için metin veya görsel belirtilmelidir.")

    # Clamp opacity to a valid ReportLab alpha range (0..1). Otherwise values
    # outside the range make ReportLab raise "setFillAlpha invalid value" and
    # the whole watermark operation fails.
    try:
        opacity = float(opacity)
    except (TypeError, ValueError):
        opacity = 0.3
    opacity = max(0.0, min(1.0, opacity))

    buffer = io.BytesIO()

    # Cap page dimensions to prevent resource exhaustion from crafted PDFs with
    # enormous MediaBox values. The tile loop iterates proportionally to
    # (width/step_x)*(height/step_y); without a cap, a 1M×1M pt page would
    # produce ~52M draw calls. Use the same 80M pixel budget as the thumbnail
    # and rasterize renderers (at 1 pt ≈ 1 unit, this gives ~8944×8944 pt max).
    MAX_WATERMARK_AREA = 80_000_000  # points²
    page_area = float(width) * float(height)
    if page_area > MAX_WATERMARK_AREA:
        scale = (MAX_WATERMARK_AREA / page_area) ** 0.5
        width = width * scale
        height = height * scale
        logger.warning(
            "Watermark page dimensions capped from %.0fx%.0f to %.0fx%.0f "
            "(area exceeded %d pt² budget)",
            width / scale, height / scale, width, height, MAX_WATERMARK_AREA,
        )

    c = canvas.Canvas(buffer, pagesize=(width, height))
    
    # Parse hex color
    if isinstance(color, str) and color.startswith('#') and len(color) == 7:
        try:
            r = int(color[1:3], 16) / 255.0
            g = int(color[3:5], 16) / 255.0
            b = int(color[5:7], 16) / 255.0
        except ValueError:
            r, g, b = 0.5, 0.5, 0.5
    else:
        r, g, b = 0.5, 0.5, 0.5
    
    if has_text:
        font_name = register_fonts()
        if font_name == "BundledFont":
            text = _sanitize_text_for_standard_font(text)
        c.setFont(font_name, font_size)
        c.setFillColor(Color(r, g, b, alpha=opacity))
        
        text_width = c.stringWidth(text, font_name, font_size)
        text_height = font_size
        
        if mode == "tile":
            step_x = max(160.0, text_width + 80.0)
            step_y = max(120.0, text_height + 80.0)
            
            y = -step_y
            while y < height + step_y * 2:
                x = -step_x
                while x < width + step_x * 2:
                    c.saveState()
                    c.translate(x, y)
                    c.rotate(rotation)
                    c.drawCentredString(0, 0, text)
                    c.restoreState()
                    x += step_x
                y += step_y
        else:  # 'center'
            c.saveState()
            c.translate(width / 2.0, height / 2.0)
            c.rotate(rotation)
            c.drawCentredString(0, 0, text)
            c.restoreState()
            
    if has_image:
        validate_image_input(image_path)
        from PIL import Image as _PILImage
        try:
            with _PILImage.open(image_path) as _probe:
                w_px, h_px = _probe.size
        except Exception as e:
            raise RuntimeError(f"Görsel filigranı okunamadı: {e}")
        if w_px <= 0 or h_px <= 0:
            raise ValueError(f"Geçersiz resim boyutu ({w_px}x{h_px}).")
        if w_px * h_px > MAX_IMAGE_PIXELS:
            raise ValueError(
                f"Görsel çok büyük ({w_px}x{h_px} px). "
                f"Maksimum {MAX_IMAGE_PIXELS:,} piksel izin veriliyor."
            )
            
        try:
            from reportlab.lib.utils import ImageReader
            img = ImageReader(image_path)
            img_width, img_height = img.getSize()
            
            # Scale image to fit max 50% of page
            max_w = width * 0.5
            max_h = height * 0.5
            scale = min(max_w / img_width, max_h / img_height)
            sw = img_width * scale
            sh = img_height * scale
            
            c.saveState()
            c.translate(width / 2.0, height / 2.0)
            c.rotate(rotation)
            c.setFillAlpha(opacity)
            c.setStrokeAlpha(opacity)
            c.drawImage(image_path, -sw / 2.0, -sh / 2.0, width=sw, height=sh, 
                       mask='auto', preserveAspectRatio=True)
            c.restoreState()
            
        except Exception as e:
            logger.error(f"Image watermark error: {e}")
            raise RuntimeError(f"Görsel filigranı eklenemedi: {e}")
    
    c.save()
    buffer.seek(0)
    return buffer.read()
def add_watermark(input_path, output_path, watermark_config, strip_metadata=False):
    """
    Apply watermark to PDF via PDFDocumentEngine.
    """
    from src.core.document_engine import PDFDocumentEngine, MetadataPolicy
    policy = MetadataPolicy(MetadataPolicy.STRIP if strip_metadata else MetadataPolicy.PRESERVE)
    return PDFDocumentEngine.transform(
        input_path=input_path,
        output_path=output_path,
        watermark_config=watermark_config,
        metadata_policy=policy
    )


def apply_watermark(input_path, output_path, watermark_config, strip_metadata=False):
    """
    Alias for add_watermark for backward compatibility.
    """
    return add_watermark(input_path, output_path, watermark_config, strip_metadata=strip_metadata)

