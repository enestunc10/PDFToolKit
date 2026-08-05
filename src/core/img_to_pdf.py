from PIL import Image, ImageOps
import os
import uuid
import logging
from src.core.safety import (
    validate_image_input,
    MAX_IMAGE_COUNT,
    MAX_IMAGE_PIXELS,
    MAX_TOTAL_IMAGE_PIXELS,
)

logger = logging.getLogger(__name__)

# Page dimensions in pixels at 100 DPI
PAGE_SIZES = {
    'A4': (827, 1169),        # 8.27 x 11.69 inches
    'Letter': (850, 1100),    # 8.5 x 11 inches
}

def _fit_image_to_page(img, page_width, page_height, margin=40):
    """
    Resize image to fit within page dimensions (with margin) and center it
    on a white background of the exact page size.
    
    Args:
        img: PIL Image object (RGB mode)
        page_width: Target page width in pixels
        page_height: Target page height in pixels
        margin: Margin in pixels on each side
        
    Returns:
        PIL Image: Image centered on white page background
    """
    available_w = page_width - (2 * margin)
    available_h = page_height - (2 * margin)
    
    # Calculate scale to fit within available area while maintaining aspect ratio
    img_w, img_h = img.size
    if img_w <= 0 or img_h <= 0:
        raise ValueError("Resim boyutları sıfır veya sıfırdan küçük olamaz.")
    scale = min(available_w / img_w, available_h / img_h)
    
    # Only downscale, don't upscale small images beyond their native resolution
    if scale > 1.0:
        scale = 1.0
    
    new_w = max(1, int(img_w * scale))
    new_h = max(1, int(img_h * scale))
    
    # Resize image
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    
    # Create white page background
    page = Image.new('RGB', (page_width, page_height), (255, 255, 255))
    
    # Center the image on the page
    x_offset = (page_width - new_w) // 2
    y_offset = (page_height - new_h) // 2
    page.paste(resized, (x_offset, y_offset))
    
    return page

def convert_images_to_pdf(file_list, page_size, output_path):
    """
    Converts a list of images to a single PDF.
    
    Args:
        file_list (list): List of image file paths.
        page_size (str): 'A4', 'Letter', or 'Fit to Image'.
        output_path (str): Destination PDF path.
        
    Returns:
        bool: True if successful.
    """
    try:
        if not file_list:
            raise ValueError("Dönüştürülecek resim dosyası seçilmedi.")

        if len(file_list) > MAX_IMAGE_COUNT:
            raise ValueError(
                f"Fazla görsel seçildi ({len(file_list)}). "
                f"Maksimum {MAX_IMAGE_COUNT} dosyaya izin veriliyor."
            )

        images = []
        total_pixels = 0
        for file in file_list:
            validate_image_input(file)
            with Image.open(file) as _opened:
                # Reject from the header BEFORE honoring EXIF orientation:
                # exif_transpose on an oriented image forces a full pixel
                # decode, so a huge image must be refused without allocating
                # its bitmap first.
                _w, _h = _opened.size
                if _w <= 0 or _h <= 0:
                    raise ValueError(f"{os.path.basename(file)}: Geçersiz resim boyutu ({_w}x{_h}).")
                if _w * _h > MAX_IMAGE_PIXELS:
                    raise ValueError(
                        f"{os.path.basename(file)}: Görsel çok büyük "
                        f"({_w}x{_h} = {_w*_h:,} px). Maksimum {MAX_IMAGE_PIXELS:,} piksel."
                    )

                # Honor EXIF orientation so phone photos (orientation 6/8) are
                # embedded the way they display, not sideways. Returns the same
                # image (no copy) when no orientation tag exists.
                img = ImageOps.exif_transpose(_opened)
                w, h = img.size
                
                # Copy or convert image before leaving the block
                has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
                if has_alpha:
                    # Convert to RGBA and flatten alpha onto white background
                    rgba_img = img.convert('RGBA')
                    background = Image.new('RGB', rgba_img.size, (255, 255, 255))
                    background.paste(rgba_img, mask=rgba_img.split()[3])
                    processed_img = background
                else:
                    processed_img = img.convert('RGB')
                
                # Apply page size formatting
                if page_size in PAGE_SIZES:
                    page_w, page_h = PAGE_SIZES[page_size]
                    processed_img = _fit_image_to_page(processed_img, page_w, page_h)

                # Aggregate budget: bound total retained memory across all images.
                # A4/Letter fitting caps each page to ~0.8 MP, but "Fit to Image"
                # keeps native resolutions, so an unbounded total could exhaust
                # memory long before MAX_IMAGE_COUNT is reached.
                w, h = processed_img.size
                if total_pixels + (w * h) > MAX_TOTAL_IMAGE_PIXELS:
                    raise ValueError(
                        f"Seçilen görsellerin toplam boyutu çok büyük. "
                        f"Maksimum toplam {MAX_TOTAL_IMAGE_PIXELS:,} piksele izin veriliyor."
                    )
                total_pixels += w * h
            
            images.append(processed_img)

        if not images:
            raise ValueError("İşlenecek geçerli resim dosyası bulunamadı.")

        # Write to output atomically: stage to a temp sibling and replace on
        # success so a failed write never truncates a pre-existing file.
        staged_output = f"{output_path}.{uuid.uuid4().hex[:8]}.part.pdf"
        try:
            images[0].save(
                staged_output, "PDF", resolution=100.0, save_all=True, append_images=images[1:]
            )
            os.replace(staged_output, output_path)
        except Exception:
            try:
                if os.path.exists(staged_output):
                    os.remove(staged_output)
            except OSError:
                pass
            raise
        return True
    except Exception as e:
        logger.error(f"Img2PDF error: {e}", exc_info=True)
        raise

