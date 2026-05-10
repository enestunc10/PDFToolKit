"""
PDF Table Extractor Module
Uses pdfplumber (MIT License) - No Ghostscript dependency required.
"""

import pdfplumber
import pandas as pd
import os
import logging

logger = logging.getLogger(__name__)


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
                
                strategies = [
                    # 1. Çizgi toleranslarını artırarak (hizalama bozukluklarını aşmak için)
                    {"vertical_strategy": "lines", "horizontal_strategy": "lines", "intersection_y_tolerance": 15, "intersection_x_tolerance": 15},
                    # 2. Çizgiler algılanamıyorsa metin boşluklarına göre ayırma stratejisi
                    {"vertical_strategy": "text", "horizontal_strategy": "text"},
                    # 3. Varsayılan ayarlar
                    None
                ]
                
                best_tables = []
                max_cells = 0
                
                for strategy in strategies:
                    try:
                        current_tables = page.extract_tables(table_settings=strategy) if strategy else page.extract_tables()
                        
                        valid_tables = []
                        cells_count = 0
                        for t in current_tables:
                            if not t or len(t) == 0: continue
                            
                            # Tek hücreli (1x1 ve tüm içeriğin yığıldığı) hatalı algılamaları sayma
                            is_single_cell = (len(t) == 1 and len(t[0]) == 1)
                            if not is_single_cell:
                                valid_tables.append(t)
                                cells_count += sum(len(row) for row in t)
                        
                        # Uygulanan stratejiler arasında en çok ayrıştırılmış hücre/sütun çıkanı seç
                        if cells_count > max_cells:
                            max_cells = cells_count
                            best_tables = valid_tables
                    except Exception:
                        pass
                
                # Eğer birden fazla hücreye sahip bir tablo bulunamadıysa, varsayılan metoda geri dön (veriyi kaybetmemek için)
                if not best_tables:
                    best_tables = [t for t in page.extract_tables() if t and len(t) > 0]

                for table in best_tables:
                    # Boş satırları (tamamen boş veya null olan satırları) temizle
                    cleaned_table = []
                    for row in table:
                        # Satırda en az bir tane boş olmayan (boşluk karakteri haricinde) hücre var mı?
                        if any(cell is not None and str(cell).strip() != "" for cell in row):
                            cleaned_table.append(row)
                    
                    if len(cleaned_table) > 0:
                        all_tables.append(cleaned_table)
                        table_info.append((cleaned_table, page_num + 1))  # Store 1-indexed page
        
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
        logger.error(f"Table extraction error: {e}", exc_info=True)
        raise Exception(f"Tablo çıkarma hatası: {str(e)}")
