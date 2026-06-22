from PIL import Image
import os
import logging
from src.core.safety import (
    validate_image_input,
    MAX_IMAGE_COUNT,
    MAX_IMAGE_PIXELS,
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
    
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)
    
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
            return False

        if len(file_list) > MAX_IMAGE_COUNT:
            raise ValueError(
                f"Fazla görsel seçildi ({len(file_list)}). "
                f"Maksimum {MAX_IMAGE_COUNT} dosyaya izin veriliyor."
            )

        images = []
        for file in file_list:
            validate_image_input(file)
            with Image.open(file) as img:
                w, h = img.size
                if w <= 0 or h <= 0:
                    raise ValueError(f"{os.path.basename(file)}: Geçersiz resim boyutu ({w}x{h}).")
                if w * h > MAX_IMAGE_PIXELS:
                    raise ValueError(
                        f"{os.path.basename(file)}: Görsel çok büyük "
                        f"({w}x{h} = {w*h:,} px). Maksimum {MAX_IMAGE_PIXELS:,} piksel."
                    )
                
                # Copy or convert image before leaving the block
                if img.mode == 'RGBA':
                    # Flatten alpha onto white background
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    processed_img = background
                else:
                    processed_img = img.convert('RGB')
                
                # Apply page size formatting
                if page_size in PAGE_SIZES:
                    page_w, page_h = PAGE_SIZES[page_size]
                    processed_img = _fit_image_to_page(processed_img, page_w, page_h)
                else:
                    # If the image was not processed and is still the original reference,
                    # copy it to release the file handle.
                    if processed_img is img:
                        processed_img = img.copy()
            
            images.append(processed_img)

        if images:
            images[0].save(
                output_path, "PDF", resolution=100.0, save_all=True, append_images=images[1:]
            )
            return True
        return False
    except Exception as e:
        logger.error(f"Img2PDF error: {e}", exc_info=True)
        raise

