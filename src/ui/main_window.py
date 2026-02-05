"""
PDF Toolkit - Main Window
Uses CustomTkinter (MIT License)
With TkinterDnD2 for drag-and-drop support
"""

import customtkinter as ctk
from tkinterdnd2 import TkinterDnD


class MainWindow(TkinterDnD.Tk):
    """Main application window with sidebar navigation and drag-drop support."""
    
    def __init__(self):
        super().__init__()
        
        # Apply CustomTkinter appearance to this window
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Window configuration
        self.title("Advanced Offline PDF Toolkit")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        # Set dark background
        self.configure(bg='#1a1a1a')
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Navigation items
        self.nav_items = [
            ("📄 Merge PDF", "merge"),
            ("✂️ Split PDF", "split"),
            ("🔍 OCR", "ocr"),
            ("📊 Table Extraction", "table"),
            ("📝 AI Summary", "summary"),
            ("🖼️ Image to PDF", "img2pdf"),
            ("📉 Compress PDF", "compress"),
            ("💧 Watermark", "watermark"),
            ("🔒 Lock PDF", "lock"),
            ("🔓 Unlock PDF", "unlock"),
            ("📋 Metadata", "metadata"),
            ("📑 Page Editor", "page_editor"),
        ]
        
        # Create sidebar
        self.create_sidebar()
        
        # Create content area
        self.create_content_area()
        
        # Initialize pages (lazy loading)
        self.pages = {}
        self.current_page = None
        
        # Load first page
        self.switch_page("merge")
        
    def create_sidebar(self):
        """Create the sidebar with navigation."""
        # Sidebar frame
        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(len(self.nav_items) + 2, weight=1)
        
        # App title
        self.title_label = ctk.CTkLabel(
            self.sidebar,
            text="PDF Toolkit",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(30, 30))
        
        # Navigation buttons
        self.nav_buttons = {}
        for i, (label, key) in enumerate(self.nav_items):
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                font=ctk.CTkFont(size=14),
                height=45,
                anchor="w",
                corner_radius=8,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                command=lambda k=key: self.switch_page(k)
            )
            btn.grid(row=i + 1, column=0, padx=15, pady=4, sticky="ew")
            self.nav_buttons[key] = btn
        
        # Theme toggle button at bottom
        self.theme_btn = ctk.CTkButton(
            self.sidebar,
            text="🌓 Toggle Theme",
            font=ctk.CTkFont(size=13),
            height=40,
            corner_radius=8,
            command=self.toggle_theme
        )
        self.theme_btn.grid(row=len(self.nav_items) + 2, column=0, padx=20, pady=20, sticky="sew")
        
    def create_content_area(self):
        """Create the main content area."""
        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        
    def switch_page(self, page_key):
        """Switch to a different page."""
        # Update button states
        for key, btn in self.nav_buttons.items():
            if key == page_key:
                btn.configure(fg_color=("gray75", "gray25"))
            else:
                btn.configure(fg_color="transparent")
        
        # Hide current page
        if self.current_page:
            self.current_page.grid_forget()
        
        # Load page if not already loaded
        if page_key not in self.pages:
            self.pages[page_key] = self.create_page(page_key)
        
        # Show new page
        self.current_page = self.pages[page_key]
        self.current_page.grid(row=0, column=0, sticky="nsew")
        
    def create_page(self, page_key):
        """Create and return the appropriate page widget."""
        if page_key == "merge":
            from src.ui.merge_ui import MergeUI
            return MergeUI(self.content_frame)
        elif page_key == "split":
            from src.ui.split_ui import SplitUI
            return SplitUI(self.content_frame)
        elif page_key == "ocr":
            from src.ui.ocr_ui import OcrUI
            return OcrUI(self.content_frame)
        elif page_key == "table":
            from src.ui.table_ui import TableUI
            return TableUI(self.content_frame)
        elif page_key == "summary":
            from src.ui.summary_ui import SummaryUI
            return SummaryUI(self.content_frame)
        elif page_key == "img2pdf":
            from src.ui.img2pdf_ui import Img2PdfUI
            return Img2PdfUI(self.content_frame)
        elif page_key == "compress":
            from src.ui.compress_ui import CompressUI
            return CompressUI(self.content_frame)
        elif page_key == "watermark":
            from src.ui.watermark_ui import WatermarkUI
            return WatermarkUI(self.content_frame)
        elif page_key == "lock":
            from src.ui.lock_ui import LockUI
            return LockUI(self.content_frame)
        elif page_key == "unlock":
            from src.ui.unlock_ui import UnlockUI
            return UnlockUI(self.content_frame)
        elif page_key == "metadata":
            from src.ui.metadata_ui import MetadataUI
            return MetadataUI(self.content_frame)
        elif page_key == "page_editor":
            from src.ui.page_editor_ui import PageEditorUI
            return PageEditorUI(self.content_frame)
        else:
            # Placeholder
            frame = ctk.CTkFrame(self.content_frame)
            label = ctk.CTkLabel(frame, text=f"Page: {page_key}", font=ctk.CTkFont(size=20))
            label.pack(expand=True)
            return frame
    
    def toggle_theme(self):
        """Toggle between dark and light theme."""
        current = ctk.get_appearance_mode()
        if current == "Dark":
            ctk.set_appearance_mode("light")
        else:
            ctk.set_appearance_mode("dark")
