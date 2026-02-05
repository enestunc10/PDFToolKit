"""
OCR Engine Module
Uses pypdfium2 (Apache 2.0 / BSD License) instead of Poppler (GPL).
No GPL/AGPL dependencies - safe for commercial use.
"""

import pytesseract
import pypdfium2 as pdfium
from PIL import Image
import os
import shutil


def setup_tesseract():
    """
    Attempts to locate Tesseract in common installation paths
    and configures it for use.
    
    Returns:
        str: Path to tesseract executable, or None if not found
    """
    tesseract_cmd = shutil.which("tesseract")
    if not tesseract_cmd:
        # Common Windows paths
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expanduser(r"~\AppData\Local\Tesseract-OCR\tesseract.exe")
        ]
        for path in common_paths:
            if os.path.exists(path):
                tesseract_cmd = path
                break
    
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    return tesseract_cmd


def pdf_to_images(pdf_path, dpi=200):
    """
    Convert PDF pages to PIL Images using pypdfium2.
    pypdfium2 is Apache 2.0 licensed - no GPL/Poppler dependency.
    
    Args:
        pdf_path (str): Path to PDF file
        dpi (int): Resolution for rendering (default 200)
        
    Returns:
        list: List of PIL Image objects
    """
    images = []
    
    try:
        pdf = pdfium.PdfDocument(pdf_path)
        
        for page_index in range(len(pdf)):
            page = pdf[page_index]
            
            # Calculate scale for desired DPI (pdfium default is 72 DPI)
            scale = dpi / 72
            
            # Render page to bitmap
            bitmap = page.render(scale=scale)
            
            # Convert to PIL Image
            pil_image = bitmap.to_pil()
            images.append(pil_image)
        
        pdf.close()
        
    except Exception as e:
        raise Exception(f"PDF görüntüye dönüştürme hatası: {str(e)}")
    
    return images


def run_ocr(input_path, lang, output_format):
    """
    Runs OCR on a PDF or Image file.
    Uses pypdfium2 (Apache 2.0) for PDF rendering - no Poppler/GPL dependency.
    
    Args:
        input_path (str): Path to source file.
        lang (str): Language code (e.g., 'eng', 'tur', 'eng+tur').
        output_format (str): 'txt' or 'pdf'.
        
    Returns:
        str: Path to output file if successful, None otherwise.
    """
    tesseract_path = setup_tesseract()
    
    if not tesseract_path:
        raise Exception("Tesseract-OCR bulunamadı! Lütfen Tesseract'ı kurun ve PATH'e ekleyin.")

    try:
        base_name = os.path.splitext(input_path)[0]
        ext = os.path.splitext(input_path)[1].lower()
        
        images = []
        if ext == '.pdf':
            # Convert PDF to images using pypdfium2 (Apache 2.0 licensed)
            images = pdf_to_images(input_path, dpi=200)
                
        elif ext in ['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.tif']:
            images = [Image.open(input_path)]
        else:
            raise Exception(f"Desteklenmeyen dosya formatı: {ext}")

        if not images:
            raise Exception("Görüntü oluşturulamadı.")

        if output_format == 'txt':
            full_text = ""
            for img in images:
                text = pytesseract.image_to_string(img, lang=lang)
                full_text += text + "\n\n"
            
            output_file = f"{base_name}_ocr.txt"
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(full_text)
            return output_file

        elif output_format == 'pdf':
            # Create searchable PDF
            output_file = f"{base_name}_ocr.pdf"
            
            from PyPDF2 import PdfWriter, PdfReader
            import io
            
            merger = PdfWriter()
            for img in images:
                pdf_bytes = pytesseract.image_to_pdf_or_hocr(img, extension='pdf', lang=lang)
                merger.append(PdfReader(io.BytesIO(pdf_bytes)))
            
            with open(output_file, "wb") as f:
                merger.write(f)
            
            return output_file

    except Exception as e:
        raise Exception(f"OCR hatası: {str(e)}")
