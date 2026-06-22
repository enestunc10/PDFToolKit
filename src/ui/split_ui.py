"""
Split PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import pypdfium2 as pdfium
from PIL import Image
import threading
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class SplitUI(ctk.CTkFrame):
    """UI for splitting PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.input_file = None
        self.page_widgets = []
        self.selected_pages = set()
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the split UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("split_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # --- Drop Zone Area ---
        self.drop_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.drop_frame.grid(row=1, column=0, sticky="nsew")
        self.drop_frame.grid_columnconfigure(0, weight=1)
        
        self.drop_zone = DropZoneWidget(
            self.drop_frame,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label=_("pdf_files"),
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        
        # --- Workspace Area (Hidden Initially) ---
        self.workspace_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace_frame.grid_columnconfigure(0, weight=1)
        self.workspace_frame.grid_rowconfigure(1, weight=1)
        
        # 1. Top bar: File info & Close
        self.top_bar = ctk.CTkFrame(self.workspace_frame, height=50)
        self.top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.top_bar.grid_columnconfigure(1, weight=1)
        
        self.lbl_filename = ctk.CTkLabel(self.top_bar, text="filename.pdf", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4ade80")
        self.lbl_filename.grid(row=0, column=0, padx=20, pady=10, sticky="w")
        
        self.btn_close_file = ctk.CTkButton(self.top_bar, text=_("split_close_file"), fg_color="#ef4444", hover_color="#dc2626", width=120, command=self.close_file)
        self.btn_close_file.grid(row=0, column=2, padx=20, pady=10, sticky="e")
        
        # 2. Main content (Thumbnails + Options)
        self.content_panel = ctk.CTkFrame(self.workspace_frame)
        self.content_panel.grid(row=1, column=0, sticky="nsew", pady=(0, 15))
        self.content_panel.grid_columnconfigure(0, weight=1)
        self.content_panel.grid_rowconfigure(0, weight=1)
        
        # Scrollable Thumbnails Area
        self.scroll_pages = ctk.CTkScrollableFrame(self.content_panel)
        self.scroll_pages.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Sub-frame inside scroll for grid layout of pages
        self.pages_grid = ctk.CTkFrame(self.scroll_pages, fg_color="transparent")
        self.pages_grid.pack(fill="both", expand=True)
        
        # 3. Options area inside content_panel
        self.options_frame = ctk.CTkFrame(self.content_panel, fg_color="transparent")
        self.options_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=15)
        
        self.split_mode = ctk.StringVar(value="range")
        self.radio_all = ctk.CTkRadioButton(self.options_frame, text=_("split_extract_all"), variable=self.split_mode, value="all", font=ctk.CTkFont(size=13))
        self.radio_all.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        self.radio_range = ctk.CTkRadioButton(self.options_frame, text=_("split_select_ranges"), variable=self.split_mode, value="range", font=ctk.CTkFont(size=13))
        self.radio_range.grid(row=1, column=0, padx=5, pady=5, sticky="w")
        
        self.range_input = ctk.CTkEntry(self.options_frame, placeholder_text=_("split_range_placeholder"), width=600, height=35)
        self.range_input.grid(row=2, column=0, padx=30, pady=(5, 5), sticky="w")
        self.range_input.bind("<KeyRelease>", self.on_range_typed)
        
        # 4. Action Button Area
        self.action_bar = ctk.CTkFrame(self.workspace_frame, fg_color="transparent")
        self.action_bar.grid(row=2, column=0, sticky="ew")
        
        # Strip metadata checkbox
        self.strip_metadata_var = ctk.BooleanVar(value=False)
        self.strip_metadata_check = ctk.CTkCheckBox(
            self.action_bar,
            text=_("pe_strip_metadata", "Meta Verilerini Temizle"),
            variable=self.strip_metadata_var,
            font=ctk.CTkFont(size=13)
        )
        self.strip_metadata_check.pack(side="right", padx=(0, 20))
        
        self.btn_split = ctk.CTkButton(self.action_bar, text=_("split_btn"), width=160, height=40, font=ctk.CTkFont(size=14, weight="bold"), command=self.start_split)
        self.btn_split.pack(side="right")

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("split_title"))
        self.btn_close_file.configure(text=_("split_close_file"))
        self.radio_all.configure(text=_("split_extract_all"))
        self.radio_range.configure(text=_("split_select_ranges"))
        self.range_input.configure(placeholder_text=_("split_range_placeholder"))
        self.btn_split.configure(text=_("split_btn"))
        self.strip_metadata_check.configure(text=_("pe_strip_metadata"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        if isinstance(file_path, list): 
            file_path = file_path[0]
        if not file_path: 
            return
            
        self.input_file = file_path
        filename = os.path.basename(file_path)
        self.lbl_filename.configure(text=f"📄 {filename}")
        
        # Switch views
        self.drop_frame.grid_forget()
        self.workspace_frame.grid(row=1, column=0, sticky="nsew")
        
        # Clear old pages
        for widget in self.pages_grid.winfo_children():
            widget.destroy()
        self.page_widgets.clear()
        self.selected_pages.clear()
        self.range_input.delete(0, 'end')
        
        # Show loading text
        self.loading_lbl = ctk.CTkLabel(self.pages_grid, text=_("split_loading"), font=ctk.CTkFont(size=16))
        self.loading_lbl.pack(pady=50)
        
        # Load PDF graphically (in background to avoid freezing)
        threading.Thread(target=self.load_pdf_pages, args=(file_path,), daemon=True).start()

    def load_pdf_pages(self, file_path):
        try:
            from src.core.safety import validate_pdf_input, validate_page_count, MAX_PREVIEW_PAGES
            validate_pdf_input(file_path)
            
            doc = pdfium.PdfDocument(file_path)
            try:
                total_pages = len(doc)
                validate_page_count(total_pages, MAX_PREVIEW_PAGES, label="PDF (Preview)")
                
                images = []
                for i in range(total_pages):
                    page = doc.get_page(i)
                    try:
                        # Lower resolution for fast thumbnail
                        bitmap = page.render(scale=0.2)
                        img = bitmap.to_pil()
                        
                        # Resize proportionally to fit nicely
                        w, h = img.size
                        target_w = 110
                        target_h = int(target_w * (h / w))
                        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(target_w, target_h))
                        images.append(ctk_img)
                    finally:
                        page.close()
            finally:
                doc.close()
            # Update UI on main thread
            self.after(0, self.render_pages, images)
        except Exception as e:
            def on_err():
                messagebox.showerror(_("error"), _("split_page_load_error").format(e))
                self.close_file()
            self.after(0, on_err)

    def render_pages(self, images):
        if hasattr(self, 'loading_lbl'):
            self.loading_lbl.destroy()
            
        for widget in self.pages_grid.winfo_children():
            widget.destroy()
            
        cols = 6  # Max columns per row
        for i, img in enumerate(images):
            page_num = i + 1
            row = i // cols
            col = i % cols
            
            # Container for thumbnail
            frame = ctk.CTkFrame(self.pages_grid, fg_color="gray25", corner_radius=8)
            frame.grid(row=row, column=col, padx=12, pady=15, sticky="nsew")
            
            lbl_img = ctk.CTkLabel(frame, image=img, text="")
            lbl_img.pack(padx=10, pady=(10, 0))
            
            lbl_text = ctk.CTkLabel(frame, text=_("pe_page").format(page_num), font=ctk.CTkFont(size=12))
            lbl_text.pack(pady=(5, 10))
            
            # Binding clicks
            for w in (frame, lbl_img, lbl_text):
                w.bind("<Button-1>", lambda e, p=page_num: self.toggle_page_selection(p))
                
            self.page_widgets.append({'frame': frame, 'page_num': page_num})

    def toggle_page_selection(self, page_num):
        self.split_mode.set("range")
        if page_num in self.selected_pages:
            self.selected_pages.remove(page_num)
        else:
            self.selected_pages.add(page_num)
        
        self.update_thumbnails_ui()
        self.update_range_input()

    def update_thumbnails_ui(self):
        for item in self.page_widgets:
            if item['page_num'] in self.selected_pages:
                item['frame'].configure(fg_color="#1f6aa5")  # Selected Blue theme
            else:
                item['frame'].configure(fg_color="gray25")   # Normal Dark
                
    def update_range_input(self):
        if not self.selected_pages:
            self.range_input.delete(0, 'end')
            return
            
        sorted_pages = sorted(list(self.selected_pages))
        ranges = []
        start = sorted_pages[0]
        prev = sorted_pages[0]
        
        for p in sorted_pages[1:]:
            if p == prev + 1:
                prev = p
            else:
                if start == prev:
                    ranges.append(str(start))
                else:
                    ranges.append(f"{start}-{prev}")
                start = p
                prev = p
        
        if start == prev:
            ranges.append(str(start))
        else:
            ranges.append(f"{start}-{prev}")
            
        range_str = ", ".join(ranges)
        self.range_input.delete(0, 'end')
        self.range_input.insert(0, range_str)

    def on_range_typed(self, event):
        val = self.range_input.get().strip()
        self.selected_pages.clear()
        if val:
            parts = val.replace(' ', '').split(',')
            max_pages = len(self.page_widgets)
            for part in parts:
                try:
                    if '-' in part:
                        sub = part.split('-', 1)  # max 1 split → "1-2-3" gibi girişlerde güvenli
                        if len(sub) == 2 and sub[0].isdigit() and sub[1].isdigit():
                            start_val = int(sub[0])
                            end_val = int(sub[1])
                            # Restrict range to actual page numbers to avoid memory exhaustion (OOM)
                            start_val = max(1, min(max_pages, start_val))
                            end_val = max(1, min(max_pages, end_val))
                            if start_val <= end_val:
                                self.selected_pages.update(range(start_val, end_val + 1))
                    elif part.isdigit():
                        val_int = int(part)
                        if 1 <= val_int <= max_pages:
                            self.selected_pages.add(val_int)
                except ValueError:
                    pass
        self.update_thumbnails_ui()

    def close_file(self):
        self.input_file = None
        self.workspace_frame.grid_forget()
        self.drop_frame.grid(row=1, column=0, sticky="nsew")
        self.drop_zone.clear_selection()
        
    def start_split(self):
        """Start the split process."""
        if not self.input_file:
            messagebox.showwarning(_("warning"), _("select_file_first"))
            return
        
        mode = self.split_mode.get()
        if mode == "range":
            param = self.range_input.get().strip()
            if not param:
                messagebox.showwarning(_("warning"), _("split_select_page"))
                return
        else:
            param = ""
        
        # Get output directory
        output_dir = filedialog.askdirectory(title=_("split_output_folder"))
        
        if output_dir:
            self.btn_split.configure(state="disabled", text=_("processing"))
            
            from src.core.pdf_split import split_pdf
            from src.core.worker import Worker
            
            self.worker = Worker(
                split_pdf,
                self.input_file, mode, f"{output_dir}|{param}",
                strip_metadata=self.strip_metadata_var.get(),
                on_finished=lambda result: self.after(0, lambda: self.handle_success(result, output_dir)),
                on_error=lambda err: self.after(0, lambda: self.handle_error(err))
            )
            self.worker.start()

    def handle_success(self, success, output_dir):
        """Handle split completion on UI thread."""
        self.btn_split.configure(state="normal", text=_("split_btn"))
        if success:
            messagebox.showinfo(_("success"), _("split_success").format(output_dir))
        else:
            messagebox.showerror(_("error"), _("split_failed"))

    def handle_error(self, error_msg):
        """Handle split error on UI thread."""
        self.btn_split.configure(state="normal", text=_("split_btn"))
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
