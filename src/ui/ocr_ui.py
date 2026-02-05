"""
OCR UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import messagebox
from src.ui.drop_zone_widget import DropZoneWidget


class OcrUI(ctk.CTkFrame):
    """UI for OCR (Optical Character Recognition)."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the OCR UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="🔍 OCR (Text Recognition)",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf', '.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff'],
            allow_multiple=False,
            file_type_label="PDF veya Resim (.pdf, .png, .jpg, .webp)",
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        
        # Language selection
        self.lang_label = ctk.CTkLabel(
            self.options_frame,
            text="Dil:",
            font=ctk.CTkFont(size=14)
        )
        self.lang_label.grid(row=0, column=0, padx=(20, 10), pady=15)
        
        self.lang_combo = ctk.CTkComboBox(
            self.options_frame,
            values=["English (eng)", "Turkish (tur)", "Eng+Tur (eng+tur)"],
            width=180
        )
        self.lang_combo.set("English (eng)")
        self.lang_combo.grid(row=0, column=1, padx=(0, 30), pady=15)
        
        # Output format selection
        self.format_label = ctk.CTkLabel(
            self.options_frame,
            text="Çıktı Formatı:",
            font=ctk.CTkFont(size=14)
        )
        self.format_label.grid(row=0, column=2, padx=(0, 10), pady=15)
        
        self.format_combo = ctk.CTkComboBox(
            self.options_frame,
            values=["Text File (.txt)", "Searchable PDF (.pdf)"],
            width=180
        )
        self.format_combo.set("Text File (.txt)")
        self.format_combo.grid(row=0, column=3, padx=(0, 20), pady=15)
        
        # OCR button
        self.btn_ocr = ctk.CTkButton(
            self,
            text="🔍 OCR Başlat",
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_ocr
        )
        self.btn_ocr.grid(row=3, column=0, pady=20)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.status_label.grid(row=4, column=0, pady=10)
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.status_label.configure(text="")
        
    def start_ocr(self):
        """Start the OCR process."""
        input_path = self.drop_zone.get_selected_file()
        
        if not input_path:
            messagebox.showwarning("Uyarı", "Lütfen önce bir dosya seçin.")
            return
        
        # Get language
        lang_map = {
            "English (eng)": "eng",
            "Turkish (tur)": "tur",
            "Eng+Tur (eng+tur)": "eng+tur"
        }
        lang = lang_map.get(self.lang_combo.get(), "eng")
        
        # Get format
        fmt_map = {
            "Text File (.txt)": "txt",
            "Searchable PDF (.pdf)": "pdf"
        }
        fmt = fmt_map.get(self.format_combo.get(), "txt")
        
        # Update UI
        self.btn_ocr.configure(state="disabled", text="İşleniyor... (Bu biraz zaman alabilir)")
        self.status_label.configure(text="OCR işlemi devam ediyor, lütfen bekleyin...")
        self.update()
        
        # Run OCR in background
        from src.core.ocr_engine import run_ocr
        from src.core.worker import Worker
        
        self.worker = Worker(
            run_ocr,
            input_path, lang, fmt,
            on_finished=lambda result: self.after(0, lambda: self.handle_success(result)),
            on_error=lambda err: self.after(0, lambda: self.handle_error(err))
        )
        self.worker.start()
        
    def handle_success(self, output_path):
        """Handle successful OCR."""
        self.btn_ocr.configure(state="normal", text="🔍 OCR Başlat")
        self.status_label.configure(text="")
        
        if output_path:
            messagebox.showinfo("Başarılı", f"OCR tamamlandı!\n\nKaydedilen: {output_path}")
        else:
            messagebox.showwarning("Uyarı", "OCR tamamlandı fakat çıktı oluşturulamadı.")
            
    def handle_error(self, error_msg):
        """Handle OCR error."""
        self.btn_ocr.configure(state="normal", text="🔍 OCR Başlat")
        self.status_label.configure(text="")
        messagebox.showerror("OCR Hatası", f"Bir hata oluştu:\n{error_msg}")
