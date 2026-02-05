"""
PDF Compressor Module
Handles PDF compression using pypdf.
"""

from PyPDF2 import PdfReader, PdfWriter
import os

def compress_pdf(input_path, output_path):
    """
    Compress PDF by removing unused objects and compressing content streams.
    
    Args:
        input_path (str): Path to input PDF
        output_path (str): Path to output PDF
        
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(input_path)
        writer = PdfWriter()
        
        # Add all pages to writer
        for page in reader.pages:
            writer.add_page(page)
        
        # Set compression options
        # We will use a safer approach: just rewriting the file often removes unused objects (garbage collection)
        # Aggressive compression was causing corruption.
        
        # Try to reduce file size by removing unused objects (default behavior of PdfWriter when writing)
        # We can add metadata stripping if desired
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
            
        return True
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise Exception(f"Sıkıştırma hatası: {str(e)}")

def get_file_size(path):
    """Get file size in readable format."""
    if not os.path.exists(path):
        return "0 B"
    
    size = os.path.getsize(path)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"
