from PyPDF2 import PdfReader, PdfWriter
import os
import logging

logger = logging.getLogger(__name__)

def lock_pdf(input_path, password):
    """
    Encrypts a PDF file with a password.
    
    Args:
        input_path (str): Path to the source PDF.
        password (str): Password to set.
        
    Returns:
        str: Path to the encrypted PDF file.
    """
    try:
        reader = PdfReader(input_path)
        writer = PdfWriter()

        # Add all pages to writer
        for page in reader.pages:
            writer.add_page(page)

        # Encrypt
        writer.encrypt(password)

        # Generate output path (avoid overwriting existing files)
        base_name = os.path.splitext(input_path)[0]
        output_path = f"{base_name}_locked.pdf"
        counter = 1
        while os.path.exists(output_path):
            output_path = f"{base_name}_locked_{counter}.pdf"
            counter += 1

        with open(output_path, "wb") as f:
            writer.write(f)
            
        return output_path
    except Exception as e:
        logger.error(f"PDF lock error: {e}", exc_info=True)
        raise Exception(f"Failed to lock PDF: {str(e)}")
