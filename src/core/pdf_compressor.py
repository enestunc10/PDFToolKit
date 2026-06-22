"""
PDF Compressor Module
Handles PDF compression using pypdf.
"""

from pypdf import PdfReader, PdfWriter
from PIL import Image as PILImage
import os
import logging
from src.core.safety import validate_pdf_input, validate_page_count, MAX_PDF_PAGES

logger = logging.getLogger(__name__)

def compress_pdf(input_path, output_path, quality=65, max_resolution=1500, grayscale=False):
    """
    Compress PDF by reducing image qualities, resizing large images, and optionally converting to grayscale.
    
    Args:
        input_path (str): Path to input PDF
        output_path (str): Path to output PDF
        quality (int): Image compression quality (1-100)
        max_resolution (int): Maximum width or height of images. Images exceeding this will be downsampled.
        grayscale (bool): If True, converts images to grayscale to significantly reduce file size.
        
    Returns:
        bool: True if successful
    """
    # --- Input validation ---
    validate_pdf_input(input_path)
    quality = max(1, min(100, int(quality)))
    max_resolution = max(72, int(max_resolution))

    try:
        reader = PdfReader(input_path)
        validate_page_count(len(reader.pages), MAX_PDF_PAGES)
        writer = PdfWriter()
        
        for page in reader.pages:
            writer.add_page(page)
            
        for page in writer.pages:
            # 1. Compress and process Image Objects using Pillow
            if hasattr(page, 'images'):
                for img in page.images:
                    try:
                        new_img = img.image
                        
                        if grayscale:
                            # Convert to Grayscale ('L' mode) to massively reduce size
                            new_img = new_img.convert('L')
                        else:
                            # Ensure image is in a compressed-friendly format (RGB or L)
                            if new_img.mode in ('RGBA', 'P', 'LA'):
                                background = PILImage.new('RGB', new_img.size, (255, 255, 255))
                                if new_img.mode == 'RGBA' or new_img.mode == 'LA':
                                    # Handle alpha mask
                                    mask = new_img.split()[-1]
                                    background.paste(new_img, mask=mask)
                                else:
                                    background.paste(new_img)
                                new_img = background
                            elif new_img.mode not in ('RGB', 'L'):
                                new_img = new_img.convert('RGB')
                        
                        # Resize (downsample) if image is larger than max_resolution
                        orig_w, orig_h = new_img.size
                        if orig_w > max_resolution or orig_h > max_resolution:
                            ratio = min(max_resolution / orig_w, max_resolution / orig_h)
                            new_w = int(orig_w * ratio)
                            new_h = int(orig_h * ratio)
                            # Use high-quality LANCZOS filter for downsampling
                            new_img = new_img.resize((new_w, new_h), PILImage.Resampling.LANCZOS)
                        
                        # Replace image in PDF with lower quality JPEG encoding
                        img.replace(new_img, quality=quality)
                    except Exception as e:
                        logger.warning(f"Skipping an image compression due to error: {e}")

            # 2. Compress Content Streams
            try:
                page.compress_content_streams()
            except Exception as e:
                logger.warning(f"Content stream compression skipped: {e}")
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
            
        return True
        
    except Exception as e:
        logger.error(f"Compression error: {e}", exc_info=True)
        raise Exception(f"Sıkıştırma hatası: {str(e)}")

def get_file_size(path):
    """Get file size in readable format."""
    if not os.path.exists(path):
        return "0 B"
    
    size = os.path.getsize(path)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"
