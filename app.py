"""
PDF Toolkit - Main Application Entry Point
Uses PyWebView for offline, local minimalist web UI desktop application.
"""

import os
import sys
import logging
import webview
from src.bridge.app_api import BridgeAPI

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("PDFToolKit")


def main():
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
