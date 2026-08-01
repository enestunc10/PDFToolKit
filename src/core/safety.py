"""
Shared safety limits and sanitizers for user-supplied files.
"""

import os
import urllib.parse

MAX_PDF_FILE_SIZE = 250 * 1024 * 1024
MAX_IMAGE_FILE_SIZE = 100 * 1024 * 1024
MAX_PDF_PAGES = 1000
MAX_PREVIEW_PAGES = 500
MAX_IMAGE_COUNT = 500
MAX_IMAGE_PIXELS = 80_000_000
MAX_SUMMARY_TEXT_CHARS = 500_000

PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n", "\uff1d", "\uff0b", "\uff0d", "\uff20")


def normalize_path(path):
    """
    Cleans up file paths from JavaScript/UI (removes file:// schemes, quotes, %20 encoding, slashes).
    """
    if not path:
        return ""
    path_str = str(path).strip().strip('"').strip("'")
    if path_str.startswith("file:///"):
        path_str = path_str[8:]
    elif path_str.startswith("file://"):
        path_str = path_str[7:]
    
    path_str = urllib.parse.unquote(path_str)
    return os.path.normpath(path_str)


def format_size(size_bytes):
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def validate_file_path(path, allowed_extensions=None, max_size=None, label="File"):
    if not path:
        raise ValueError(f"{label} path is empty.")

    path = normalize_path(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"{label} not found: {path}")

    if allowed_extensions is not None:
        ext = os.path.splitext(path)[1].lower()
        if ext not in {item.lower() for item in allowed_extensions}:
            allowed = ", ".join(sorted(allowed_extensions))
            raise ValueError(f"{label} must be one of: {allowed}")

    if max_size is not None:
        size = os.path.getsize(path)
        if size > max_size:
            raise ValueError(
                f"{label} is too large ({format_size(size)}). "
                f"Maximum allowed size is {format_size(max_size)}."
            )

    return path


def validate_pdf_input(path):
    return validate_file_path(path, PDF_EXTENSIONS, MAX_PDF_FILE_SIZE, "PDF file")


def validate_image_input(path):
    return validate_file_path(path, IMAGE_EXTENSIONS, MAX_IMAGE_FILE_SIZE, "Image file")


def validate_page_count(total_pages, max_pages=MAX_PDF_PAGES, label="PDF"):
    if total_pages < 1:
        raise ValueError(f"{label} has no pages.")
    if total_pages > max_pages:
        raise ValueError(f"{label} has {total_pages} pages. Maximum allowed is {max_pages}.")


def parse_page_ranges(range_str, total_pages, max_selected=MAX_PDF_PAGES):
    spec = (range_str or "").strip().lower()
    if not spec:
        return []

    validate_page_count(total_pages, MAX_PDF_PAGES)
    if spec == "all":
        if total_pages > max_selected:
            raise ValueError(f"Too many pages selected. Maximum allowed is {max_selected}.")
        return list(range(total_pages))

    pages = set()
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue

        if "-" in part:
            start_text, end_text = part.split("-", 1)
            if not start_text.isdigit() or not end_text.isdigit():
                continue
            start = int(start_text)
            end = int(end_text)
            if start > end:
                continue
        elif part.isdigit():
            start = end = int(part)
        else:
            continue

        start = max(1, start)
        end = min(total_pages, end)
        if start > end:
            continue

        selected_count = end - start + 1
        if len(pages) + selected_count > max_selected:
            raise ValueError(f"Too many pages selected. Maximum allowed is {max_selected}.")
        pages.update(range(start - 1, end))

    return sorted(pages)


def sanitize_spreadsheet_cell(value):
    if isinstance(value, str):
        stripped = value.lstrip()
        if stripped.startswith(FORMULA_PREFIXES):
            return "'" + value
    return value


def sanitize_spreadsheet_table(table):
    return [[sanitize_spreadsheet_cell(cell) for cell in row] for row in table]
