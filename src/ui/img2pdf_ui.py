"""
Image to PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget


class Img2PdfUI(ctk.CTkFrame):
    """UI for converting images to PDF."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.file_list_data = []
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the image to PDF UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="🖼️ Image to PDF",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff'],
            allow_multiple=True,
            file_type_label="Resim dosyaları (.jpg, .png, .webp)",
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
            text="Seçilen Resimler:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.list_header.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="w")
        
        # Scrollable file list
        self.file_listbox = ctk.CTkScrollableFrame(self.list_frame, height=150)
        self.file_listbox.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.file_listbox.grid_columnconfigure(0, weight=1)
        
        # Options frame
        self.options_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.options_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        
        self.size_label = ctk.CTkLabel(
            self.options_frame,
            text="Sayfa Boyutu:",
            font=ctk.CTkFont(size=14)
        )
        self.size_label.pack(side="left", padx=(0, 10))
        
        self.size_combo = ctk.CTkComboBox(
            self.options_frame,
            values=["A4", "Letter", "Fit to Image"],
            width=150
        )
        self.size_combo.set("A4")
        self.size_combo.pack(side="left")
        
        # Buttons frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=4, column=0, sticky="ew")
        
        # Left buttons
        self.btn_remove = ctk.CTkButton(
            self.btn_frame,
            text="🗑️ Seçileni Kaldır",
            width=140,
            command=self.remove_selected
        )
        self.btn_remove.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(
            self.btn_frame,
            text="🧹 Tümünü Temizle",
            width=140,
            fg_color="gray40",
            hover_color="gray30",
            command=self.clear_all
        )
        self.btn_clear.pack(side="left")
        
        # Convert button (right)
        self.btn_convert = ctk.CTkButton(
            self.btn_frame,
            text="🖼️ PDF'e Dönüştür",
            width=180,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_convert
        )
        self.btn_convert.pack(side="right")
        
        # File item widgets storage
        self.file_items = []
        self.selected_index = None
        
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
        
        item_frame = ctk.CTkFrame(self.file_listbox, height=35)
        item_frame.grid(row=index, column=0, sticky="ew", pady=2)
        item_frame.grid_columnconfigure(1, weight=1)
        
        # Index label
        idx_label = ctk.CTkLabel(
            item_frame,
            text=f"{index + 1}.",
            width=30,
            font=ctk.CTkFont(size=12)
        )
        idx_label.grid(row=0, column=0, padx=(10, 5), pady=6)
        
        # Filename
        filename = os.path.basename(file_path)
        name_label = ctk.CTkLabel(
            item_frame,
            text=filename,
            font=ctk.CTkFont(size=12),
            anchor="w"
        )
        name_label.grid(row=0, column=1, padx=5, pady=6, sticky="w")
        
        # Make clickable
        for widget in [item_frame, idx_label, name_label]:
            widget.bind("<Button-1>", lambda e, i=index: self.select_item(i))
        
        self.file_items.append({
            'frame': item_frame,
            'path': file_path
        })
        
    def select_item(self, index):
        """Select an item in the list."""
        if self.selected_index is not None and self.selected_index < len(self.file_items):
            self.file_items[self.selected_index]['frame'].configure(
                fg_color=("gray85", "gray17")
            )
        
        self.selected_index = index
        if index < len(self.file_items):
            self.file_items[index]['frame'].configure(
                fg_color=("gray75", "gray30")
            )
            
    def remove_selected(self):
        """Remove the selected file."""
        if self.selected_index is not None and self.selected_index < len(self.file_items):
            del self.file_list_data[self.selected_index]
            self.rebuild_list()
            self.selected_index = None
            
    def clear_all(self):
        """Clear all files."""
        self.file_list_data.clear()
        self.rebuild_list()
        self.selected_index = None
        
    def rebuild_list(self):
        """Rebuild the file list display."""
        for item in self.file_items:
            item['frame'].destroy()
        self.file_items.clear()
        
        for path in self.file_list_data:
            self.add_file_item(path)
    
    def start_convert(self):
        """Start the conversion process."""
        if not self.file_list_data:
            messagebox.showwarning("Uyarı", "Lütfen en az bir resim seçin.")
            return
        
        page_size = self.size_combo.get()
        
        save_path = filedialog.asksaveasfilename(
            title="PDF'i Kaydet",
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if save_path:
            try:
                self.btn_convert.configure(state="disabled", text="Dönüştürülüyor...")
                self.update()
                
                from src.core.img_to_pdf import convert_images_to_pdf
                success = convert_images_to_pdf(self.file_list_data, page_size, save_path)
                
                if success:
                    messagebox.showinfo("Başarılı", f"Resimler PDF'e dönüştürüldü!\n\nKaydedilen: {save_path}")
                    self.clear_all()
                else:
                    messagebox.showerror("Hata", "Dönüştürme başarısız oldu.")
                    
            except Exception as e:
                messagebox.showerror("Hata", f"Bir hata oluştu:\n{str(e)}")
            finally:
                self.btn_convert.configure(state="normal", text="🖼️ PDF'e Dönüştür")
