"""
PDF Table Extractor Module
Uses pdfplumber (MIT License) - No Ghostscript dependency required.
"""

import logging
import os
import uuid

import pandas as pd
import pdfplumber

from pypdf import PdfReader

from src.core.safety import (
    MAX_PDF_PAGES,
    normalize_path,
    parse_page_ranges,
    raise_if_encrypted,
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
        list: 0-indexed page numbers, preserving the user-requested order.
              (The underlying parse_page_ranges keeps the input order rather
              than re-sorting, so "3,1" yields [2, 0].)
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

    # Guarded fallback: if the bare extract_tables() call itself fails on a
    # malformed page (all three strategies above already failed, so the page
    # is likely corrupted), return an empty list rather than let the exception
    # abort the entire extraction and discard every earlier partial result.
    try:
        return [table for table in page.extract_tables() if table]
    except Exception:
        return []


def _remove_empty_rows(table):
    return [
        row
        for row in table
        if any(cell is not None and str(cell).strip() != "" for cell in row)
    ]


def _is_likely_header(first_row, data_rows):
    """
    Heuristic to determine if the first row is likely a header row.

    Decision rules, in priority order:
      * A first row that is entirely numeric is data.
      * A numeric first row that resembles the data rows is data.
      * A first row that is numerically distinct from the data rows (text over
        numeric, or numeric over text) is a header.
      * When both the first row and the data rows are plain text, numeric ratio
        cannot separate header from data. Two further signals are used:
          - header rows are usually LESS fully populated than the data rows
            beneath them (blank cells for merged/spanning columns), whereas a
            headerless table's first row is as complete as the rest; and
          - header labels do not repeat inside the same column of the data.
      * If neither signal is conclusive, stay conservative and treat the first
        row as data so a headerless table never silently loses its first row.
    """
    if not data_rows:
        return False

    # Check if any cell in the first row is non-empty
    non_empty_cells = [cell for cell in first_row if cell is not None and str(cell).strip()]
    if not non_empty_cells:
        return False

    # If every non-empty cell in the first row parses as a number, it's likely data
    numeric_count = 0
    for cell in non_empty_cells:
        try:
            float(str(cell).replace(',', '.').replace(' ', ''))
            numeric_count += 1
        except (ValueError, TypeError):
            pass
    if numeric_count == len(non_empty_cells):
        return False

    def row_numeric_ratio(row):
        cells = [cell for cell in row if cell is not None and str(cell).strip()]
        if not cells:
            return 0
        num = 0
        for cell in cells:
            try:
                float(str(cell).replace(',', '.').replace(' ', ''))
                num += 1
            except (ValueError, TypeError):
                pass
        return num / len(cells)

    first_ratio = row_numeric_ratio(first_row)
    data_ratios = [row_numeric_ratio(r) for r in data_rows[:5]]
    avg_data_ratio = sum(data_ratios) / len(data_ratios) if data_ratios else 0

    def fraction_empty(row):
        if not row:
            return 0
        return sum(1 for c in row if c is None or not str(c).strip()) / len(row)

    # Numeric first row that resembles the data rows → data, not a header.
    if first_ratio > 0.3 and abs(first_ratio - avg_data_ratio) < 0.2:
        return False

    # Numerically distinct first row → header: a numeric row over text data is
    # structurally different from its data.
    if first_ratio > 0.3 and avg_data_ratio <= 0.3:
        return True

    # A text first row over numeric data is NOT reliable header evidence on its
    # own: headerless tables frequently open with a text row (names, cities,
    # "N/A") above numeric columns, and consuming it silently loses a data row.
    # It only gets promoted if the classic header signature below (blank/merged
    # cells, or non-repeating labels) confirms it; otherwise it is treated as
    # data per the conservative invariant (BUG: text-over-numeric consumed the
    # first row of headerless tables).
    if first_ratio <= 0.3 and avg_data_ratio > 0.3:
        first_empty = fraction_empty(first_row)
        if first_empty > 0:
            data_empty = sum(fraction_empty(r) for r in data_rows[:5]) / len(data_rows[:5])
            if first_empty > data_empty:
                return True
        return False

    # From here both the first row and the data rows are text-heavy; numeric
    # ratio carries no information. The strongest remaining signal is fullness:
    # a header row typically has blank cells (merged/spanning columns) while the
    # data rows beneath it are fully populated. A headerless table's first row
    # is as complete as the rest, so it is not consumed.
    first_empty = fraction_empty(first_row)
    data_empty = sum(fraction_empty(r) for r in data_rows[:5]) / len(data_rows[:5])

    if first_empty > 0 and first_empty > data_empty:
        return True

    # If any first-row value repeats inside the same column of the data rows,
    # the first row reads like data values rather than column labels.
    num_cols = len(first_row)
    for col_idx in range(num_cols):
        first_val = first_row[col_idx]
        if first_val is None or not str(first_val).strip():
            continue
        first_val_lower = str(first_val).strip().lower()
        for dr in data_rows[:5]:
            if col_idx < len(dr):
                dv = dr[col_idx]
                if dv is not None and str(dv).strip().lower() == first_val_lower:
                    return False

    # No decisive signal: keep the first row as data so a headerless table does
    # not silently lose a row (BUG-1).
    return False


def _table_to_dataframe(table):
    df = pd.DataFrame(table)

    if len(df) > 1:
        first_row = df.iloc[0]
        data_rows = [df.iloc[i].tolist() for i in range(1, min(len(df), 6))]
        if (all(isinstance(item, str) or item is None for item in first_row)
                and _is_likely_header(first_row.tolist(), data_rows)):
            cols = []
            seen = {}
            for i, item in enumerate(first_row):
                col_name = str(item).strip() if item is not None else ""
                if not col_name:
                    col_name = f"Column_{i+1}"
                
                # Handle duplicate column names
                if col_name in seen:
                    seen[col_name] += 1
                    col_name = f"{col_name}_{seen[col_name]}"
                else:
                    seen[col_name] = 1
                cols.append(col_name)
            df.columns = cols
            df = df[1:]

    return df


def extract_tables(input_path, pages, output_destination):
    """
    Extract tables from a PDF and save them as an Excel workbook.

    Args:
        input_path (str): Path to source PDF.
        pages (str): Page numbers, e.g. "1,2-4" or "all".
        output_destination (str): File path (.xlsx) or directory to save Excel files.

    Returns:
        int: Number of tables extracted.
    """
    try:
        validate_pdf_input(input_path)

        if not output_destination or not isinstance(output_destination, str):
            raise ValueError("Geçersiz veya boş çıktı hedefi belirtildi.")

        # Reject encrypted PDFs up front with a friendly message; pdfplumber
        # surfaces a raw pypdf "File has not been decrypted" error otherwise.
        with open(input_path, 'rb') as f:
            raise_if_encrypted(PdfReader(f), label="PDF")

        clean_dest = normalize_path(output_destination)

        if clean_dest.lower().endswith(".xlsx"):
            output_file = clean_dest
            parent_dir = os.path.dirname(output_file)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
        else:
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_file = os.path.join(clean_dest, f"{base_name}_tables.xlsx")
            os.makedirs(clean_dest, exist_ok=True)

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

        # Write through a lowercase-extension staging file, then rename to the
        # user-chosen name. pandas/openpyxl reject uppercase or mixed-case
        # ".XLSX" paths ("Invalid extension for engine"), so writing directly to
        # the chosen path would fail for e.g. "Tablo.XLSX". The staged rename
        # also keeps the write atomic (no truncation of a pre-existing file).
        staged_xlsx = f"{output_file}.{uuid.uuid4().hex[:8]}.part.xlsx"
        try:
            with pd.ExcelWriter(staged_xlsx, engine="openpyxl") as writer:
                for index, (table, page_num) in enumerate(table_info, start=1):
                    df = _table_to_dataframe(table)
                    sheet_name = f"Table_{index}_Page_{page_num}"[:31]
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            os.replace(staged_xlsx, output_file)
        except Exception:
            try:
                if os.path.exists(staged_xlsx):
                    os.remove(staged_xlsx)
            except OSError:
                pass
            raise

        return len(table_info)

    except Exception as e:
        logger.error(f"Table extraction error: {e}", exc_info=True)
        raise Exception(f"Tablo cikarma hatasi: {str(e)}")
