"""
Table Extraction UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class TableUI(ctk.CTkFrame):
    """UI for extracting tables from PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the table extraction UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("table_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label=_("pdf_files"),
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        
        # Page selection
        self.page_label = ctk.CTkLabel(
            self.options_frame,
            text=_("table_pages"),
            font=ctk.CTkFont(size=14)
        )
        self.page_label.grid(row=0, column=0, padx=(20, 10), pady=15)
        
        self.page_input = ctk.CTkEntry(
            self.options_frame,
            placeholder_text=_("table_pages_placeholder"),
            width=200
        )
        self.page_input.insert(0, "all")
        self.page_input.grid(row=0, column=1, padx=(0, 20), pady=15)
        
        # Extract button
        self.btn_extract = ctk.CTkButton(
            self,
            text=_("table_extract_btn"),
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_extract
        )
        self.btn_extract.grid(row=3, column=0, pady=20)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.status_label.grid(row=4, column=0, pady=10)

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("table_title"))
        self.page_label.configure(text=_("table_pages"))
        self.page_input.configure(placeholder_text=_("table_pages_placeholder"))
        self.btn_extract.configure(text=_("table_extract_btn"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.status_label.configure(text="")
        
    def start_extract(self):
        """Start table extraction."""
        input_path = self.drop_zone.get_selected_file()
        
        if not input_path:
            messagebox.showwarning(_("warning"), _("select_file_first"))
            return
        
        pages = self.page_input.get().strip()
        if not pages:
            pages = "all"
        
        # Get output directory
        output_dir = filedialog.askdirectory(title=_("table_output_folder"))
        
        if output_dir:
            # Update UI
            self.btn_extract.configure(state="disabled", text=_("table_extracting"))
            self.status_label.configure(text=_("table_in_progress"))
            self.update()
            
            # Run extraction in background
            from src.core.table_extractor import extract_tables
            from src.core.worker import Worker
            
            self.worker = Worker(
                extract_tables,
                input_path, pages, output_dir,
                on_finished=lambda result: self.after(0, lambda: self.handle_success(result)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()
            
    def handle_success(self, count):
        """Handle successful extraction."""
        self.btn_extract.configure(state="normal", text=_("table_extract_btn"))
        self.status_label.configure(text="")
        
        if count > 0:
            messagebox.showinfo(_("success"), _("table_success").format(count))
        else:
            messagebox.showinfo(_("info"), _("table_no_tables"))
            
    def handle_error(self, error_msg):
        """Handle extraction error."""
        self.btn_extract.configure(state="normal", text=_("table_extract_btn"))
        self.status_label.configure(text="")
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
