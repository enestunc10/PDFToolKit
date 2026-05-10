from PyPDF2 import PdfReader, PdfWriter
import os
import logging

logger = logging.getLogger(__name__)

def unlock_pdf(input_path, password):
    """
    Removes password protection from a PDF file.
    
    Args:
        input_path (str): Path to the locked PDF.
        password (str): Password to unlock the file.
        
    Returns:
        str: Path to the unlocked PDF file.
    """
    try:
        reader = PdfReader(input_path)
        
        if reader.is_encrypted:
            if not reader.decrypt(password):
                raise Exception("Incorrect password!")
        else:
            # If not encrypted, just copy it, but maybe warn?
            # For now, we'll just proceed to save it as "unlocked"
            pass

        writer = PdfWriter()

        # Add all pages to writer
        for page in reader.pages:
            writer.add_page(page)

        # Generate output path (avoid overwriting existing files)
        base_name = os.path.splitext(input_path)[0]
        output_path = f"{base_name}_unlocked.pdf"
        counter = 1
        while os.path.exists(output_path):
            output_path = f"{base_name}_unlocked_{counter}.pdf"
            counter += 1

        with open(output_path, "wb") as f:
            writer.write(f)
            
        return output_path
    except Exception as e:
        logger.error(f"PDF unlock error: {e}", exc_info=True)
        raise Exception(f"Failed to unlock PDF: {str(e)}")
