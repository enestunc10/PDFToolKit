"""
Watermark UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox, colorchooser
import os
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class WatermarkUI(ctk.CTkFrame):
    """UI for adding watermarks to PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.selected_color = "#CC0000"  # Kırmızı varsayılan - daha görünür
        self.selected_image_path = None
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the watermark UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("wm_title"),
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
        
        # Settings frame (initially hidden)
        self.settings_frame = ctk.CTkFrame(self)
        self.settings_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        self.settings_frame.grid_columnconfigure(1, weight=1)
        
        # Tab view for text/image watermark
        self.tabview = ctk.CTkTabview(self.settings_frame, height=200)
        self.tabview.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15, pady=15)
        
        # Text Watermark Tab
        self._text_tab_name = _("wm_text_tab")
        tab_text = self.tabview.add(self._text_tab_name)
        tab_text.grid_columnconfigure(1, weight=1)
        
        self.wm_text_label = ctk.CTkLabel(tab_text, text=_("wm_text_label"), font=ctk.CTkFont(size=13))
        self.wm_text_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.text_input = ctk.CTkEntry(tab_text, placeholder_text=_("wm_default_text"), width=250)
        self.text_input.insert(0, _("wm_default_text"))
        self.text_input.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        self.wm_font_label = ctk.CTkLabel(tab_text, text=_("wm_font_size"), font=ctk.CTkFont(size=13))
        self.wm_font_label.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.font_size = ctk.CTkEntry(tab_text, width=80)
        self.font_size.insert(0, "50")
        self.font_size.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        self.wm_color_label = ctk.CTkLabel(tab_text, text=_("wm_color"), font=ctk.CTkFont(size=13))
        self.wm_color_label.grid(row=2, column=0, padx=10, pady=10, sticky="w")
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
        self._image_tab_name = _("wm_image_tab")
        tab_image = self.tabview.add(self._image_tab_name)
        tab_image.grid_columnconfigure(1, weight=1)
        
        self.btn_select_image = ctk.CTkButton(
            tab_image,
            text=_("wm_select_image"),
            width=150,
            command=self.select_image
        )
        self.btn_select_image.grid(row=0, column=0, padx=10, pady=15, sticky="w")
        
        self.image_path_label = ctk.CTkLabel(
            tab_image,
            text=_("wm_no_image"),
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.image_path_label.grid(row=0, column=1, padx=10, pady=15, sticky="w")
        
        # Common settings
        common_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        common_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 15))
        
        self.opacity_label = ctk.CTkLabel(common_frame, text=_("wm_opacity"), font=ctk.CTkFont(size=13))
        self.opacity_label.pack(side="left", padx=(0, 10))
        self.opacity_slider = ctk.CTkSlider(common_frame, from_=10, to=100, width=150)
        self.opacity_slider.set(50)
        self.opacity_slider.pack(side="left", padx=(0, 30))
        
        self.rotation_label = ctk.CTkLabel(common_frame, text=_("wm_rotation"), font=ctk.CTkFont(size=13))
        self.rotation_label.pack(side="left", padx=(0, 10))
        self.rotation_entry = ctk.CTkEntry(common_frame, width=60)
        self.rotation_entry.insert(0, "45")
        self.rotation_entry.pack(side="left")
        ctk.CTkLabel(common_frame, text="°", font=ctk.CTkFont(size=13)).pack(side="left")
        
        # Initially hide settings
        self.settings_frame.grid_remove()
        
        # Strip Metadata Checkbox
        self.strip_metadata_var = ctk.BooleanVar(value=False)
        self.strip_metadata_check = ctk.CTkCheckBox(
            self,
            text=_("pe_strip_metadata", "Meta Verilerini Temizle"),
            variable=self.strip_metadata_var,
            font=ctk.CTkFont(size=13)
        )
        self.strip_metadata_check.grid(row=3, column=0, pady=(10, 0))
        self.strip_metadata_check.grid_remove()
        
        # Apply button
        self.btn_apply = ctk.CTkButton(
            self,
            text=_("wm_apply_btn"),
            width=220,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.apply_watermark
        )
        self.btn_apply.grid(row=4, column=0, pady=20)

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("wm_title"))
        self.wm_text_label.configure(text=_("wm_text_label"))
        self.wm_font_label.configure(text=_("wm_font_size"))
        self.wm_color_label.configure(text=_("wm_color"))
        self.btn_select_image.configure(text=_("wm_select_image"))
        if not self.selected_image_path:
            self.image_path_label.configure(text=_("wm_no_image"))
        self.opacity_label.configure(text=_("wm_opacity"))
        self.rotation_label.configure(text=_("wm_rotation"))
        self.strip_metadata_check.configure(text=_("pe_strip_metadata"))
        self.btn_apply.configure(text=_("wm_apply_btn"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        
        if not file_path:
            self.settings_frame.grid_remove()
            self.strip_metadata_check.grid_remove()
            self.btn_apply.configure(state="disabled")
            return
            
        self.settings_frame.grid()
        self.strip_metadata_check.grid()
        self.btn_apply.configure(state="normal")
        
    def pick_color(self):
        """Open color picker dialog."""
        color = colorchooser.askcolor(color=self.selected_color, title=_("wm_pick_color"))
        if color[1]:
            self.selected_color = color[1]
            self.btn_color.configure(fg_color=self.selected_color, hover_color=self.selected_color)
            
    def select_image(self):
        """Select an image for watermark."""
        path = filedialog.askopenfilename(
            title=_("wm_select_image_title"),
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
        try:
            rotation = int(self.rotation_entry.get())
        except (ValueError, TypeError):
            rotation = 45

        config = {
            'opacity': self.opacity_slider.get() / 100.0,
            'rotation': rotation
        }
        
        current_tab = self.tabview.get()
        
        if current_tab == self._text_tab_name:
            config['type'] = 'text'
            config['text'] = self.text_input.get() or _("wm_default_text")
            try:
                config['font_size'] = int(self.font_size.get())
                if config['font_size'] < 1:
                    config['font_size'] = 50
            except (ValueError, TypeError):
                config['font_size'] = 50
            config['color'] = self.selected_color
        else:
            if not self.selected_image_path:
                messagebox.showwarning(_("warning"), _("wm_select_image_warning"))
                return
            config['type'] = 'image'
            config['image_path'] = self.selected_image_path
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_watermarked.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title=_("wm_save_title"),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            # Check if input and output are the same file
            if os.path.normpath(os.path.abspath(self.current_file)).lower() == os.path.normpath(os.path.abspath(output_path)).lower():
                messagebox.showerror(_("error"), _("same_file_error"))
                return

            # Update UI
            self.btn_apply.configure(state="disabled", text=_("processing"))
            self.update()
            
            # Run in background
            from src.core.pdf_watermark import apply_watermark
            from src.core.worker import Worker
            
            self.worker = Worker(
                apply_watermark,
                self.current_file, output_path, config,
                strip_metadata=self.strip_metadata_var.get(),
                on_finished=lambda _: self.after(0, lambda: self.handle_success(output_path)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()
            
    def handle_success(self, output_path):
        """Handle successful watermark application."""
        self.btn_apply.configure(state="normal", text=_("wm_apply_btn"))
        messagebox.showinfo(_("success"), _("wm_success").format(output_path))
        
    def handle_error(self, error_msg):
        """Handle watermark error."""
        self.btn_apply.configure(state="normal", text=_("wm_apply_btn"))
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
