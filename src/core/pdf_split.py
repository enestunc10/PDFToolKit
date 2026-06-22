from pypdf import PdfReader, PdfWriter
import os
import logging
from src.core.safety import validate_pdf_input, validate_page_count, MAX_PDF_PAGES

logger = logging.getLogger(__name__)

def parse_range(range_str, max_pages):
    """
    Parses a range string (e.g., "1-3, 5, 8-10") into a set of 0-indexed page numbers.
    """
    pages = set()
    parts = range_str.split(',')
    for part in parts:
        part = part.strip()
        if '-' in part:
            sub = part.split('-', 1)  # max 1 split → "1-2-3" gibi hatalı giriş güvenle ele alınır
            if len(sub) != 2 or not sub[0].isdigit() or not sub[1].isdigit():
                continue  # Geçersiz aralığı atla, crash'e izin verme
            start_n, end_n = int(sub[0]), int(sub[1])
            # Adjust for 0-index and bounds
            start_n = max(1, start_n) - 1
            end_n = min(max_pages, end_n) - 1
            for i in range(start_n, end_n + 1):
                pages.add(i)
        else:
            if part.isdigit():
                page = int(part) - 1
                if 0 <= page < max_pages:
                    pages.add(page)
    return sorted(list(pages))

def split_pdf(input_path, mode, output_param, strip_metadata=False):
    """
    Splits a PDF file.
    
    Args:
        input_path (str): Path to source PDF.
        mode (str): "range" or "all".
        output_param (str): 
            If mode="range": "output_dir|range_string"
            If mode="all": "output_dir|"
        strip_metadata (bool): If True, removes sensitive metadata and sets minimal info.
            
    Returns:
        bool: True if successful.
    """
    try:
        validate_pdf_input(input_path)
        with open(input_path, 'rb') as pdf_file:
            reader = PdfReader(pdf_file)
            total_pages = len(reader.pages)
            validate_page_count(total_pages, MAX_PDF_PAGES)
            
            parts = output_param.split('|', 1)  # max 1 split → fazladan '|' olan yollarda güvenli
            if len(parts) != 2:
                raise ValueError("output_param '|' ayırıcısı içermelidir (örn. 'output_dir|range').")
            output_dir, param = parts
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            
            if mode == "range":
                pages_to_extract = parse_range(param, total_pages)
                if not pages_to_extract:  # Geçersiz/boş aralık → sessizce boş PDF oluşturmak yerine hata dön
                     logger.warning(f"parse_range bos liste donurdu, param={param!r}")
                     raise ValueError("Geçersiz veya boş sayfa aralığı girdiniz.")
                writer = PdfWriter()
                for p in pages_to_extract:
                    writer.add_page(reader.pages[p])
                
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
                
                output_file = os.path.join(output_dir, f"{base_name}_split.pdf")
                if os.path.normpath(os.path.abspath(output_file)).lower() == os.path.normpath(os.path.abspath(input_path)).lower():
                    raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")
                with open(output_file, "wb") as f:
                    writer.write(f)
                    
            elif mode == "all":
                for i in range(total_pages):
                    writer = PdfWriter()
                    writer.add_page(reader.pages[i])
                    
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
                        
                    output_file = os.path.join(output_dir, f"{base_name}_page_{i+1}.pdf")
                    if os.path.normpath(os.path.abspath(output_file)).lower() == os.path.normpath(os.path.abspath(input_path)).lower():
                        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")
                    with open(output_file, "wb") as f:
                        writer.write(f)
                        
        return True
    except Exception as e:
        logger.error(f"Error splitting PDF: {e}", exc_info=True)
        raise
