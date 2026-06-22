"""
PDF Watermark Module
Uses ReportLab (BSD License) and pypdf for watermark generation and application.
ReportLab supports transparency properly for watermarks.
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
import os
import tempfile
import io
import math
import logging
from src.core.safety import (
    validate_pdf_input,
    validate_image_input,
    MAX_IMAGE_PIXELS,
)

logger = logging.getLogger(__name__)


def register_fonts():
    """Register system fonts for use in watermarks."""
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
    
    return font_registered or "DejaVuSans"


def create_watermark_pdf(width, height, text=None, image_path=None,
                         opacity=0.3, rotation=45, font_size=50, color="#888888"):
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
        
    Returns:
        bytes: PDF content as bytes
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(width, height))
    
    # Parse color
    if color.startswith('#'):
        r = int(color[1:3], 16) / 255.0
        g = int(color[3:5], 16) / 255.0
        b = int(color[5:7], 16) / 255.0
    else:
        r, g, b = 0.5, 0.5, 0.5
    
    if text:
        # Register and set font
        font_name = register_fonts()
        c.setFont(font_name, font_size)
        
        # Set color with opacity/alpha
        c.setFillColor(Color(r, g, b, alpha=opacity))
        
        # Calculate text dimensions
        text_width = c.stringWidth(text, font_name, font_size)
        text_height = font_size
        
        # Calculate diagonal spacing for tiling
        diagonal = math.sqrt(text_width**2 + text_height**2) + 50
        
        # Tile watermarks across the page
        c.saveState()
        
        # Calculate number of tiles needed
        num_x = int(width / diagonal) + 3
        num_y = int(height / diagonal) + 3
        
        # Start from negative positions to ensure full coverage
        start_x = -diagonal
        start_y = -diagonal
        
        for i in range(-1, num_y + 1):
            for j in range(-1, num_x + 1):
                x = start_x + j * diagonal
                y = start_y + i * diagonal
                
                c.saveState()
                c.translate(x + diagonal/2, y + diagonal/2)
                c.rotate(rotation)
                c.drawCentredString(0, 0, text)
                c.restoreState()
        
        c.restoreState()
        
    elif image_path and os.path.exists(image_path):
        # Validate image before loading into ReportLab
        validate_image_input(image_path)
        from PIL import Image as _PILImage
        with _PILImage.open(image_path) as _probe:
            w_px, h_px = _probe.size
        if w_px <= 0 or h_px <= 0:
            raise ValueError(f"Geçersiz resim boyutu ({w_px}x{h_px}).")
        if w_px * h_px > MAX_IMAGE_PIXELS:
            raise ValueError(
                f"Görsel çok büyük ({w_px}x{h_px} px). "
                f"Maksimum {MAX_IMAGE_PIXELS:,} piksel izin veriliyor."
            )
        # Draw image watermark
        from reportlab.lib.utils import ImageReader
        
        try:
            img = ImageReader(image_path)
            img_width, img_height = img.getSize()
            if img_width <= 0 or img_height <= 0:
                raise ValueError("Filigran görselinin genişliği veya yüksekliği sıfır olamaz.")
            
            # Scale image to fit (max 40% of page)
            max_width = width * 0.4
            max_height = height * 0.4
            
            scale = min(max_width / img_width, max_height / img_height)
            scaled_width = img_width * scale
            scaled_height = img_height * scale
            
            # Center position
            x = (width - scaled_width) / 2
            y = (height - scaled_height) / 2
            
            # Apply rotation around center
            c.saveState()
            c.translate(width/2, height/2)
            c.rotate(rotation)
            c.translate(-scaled_width/2, -scaled_height/2)
            
            # Draw with opacity (ReportLab supports this)
            c.setFillAlpha(opacity)
            c.setStrokeAlpha(opacity)
            c.drawImage(image_path, 0, 0, width=scaled_width, height=scaled_height, 
                       mask='auto', preserveAspectRatio=True)
            
            c.restoreState()
            
        except Exception as e:
            logger.error(f"Image watermark error: {e}")
    
    c.save()
    buffer.seek(0)
    return buffer.read()
def add_watermark(input_path, output_path, watermark_config, strip_metadata=False):
    """
    Apply watermark to PDF.
    
    Args:
        input_path (str): Input PDF path
        output_path (str): Output PDF path
        watermark_config (dict): Configuration for watermark
            - text (str): Text content
            - image_path (str): Image path for image watermark
            - opacity (float): 0.0 to 1.0
            - rotation (int): Rotation angle
            - font_size (int): Font size for text
            - color (str): Hex color
        strip_metadata (bool): If True, removes sensitive metadata and sets minimal info.
            
    Returns:
        bool: True if successful
    """
    try:
        validate_pdf_input(input_path)
        with open(input_path, 'rb') as pdf_file:
            reader = PdfReader(pdf_file)
            writer = PdfWriter()
            
            for page_num, page in enumerate(reader.pages):
                # Get page dimensions
                media_box = page.mediabox
                page_width = float(media_box.width)
                page_height = float(media_box.height)
                
                # Create watermark PDF for this page size
                watermark_pdf_bytes = create_watermark_pdf(
                    page_width, page_height,
                    text=watermark_config.get('text'),
                    image_path=watermark_config.get('image_path'),
                    opacity=watermark_config.get('opacity', 0.3),
                    rotation=watermark_config.get('rotation', 45),
                    font_size=watermark_config.get('font_size', 50),
                    color=watermark_config.get('color', '#888888')
                )
                
                # Read the watermark PDF
                watermark_reader = PdfReader(io.BytesIO(watermark_pdf_bytes))
                watermark_page = watermark_reader.pages[0]
                
                # Merge watermark ON TOP of the original content
                # This ensures watermark is visible even on image-based PDFs
                page.merge_page(watermark_page)
                
                # Add the merged page to writer
                writer.add_page(page)
            
            # Preserve or strip metadata
            if strip_metadata:
                from datetime import datetime
                now = datetime.now().strftime('D:%Y%m%d%H%M%S')
                writer.add_metadata({
                    '/Producer': 'PDFToolKit',
                    '/CreationDate': now,
                    '/ModDate': now
                })
            elif reader.metadata:
                writer.add_metadata(reader.metadata)
                
            # Write output
            with open(output_path, 'wb') as f:
                writer.write(f)
        
        return True
        
    except Exception as e:
        raise Exception(f"Filigran ekleme hatası: {str(e)}")
 
 
def apply_watermark(input_path, output_path, watermark_config, strip_metadata=False):
    """
    Alias for add_watermark for backward compatibility.
    """
    return add_watermark(input_path, output_path, watermark_config, strip_metadata=strip_metadata)
