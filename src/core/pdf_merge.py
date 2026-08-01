from pypdf import PdfWriter, PdfReader
import os
import logging
from src.core.safety import validate_pdf_input, normalize_path, MAX_PDF_PAGES

logger = logging.getLogger(__name__)

def merge_pdfs(file_list, output_path, strip_metadata=False):
    """
    Merges a list of PDF files into a single PDF.
    
    Args:
        file_list (list): List of file paths to merge.
        output_path (str): Destination path for the merged PDF.
        strip_metadata (bool): If True, removes sensitive metadata and sets minimal info.
    
    Returns:
        bool: True if successful, False otherwise.
    """
    try:
        if not file_list:
            raise ValueError("Birleştirilecek dosya listesi boş.")

        norm_output = normalize_path(output_path)
        if not norm_output:
            raise ValueError("Çıktı dosyası yolu boş olamaz.")

        # Normalize and validate all input paths
        clean_file_list = []
        for pdf in file_list:
            clean_pdf = validate_pdf_input(pdf)
            if clean_pdf == norm_output:
                raise ValueError("Hata: Çıktı dosyası ile kaynak dosyalardan biri aynı olamaz. Lütfen farklı bir isim veya konum seçin.")
            clean_file_list.append(clean_pdf)

        # Check total page count won't blow up
        total_pages = 0
        for pdf in clean_file_list:
            with open(pdf, 'rb') as f:
                reader = PdfReader(f)
                total_pages += len(reader.pages)
            if total_pages > MAX_PDF_PAGES:
                raise ValueError(
                    f"Toplam sayfa sayısı ({total_pages}) izin verilen limiti ({MAX_PDF_PAGES}) aşıyor."
                )

        merger = PdfWriter()
        for pdf in clean_file_list:
            merger.append(pdf)

        if strip_metadata:
            merger._info.clear()
            from datetime import datetime
            now = datetime.now().strftime('D:%Y%m%d%H%M%S')
            merger.add_metadata({
                '/Producer': 'PDFToolKit',
                '/CreationDate': now,
                '/ModDate': now
            })

        merger.write(norm_output)
        merger.close()
        return True
    except Exception as e:
        logger.error(f"Error merging PDFs: {e}", exc_info=True)
        raise
