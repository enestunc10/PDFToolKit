"""
Metadata UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import messagebox
import os
import logging
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator

logger = logging.getLogger(__name__)


class MetadataUI(ctk.CTkFrame):
    """UI for viewing and editing PDF metadata."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the metadata UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("meta_title"),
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
        
        # PDF Info Frame
        self.info_frame = ctk.CTkFrame(self)
        self.info_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        self.info_frame.grid_columnconfigure(1, weight=1)
        
        # Info header
        self.info_header_label = ctk.CTkLabel(
            self.info_frame,
            text=_("meta_pdf_info"),
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.info_header_label.grid(row=0, column=0, columnspan=4, padx=15, pady=(15, 10), sticky="w")
        
        # Info labels
        self.page_count_label = ctk.CTkLabel(self.info_frame, text=_("meta_page_count"))
        self.page_count_label.grid(row=1, column=0, padx=(15, 5), pady=5, sticky="w")
        self.info_pages = ctk.CTkLabel(self.info_frame, text="-")
        self.info_pages.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        self.file_size_label = ctk.CTkLabel(self.info_frame, text=_("meta_file_size"))
        self.file_size_label.grid(row=1, column=2, padx=(15, 5), pady=5, sticky="w")
        self.info_size = ctk.CTkLabel(self.info_frame, text="-")
        self.info_size.grid(row=1, column=3, padx=(5, 15), pady=5, sticky="w")
        
        self.encrypted_label = ctk.CTkLabel(self.info_frame, text=_("meta_encrypted"))
        self.encrypted_label.grid(row=2, column=0, padx=(15, 5), pady=(5, 15), sticky="w")
        self.info_encrypted = ctk.CTkLabel(self.info_frame, text="-")
        self.info_encrypted.grid(row=2, column=1, padx=5, pady=(5, 15), sticky="w")
        
        # Initially hide info
        self.info_frame.grid_remove()
        
        # Metadata Edit Frame (Scrollable)
        self.edit_scroll = ctk.CTkScrollableFrame(self, label_text=_("meta_edit"))
        self.edit_scroll.grid(row=3, column=0, sticky="nsew", pady=(0, 15))
        self.edit_scroll.grid_columnconfigure(1, weight=1)
        
        # Metadata fields
        row = 0
        
        self.doc_title_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_doc_title"))
        self.doc_title_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.title_input = ctk.CTkEntry(self.edit_scroll, placeholder_text=_("meta_doc_title_placeholder"))
        self.title_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        self.author_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_author"))
        self.author_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.author_input = ctk.CTkEntry(self.edit_scroll, placeholder_text=_("meta_author_placeholder"))
        self.author_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        self.subject_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_subject"))
        self.subject_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.subject_input = ctk.CTkEntry(self.edit_scroll, placeholder_text=_("meta_subject_placeholder"))
        self.subject_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        self.keywords_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_keywords"))
        self.keywords_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.keywords_input = ctk.CTkEntry(self.edit_scroll, placeholder_text=_("meta_keywords_placeholder"))
        self.keywords_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        self.creator_label_text = ctk.CTkLabel(self.edit_scroll, text="Creator:")
        self.creator_label_text.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.creator_input = ctk.CTkEntry(self.edit_scroll, placeholder_text=_("meta_creator_placeholder"))
        self.creator_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Producer:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.producer_label = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.producer_label.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        row += 1
        
        self.creation_date_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_creation_date"))
        self.creation_date_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.creation_date_value = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.creation_date_value.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        row += 1
        
        self.mod_date_label = ctk.CTkLabel(self.edit_scroll, text=_("meta_mod_date"))
        self.mod_date_label.grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.mod_date_value = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.mod_date_value.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        
        # Initially hide edit scroll
        self.edit_scroll.grid_remove()
        
        # Buttons frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        
        self.btn_refresh = ctk.CTkButton(
            self.btn_frame,
            text=_("meta_refresh"),
            width=100,
            command=self.refresh_metadata
        )
        self.btn_refresh.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(
            self.btn_frame,
            text=_("meta_clear"),
            width=150,
            fg_color="gray40",
            hover_color="gray30",
            command=self.clear_metadata_confirm
        )
        self.btn_clear.pack(side="left", padx=(0, 10))
        
        self.btn_save = ctk.CTkButton(
            self.btn_frame,
            text=_("meta_save_changes"),
            width=180,
            font=ctk.CTkFont(weight="bold"),
            command=self.save_metadata
        )
        self.btn_save.pack(side="right")
        
        # Initially hide buttons
        self.btn_frame.grid_remove()

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("meta_title"))
        self.info_header_label.configure(text=_("meta_pdf_info"))
        self.page_count_label.configure(text=_("meta_page_count"))
        self.file_size_label.configure(text=_("meta_file_size"))
        self.encrypted_label.configure(text=_("meta_encrypted"))
        self.edit_scroll.configure(label_text=_("meta_edit"))
        self.doc_title_label.configure(text=_("meta_doc_title"))
        self.title_input.configure(placeholder_text=_("meta_doc_title_placeholder"))
        self.author_label.configure(text=_("meta_author"))
        self.author_input.configure(placeholder_text=_("meta_author_placeholder"))
        self.subject_label.configure(text=_("meta_subject"))
        self.subject_input.configure(placeholder_text=_("meta_subject_placeholder"))
        self.keywords_label.configure(text=_("meta_keywords"))
        self.keywords_input.configure(placeholder_text=_("meta_keywords_placeholder"))
        self.creator_input.configure(placeholder_text=_("meta_creator_placeholder"))
        self.creation_date_label.configure(text=_("meta_creation_date"))
        self.mod_date_label.configure(text=_("meta_mod_date"))
        self.btn_refresh.configure(text=_("meta_refresh"))
        self.btn_clear.configure(text=_("meta_clear"))
        self.btn_save.configure(text=_("meta_save_changes"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        self.load_metadata()
        
    def load_metadata(self):
        """Load metadata from the PDF."""
        if not self.current_file:
            self.info_frame.grid_remove()
            self.edit_scroll.grid_remove()
            self.btn_frame.grid_remove()
            return
        
        try:
            from src.core.pdf_metadata import get_metadata, get_pdf_info
            
            # Get metadata
            metadata = get_metadata(self.current_file)
            info = get_pdf_info(self.current_file)
            
            # Update info labels
            self.info_pages.configure(text=str(info['pages']))
            self.info_size.configure(text=info['size_formatted'])
            encrypted_text = _("meta_yes") if info['encrypted'] else _("meta_no")
            self.info_encrypted.configure(text=encrypted_text)
            
            # Update metadata fields
            self.title_input.delete(0, "end")
            self.title_input.insert(0, metadata.get('Title', ''))
            
            self.author_input.delete(0, "end")
            self.author_input.insert(0, metadata.get('Author', ''))
            
            self.subject_input.delete(0, "end")
            self.subject_input.insert(0, metadata.get('Subject', ''))
            
            self.keywords_input.delete(0, "end")
            self.keywords_input.insert(0, metadata.get('Keywords', ''))
            
            self.creator_input.delete(0, "end")
            self.creator_input.insert(0, metadata.get('Creator', ''))
            
            self.producer_label.configure(text=metadata.get('Producer', '-'))
            self.creation_date_value.configure(text=metadata.get('CreationDate', '-'))
            self.mod_date_value.configure(text=metadata.get('ModDate', '-'))
            
            # Show frames
            self.info_frame.grid()
            self.edit_scroll.grid()
            self.btn_frame.grid()
            
        except Exception as e:
            logger.error(f"Metadata loading error: {e}", exc_info=True)
            messagebox.showerror(_("error"), _("meta_load_error").format(type(e).__name__))
            
    def refresh_metadata(self):
        """Refresh metadata display."""
        if self.current_file:
            self.load_metadata()
            messagebox.showinfo(_("info"), _("meta_refreshed"))
            
    def save_metadata(self):
        """Save metadata changes."""
        if not self.current_file:
            return

        MAX_FIELD_LEN = 500
        fields = {
            'Title':    self.title_input.get(),
            'Author':   self.author_input.get(),
            'Subject':  self.subject_input.get(),
            'Keywords': self.keywords_input.get(),
            'Creator':  self.creator_input.get(),
        }
        for name, value in fields.items():
            if len(value) > MAX_FIELD_LEN:
                messagebox.showerror(
                    _("error"),
                    f"{name} alanı çok uzun ({len(value)} karakter). "
                    f"En fazla {MAX_FIELD_LEN} karakter girilebilir."
                )
                return
        
        # Disable buttons during background operation
        self.btn_save.configure(state="disabled", text=_("processing"))
        self.btn_clear.configure(state="disabled")
        self.btn_refresh.configure(state="disabled")
        self.update()
        
        from src.core.worker import Worker
        
        def run_save():
            import tempfile
            import shutil
            from src.core.pdf_metadata import update_metadata

            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = os.path.join(temp_dir, 'temp_output.pdf')
                update_metadata(self.current_file, temp_path, fields)
                shutil.move(temp_path, self.current_file)

        def on_finished(result):
            self.btn_save.configure(state="normal", text=_("meta_save_changes"))
            self.btn_clear.configure(state="normal")
            self.btn_refresh.configure(state="normal")
            messagebox.showinfo(_("success"), _("meta_updated"))
            self.load_metadata()

        def on_error(err):
            self.btn_save.configure(state="normal", text=_("meta_save_changes"))
            self.btn_clear.configure(state="normal")
            self.btn_refresh.configure(state="normal")
            logger.error(f"Metadata save error: {err}", exc_info=True)
            messagebox.showerror(_("error"), _("meta_save_error").format(err))

        self.worker = Worker(
            run_save,
            on_finished=lambda res: self.after(0, lambda: on_finished(res)),
            on_error=lambda err: self.after(0, lambda: on_error(err))
        )
        self.worker.start()
            
    def clear_metadata_confirm(self):
        """Confirm and clear all metadata."""
        if not self.current_file:
            return
        
        result = messagebox.askyesno(
            _("confirmation"),
            _("meta_clear_confirm")
        )
        
        if result:
            self.btn_save.configure(state="disabled")
            self.btn_clear.configure(state="disabled", text=_("processing"))
            self.btn_refresh.configure(state="disabled")
            self.update()
            
            from src.core.worker import Worker

            def run_clear():
                import tempfile
                import shutil
                from src.core.pdf_metadata import clear_metadata

                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_path = os.path.join(temp_dir, 'temp_output.pdf')
                    clear_metadata(self.current_file, temp_path)
                    shutil.move(temp_path, self.current_file)

            def on_finished(result):
                self.btn_save.configure(state="normal")
                self.btn_clear.configure(state="normal", text=_("meta_clear"))
                self.btn_refresh.configure(state="normal")
                messagebox.showinfo(_("success"), _("meta_cleared"))
                self.load_metadata()

            def on_error(err):
                self.btn_save.configure(state="normal")
                self.btn_clear.configure(state="normal", text=_("meta_clear"))
                self.btn_refresh.configure(state="normal")
                logger.error(f"Metadata clear error: {err}", exc_info=True)
                messagebox.showerror(_("error"), _("meta_clear_error").format(err))

            self.worker = Worker(
                run_clear,
                on_finished=lambda res: self.after(0, lambda: on_finished(res)),
                on_error=lambda err: self.after(0, lambda: on_error(err))
            )
            self.worker.start()
