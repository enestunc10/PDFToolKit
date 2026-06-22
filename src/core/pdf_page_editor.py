"""
PDF Page Editor Module
Handles page rotation, deletion, reordering, and extraction.
"""

from pypdf import PdfReader, PdfWriter
import os
import logging

logger = logging.getLogger(__name__)


def get_page_count(pdf_path):
    """
    Get the total number of pages in a PDF.

    Args:
        pdf_path (str): Path to PDF file

    Returns:
        int: Number of pages
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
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
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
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
        logger.warning(f"Sayfa bilgisi okuma hatası (sayfa {page_num}): {str(e)}")
        return None


def _write_output(reader, writer, output_path, strip_metadata: bool):
    """
    Write the writer to output_path, optionally copying metadata.

    Args:
        reader: PdfReader instance (source)
        writer: PdfWriter instance (destination)
        output_path (str): Destination file path
        strip_metadata (bool): If True, metadata is NOT copied.
    """
    if not strip_metadata and reader.metadata:
        writer.add_metadata(reader.metadata)

    with open(output_path, 'wb') as output_file:
        writer.write(output_file)


def rotate_pages(pdf_path, output_path, page_rotations, strip_metadata=False):
    """
    Rotate specified pages.

    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        page_rotations (dict): {page_num: angle} where angle is 90, 180, or 270
        strip_metadata (bool): If True, metadata from the source PDF is NOT
            copied to the output. Useful for privacy-sensitive documents.

    Returns:
        bool: True if successful
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()

            for i, page in enumerate(reader.pages):
                if i in page_rotations:
                    page.rotate(page_rotations[i])
                writer.add_page(page)

            _write_output(reader, writer, output_path, strip_metadata)
        return True

    except Exception as e:
        raise Exception(f"Sayfa döndürme hatası: {str(e)}")


def delete_pages(pdf_path, output_path, pages_to_delete, strip_metadata=False):
    """
    Delete specified pages from PDF.

    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        pages_to_delete (list): List of page numbers to delete (0-indexed)
        strip_metadata (bool): If True, metadata from the source PDF is NOT
            copied to the output.

    Returns:
        bool: True if successful
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()

            delete_set = set(pages_to_delete)
            valid_deletions = {p for p in delete_set if 0 <= p < len(reader.pages)}
            if len(valid_deletions) >= len(reader.pages):
                raise ValueError("Bir PDF dosyasındaki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.")

            for i, page in enumerate(reader.pages):
                if i not in delete_set:
                    writer.add_page(page)

            _write_output(reader, writer, output_path, strip_metadata)
        return True

    except Exception as e:
        raise Exception(f"Sayfa silme hatası: {str(e)}")


def reorder_pages(pdf_path, output_path, new_order, strip_metadata=False):
    """
    Reorder pages according to new order.

    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        new_order (list): List of page numbers in new order (0-indexed)
        strip_metadata (bool): If True, metadata from the source PDF is NOT
            copied to the output.

    Returns:
        bool: True if successful
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()

            for page_num in new_order:
                if 0 <= page_num < len(reader.pages):
                    writer.add_page(reader.pages[page_num])

            _write_output(reader, writer, output_path, strip_metadata)
        return True

    except Exception as e:
        raise Exception(f"Sayfa sıralama hatası: {str(e)}")


def extract_pages(pdf_path, output_path, pages_to_extract, strip_metadata=False):
    """
    Extract specific pages to a new PDF.

    Args:
        pdf_path (str): Path to input PDF
        output_path (str): Path to output PDF
        pages_to_extract (list): List of page numbers to extract (0-indexed)
        strip_metadata (bool): If True, metadata from the source PDF is NOT
            copied to the output.

    Returns:
        bool: True if successful
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()

            for page_num in pages_to_extract:
                if 0 <= page_num < len(reader.pages):
                    writer.add_page(reader.pages[page_num])

            _write_output(reader, writer, output_path, strip_metadata)
        return True

    except Exception as e:
        raise Exception(f"Sayfa çıkarma hatası: {str(e)}")


def apply_all_edits(pdf_path, output_path, edits, strip_metadata=False):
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
        strip_metadata (bool): If True, metadata from the source PDF is NOT
            copied to the output.

    Returns:
        bool: True if successful
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()

            rotations = edits.get('rotations', {})
            deletions = set(edits.get('deletions', []))
            new_order = edits.get('new_order', None)

            page_sequence = new_order if new_order else range(len(reader.pages))

            # Check if all pages are deleted
            remaining_pages_count = sum(1 for p in page_sequence if p not in deletions)
            if remaining_pages_count == 0:
                raise ValueError("Bir PDF dosyasındaki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.")

            for page_num in page_sequence:
                if page_num in deletions:
                    continue

                page = reader.pages[page_num]

                if page_num in rotations:
                    page.rotate(rotations[page_num])

                writer.add_page(page)

            _write_output(reader, writer, output_path, strip_metadata)
        return True

    except Exception as e:
        raise Exception(f"Düzenleme uygulama hatası: {str(e)}")
