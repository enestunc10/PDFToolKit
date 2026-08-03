"""
PDF Metadata Module
Handles reading, updating, and clearing PDF metadata information.
"""

from pypdf import PdfReader, PdfWriter
from datetime import datetime
import os
import uuid
from src.core.safety import normalize_path, raise_if_encrypted


def format_pdf_date(date_string):
    """
    Convert PDF date format (D:YYYYMMDDHHmmSSOHH'mm') to readable format.
    
    Args:
        date_string (str): PDF date string
        
    Returns:
        str: Formatted date string or original if parsing fails
    """
    if not date_string:
        return "N/A"
    
    try:
        # PDF date format: D:YYYYMMDDHHmmSSOHH'mm'
        if date_string.startswith('D:'):
            date_string = date_string[2:]
        
        # Extract the date part (first 14 characters: YYYYMMDDHHmmss)
        date_part = date_string[:14]
        
        # Parse the date
        dt = datetime.strptime(date_part, '%Y%m%d%H%M%S')
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except Exception as e:
        # Return original string if parsing fails
        return str(date_string)


def _safe_str(val):
    """Convert any pypdf metadata value to a plain JSON-safe string."""
    if val is None:
        return ''
    try:
        return str(val)
    except Exception:
        return ''


def _set_or_remove_field(metadata, key, value):
    """Set a metadata field from a UI value, or remove the key when empty."""
    if value is None:
        return
    if not str(value).strip():
        metadata.pop(key, None)
    else:
        metadata[key] = str(value)


def get_metadata(pdf_path):
    """
    Extract metadata from a PDF file.
    
    Args:
        pdf_path (str): Path to the PDF file
        
    Returns:
        dict: Dictionary containing metadata fields
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            metadata = reader.metadata
            
            if not metadata:
                return {
                    'Title': '',
                    'Author': '',
                    'Subject': '',
                    'Keywords': '',
                    'Creator': '',
                    'Producer': '',
                    'CreationDate': '',
                    'ModDate': ''
                }
            
            # Extract metadata fields - _safe_str ensures JSON serializability
            # even for pypdf-specific types (ByteStringObject, IndirectObject, etc.)
            result = {
                'Title': _safe_str(metadata.get('/Title', '')),
                'Author': _safe_str(metadata.get('/Author', '')),
                'Subject': _safe_str(metadata.get('/Subject', '')),
                'Keywords': _safe_str(metadata.get('/Keywords', '')),
                'Creator': _safe_str(metadata.get('/Creator', '')),
                'Producer': _safe_str(metadata.get('/Producer', '')),
                'CreationDate': format_pdf_date(_safe_str(metadata.get('/CreationDate', ''))),
                'ModDate': format_pdf_date(_safe_str(metadata.get('/ModDate', '')))
            }
            
            return result
        
    except Exception as e:
        raise Exception(f"Metadata okuma hatası: {str(e)}")


def update_metadata(input_path, output_path, metadata_dict):
    """
    Update PDF metadata and save to a new file.
    
    Args:
        input_path (str): Path to input PDF file
        output_path (str): Path to output PDF file
        metadata_dict (dict): Dictionary containing metadata to update
                             Keys: Title, Author, Subject, Keywords, Creator
        
    Returns:
        bool: True if successful
    """
    clean_input = normalize_path(input_path)
    clean_output = normalize_path(output_path)
    if os.path.normpath(os.path.abspath(clean_input)).lower() == os.path.normpath(os.path.abspath(clean_output)).lower():
        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")

    metadata_dict = metadata_dict or {}

    try:
        with open(clean_input, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            writer = PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
            
            # Start from the existing metadata so fields that are NOT being
            # updated (including non-standard keys such as XMP/custom entries)
            # are preserved instead of silently dropped.
            metadata = {}
            if reader.metadata:
                for key, value in reader.metadata.items():
                    metadata[key] = value
            
            title = metadata_dict.get('Title') if 'Title' in metadata_dict else metadata_dict.get('title')
            author = metadata_dict.get('Author') if 'Author' in metadata_dict else metadata_dict.get('author')
            subject = metadata_dict.get('Subject') if 'Subject' in metadata_dict else metadata_dict.get('subject')
            keywords = metadata_dict.get('Keywords') if 'Keywords' in metadata_dict else metadata_dict.get('keywords')
            creator = metadata_dict.get('Creator') if 'Creator' in metadata_dict else metadata_dict.get('creator')

            _set_or_remove_field(metadata, '/Title', title)
            _set_or_remove_field(metadata, '/Author', author)
            _set_or_remove_field(metadata, '/Subject', subject)
            _set_or_remove_field(metadata, '/Keywords', keywords)
            _set_or_remove_field(metadata, '/Creator', creator)
            
            # Always set Producer to our app
            metadata['/Producer'] = 'PDFToolKit'
            
            # Set modification date to now
            now = datetime.now().strftime('D:%Y%m%d%H%M%S')
            metadata['/ModDate'] = now
            
            # Preserve creation date if exists
            if '/CreationDate' not in metadata:
                metadata['/CreationDate'] = now
            
            writer.add_metadata(metadata)
            
            # Write to file atomically: stage to a temp sibling and replace on
            # success so a failed write never truncates a pre-existing file.
            staged_output = f"{clean_output}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as output_file:
                    writer.write(output_file)
                os.replace(staged_output, clean_output)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise
            
            return True
        
    except Exception as e:
        raise Exception(f"Metadata güncelleme hatası: {str(e)}")


def clear_metadata(input_path, output_path):
    """
    Remove all metadata from PDF and save to a new file.
    
    Args:
        input_path (str): Path to input PDF file
        output_path (str): Path to output PDF file
        
    Returns:
        bool: True if successful
    """
    clean_input = normalize_path(input_path)
    clean_output = normalize_path(output_path)
    if os.path.normpath(os.path.abspath(clean_input)).lower() == os.path.normpath(os.path.abspath(clean_output)).lower():
        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")

    try:
        with open(clean_input, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            writer = PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
            
            # Add minimal metadata (only Producer and dates)
            now = datetime.now().strftime('D:%Y%m%d%H%M%S')
            metadata = {
                '/Producer': 'PDFToolKit',
                '/CreationDate': now,
                '/ModDate': now
            }
            
            writer.add_metadata(metadata)
            
            # Write to file atomically: stage to a temp sibling and replace on
            # success so a failed write never truncates a pre-existing file.
            staged_output = f"{clean_output}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as output_file:
                    writer.write(output_file)
                os.replace(staged_output, clean_output)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise
            
            return True
        
    except Exception as e:
        raise Exception(f"Metadata temizleme hatası: {str(e)}")


def get_pdf_info(pdf_path):
    """
    Get general information about a PDF file.
    
    Args:
        pdf_path (str): Path to the PDF file
        
    Returns:
        dict: Dictionary containing PDF info (pages, size, etc.)
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            file_size = os.path.getsize(pdf_path)
            
            info = {
                'pages': len(reader.pages),
                'size': file_size,
                'size_formatted': format_file_size(file_size),
                'encrypted': reader.is_encrypted
            }
            
            return info
        
    except Exception as e:
        raise Exception(f"PDF bilgisi okuma hatası: {str(e)}")


def format_file_size(size_bytes):
    """
    Convert bytes to human-readable format.
    
    Args:
        size_bytes (int): Size in bytes
        
    Returns:
        str: Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"
