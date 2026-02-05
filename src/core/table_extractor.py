"""
PDF Table Extractor Module
Uses pdfplumber (MIT License) - No Ghostscript dependency required.
"""

import pdfplumber
import pandas as pd
import os


def parse_page_range(pages_str, total_pages):
    """
    Parse page range string into list of page numbers.
    
    Args:
        pages_str (str): Page specification (e.g., '1,2-4', 'all')
        total_pages (int): Total number of pages in PDF
        
    Returns:
        list: List of 0-indexed page numbers
    """
    if pages_str.lower() == 'all':
        return list(range(total_pages))
    
    page_list = []
    parts = pages_str.replace(' ', '').split(',')
    
    for part in parts:
        if '-' in part:
            start, end = part.split('-')
            start = int(start) - 1  # Convert to 0-indexed
            end = int(end) - 1
            page_list.extend(range(start, end + 1))
        else:
            page_list.append(int(part) - 1)  # Convert to 0-indexed
    
    # Filter valid pages
    return [p for p in page_list if 0 <= p < total_pages]


def extract_tables(input_path, pages, output_dir):
    """
    Extracts tables from a PDF and saves them as Excel files.
    Uses pdfplumber which is MIT licensed and doesn't require Ghostscript.
    
    Args:
        input_path (str): Path to source PDF.
        pages (str): Page numbers (e.g., '1,2-4', 'all').
        output_dir (str): Directory to save Excel files.
        
    Returns:
        int: Number of tables extracted.
    """
    try:
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}_tables.xlsx")
        
        all_tables = []
        table_info = []  # Store (table_data, page_num) tuples
        
        with pdfplumber.open(input_path) as pdf:
            total_pages = len(pdf.pages)
            page_numbers = parse_page_range(pages, total_pages)
            
            for page_num in page_numbers:
                page = pdf.pages[page_num]
                tables = page.extract_tables()
                
                for table in tables:
                    if table and len(table) > 0:
                        all_tables.append(table)
                        table_info.append((table, page_num + 1))  # Store 1-indexed page
        
        if len(all_tables) > 0:
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                for i, (table, page_num) in enumerate(table_info):
                    # Convert to DataFrame
                    df = pd.DataFrame(table)
                    
                    # Use first row as header if it looks like a header
                    if len(df) > 1:
                        # Check if first row might be headers (non-numeric)
                        first_row = df.iloc[0]
                        if all(isinstance(x, str) or x is None for x in first_row):
                            df.columns = df.iloc[0]
                            df = df[1:]
                    
                    sheet_name = f"Table_{i+1}_Page_{page_num}"
                    # Excel sheet names max 31 chars
                    sheet_name = sheet_name[:31]
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            return len(all_tables)
        
        return 0
        
    except Exception as e:
        print(f"Table Extraction Error: {e}")
        raise Exception(f"Tablo çıkarma hatası: {str(e)}")
