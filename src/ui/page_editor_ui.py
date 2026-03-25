"""
Page Editor UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget


class PageCardWidget(ctk.CTkFrame):
    """Card widget representing a single page."""
    
    def __init__(self, parent, page_num, page_info=None, on_rotate=None, on_delete=None, on_select=None):
        super().__init__(parent, height=80)
        self.page_num = page_num
        self.rotation = 0
        self.is_deleted = False
        self.is_selected = False
        self.on_rotate_callback = on_rotate
        self.on_delete_callback = on_delete
        self.on_select_callback = on_select
        
        self.grid_columnconfigure(1, weight=1)
        
        # Checkbox
        self.checkbox_var = ctk.BooleanVar(value=False)
        self.checkbox = ctk.CTkCheckBox(
            self,
            text="",
            variable=self.checkbox_var,
            width=20,
            command=self._on_check
        )
        self.checkbox.grid(row=0, column=0, padx=(15, 10), pady=15)
        
        # Page info section
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="w", pady=15)
        
        self.page_label = ctk.CTkLabel(
            info_frame,
            text=f"Sayfa {page_num + 1}",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.page_label.pack(anchor="w")
        
        if page_info:
            info_text = f"📐 {page_info.get('orientation', 'N/A')} | 📏 {page_info.get('size', 'N/A')}"
            self.info_label = ctk.CTkLabel(
                info_frame,
                text=info_text,
                font=ctk.CTkFont(size=11),
                text_color="gray"
            )
            self.info_label.pack(anchor="w")
        
        # Rotation indicator
        self.rotation_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("blue", "#00a0ff")
        )
        self.rotation_label.grid(row=0, column=2, padx=10)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=3, padx=(10, 15), pady=15)
        
        self.btn_rotate_left = ctk.CTkButton(
            btn_frame,
            text="↺",
            width=35,
            height=35,
            command=lambda: self._rotate(-90)
        )
        self.btn_rotate_left.pack(side="left", padx=2)
        
        self.btn_rotate_right = ctk.CTkButton(
            btn_frame,
            text="↻",
            width=35,
            height=35,
            command=lambda: self._rotate(90)
        )
        self.btn_rotate_right.pack(side="left", padx=2)
        
        self.btn_delete = ctk.CTkButton(
            btn_frame,
            text="🗑️",
            width=35,
            height=35,
            fg_color=("gray70", "gray30"),
            hover_color=("red", "#ff4444"),
            command=self._toggle_delete
        )
        self.btn_delete.pack(side="left", padx=2)
        
        self._update_style()
        
    def _on_check(self):
        """Handle checkbox state change."""
        self.is_selected = self.checkbox_var.get()
        if self.on_select_callback:
            self.on_select_callback(self.page_num, self.is_selected)
        self._update_style()
        
    def _rotate(self, angle):
        """Rotate the page."""
        self.rotation = (self.rotation + angle) % 360
        if self.on_rotate_callback:
            self.on_rotate_callback(self.page_num, angle)
        self._update_rotation_label()
        
    def _toggle_delete(self):
        """Toggle delete status."""
        self.is_deleted = not self.is_deleted
        if self.on_delete_callback:
            self.on_delete_callback(self.page_num)
        self._update_style()
        
    def _update_rotation_label(self):
        """Update rotation indicator."""
        if self.rotation != 0:
            self.rotation_label.configure(text=f"↻ {self.rotation}°")
        else:
            self.rotation_label.configure(text="")
            
    def _update_style(self):
        """Update visual style based on state."""
        if self.is_deleted:
            self.configure(fg_color=("red", "#442222"), border_width=2, border_color="red")
        elif self.is_selected:
            self.configure(fg_color=("lightblue", "#223344"), border_width=2, border_color=("blue", "#0088ff"))
        else:
            self.configure(fg_color=("gray90", "gray17"), border_width=0)


class PageEditorUI(ctk.CTkFrame):
    """UI for editing PDF pages."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.page_widgets = []
        self.rotations = {}
        self.deletions = set()
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the page editor UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="📑 PDF Page Editor",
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
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        
        # Info bar
        self.info_label = ctk.CTkLabel(
            self,
            text="💡 Her sayfanın butonlarını kullanarak döndürme ve silme işlemi yapabilirsiniz.",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.info_label.grid(row=2, column=0, pady=(0, 10), sticky="w")
        self.info_label.grid_remove()
        
        # Page list (scrollable)
        self.page_list = ctk.CTkScrollableFrame(self, label_text="Sayfalar")
        self.page_list.grid(row=3, column=0, sticky="nsew", pady=(0, 15))
        self.page_list.grid_columnconfigure(0, weight=1)
        self.page_list.grid_remove()
        
        # Bottom action bar
        self.bottom_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_bar.grid(row=4, column=0, sticky="ew")
        
        self.status_label = ctk.CTkLabel(
            self.bottom_bar,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.pack(side="left")
        
        self.btn_save = ctk.CTkButton(
            self.bottom_bar,
            text="💾 Kaydet",
            width=120,
            font=ctk.CTkFont(weight="bold"),
            command=self.save_changes
        )
        self.btn_save.pack(side="right")
        
        self.btn_reset = ctk.CTkButton(
            self.bottom_bar,
            text="🔄 Sıfırla",
            width=100,
            fg_color="gray40",
            hover_color="gray30",
            command=self.reset_all
        )
        self.btn_reset.pack(side="right", padx=(0, 10))
        
        self.btn_extract = ctk.CTkButton(
            self.bottom_bar,
            text="📤 Seçilenleri Çıkar",
            width=140,
            command=self.extract_selected
        )
        self.btn_extract.pack(side="right", padx=(0, 10))
        
        # Initially hide bottom bar
        self.bottom_bar.grid_remove()
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        self.load_pdf()
        
    def load_pdf(self):
        """Load and display PDF pages."""
        # Clean up existing widgets / state first
        for widget in self.page_widgets:
            widget.destroy()
        self.page_widgets.clear()
        self.rotations.clear()
        self.deletions.clear()
        
        if not self.current_file:
            # Hide ui elements if cleared
            self.info_label.grid_remove()
            self.page_list.grid_remove()
            self.bottom_bar.grid_remove()
            return
        
        try:
            # Get page info
            from src.core.pdf_page_editor import get_page_count, get_page_info
            
            page_count = get_page_count(self.current_file)
            
            # Create page cards
            for i in range(page_count):
                page_info = get_page_info(self.current_file, i)
                
                card = PageCardWidget(
                    self.page_list,
                    page_num=i,
                    page_info=page_info,
                    on_rotate=self.on_page_rotate,
                    on_delete=self.on_page_delete,
                    on_select=self.on_page_select
                )
                card.grid(row=i, column=0, sticky="ew", pady=3, padx=5)
                self.page_widgets.append(card)
            
            # Show UI elements
            self.info_label.grid()
            self.page_list.grid()
            self.bottom_bar.grid()
            
            self.update_status()
            
        except Exception as e:
            messagebox.showerror("Hata", f"PDF yükleme hatası:\n{str(e)}")
            
    def on_page_rotate(self, page_num, angle):
        """Handle page rotation."""
        if page_num not in self.rotations:
            self.rotations[page_num] = 0
        self.rotations[page_num] = (self.rotations[page_num] + angle) % 360
        self.update_status()
        
    def on_page_delete(self, page_num):
        """Handle page deletion toggle."""
        if page_num in self.deletions:
            self.deletions.remove(page_num)
        else:
            self.deletions.add(page_num)
        self.update_status()
        
    def on_page_select(self, page_num, is_selected):
        """Handle page selection."""
        self.update_status()
        
    def update_status(self):
        """Update status display."""
        rotated = len([r for r in self.rotations.values() if r != 0])
        deleted = len(self.deletions)
        
        status_parts = []
        if rotated > 0:
            status_parts.append(f"{rotated} sayfa döndürüldü")
        if deleted > 0:
            status_parts.append(f"{deleted} sayfa silinecek")
        
        if status_parts:
            self.status_label.configure(text=" | ".join(status_parts))
        else:
            self.status_label.configure(text="")
            
    def reset_all(self):
        """Reset all changes."""
        self.load_pdf()
        
    def save_changes(self):
        """Save changes to PDF."""
        if not self.current_file:
            return
        
        # Check if there are any changes
        has_rotations = any(r != 0 for r in self.rotations.values())
        has_deletions = len(self.deletions) > 0
        
        if not has_rotations and not has_deletions:
            messagebox.showinfo("Bilgi", "Kaydedilecek değişiklik yok.")
            return
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_edited.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title="Düzenlenmiş PDF'i Kaydet",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            try:
                self.btn_save.configure(state="disabled", text="Kaydediliyor...")
                self.update()
                
                from src.core.pdf_page_editor import apply_all_edits
                
                # Clean rotations (remove 0s)
                clean_rotations = {k: v for k, v in self.rotations.items() if v != 0}
                
                # Create edits dictionary
                edits = {
                    'rotations': clean_rotations,
                    'deletions': list(self.deletions)
                }
                
                apply_all_edits(
                    self.current_file,
                    output_path,
                    edits
                )
                
                messagebox.showinfo("Başarılı", f"PDF düzenlendi!\n\nKaydedilen: {output_path}")
                
            except Exception as e:
                messagebox.showerror("Hata", f"Bir hata oluştu:\n{str(e)}")
            finally:
                self.btn_save.configure(state="normal", text="💾 Kaydet")
                
    def extract_selected(self):
        """Extract selected pages to a new PDF."""
        if not self.current_file:
            return
        
        # Get selected pages
        selected = [i for i, widget in enumerate(self.page_widgets) if widget.is_selected]
        
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen çıkarmak istediğiniz sayfaları seçin.")
            return
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_extracted.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title="Çıkarılan Sayfaları Kaydet",
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            try:
                from src.core.pdf_page_editor import extract_pages
                extract_pages(self.current_file, output_path, selected)
                messagebox.showinfo("Başarılı", f"{len(selected)} sayfa çıkarıldı!\n\nKaydedilen: {output_path}")
            except Exception as e:
                messagebox.showerror("Hata", f"Bir hata oluştu:\n{str(e)}")
