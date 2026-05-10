from PIL import Image
import os
import logging

logger = logging.getLogger(__name__)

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

        images = []
        for file in file_list:
            img = Image.open(file)
            if img.mode == 'RGBA':
                img = img.convert('RGB')
            images.append(img)

        # TODO: Implement resizing logic based on page_size
        # For now, we'll just save them as is (Fit to Image behavior essentially)
        
        if images:
            images[0].save(
                output_path, "PDF", resolution=100.0, save_all=True, append_images=images[1:]
            )
            return True
        return False
    except Exception as e:
        logger.error(f"Img2PDF error: {e}", exc_info=True)
        return False
