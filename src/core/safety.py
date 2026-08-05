"""
Shared safety limits and sanitizers for user-supplied files.
"""

import io
import os
import re
import urllib.parse

MAX_PDF_FILE_SIZE = 250 * 1024 * 1024
MAX_IMAGE_FILE_SIZE = 100 * 1024 * 1024
MAX_PDF_PAGES = 1000
MAX_PREVIEW_PAGES = 500
MAX_IMAGE_COUNT = 500
MAX_IMAGE_PIXELS = 80_000_000
MAX_TOTAL_IMAGE_PIXELS = 500_000_000

PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n", "\uff1d", "\uff0b", "\uff0d", "\uff20")

# Leading characters stripped before formula detection: Unicode whitespace plus
# non-printing format characters (BOM, zero-width space/joiners, soft hyphen,
# LRM/RLM) that spreadsheet engines ignore but that would otherwise hide an
# injection prefix from a plain lstrip(). Bidirectional control characters
# (U+202A-U+202E: LRE/RLE/PDF/LRO/RLO; U+2066-U+2069: LRI/RLI/FSI/PDI) are
# format characters too: a leading RLO would otherwise hide the "=" so
# sanitize_spreadsheet_cell misses the formula (see the U+202E bypass).
_LEADING_IGNORE_CHARS = re.compile(r"^[\s\ufeff\u200b\u200c\u200d\u00ad\u200e\u200f\u202a-\u202e\u2066-\u2069]+")

# Thousands-grouping separator: a "." or "," preceded by a digit and followed by
# exactly three digits, e.g. the comma in "1,234.56" or the dot in "1.234,56".
_GROUPING_SEP = re.compile(r'(?<=[0-9])[.,](?=[0-9]{3}\b)')


def _is_numeric_literal(value):
    """True when a +/- prefixed cell is a plain number, not a spreadsheet formula."""
    s = value.strip()
    if not s:
        return False
    if not any(ch.isdigit() for ch in s):
        return False
    if any(ch not in "0123456789.,%eE+-" for ch in s):
        return False
    s = s.replace('%', '').replace(' ', '')
    prev = None
    while prev != s:
        prev = s
        s = _GROUPING_SEP.sub('', s)
    try:
        float(s.replace(',', '.'))
        return True
    except ValueError:
        return False


def normalize_path(path):
    """
    Cleans up file paths from JavaScript/UI (removes file:// schemes, quotes, %20 encoding, slashes).
    """
    if not path:
        return ""
    path_str = str(path).strip().strip('"').strip("'")
    if path_str.startswith("file://"):
        parsed = urllib.parse.urlparse(path_str)
        raw_path = urllib.parse.unquote(parsed.path)
        if parsed.netloc and parsed.netloc.lower() != "localhost":
            # UNC path (e.g. file://server/share/file.pdf)
            path_str = f"\\\\{parsed.netloc}{raw_path}"
        else:
            # Local Windows path (e.g. file:///C:/path -> raw_path='/C:/path')
            if len(raw_path) > 2 and raw_path[0] == "/" and raw_path[2] == ":":
                path_str = raw_path[1:]
            else:
                path_str = raw_path
    else:
        # Native filesystem paths (from dialogs, drops, etc.) are already literal.
        # Do NOT urllib.parse.unquote them: decoding %XX here would silently corrupt
        # any real path containing a percent sign (e.g. "rapor%20final.pdf").
        pass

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


ENCRYPTED_PDF_MESSAGE = (
    "Şifreli (parola korumalı) PDF dosyaları desteklenmiyor. "
    "Lütfen şifresi olmayan bir PDF dosyası kullanın."
)


def raise_if_encrypted(reader, label="PDF"):
    """
    Raise a friendly ValueError when a pypdf PdfReader points to an
    encrypted (password-protected) PDF. Accessing reader.pages on such a file
    would otherwise raise a raw pypdf FileNotDecryptedError that leaks an
    English error to the UI.
    """
    if getattr(reader, "is_encrypted", False):
        raise ValueError(ENCRYPTED_PDF_MESSAGE)


def validate_image_input(path):
    return validate_file_path(path, IMAGE_EXTENSIONS, MAX_IMAGE_FILE_SIZE, "Image file")


# Standard PDF header; per the PDF spec it may be preceded by up to 1024 bytes
# of junk in broken files, so presence anywhere in that prefix is accepted.
PDF_MAGIC = b"%PDF-"


def is_pdf_content(data):
    """True when the byte content plausibly is a PDF (header found in first 1 KB)."""
    if not isinstance(data, (bytes, bytearray)):
        return False
    return PDF_MAGIC in bytes(data[:1024])


def is_image_content(data):
    """True when PIL can open the byte content as a real image."""
    if not isinstance(data, (bytes, bytearray)):
        return False
    try:
        from PIL import Image as _PILImage
        with _PILImage.open(io.BytesIO(data)) as _img:
            _img.verify()
        return True
    except Exception:
        return False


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

    pages = []
    seen = set()
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue

        if "-" in part:
            start_text, end_text = part.split("-", 1)
            if not start_text.isdigit() or not end_text.isdigit():
                raise ValueError(f"Geçersiz sayfa aralığı: '{part}'")
            start = int(start_text)
            end = int(end_text)
            if start > end:
                raise ValueError(f"Geçersiz sayfa aralığı (başlangıç bitişten büyük): '{part}'")
            if start < 1 or end > total_pages:
                raise ValueError(f"Sayfa aralığı belge sayfa sayısını aşıyor ({total_pages}): '{part}'")
        elif part.isdigit():
            start = end = int(part)
            if start < 1 or start > total_pages:
                raise ValueError(f"Sayfa numarası belge dışında ({total_pages} sayfa): '{part}'")
        else:
            raise ValueError(f"Geçersiz sayfa ifadesi: '{part}'")

        selected = range(start - 1, end)
        if len(seen | set(selected)) > max_selected:
            raise ValueError(f"Too many pages selected. Maximum allowed is {max_selected}.")
        # Preserve the user-requested order; dedupe overlapping ranges.
        for p in selected:
            if p not in seen:
                seen.add(p)
                pages.append(p)

    return pages


def sanitize_spreadsheet_cell(value):
    if isinstance(value, str):
        stripped = _LEADING_IGNORE_CHARS.sub("", value)
        if stripped.startswith(FORMULA_PREFIXES):
            # Keep signed numeric literals (e.g. -12.5, -1.234,56, +42) as numbers;
            # only quote actual formula-looking content to block CSV/Excel injection.
            if stripped[0] in ("-", "+") and _is_numeric_literal(stripped):
                return value
            return "'" + value
    return value


def sanitize_spreadsheet_table(table):
    return [[sanitize_spreadsheet_cell(cell) for cell in row] for row in table]
