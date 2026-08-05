# PDF Toolkit

A comprehensive PDF processing toolkit that runs completely offline (no internet connection required). It features a modern, minimalist web-based desktop interface built with Python and PyWebView. You can easily process files using drag-and-drop. The application prioritizes user privacy and runs entirely locally, sending no files to external servers. It supports both Turkish and English.

---

## About the Project

PDF Toolkit is a desktop application designed to combine daily PDF operations into a single tool. Instead of switching between multiple online tools or different software, you can perform PDF merging, splitting, page editing, table extraction, compression, watermarking, and metadata operations from a single interface.

## Features

| Feature | Description |
|---|---|
| PDF Merge | Merge multiple PDF files into a single document. |
| PDF Split | Split by page range, into page blocks, extract multiple ranges as separate files, split into equal parts, or extract each page as a separate file. |
| Page Editor | Reorder pages via drag-and-drop, rotate, delete, or extract selected pages into a separate PDF. |
| Table Extraction | Detect tables within a PDF and save them in Excel (.xlsx) format. |
| Image to PDF | Convert images (JPG, PNG, WebP, etc.) into a single PDF document. |
| PDF Compression | Reduce file size by cleaning redundant objects and compressing content. |
| Add Watermark | Add text or image-based watermarks with center/tile layout, font size, color, opacity, and angle controls. |
| Metadata | View, edit, and clear PDF metadata (Title, Author, Subject, Keywords, Creator, etc.). |
| Multi-language | Toggle between Turkish and English interfaces with one click. |

---

## Technical Structure and Architecture

The project is structured modularly, split into business logic ("core") and interface ("web"):

- `app.py` : Application entry point. Creates the offline desktop window with PyWebView and loads the `web/index.html` interface.
- `src/core/` : Backend layer that runs all PDF operations. The core is a single-pass operation engine, `document_engine.py` (merge, split, page transformations, compression, watermarking, metadata policies), alongside single-purpose delegation modules (`pdf_merge.py`, `pdf_split.py`, `pdf_page_editor.py`, `pdf_compressor.py`, `pdf_watermark.py`, `pdf_metadata.py`, `table_extractor.py`, `img_to_pdf.py`).
- `src/core/safety.py` : Shared safety limits and validators for user-supplied files (file size, page count, image pixel limits, path normalization, encrypted/unreadable PDF checks, spreadsheet formula injection protection).
- `src/bridge/app_api.py` : `BridgeAPI` — the local IPC bridge between JavaScript and Python, invoked from the browser via `window.pywebview.api`. It is not a REST server or HTTP endpoint.
- `src/utils/translations.py` : Turkish/English translation manager.
- `web/` : Rich client interface (`index.html`, `css/styles.css`, `js/api.js`, `js/i18n.js`, `js/app.js`).

### Technologies Used

- **Python & PyWebView**: Core language and desktop window / local UI engine.
- **pypdf**: PDF structural operations (merge, split, metadata, compression, etc.).
- **pypdfium2**: PDF page preview (thumbnail) rendering.
- **pdfplumber + pandas + openpyxl**: Mathematical table detection and Excel (.xlsx) output.
- **Pillow**: Image loading/processing (image-to-PDF conversion).
- **ReportLab**: Watermarking and PDF writing/drawing layers.

### Security and Design Decisions

- **Isolation:** No operation requires an internet connection; the interface uses only local resources (including the bundled DejaVu font in `src/core/fonts/`) and makes no external requests. No files are sent to external servers.
- **Input Limits (`safety.py`):** Constraints such as maximum PDF size (250 MB), page count (1000), preview pages (500), and image count/pixel limits prevent excessive resource usage.
- **Encrypted/Unreadable Files:** Password-protected or corrupt PDFs are refused with a safe, clear message instead of leaking a raw pypdf error.
- **Spreadsheet Security:** Cells exported to Excel are sanitized against formula/CSV injection (e.g. formulas starting with `=`, `+`, `-`).
- **Atomic Writes:** Outputs are written to a temporary file and swapped in on success, so a failed write never corrupts an existing file.

---

## Installation

1. Clone the Repository:
   ```bash
   git clone https://github.com/enestunc10/PDFToolKit.git
   cd PDFToolKit
   ```

2. Create a Virtual Environment (Recommended):
   ```bash
   python -m venv venv
   # On Windows: venv\Scripts\activate
   # On macOS/Linux: source venv/bin/activate
   ```

3. Install Dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Launch the Application:
   ```bash
   python app.py
   ```

---

## Usage

Language Switching:
- Use the **TR / EN** buttons at the bottom of the left sidebar to toggle between Turkish and English.

PDF Operations:
1. Select the operation you want to perform from the left sidebar (PDF Merge, Split, Page Editor, Image to PDF, Table Extraction, Compress, Watermark, Metadata).
2. Add your files by dragging and dropping them into the relevant area, or click the "Browse" button to select files.
3. Configure the operation parameters (e.g., page range, split method, compression level, watermark text/image).
4. Start the operation, then choose the output location once it completes.

---

## Disclaimer

This application is provided "as is". Authors accept no responsibility for any damages (data loss, service interruption, etc.).

- **Backup Your Files:** Always back up important PDF files before processing.
- **Test First:** Test application behavior on non-critical documents before working with important ones.
- **Privacy:** The application runs completely offline; no files are sent to external servers.
- **Error Risk:** Unexpected results may occur during PDF processing; we recommend expert review for critical documents.

---

## License

This project is distributed under the [GNU Affero General Public License v3 (AGPL-3.0)](https://www.gnu.org/licenses/agpl-3.0.html) as open source software. You can use the application "as is" without any warranty. For detailed information, please check the LICENSE file in the repository.
