from PyPDF2 import PdfReader, PdfWriter
import os
import logging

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
            start, end = map(int, part.split('-'))
            # Adjust for 0-index and bounds
            start = max(1, start) - 1
            end = min(max_pages, end) - 1
            for i in range(start, end + 1):
                pages.add(i)
        else:
            if part.isdigit():
                page = int(part) - 1
                if 0 <= page < max_pages:
                    pages.add(page)
    return sorted(list(pages))

def split_pdf(input_path, mode, output_param):
    """
    Splits a PDF file.
    
    Args:
        input_path (str): Path to source PDF.
        mode (str): "range" or "all".
        output_param (str): 
            If mode="range": "output_dir|range_string"
            If mode="all": "output_dir|"
            
    Returns:
        bool: True if successful.
    """
    try:
        reader = PdfReader(input_path)
        total_pages = len(reader.pages)
        
        output_dir, param = output_param.split('|')
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        
        if mode == "range":
            pages_to_extract = parse_range(param, total_pages)
            writer = PdfWriter()
            for p in pages_to_extract:
                writer.add_page(reader.pages[p])
            
            output_file = os.path.join(output_dir, f"{base_name}_split.pdf")
            with open(output_file, "wb") as f:
                writer.write(f)
                
        elif mode == "all":
            for i in range(total_pages):
                writer = PdfWriter()
                writer.add_page(reader.pages[i])
                output_file = os.path.join(output_dir, f"{base_name}_page_{i+1}.pdf")
                with open(output_file, "wb") as f:
                    writer.write(f)
                    
        return True
    except Exception as e:
        logger.error(f"Error splitting PDF: {e}", exc_info=True)
        return False
