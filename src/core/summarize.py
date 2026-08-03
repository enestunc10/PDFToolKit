from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.nlp.stemmers import Stemmer
from sumy.utils import get_stop_words
from pypdf import PdfReader
import nltk
import logging
from src.core.safety import (
    MAX_PDF_PAGES,
    MAX_SUMMARY_TEXT_CHARS,
    raise_if_encrypted,
    validate_page_count,
    validate_pdf_input,
)

logger = logging.getLogger(__name__)

def ensure_nltk_data():
    """
    Checks for required NLTK data without downloading at runtime.
    """
    missing = []
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        missing.append("punkt")
        
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        missing.append("punkt_tab")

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
