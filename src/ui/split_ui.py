"""
Split PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from src.ui.drop_zone_widget import DropZoneWidget


class SplitUI(ctk.CTkFrame):
    """UI for splitting PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the split UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="✂️ Split PDF",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label="PDF dosyaları (.pdf)",
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        self.options_frame.grid_columnconfigure(0, weight=1)
        
        # Options header
        self.options_label = ctk.CTkLabel(
            self.options_frame,
            text="Bölme Seçenekleri",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.options_label.grid(row=0, column=0, padx=20, pady=(15, 15), sticky="w")
        
        # Radio buttons for split mode
        self.split_mode = ctk.StringVar(value="range")
        
        self.radio_range = ctk.CTkRadioButton(
            self.options_frame,
            text="Sayfa Aralığına Göre Böl (örn: 1-5, 8, 10-12)",
            variable=self.split_mode,
            value="range",
            font=ctk.CTkFont(size=13)
        )
        self.radio_range.grid(row=1, column=0, padx=20, pady=5, sticky="w")
        
        # Range input
        self.range_input = ctk.CTkEntry(
            self.options_frame,
            placeholder_text="Sayfa aralığı girin...",
            width=300,
            height=35
        )
        self.range_input.grid(row=2, column=0, padx=40, pady=(5, 15), sticky="w")
        
        self.radio_all = ctk.CTkRadioButton(
            self.options_frame,
            text="Tüm Sayfaları Ayrı Dosyalar Olarak Çıkar",
            variable=self.split_mode,
            value="all",
            font=ctk.CTkFont(size=13)
        )
        self.radio_all.grid(row=3, column=0, padx=20, pady=(5, 20), sticky="w")
        
        # Split button
        self.btn_split = ctk.CTkButton(
            self,
            text="✂️ PDF'i Böl",
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_split
        )
        self.btn_split.grid(row=3, column=0, pady=20)
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        pass
        
    def start_split(self):
        """Start the split process."""
        input_path = self.drop_zone.get_selected_file()
        
        if not input_path:
            messagebox.showwarning("Uyarı", "Lütfen önce bir dosya seçin.")
            return
        
        mode = self.split_mode.get()
        
        if mode == "range":
            param = self.range_input.get().strip()
            if not param:
                messagebox.showwarning("Uyarı", "Lütfen sayfa aralığı girin.")
                return
        else:
            param = ""
        
        # Get output directory
        output_dir = filedialog.askdirectory(title="Çıktı Klasörünü Seçin")
        
        if output_dir:
            try:
                self.btn_split.configure(state="disabled", text="İşleniyor...")
                self.update()
                
                from src.core.pdf_split import split_pdf
                success = split_pdf(input_path, mode, f"{output_dir}|{param}")
                
                if success:
                    messagebox.showinfo("Başarılı", f"PDF başarıyla bölündü!\n\nÇıktı klasörü: {output_dir}")
                else:
                    messagebox.showerror("Hata", "PDF bölme işlemi başarısız oldu.")
                    
            except Exception as e:
                messagebox.showerror("Hata", f"Bir hata oluştu:\n{str(e)}")
            finally:
                self.btn_split.configure(state="normal", text="✂️ PDF'i Böl")
