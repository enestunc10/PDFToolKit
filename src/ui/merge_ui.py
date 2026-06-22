"""
Merge PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class MergeUI(ctk.CTkFrame):
    """UI for merging multiple PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.file_list_data = []
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        

    def setup_ui(self):
        """Setup the merge UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("merge_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf'],
            allow_multiple=True,
            file_type_label=_("pdf_files"),
            on_files_selected=self.on_files_selected
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        
        # File list frame
        self.list_frame = ctk.CTkFrame(self)
        self.list_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 15))
        self.list_frame.grid_columnconfigure(0, weight=1)
        self.list_frame.grid_rowconfigure(1, weight=1)
        
        # List header
        self.list_header = ctk.CTkLabel(
            self.list_frame,
            text=_("merge_selected_files"),
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.list_header.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="w")
        
        # Scrollable file list
        self.file_listbox = ctk.CTkScrollableFrame(self.list_frame, height=200)
        self.file_listbox.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.file_listbox.grid_columnconfigure(0, weight=1)
        
        # Buttons frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, sticky="ew")
        
        # Left buttons
        self.btn_remove = ctk.CTkButton(
            self.btn_frame,
            text=_("merge_remove_selected"),
            width=140,
            command=self.remove_selected
        )
        self.btn_remove.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(
            self.btn_frame,
            text=_("merge_clear_all"),
            width=140,
            fg_color="gray40",
            hover_color="gray30",
            command=self.clear_all
        )
        self.btn_clear.pack(side="left")
        
        # Strip metadata checkbox
        self.strip_metadata_var = ctk.BooleanVar(value=False)
        self.strip_metadata_check = ctk.CTkCheckBox(
            self.btn_frame,
            text=_("pe_strip_metadata", "Meta Verilerini Temizle"),
            variable=self.strip_metadata_var,
            font=ctk.CTkFont(size=13)
        )
        self.strip_metadata_check.pack(side="right", padx=(0, 20))

        # Merge button (right)
        self.btn_merge = ctk.CTkButton(
            self.btn_frame,
            text=_("merge_btn"),
            width=180,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_merge
        )
        self.btn_merge.pack(side="right")
        
        # File item widgets storage
        self.file_items = []
        self.selected_index = None

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("merge_title"))
        self.list_header.configure(text=_("merge_selected_files"))
        self.btn_remove.configure(text=_("merge_remove_selected"))
        self.btn_clear.configure(text=_("merge_clear_all"))
        self.btn_merge.configure(text=_("merge_btn"))
        self.strip_metadata_check.configure(text=_("pe_strip_metadata"))
        
    def on_files_selected(self, file_paths):
        """Handle files selected from drop zone."""
        for path in file_paths:
            if path not in self.file_list_data:
                self.file_list_data.append(path)
                self.add_file_item(path)
        self.drop_zone.clear_selection()
        
    def add_file_item(self, file_path):
        """Add a file item to the list."""
        index = len(self.file_items)
        
        item_frame = ctk.CTkFrame(self.file_listbox, height=40)
        item_frame.grid(row=index, column=0, sticky="ew", pady=2)
        item_frame.grid_columnconfigure(1, weight=1)
        
        # Index label
        idx_label = ctk.CTkLabel(
            item_frame,
            text=f"{index + 1}.",
            width=30,
            font=ctk.CTkFont(size=12)
        )
        idx_label.grid(row=0, column=0, padx=(10, 5), pady=8)
        
        # Filename
        filename = os.path.basename(file_path)
        name_label = ctk.CTkLabel(
            item_frame,
            text=filename,
            font=ctk.CTkFont(size=12),
            anchor="w"
        )
        name_label.grid(row=0, column=1, padx=5, pady=8, sticky="w")
        
        # Make clickable for selection
        for widget in [item_frame, idx_label, name_label]:
            widget.bind("<Button-1>", lambda e, i=index: self.select_item(i))
        
        self.file_items.append({
            'frame': item_frame,
            'path': file_path
        })
        
    def select_item(self, index):
        """Select an item in the list."""
        # Reset previous selection
        if self.selected_index is not None and self.selected_index < len(self.file_items):
            self.file_items[self.selected_index]['frame'].configure(
                fg_color=("gray85", "gray17")
            )
        
        # Set new selection
        self.selected_index = index
        if index < len(self.file_items):
            self.file_items[index]['frame'].configure(
                fg_color=("gray75", "gray30")
            )
            
    def remove_selected(self):
        """Remove the selected file from the list."""
        if self.selected_index is not None and self.selected_index < len(self.file_items):
            # Remove from data
            del self.file_list_data[self.selected_index]
            
            # Rebuild the list
            self.rebuild_list()
            self.selected_index = None
            
    def clear_all(self):
        """Clear all files from the list."""
        self.file_list_data.clear()
        self.rebuild_list()
        self.selected_index = None
        
    def rebuild_list(self):
        """Rebuild the file list display."""
        # Clear existing items
        for item in self.file_items:
            item['frame'].destroy()
        self.file_items.clear()
        
        # Re-add items
        for path in self.file_list_data:
            self.add_file_item(path)
    
    def start_merge(self):
        """Start the merge process."""
        if len(self.file_list_data) < 2:
            messagebox.showwarning(_("warning"), _("merge_warning_min2"))
            return
        
        # Get save path
        save_path = filedialog.asksaveasfilename(
            title=_("merge_save_title"),
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if save_path:
            # Check if save path is the same as any of the input files
            save_abs = os.path.normpath(os.path.abspath(save_path)).lower()
            for input_file in self.file_list_data:
                input_abs = os.path.normpath(os.path.abspath(input_file)).lower()
                if save_abs == input_abs:
                    messagebox.showerror(_("error"), _("same_file_error"))
                    return

            self.btn_merge.configure(state="disabled", text=_("processing"))
            
            from src.core.pdf_merge import merge_pdfs
            from src.core.worker import Worker
            
            # Listeyi kopyala: Worker çalışırken değişmesini önle
            files_snapshot = list(self.file_list_data)
            
            self.worker = Worker(
                merge_pdfs,
                files_snapshot, save_path,
                strip_metadata=self.strip_metadata_var.get(),
                on_finished=lambda result: self.after(0, lambda: self.handle_success(result, save_path)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()

    def handle_success(self, success, save_path):
        """Handle merge completion on UI thread."""
        self.btn_merge.configure(state="normal", text=_("merge_btn"))
        messagebox.showinfo(_("success"), _("merge_success").format(save_path))
        self.clear_all()

    def handle_error(self, error_msg):
        """Handle merge error on UI thread."""
        self.btn_merge.configure(state="normal", text=_("merge_btn"))
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
