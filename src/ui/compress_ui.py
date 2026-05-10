"""
Compress PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class CompressUI(ctk.CTkFrame):
    """UI for compressing PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the compress UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("compress_title", "📉 PDF Sıkıştırma"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label=_("compress_drop", "PDF dosyaları (.pdf)"),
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
        
        # Compression level selector
        self.quality_var = ctk.StringVar(value=_("compress_mid", "Orta (Önerilen)"))
        self.quality_menu = ctk.CTkOptionMenu(
            self.info_frame,
            values=[
                _("compress_high", "Yüksek (Daha yüksek kalite)"),
                _("compress_mid", "Orta (Önerilen)"),
                _("compress_low", "Düşük (Daha küçük dosya)")
            ],
            variable=self.quality_var,
            width=200,
            font=ctk.CTkFont(size=13)
        )
        self.quality_menu.grid(row=1, column=0, pady=(0, 10))
        
        # Grayscale Checkbox
        self.grayscale_var = ctk.BooleanVar(value=False)
        self.grayscale_check = ctk.CTkCheckBox(
            self.info_frame,
            text=_("compress_gray", "Siyah Beyaz (Daha Fazla Sıkıştırma)"),
            variable=self.grayscale_var,
            font=ctk.CTkFont(size=13)
        )
        self.grayscale_check.grid(row=2, column=0, pady=(0, 15))
        
        # Compress button
        self.btn_compress = ctk.CTkButton(
            self.info_frame,
            text=_("compress_btn", "📉 Sıkıştır ve Kaydet"),
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.start_compression
        )
        self.btn_compress.grid(row=3, column=0, pady=(0, 15))
        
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

    def update_texts(self):
        """Update strings upon language change."""
        self.header.configure(text=_("compress_title"))
        self.drop_zone.file_type_label = _("compress_drop")
        self.drop_zone.hint_label.configure(text=_("dz_accepted").format(self.drop_zone.file_type_label))
        self.quality_menu.configure(values=[
            _("compress_high"),
            _("compress_mid"),
            _("compress_low")
        ])
        self.quality_var.set(_("compress_mid"))
        self.grayscale_check.configure(text=_("compress_gray"))
        self.btn_compress.configure(text=_("compress_btn"))
        self.btn_compress.configure(text=_("compress_btn"))
        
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
            title=_("compress_save_title"),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            # Update UI
            self.btn_compress.configure(state="disabled", text=_("compressing", "Sıkıştırılıyor..."))
            self.update()
            
            # Run compression in background
            from src.core.pdf_compressor import compress_pdf, get_file_size
            from src.core.worker import Worker
            
            def do_compress():
                quality_str = self.quality_var.get()
                is_grayscale = self.grayscale_var.get()
                
                # Default to mid
                quality = 60
                max_res = 1500
                
                if _("compress_low") in quality_str or "Düşük" in quality_str or "Low" in quality_str:
                    quality = 30
                    max_res = 800
                elif _("compress_high") in quality_str or "Yüksek" in quality_str or "High" in quality_str:
                    quality = 85
                    max_res = 2500
                    
                success = compress_pdf(
                    self.current_file, 
                    output_path, 
                    quality=quality, 
                    max_resolution=max_res, 
                    grayscale=is_grayscale
                )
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
        self.btn_compress.configure(state="normal", text=_("compress_btn", "📉 Sıkıştır ve Kaydet"))
        
        success, original_size, new_size, output_path = result
        
        if success:
            self.result_label.configure(
                text=f"✅ {_( 'success' )}!\n\nOriginal: {original_size}\nNew: {new_size}"
            )
            self.result_frame.grid()
            msg = _("compress_success", "PDF sıkıştırıldı!\n\nKaydedilen: {}").format(output_path)
            messagebox.showinfo(_("success", "Başarılı"), msg)
        else:
            messagebox.showerror(_("error", "Hata"), _("error", "Sıkıştırma başarısız oldu."))
            
    def handle_error(self, error_msg):
        """Handle compression error."""
        self.btn_compress.configure(state="normal", text=_("compress_btn", "📉 Sıkıştır ve Kaydet"))
        messagebox.showerror(_("error", "Hata"), f"Error:\n{error_msg}")
