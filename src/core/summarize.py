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
            + ". Install it during setup; runtime downloads are disabled."
        )

def extract_text_from_pdf(pdf_path):
    try:
        validate_pdf_input(pdf_path)
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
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
        logger.error(f"Text extraction error: {e}")
        return ""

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
    except RuntimeError as e:
        return str(e)
    
    text = extract_text_from_pdf(input_path)
    if not text or not text.strip():
        return "Could not extract text from PDF. The file might be empty or scanned (image-based)."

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
        stemmer = Stemmer(language)
        summarizer = LsaSummarizer(stemmer)
        summarizer.stop_words = get_stop_words(language)

        summary = []
        for sentence in summarizer(parser.document, target_sentences):
            summary.append(str(sentence))

        if not summary:
            return "Could not generate summary. Text might be too short."

        return "\n\n".join(summary)
    except Exception as e:
        return f"Summarization Error: {e}"
