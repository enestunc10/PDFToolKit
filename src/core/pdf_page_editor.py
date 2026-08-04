"""
PDF Page Editor Module
Delegates page operations to PDFDocumentEngine deep module.
"""

import logging
from pypdf import PdfReader
from src.core.document_engine import PDFDocumentEngine, MetadataPolicy
from src.core.safety import raise_if_encrypted

logger = logging.getLogger(__name__)


def get_page_count(pdf_path):
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            return len(reader.pages)
    except Exception as e:
        raise RuntimeError(f"Sayfa sayısı okuma hatası: {str(e)}") from e


def get_page_info(pdf_path, page_num):
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            if page_num < 0 or page_num >= len(reader.pages):
                return None

            page = reader.pages[page_num]
            mediabox = page.mediabox
            width = float(mediabox.width)
            height = float(mediabox.height)

            # A page's /Rotate changes how it is DISPLAYED: a landscape MediaBox
            # with /Rotate 90 or 270 is shown as portrait (and vice versa). The
            # orientation/dimensions reported here must match what the reader
            # sees, so account for /Rotate (width/height swap on 90/270).
            rotate = int(page.rotation or 0) % 360
            if rotate in (90, 270):
                width, height = height, width

            orientation = "Yatay" if width > height else "Dikey"

            return {
                'orientation': orientation,
                'width': width,
                'height': height,
                'size': f"{int(width)}x{int(height)}"
            }
    except Exception as e:
        logger.warning(f"Sayfa bilgisi okuma hatası (sayfa {page_num}): {str(e)}")
        return None


def apply_all_edits(pdf_path, output_path, edits, strip_metadata=False):
    """Delegates all edits to PDFDocumentEngine."""
    policy = MetadataPolicy(MetadataPolicy.STRIP if strip_metadata else MetadataPolicy.PRESERVE)
    return PDFDocumentEngine.transform(
        input_path=pdf_path,
        output_path=output_path,
        edits=edits,
        metadata_policy=policy
    )


def rotate_pages(pdf_path, output_path, page_rotations, strip_metadata=False):
    """Delegates page rotation to PDFDocumentEngine."""
    edits = {'rotations': page_rotations}
    return apply_all_edits(pdf_path, output_path, edits, strip_metadata=strip_metadata)


def delete_pages(pdf_path, output_path, pages_to_delete, strip_metadata=False):
    """Delegates page deletion to PDFDocumentEngine."""
    edits = {'deletions': pages_to_delete}
    return apply_all_edits(pdf_path, output_path, edits, strip_metadata=strip_metadata)


def reorder_pages(pdf_path, output_path, new_order, strip_metadata=False):
    """Delegates page reordering to PDFDocumentEngine."""
    edits = {'new_order': new_order}
    return apply_all_edits(pdf_path, output_path, edits, strip_metadata=strip_metadata)


def extract_pages(pdf_path, output_path, pages_to_extract, strip_metadata=False):
    """Delegates page extraction to PDFDocumentEngine."""
    edits = {'extractions': pages_to_extract}
    return apply_all_edits(pdf_path, output_path, edits, strip_metadata=strip_metadata)
