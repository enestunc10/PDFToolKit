from PyPDF2 import PdfWriter, PdfReader
import logging

logger = logging.getLogger(__name__)

def merge_pdfs(file_list, output_path):
    """
    Merges a list of PDF files into a single PDF.
    
    Args:
        file_list (list): List of file paths to merge.
        output_path (str): Destination path for the merged PDF.
    
    Returns:
        bool: True if successful, False otherwise.
    """
    try:
        merger = PdfWriter()
        
        for pdf in file_list:
            merger.append(pdf)
            
        merger.write(output_path)
        merger.close()
        return True
    except Exception as e:
        logger.error(f"Error merging PDFs: {e}", exc_info=True)
        return False
