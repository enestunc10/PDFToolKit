"""
Compress PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget


class CompressUI(ctk.CTkFrame):
    """UI for compressing PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the compress UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="📉 PDF Sıkıştırma",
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
        
        # File info frame
        self.info_frame = ctk.CTkFrame(self)
        self.info_frame.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        self.info_frame.grid_columnconfigure(0, weight=1)
        
        self.file_info_label = ctk.CTkLabel(
            self.info_frame,
            text="",
            font=ctk.CTkFont(size=14)
        )
        self.file_info_label.grid(row=0, column=0, pady=15)
        
        # Compress button
        self.btn_compress = ctk.CTkButton(
            self.info_frame,
            text="📉 Sıkıştır ve Kaydet",
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.start_compression
        )
        self.btn_compress.grid(row=1, column=0, pady=(0, 15))
        
        # Result frame
        self.result_frame = ctk.CTkFrame(self)
        self.result_frame.grid(row=3, column=0, sticky="ew", pady=(0, 20))
        self.result_frame.grid_columnconfigure(0, weight=1)
        
        self.result_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.result_label.grid(row=0, column=0, pady=15)
        
        # Initially hide result
        self.result_frame.grid_remove()
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        
        if not file_path:
            self.file_info_label.configure(text="")
            self.btn_compress.configure(state="disabled")
            self.result_frame.grid_remove()
            return

        from src.core.pdf_compressor import get_file_size
        size = get_file_size(file_path)
        filename = os.path.basename(file_path)
        
        self.file_info_label.configure(text=f"📄 {filename} ({size})")
        self.btn_compress.configure(state="normal")
        self.result_frame.grid_remove()
        
    def start_compression(self):
        """Start the compression process."""
        if not self.current_file:
            return
        
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_compressed.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title="Sıkıştırılmış PDF'i Kaydet",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            # Update UI
            self.btn_compress.configure(state="disabled", text="Sıkıştırılıyor...")
            self.update()
            
            # Run compression in background
            from src.core.pdf_compressor import compress_pdf, get_file_size
            from src.core.worker import Worker
            
            def do_compress():
                success = compress_pdf(self.current_file, output_path)
                if success:
                    original_size = get_file_size(self.current_file)
                    new_size = get_file_size(output_path)
                    return (True, original_size, new_size, output_path)
                return (False, None, None, None)
            
            self.worker = Worker(
                do_compress,
                on_finished=lambda result: self.after(0, lambda: self.handle_success(result)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()
            
    def handle_success(self, result):
        """Handle successful compression."""
        self.btn_compress.configure(state="normal", text="📉 Sıkıştır ve Kaydet")
        
        success, original_size, new_size, output_path = result
        
        if success:
            self.result_label.configure(
                text=f"✅ Sıkıştırma tamamlandı!\n\nOrijinal: {original_size}\nYeni: {new_size}"
            )
            self.result_frame.grid()
            messagebox.showinfo("Başarılı", f"PDF sıkıştırıldı!\n\nKaydedilen: {output_path}")
        else:
            messagebox.showerror("Hata", "Sıkıştırma başarısız oldu.")
            
    def handle_error(self, error_msg):
        """Handle compression error."""
        self.btn_compress.configure(state="normal", text="📉 Sıkıştır ve Kaydet")
        messagebox.showerror("Hata", f"Bir hata oluştu:\n{error_msg}")
