"""
PDF Metadata Module
Handles reading, updating, and clearing PDF metadata information.
"""

from pypdf import PdfReader, PdfWriter
from datetime import datetime
import os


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
            
            # Extract metadata fields
            result = {
                'Title': metadata.get('/Title', ''),
                'Author': metadata.get('/Author', ''),
                'Subject': metadata.get('/Subject', ''),
                'Keywords': metadata.get('/Keywords', ''),
                'Creator': metadata.get('/Creator', ''),
                'Producer': metadata.get('/Producer', ''),
                'CreationDate': format_pdf_date(metadata.get('/CreationDate', '')),
                'ModDate': format_pdf_date(metadata.get('/ModDate', ''))
            }
            
            # Convert None to empty string
            for key in result:
                if result[key] is None:
                    result[key] = ''
            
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
    try:
        with open(input_path, 'rb') as f:
            reader = PdfReader(f)
            writer = PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
            
            # Update metadata
            metadata = {}
            
            title = metadata_dict.get('Title') if 'Title' in metadata_dict else metadata_dict.get('title')
            author = metadata_dict.get('Author') if 'Author' in metadata_dict else metadata_dict.get('author')
            subject = metadata_dict.get('Subject') if 'Subject' in metadata_dict else metadata_dict.get('subject')
            keywords = metadata_dict.get('Keywords') if 'Keywords' in metadata_dict else metadata_dict.get('keywords')
            creator = metadata_dict.get('Creator') if 'Creator' in metadata_dict else metadata_dict.get('creator')

            if title is not None:
                metadata['/Title'] = str(title)
            if author is not None:
                metadata['/Author'] = str(author)
            if subject is not None:
                metadata['/Subject'] = str(subject)
            if keywords is not None:
                metadata['/Keywords'] = str(keywords)
            if creator is not None:
                metadata['/Creator'] = str(creator)
            
            # Always set Producer to our app
            metadata['/Producer'] = 'PDFToolKit'
            
            # Set modification date to now
            now = datetime.now().strftime('D:%Y%m%d%H%M%S')
            metadata['/ModDate'] = now
            
            # Preserve creation date if exists
            if reader.metadata and reader.metadata.get('/CreationDate'):
                metadata['/CreationDate'] = reader.metadata['/CreationDate']
            else:
                metadata['/CreationDate'] = now
            
            writer.add_metadata(metadata)
            
            # Write to file
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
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
    try:
        with open(input_path, 'rb') as f:
            reader = PdfReader(f)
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
            
            # Write to file
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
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
