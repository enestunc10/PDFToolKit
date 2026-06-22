"""
Image to PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import re
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class Img2PdfUI(ctk.CTkFrame):
    """UI for converting images to PDF."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.file_list_data = []
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the image to PDF UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("img2pdf_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff'],
            allow_multiple=True,
            file_type_label=_("img2pdf_file_types"),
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
            text=_("img2pdf_selected"),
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
            text=_("img2pdf_page_size"),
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
        self.btn_up = ctk.CTkButton(
            self.btn_frame,
            text=_("img2pdf_up"),
            width=90,
            command=self.move_up
        )
        self.btn_up.pack(side="left", padx=(0, 5))
        
        self.btn_down = ctk.CTkButton(
            self.btn_frame,
            text=_("img2pdf_down"),
            width=90,
            command=self.move_down
        )
        self.btn_down.pack(side="left", padx=(0, 10))

        self.btn_remove = ctk.CTkButton(
            self.btn_frame,
            text=_("img2pdf_remove"),
            width=110,
            command=self.remove_selected
        )
        self.btn_remove.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(
            self.btn_frame,
            text=_("img2pdf_clear"),
            width=110,
            fg_color="gray40",
            hover_color="gray30",
            command=self.clear_all
        )
        self.btn_clear.pack(side="left")
        
        # Convert button (right)
        self.btn_convert = ctk.CTkButton(
            self.btn_frame,
            text=_("img2pdf_convert"),
            width=180,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_convert
        )
        self.btn_convert.pack(side="right")
        
        # File item widgets storage
        self.file_items = []
        self.selected_index = None

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("img2pdf_title"))
        self.list_header.configure(text=_("img2pdf_selected"))
        self.size_label.configure(text=_("img2pdf_page_size"))
        self.btn_up.configure(text=_("img2pdf_up"))
        self.btn_down.configure(text=_("img2pdf_down"))
        self.btn_remove.configure(text=_("img2pdf_remove"))
        self.btn_clear.configure(text=_("img2pdf_clear"))
        self.btn_convert.configure(text=_("img2pdf_convert"))
        
    def on_files_selected(self, file_paths):
        """Handle files selected from drop zone."""
        for path in file_paths:
            if path not in self.file_list_data:
                self.file_list_data.append(path)
                
        # Dosya isimlerine göre doğal sıralama (doğal sayı ve alfabetik)
        def natural_sort_key(s):
            return [int(text) if text.isdigit() else text.lower()
                    for text in re.split('([0-9]+)', os.path.basename(s))]
                    
        self.file_list_data.sort(key=natural_sort_key)
        self.rebuild_list()
        self.selected_index = None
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
        
        # Make clickable and draggable
        for widget in [item_frame, idx_label, name_label]:
            widget.bind("<ButtonPress-1>", lambda e, i=index: self.on_drag_start(e, i))
            widget.bind("<B1-Motion>", lambda e, i=index: self.on_drag_motion(e, i))
            widget.bind("<ButtonRelease-1>", lambda e, i=index: self.on_drag_release(e, i))
        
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

    def on_drag_start(self, event, index):
        """Sürüklemeye başlama olayını tetikler."""
        self.drag_start_index = index
        self.select_item(index)
        # Sürüklenen öğe için ufak bir renk değişimi efekti (örneğin daha koyu gri)
        if index < len(self.file_items):
            self.file_items[index]['frame'].configure(fg_color=("gray60", "gray45"))

    def on_drag_motion(self, event, index):
        """Fare sürükleme hareketi (ileride görsel veya imleç güncellemesi eklenebilir)."""
        pass

    def on_drag_release(self, event, index):
        """Sürükleme bırakıldığında listeyi günceller."""
        if getattr(self, 'drag_start_index', None) is None:
            return
            
        y_release = event.y_root
        target_index = self.drag_start_index
        
        # Farenin bırakıldığı y eksenindeki koordinatın hangi liste elemanının üstüne geldiğini bul
        for i, item in enumerate(self.file_items):
            frame = item['frame']
            try:
                if frame.winfo_rooty() <= y_release <= (frame.winfo_rooty() + frame.winfo_height()):
                    target_index = i
                    break
            except Exception:
                pass
                
        # Eğer liste sınırları dışına taşırılarak bırakıldıysa ya en başa ya en sona yerleştir
        if target_index == self.drag_start_index and self.file_items:
            try:
                first = self.file_items[0]['frame']
                last = self.file_items[-1]['frame']
                if y_release > (last.winfo_rooty() + last.winfo_height()):
                    target_index = len(self.file_items) - 1
                elif y_release < first.winfo_rooty():
                    target_index = 0
            except Exception:
                pass
                
        if self.drag_start_index != target_index:
            # Sürüklenen öğeyi asıl veri listesinde ("file_list_data") taşı ve arayüzü tekrar oluştur
            data = self.file_list_data.pop(self.drag_start_index)
            self.file_list_data.insert(target_index, data)
            self.rebuild_list()
            self.select_item(target_index)
        else:
            # Yeri değişmemişse taşıma renk efektini iptal edip normal seçili renge döndür
            self.select_item(self.drag_start_index)
            
        self.drag_start_index = None
            
    def move_up(self):
        """Move the selected file up in the list."""
        if self.selected_index is not None and self.selected_index > 0:
            idx = self.selected_index
            # Swap with the item above
            self.file_list_data[idx], self.file_list_data[idx-1] = self.file_list_data[idx-1], self.file_list_data[idx]
            self.rebuild_list()
            self.select_item(idx - 1)
            
    def move_down(self):
        """Move the selected file down in the list."""
        if self.selected_index is not None and self.selected_index < len(self.file_list_data) - 1:
            idx = self.selected_index
            # Swap with the item below
            self.file_list_data[idx], self.file_list_data[idx+1] = self.file_list_data[idx+1], self.file_list_data[idx]
            self.rebuild_list()
            self.select_item(idx + 1)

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
        """Start the conversion process in a background thread."""
        if not self.file_list_data:
            messagebox.showwarning(_("warning"), _("img2pdf_warning"))
            return

        page_size = self.size_combo.get()

        save_path = filedialog.asksaveasfilename(
            title=_("img2pdf_save_title"),
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )

        if not save_path:
            return

        from src.core.img_to_pdf import convert_images_to_pdf
        from src.core.worker import Worker

        # Snapshot the list so drag-reorder during conversion doesn’t affect it
        file_snapshot = list(self.file_list_data)

        self.btn_convert.configure(state="disabled", text=_("img2pdf_converting"))
        self.update()

        def do_convert():
            return convert_images_to_pdf(file_snapshot, page_size, save_path)

        def on_done(success):
            self.btn_convert.configure(state="normal", text=_("img2pdf_convert"))
            if success:
                messagebox.showinfo(_("success"), _("img2pdf_success").format(save_path))
                self.clear_all()
            else:
                messagebox.showerror(_("error"), _("img2pdf_failed"))

        def on_error(err):
            self.btn_convert.configure(state="normal", text=_("img2pdf_convert"))
            messagebox.showerror(_("error"), _("error_occurred").format(err))

        self._worker = Worker(
            do_convert,
            on_finished=lambda result: self.after(0, lambda: on_done(result)),
            on_error=lambda err: self.after(0, lambda: on_error(err))
        )
        self._worker.start()
