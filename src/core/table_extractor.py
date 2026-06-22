"""
PDF Table Extractor Module
Uses pdfplumber (MIT License) - No Ghostscript dependency required.
"""

import logging
import os

import pandas as pd
import pdfplumber

from src.core.safety import (
    MAX_PDF_PAGES,
    parse_page_ranges,
    sanitize_spreadsheet_table,
    validate_page_count,
    validate_pdf_input,
)

logger = logging.getLogger(__name__)


def parse_page_range(pages_str, total_pages):
    """
    Parse a page specification into 0-indexed page numbers.

    Args:
        pages_str (str): Page specification, e.g. "1,2-4" or "all".
        total_pages (int): Total number of pages in the PDF.

    Returns:
        list: Sorted list of 0-indexed page numbers.
    """
    return parse_page_ranges(pages_str, total_pages, max_selected=MAX_PDF_PAGES)


def _extract_best_tables(page):
    strategies = [
        {"vertical_strategy": "lines", "horizontal_strategy": "lines", "intersection_y_tolerance": 15, "intersection_x_tolerance": 15},
        {"vertical_strategy": "text", "horizontal_strategy": "text"},
        None,
    ]

    best_tables = []
    max_cells = 0

    for strategy in strategies:
        try:
            current_tables = page.extract_tables(table_settings=strategy) if strategy else page.extract_tables()
            valid_tables = []
            cells_count = 0

            for table in current_tables:
                if not table:
                    continue

                is_single_cell = len(table) == 1 and len(table[0]) == 1
                if not is_single_cell:
                    valid_tables.append(table)
                    cells_count += sum(len(row) for row in table)

            if cells_count > max_cells:
                max_cells = cells_count
                best_tables = valid_tables
        except Exception:
            continue

    if best_tables:
        return best_tables

    return [table for table in page.extract_tables() if table]


def _remove_empty_rows(table):
    return [
        row
        for row in table
        if any(cell is not None and str(cell).strip() != "" for cell in row)
    ]


def _table_to_dataframe(table):
    df = pd.DataFrame(table)

    if len(df) > 1:
        first_row = df.iloc[0]
        if all(isinstance(item, str) or item is None for item in first_row):
            df.columns = df.iloc[0]
            df = df[1:]

    return df


def extract_tables(input_path, pages, output_dir):
    """
    Extract tables from a PDF and save them as an Excel workbook.

    Args:
        input_path (str): Path to source PDF.
        pages (str): Page numbers, e.g. "1,2-4" or "all".
        output_dir (str): Directory to save Excel files.

    Returns:
        int: Number of tables extracted.
    """
    try:
        validate_pdf_input(input_path)

        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}_tables.xlsx")
        table_info = []

        with pdfplumber.open(input_path) as pdf:
            total_pages = len(pdf.pages)
            validate_page_count(total_pages, MAX_PDF_PAGES)
            page_numbers = parse_page_range(pages, total_pages)

            for page_num in page_numbers:
                page = pdf.pages[page_num]

                for table in _extract_best_tables(page):
                    cleaned_table = _remove_empty_rows(table)
                    if cleaned_table:
                        safe_table = sanitize_spreadsheet_table(cleaned_table)
                        table_info.append((safe_table, page_num + 1))

        if not table_info:
            return 0

        with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
            for index, (table, page_num) in enumerate(table_info, start=1):
                df = _table_to_dataframe(table)
                sheet_name = f"Table_{index}_Page_{page_num}"[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)

        return len(table_info)

    except Exception as e:
        logger.error(f"Table extraction error: {e}", exc_info=True)
        raise Exception(f"Tablo cikarma hatasi: {str(e)}")
