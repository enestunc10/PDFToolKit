"""
PDF Page Editor Module
Handles page rotation, deletion, reordering, and extraction.
"""

from PyPDF2 import PdfReader, PdfWriter
import os



def get_page_count(pdf_path):
    """
    Get the total number of pages in a PDF.
    
    Args:
        pdf_path (str): Path to PDF file
        
    Returns:
        int: Number of pages
    """
    try:
        reader = PdfReader(pdf_path)
        return len(reader.pages)
    except Exception as e:
        raise Exception(f"Sayfa sayısı okuma hatası: {str(e)}")


def get_page_info(pdf_path, page_num):
    """
    Get basic information about a specific page.
    
    Args:
        pdf_path (str): Path to PDF file
        page_num (int): Page number (0-indexed)
        
    Returns:
        dict: Page info including orientation and dimensions
    """
    try:
        reader = PdfReader(pdf_path)
        if page_num < 0 or page_num >= len(reader.pages):
            return None
            
        page = reader.pages[page_num]
        
        # Get page dimensions
        mediabox = page.mediabox
        width = float(mediabox.width)
        height = float(mediabox.height)
        
        # Determine orientation
        if width > height:
            orientation = "Yatay"
        else:
            orientation = "Dikey"
            
        return {
            'orientation': orientation,
            'width': width,
            'height': height,
            'size': f"{int(width)}x{int(height)}"
        }
        
    except Exception as e:
        print(f"Sayfa bilgisi okuma hatası (sayfa {page_num}): {str(e)}")
        return None


def rotate_pages(pdf_path, output_path, page_rotations):
    """
    Rotate specified pages.
    
    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        page_rotations (dict): {page_num: angle} where angle is 90, 180, or 270
        
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        # Process each page
        for i, page in enumerate(reader.pages):
            if i in page_rotations:
                angle = page_rotations[i]
                # Rotate the page
                page.rotate(angle)
            
            writer.add_page(page)
        
        # Copy metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
        
    except Exception as e:
        raise Exception(f"Sayfa döndürme hatası: {str(e)}")


def delete_pages(pdf_path, output_path, pages_to_delete):
    """
    Delete specified pages from PDF.
    
    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        pages_to_delete (list): List of page numbers to delete (0-indexed)
        
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        # Convert to set for faster lookup
        delete_set = set(pages_to_delete)
        
        # Add pages that are not in delete list
        for i, page in enumerate(reader.pages):
            if i not in delete_set:
                writer.add_page(page)
        
        # Copy metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
        
    except Exception as e:
        raise Exception(f"Sayfa silme hatası: {str(e)}")


def reorder_pages(pdf_path, output_path, new_order):
    """
    Reorder pages according to new order.
    
    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        new_order (list): List of page numbers in new order (0-indexed)
        
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        # Add pages in new order
        for page_num in new_order:
            if 0 <= page_num < len(reader.pages):
                writer.add_page(reader.pages[page_num])
        
        # Copy metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
        
    except Exception as e:
        raise Exception(f"Sayfa sıralama hatası: {str(e)}")


def extract_pages(pdf_path, output_path, pages_to_extract):
    """
    Extract specific pages to a new PDF.
    
    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        pages_to_extract (list): List of page numbers to extract (0-indexed)
        
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        # Add specified pages
        for page_num in pages_to_extract:
            if 0 <= page_num < len(reader.pages):
                writer.add_page(reader.pages[page_num])
        
        # Copy metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
        
    except Exception as e:
        raise Exception(f"Sayfa çıkarma hatası: {str(e)}")


def apply_all_edits(pdf_path, output_path, edits):
    """
    Apply multiple edits (rotate, delete, reorder) in one operation.
    
    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        edits (dict): Dictionary containing edits:
            {
                'rotations': {page_num: angle},
                'deletions': [page_num, ...],
                'new_order': [page_num, ...] (optional, if reordering)
            }
    
    Returns:
        bool: True if successful
    """
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        rotations = edits.get('rotations', {})
        deletions = set(edits.get('deletions', []))
        new_order = edits.get('new_order', None)
        
        # If reordering, use new order; otherwise use original order
        if new_order:
            page_sequence = new_order
        else:
            page_sequence = range(len(reader.pages))
        
        # Process pages
        for page_num in page_sequence:
            # Skip deleted pages
            if page_num in deletions:
                continue
            
            # Get page
            page = reader.pages[page_num]
            
            # Apply rotation if specified
            if page_num in rotations:
                page.rotate(rotations[page_num])
            
            # Add to writer
            writer.add_page(page)
        
        # Copy metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        
        # Write to output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
        
    except Exception as e:
        raise Exception(f"Düzenleme uygulama hatası: {str(e)}")
