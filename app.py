"""
PDF Toolkit - Main Application Entry Point
Uses PyWebView for offline, local minimalist web UI desktop application.
"""

import os
import sys
import threading
import logging
import webview
from src.bridge.app_api import BridgeAPI

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("PDFToolKit")


def _ensure_nltk_data_in_background():
    """
    Best-effort background installation of the NLTK tokenizer data needed by
    the summarizer. Runs off the main thread so app startup is not delayed and
    offline systems are unaffected (a missing download is tolerated silently).
    """
    try:
        import nltk
    except Exception:
        return

    def _worker():
        try:
            for pkg in ("punkt_tab", "punkt"):
                try:
                    nltk.data.find(f"tokenizers/{pkg}")
                except LookupError:
                    nltk.download(pkg, quiet=True)
        except Exception as e:
            logger.warning(f"NLTK data installation skipped: {e}")

    threading.Thread(target=_worker, daemon=True).start()


# NOTE on navigation confinement: pywebview 6 does not expose a URL-interception
# hook (its before_load event fires with no arguments, before JS injection, and
# cannot veto navigation). The window is therefore locked to the packaged local
# app by never loading remote content: the HTML references only local assets and
# makes no external requests (see web/index.html). Keep it that way.


def main():
    _ensure_nltk_data_in_background()
    api = BridgeAPI()
    
    # Absolute path to web/index.html
    base_dir = os.path.dirname(os.path.abspath(__file__))
    html_path = os.path.join(base_dir, "web", "index.html")

    if not os.path.exists(html_path):
        logger.error(f"HTML entry point not found at: {html_path}")
        sys.exit(1)

    logger.info(f"Starting PDF ToolKit with PyWebView entry: {html_path}")

    # Create PyWebView desktop window
    window = webview.create_window(
        title="PDF ToolKit",
        url=html_path,
        js_api=api,
        width=1220,
        height=840,
        min_size=(960, 640),
        background_color="#FFFFFF",
        resizable=True
    )
    
    api.set_window(window)

    # Start PyWebView GUI loop
    webview.start(debug=False)


if __name__ == "__main__":
    main()
