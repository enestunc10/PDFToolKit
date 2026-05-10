from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.nlp.stemmers import Stemmer
from sumy.utils import get_stop_words
from PyPDF2 import PdfReader
import nltk
import logging

logger = logging.getLogger(__name__)

def ensure_nltk_data():
    """
    Checks for required NLTK data and downloads if missing.
    """
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        logger.info("Downloading NLTK 'punkt' data...")
        nltk.download('punkt')
        
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        # Newer versions of NLTK/sumy might need this
        try:
            nltk.download('punkt_tab')
        except Exception as e:
            logger.debug(f"punkt_tab download skipped: {e}")

def extract_text_from_pdf(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text
    except Exception as e:
        logger.error(f"Text extraction error: {e}")
        return ""

def summarize_pdf(input_path, length_mode="medium", language="english"):
    """
    Summarizes a PDF file.
    
    Args:
        input_path (str): Path to PDF.
        length_mode (str): 'short', 'medium', 'detailed'.
        language (str): Language for stop words/stemmer.
        
    Returns:
        str: Summary text.
    """
    ensure_nltk_data()
    
    text = extract_text_from_pdf(input_path)
    if not text or not text.strip():
        return "Could not extract text from PDF. The file might be empty or scanned (image-based). Try OCR first."

    # Determine sentence count based on mode
    # This is a heuristic.
    sentence_count = 5
    if length_mode == "short":
        sentence_count = 3
    elif length_mode == "medium":
        sentence_count = 7
    elif length_mode == "detailed":
        sentence_count = 15

    try:
        parser = PlaintextParser.from_string(text, Tokenizer(language))
        stemmer = Stemmer(language)
        summarizer = LsaSummarizer(stemmer)
        summarizer.stop_words = get_stop_words(language)

        summary = []
        for sentence in summarizer(parser.document, sentence_count):
            summary.append(str(sentence))

        if not summary:
            return "Could not generate summary. Text might be too short."

        # return "\n\n".join(summary)
        return summary
    except Exception as e:
        return f"Summarization Error: {e}"
