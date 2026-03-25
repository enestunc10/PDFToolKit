"""
Watermark UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox, colorchooser
import os
from src.ui.drop_zone_widget import DropZoneWidget


class WatermarkUI(ctk.CTkFrame):
    """UI for adding watermarks to PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.selected_color = "#CC0000"  # Kırmızı varsayılan - daha görünür
        self.selected_image_path = None
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the watermark UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="💧 PDF Filigran Ekle",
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
        
        # Settings frame (initially hidden)
        self.settings_frame = ctk.CTkFrame(self)
        self.settings_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        self.settings_frame.grid_columnconfigure(1, weight=1)
        
        # Tab view for text/image watermark
        self.tabview = ctk.CTkTabview(self.settings_frame, height=200)
        self.tabview.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15, pady=15)
        
        # Text Watermark Tab
        tab_text = self.tabview.add("Metin Filigranı")
        tab_text.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(tab_text, text="Filigran Metni:", font=ctk.CTkFont(size=13)).grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        self.text_input = ctk.CTkEntry(tab_text, placeholder_text="GİZLİ", width=250)
        self.text_input.insert(0, "GİZLİ")
        self.text_input.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        ctk.CTkLabel(tab_text, text="Yazı Boyutu:", font=ctk.CTkFont(size=13)).grid(
            row=1, column=0, padx=10, pady=10, sticky="w"
        )
        self.font_size = ctk.CTkEntry(tab_text, width=80)
        self.font_size.insert(0, "50")
        self.font_size.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        ctk.CTkLabel(tab_text, text="Renk:", font=ctk.CTkFont(size=13)).grid(
            row=2, column=0, padx=10, pady=10, sticky="w"
        )
        self.btn_color = ctk.CTkButton(
            tab_text,
            text="",
            width=50,
            height=30,
            fg_color=self.selected_color,
            hover_color=self.selected_color,
            command=self.pick_color
        )
        self.btn_color.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        # Image Watermark Tab
        tab_image = self.tabview.add("Resim Filigranı")
        tab_image.grid_columnconfigure(1, weight=1)
        
        self.btn_select_image = ctk.CTkButton(
            tab_image,
            text="📁 Resim Seç...",
            width=150,
            command=self.select_image
        )
        self.btn_select_image.grid(row=0, column=0, padx=10, pady=15, sticky="w")
        
        self.image_path_label = ctk.CTkLabel(
            tab_image,
            text="Resim seçilmedi",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.image_path_label.grid(row=0, column=1, padx=10, pady=15, sticky="w")
        
        # Common settings
        common_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        common_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 15))
        
        ctk.CTkLabel(common_frame, text="Şeffaflık:", font=ctk.CTkFont(size=13)).pack(
            side="left", padx=(0, 10)
        )
        self.opacity_slider = ctk.CTkSlider(common_frame, from_=10, to=100, width=150)
        self.opacity_slider.set(50)
        self.opacity_slider.pack(side="left", padx=(0, 30))
        
        ctk.CTkLabel(common_frame, text="Döndürme:", font=ctk.CTkFont(size=13)).pack(
            side="left", padx=(0, 10)
        )
        self.rotation_entry = ctk.CTkEntry(common_frame, width=60)
        self.rotation_entry.insert(0, "45")
        self.rotation_entry.pack(side="left")
        ctk.CTkLabel(common_frame, text="°", font=ctk.CTkFont(size=13)).pack(side="left")
        
        # Initially hide settings
        self.settings_frame.grid_remove()
        
        # Apply button
        self.btn_apply = ctk.CTkButton(
            self,
            text="💧 Filigran Ekle ve Kaydet",
            width=220,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.apply_watermark
        )
        self.btn_apply.grid(row=3, column=0, pady=20)
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        
        if not file_path:
            self.settings_frame.grid_remove()
            self.btn_apply.configure(state="disabled")
            return
            
        self.settings_frame.grid()
        self.btn_apply.configure(state="normal")
        
    def pick_color(self):
        """Open color picker dialog."""
        color = colorchooser.askcolor(color=self.selected_color, title="Renk Seç")
        if color[1]:
            self.selected_color = color[1]
            self.btn_color.configure(fg_color=self.selected_color, hover_color=self.selected_color)
            
    def select_image(self):
        """Select an image for watermark."""
        path = filedialog.askopenfilename(
            title="Resim Seç",
            filetypes=[("Images", "*.png *.jpg *.jpeg")]
        )
        if path:
            self.selected_image_path = path
            self.image_path_label.configure(text=os.path.basename(path))
            
    def apply_watermark(self):
        """Apply the watermark."""
        if not self.current_file:
            return
        
        # Build config
        config = {
            'opacity': self.opacity_slider.get() / 100.0,
            'rotation': int(self.rotation_entry.get() or 45)
        }
        
        current_tab = self.tabview.get()
        
        if current_tab == "Metin Filigranı":
            config['type'] = 'text'
            config['text'] = self.text_input.get() or "GİZLİ"
            config['font_size'] = int(self.font_size.get() or 50)
            config['color'] = self.selected_color
        else:
            if not self.selected_image_path:
                messagebox.showwarning("Uyarı", "Lütfen bir resim seçin.")
                return
            config['type'] = 'image'
            config['image_path'] = self.selected_image_path
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_watermarked.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title="Filigranlı PDF'i Kaydet",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            # Update UI
            self.btn_apply.configure(state="disabled", text="İşleniyor...")
            self.update()
            
            # Run in background
            from src.core.pdf_watermark import apply_watermark
            from src.core.worker import Worker
            
            self.worker = Worker(
                apply_watermark,
                self.current_file, output_path, config,
                on_finished=lambda _: self.after(0, lambda: self.handle_success(output_path)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()
            
    def handle_success(self, output_path):
        """Handle successful watermark application."""
        self.btn_apply.configure(state="normal", text="💧 Filigran Ekle ve Kaydet")
        messagebox.showinfo("Başarılı", f"Filigran eklendi!\n\nKaydedilen: {output_path}")
        
    def handle_error(self, error_msg):
        """Handle watermark error."""
        self.btn_apply.configure(state="normal", text="💧 Filigran Ekle ve Kaydet")
        messagebox.showerror("Hata", f"Bir hata oluştu:\n{error_msg}")
