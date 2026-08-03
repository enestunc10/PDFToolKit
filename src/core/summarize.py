from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.nlp.stemmers import Stemmer
from sumy.utils import get_stop_words
from pypdf import PdfReader
import nltk
import logging
import threading
from src.core.safety import (
    MAX_PDF_PAGES,
    MAX_SUMMARY_TEXT_CHARS,
    raise_if_encrypted,
    validate_page_count,
    validate_pdf_input,
)

logger = logging.getLogger(__name__)

# The startup installer (app.py) and the summarizer share this lock so a
# background install and an on-demand check never race: a summarize request
# issued while the install is still running waits for it to finish instead of
# reporting the data as missing. A timeout bounds the wait so a stalled
# download cannot freeze the summarizer.
_NLTK_DOWNLOAD_LOCK = threading.Lock()
_NLTK_REQUIRED_PACKAGES = ("punkt_tab", "punkt")


def _find_missing_nltk_packages():
    """Return the list of required NLTK packages that are not installed yet."""
    missing = []
    for pkg in _NLTK_REQUIRED_PACKAGES:
        try:
            nltk.data.find(f"tokenizers/{pkg}")
        except LookupError:
            missing.append(pkg)
    return missing


def install_nltk_data():
    """
    Best-effort, serialized installation of the NLTK tokenizer data needed by
    the summarizer. Already-installed packages are skipped. Intended for the
    startup background thread (app.py).
    """
    with _NLTK_DOWNLOAD_LOCK:
        for pkg in _find_missing_nltk_packages():
            nltk.download(pkg, quiet=True)


def ensure_nltk_data():
    """
    Ensure the required NLTK data is present before summarizing.

    If a background installation is still in progress, waits (bounded) for it
    to finish and re-checks, so a summary requested moments after startup does
    not spuriously fail with a "missing data" error.
    """
    if not _find_missing_nltk_packages():
        return

    # Wait (bounded) for a background install to finish before re-checking.
    # Timeout of 60s prevents a stalled download from freezing the summarizer.
    acquired = _NLTK_DOWNLOAD_LOCK.acquire(timeout=60)
    if acquired:
        try:
            missing = _find_missing_nltk_packages()
        finally:
            _NLTK_DOWNLOAD_LOCK.release()
    else:
        missing = _find_missing_nltk_packages()

    if missing:
        raise RuntimeError(
            "Required NLTK data is missing: "
            + ", ".join(missing)
            + ". The app installs it automatically at startup; "
            "restart the app with an internet connection, or install it "
            "manually with: python -m nltk.downloader punkt_tab punkt"
        )

def extract_text_from_pdf(pdf_path):
    try:
        validate_pdf_input(pdf_path)
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            validate_page_count(len(reader.pages), MAX_PDF_PAGES)
            text = ""
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
                    if len(text) >= MAX_SUMMARY_TEXT_CHARS:
                        logger.warning("Summary input text truncated at safety limit.")
                        return text[:MAX_SUMMARY_TEXT_CHARS]
            return text
    except Exception as e:
        logger.error(f"Text extraction error: {e}", exc_info=True)
        raise RuntimeError("PDF text extraction failed.") from e

def summarize_pdf(input_path, length_mode="medium", language="turkish", sentence_count=None):
    """
    Summarizes a PDF file.
    
    Args:
        input_path (str): Path to PDF.
        length_mode (str or int): 'short', 'medium', 'detailed' or sentence count integer.
        language (str): Language for stop words/stemmer.
        sentence_count (int, optional): Direct sentence count.
        
    Returns:
        str: Summary text.
    """
    try:
        ensure_nltk_data()
    except RuntimeError:
        raise
    
    text = extract_text_from_pdf(input_path)
    if not text or not text.strip():
        raise ValueError("Could not extract text from PDF. The file might be empty or scanned (image-based).")

    # Determine sentence count
    if sentence_count is not None:
        target_sentences = max(1, int(sentence_count))
    elif isinstance(length_mode, int):
        target_sentences = max(1, length_mode)
    elif length_mode == "short":
        target_sentences = 3
    elif length_mode == "medium":
        target_sentences = 7
    elif length_mode == "detailed":
        target_sentences = 15
    else:
        target_sentences = 5

    try:
        parser = PlaintextParser.from_string(text, Tokenizer(language))
        try:
            stemmer = Stemmer(language)
            summarizer = LsaSummarizer(stemmer)
        except LookupError:
            summarizer = LsaSummarizer()
        
        try:
            summarizer.stop_words = get_stop_words(language)
        except Exception:
            if language and language.lower() in ("turkish", "tr"):
                summarizer.stop_words = (
                    "acaba", "ama", "aslında", "az", "bazı", "belki", "biri", "birkaç", "birşey",
                    "biz", "bu", "buna", "bunda", "bundan", "bunlar", "bunu", "bunun", "da", "daha",
                    "de", "defa", "diye", "en", "gibi", "hem", "her", "hiç", "için", "ile", "ise",
                    "kez", "ki", "kim", "mı", "mu", "mü", "mi", "nasıl", "ne", "neden", "nerde",
                    "nerede", "nereye", "niçin", "niye", "o", "sanki", "şey", "siz", "şu", "tüm",
                    "ve", "veya", "ya", "yani", "yok"
                )
            else:
                logger.warning(f"Stop words unavailable for language: {language}")

        summary = []
        for sentence in summarizer(parser.document, target_sentences):
            summary.append(str(sentence))

        if not summary:
            raise ValueError("Could not generate summary. Text might be too short.")

        return "\n\n".join(summary)
    except Exception as e:
        raise RuntimeError(f"Summarization Error: {e}") from e
