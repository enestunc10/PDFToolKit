# PDF Toolkit

A comprehensive PDF processing toolkit that runs completely offline (no internet connection required). It features a modern graphical user interface developed with Python and CustomTkinter. You can easily process files using drag-and-drop. The application prioritizes user privacy, operating entirely locally without sending any files to external servers. It supports multi-language (Turkish/English).

---

## About the Project

PDF Toolkit is a desktop application designed to combine daily PDF operations into a single tool. Instead of switching between multiple online tools or different software, you can perform PDF merging, splitting, table extraction, AI-powered summarization, and many other tasks through a single interface.

## Features

| Feature | Description |
|---|---|
| PDF Merge | Merge multiple PDF files into a single document. |
| PDF Split | Split a PDF based on page ranges or extract each page as a separate file. |
| Page Editor | Manually select, rotate, delete, or extract pages from a PDF. |
| Table Extraction | Detect tables within a PDF and save them in Excel (.xlsx) format. |
| AI Summarization | Automatically summarize PDF content using the LSA algorithm via NLTK. |
| Image to PDF | Convert images (JPG, PNG, WebP, etc.) into a single PDF document. |
| PDF Compression | Reduce file size by removing redundant objects and compressing content. |
| Add Watermark | Add text or image-based watermarks to the PDF. |
| PDF Lock | Set a password to restrict access to a PDF file. |
| PDF Unlock | Permanently remove the password lock from a PDF file (if password is known). |
| Metadata | View and edit PDF metadata (Author, Title, etc.). |
| Multi-language | Toggle between Turkish and English interfaces with one click. |

---

## Technical Structure and Architecture

The project is structured modularly, split into "Core" (business logic) and "UI" (user interface):

- `src/core/`: Contains independent, single-purpose background services for each PDF operation (e.g., `pdf_merge.py`, `pdf_compressor.py`).
- `src/ui/`: Contains custom CustomTkinter components for each module, managing tab switching and UI layouts.
- `src/utils/`: Houses utility helper scripts like translations (`translations.py`).

### Technologies Used

- Python & CustomTkinter: Core programming language and modern UI engine.
- TkinterDnD2: Advanced drag-and-drop event handling.
- PyPDF2: PDF structural operations (merging, locking, splitting, metadata, etc.).
- pypdf: Optimized functions for PDF compression.
- pypdfium2: PDF page preview rendering.
- pdfplumber: Mathematical table detection and data extraction.
- sumy & NLTK: Natural language processing, text tokenization, and LSA algorithm.
- ReportLab & Pillow: Drawing layers (watermarks), PDF writing from scratch, and image rendering.

### Security and Design Decisions

- Isolation: No internet connection is required for any operation.
- Threading: All long-running tasks run asynchronously in separate threads using the `Worker` class, preventing the UI from freezing.
- Memory Management: Temporary files are created using context managers and cleared from RAM immediately after completion without leaving remnants.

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

Settings:
- **Language Switch**: Toggle between Turkish and English using the "TR" and "EN" buttons on the bottom left.
- **Theme Toggle**: Switch between Dark, Light, and System Themes using the theme button (moon/sun icon). System Theme is the default.

PDF Operations:
1. Select the operation you want to perform from the left sidebar (PDF Merge, Split, etc.).
2. Add your PDF file by dragging and dropping it into the "Drop Zone" on the right, or click the "Browse" button to select a file.
3. Configure the operation parameters (e.g., page range, compression quality, etc.).
4. Click "Start Operation" or the corresponding action button.
5. Once complete, select the destination folder to save the output file.

---

## Disclaimer

This application is provided "as is". Authors accept no responsibility for any damages (data loss, service interruption, etc.).

- **Backup Your Files:** Always backup important PDF files before processing.
- **Test First:** Test application behavior on non-critical documents before working with important ones.
- **Privacy:** Application runs completely offline - no files are sent to external servers.
- **Error Risk:** Unexpected results may occur during PDF processing - we recommend expert review for critical documents.

---

## License

This project is distributed under the GNU Affero General Public License v3 (AGPL-3.0) as open source software. You can use the application "as is" without any warranty. For detailed information, please check the LICENSE file in the repository.
