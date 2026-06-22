from pypdf import PdfWriter, PdfReader
import logging
from src.core.safety import validate_pdf_input, validate_page_count, MAX_PDF_PAGES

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

        # Validate all inputs before starting
        for pdf in file_list:
            validate_pdf_input(pdf)

        # Check total page count won't blow up
        total_pages = 0
        for pdf in file_list:
            with open(pdf, 'rb') as f:
                reader = PdfReader(f)
                total_pages += len(reader.pages)
            if total_pages > MAX_PDF_PAGES:
                raise ValueError(
                    f"Toplam sayfa sayısı ({total_pages}) izin verilen limiti ({MAX_PDF_PAGES}) aşıyor."
                )

        merger = PdfWriter()
        for pdf in file_list:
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

        merger.write(output_path)
        merger.close()
        return True
    except Exception as e:
        logger.error(f"Error merging PDFs: {e}", exc_info=True)
        raise
