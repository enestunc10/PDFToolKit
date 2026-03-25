"""
Metadata UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import messagebox
import os
from src.ui.drop_zone_widget import DropZoneWidget


class MetadataUI(ctk.CTkFrame):
    """UI for viewing and editing PDF metadata."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the metadata UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="📋 PDF Metadata",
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
        
        # PDF Info Frame
        self.info_frame = ctk.CTkFrame(self)
        self.info_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        self.info_frame.grid_columnconfigure(1, weight=1)
        
        # Info header
        ctk.CTkLabel(
            self.info_frame,
            text="PDF Bilgileri",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, columnspan=4, padx=15, pady=(15, 10), sticky="w")
        
        # Info labels
        ctk.CTkLabel(self.info_frame, text="Sayfa Sayısı:").grid(row=1, column=0, padx=(15, 5), pady=5, sticky="w")
        self.info_pages = ctk.CTkLabel(self.info_frame, text="-")
        self.info_pages.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        ctk.CTkLabel(self.info_frame, text="Dosya Boyutu:").grid(row=1, column=2, padx=(15, 5), pady=5, sticky="w")
        self.info_size = ctk.CTkLabel(self.info_frame, text="-")
        self.info_size.grid(row=1, column=3, padx=(5, 15), pady=5, sticky="w")
        
        ctk.CTkLabel(self.info_frame, text="Şifreli:").grid(row=2, column=0, padx=(15, 5), pady=(5, 15), sticky="w")
        self.info_encrypted = ctk.CTkLabel(self.info_frame, text="-")
        self.info_encrypted.grid(row=2, column=1, padx=5, pady=(5, 15), sticky="w")
        
        # Initially hide info
        self.info_frame.grid_remove()
        
        # Metadata Edit Frame (Scrollable)
        self.edit_scroll = ctk.CTkScrollableFrame(self, label_text="Metadata Düzenle")
        self.edit_scroll.grid(row=3, column=0, sticky="nsew", pady=(0, 15))
        self.edit_scroll.grid_columnconfigure(1, weight=1)
        
        # Metadata fields
        row = 0
        
        ctk.CTkLabel(self.edit_scroll, text="Başlık:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.title_input = ctk.CTkEntry(self.edit_scroll, placeholder_text="Belge başlığı...")
        self.title_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Yazar:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.author_input = ctk.CTkEntry(self.edit_scroll, placeholder_text="Yazar adı...")
        self.author_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Konu:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.subject_input = ctk.CTkEntry(self.edit_scroll, placeholder_text="Konu...")
        self.subject_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Anahtar Kelimeler:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.keywords_input = ctk.CTkEntry(self.edit_scroll, placeholder_text="Virgülle ayırın...")
        self.keywords_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Creator:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.creator_input = ctk.CTkEntry(self.edit_scroll, placeholder_text="Oluşturan uygulama...")
        self.creator_input.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Producer:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.producer_label = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.producer_label.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Oluşturma Tarihi:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.creation_date_label = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.creation_date_label.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        row += 1
        
        ctk.CTkLabel(self.edit_scroll, text="Değiştirme Tarihi:").grid(row=row, column=0, padx=10, pady=8, sticky="w")
        self.mod_date_label = ctk.CTkLabel(self.edit_scroll, text="-", text_color="gray")
        self.mod_date_label.grid(row=row, column=1, padx=10, pady=8, sticky="w")
        
        # Initially hide edit scroll
        self.edit_scroll.grid_remove()
        
        # Buttons frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        
        self.btn_refresh = ctk.CTkButton(
            self.btn_frame,
            text="🔄 Yenile",
            width=100,
            command=self.refresh_metadata
        )
        self.btn_refresh.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(
            self.btn_frame,
            text="🗑️ Metadata Temizle",
            width=150,
            fg_color="gray40",
            hover_color="gray30",
            command=self.clear_metadata_confirm
        )
        self.btn_clear.pack(side="left", padx=(0, 10))
        
        self.btn_save = ctk.CTkButton(
            self.btn_frame,
            text="💾 Değişiklikleri Kaydet",
            width=180,
            font=ctk.CTkFont(weight="bold"),
            command=self.save_metadata
        )
        self.btn_save.pack(side="right")
        
        # Initially hide buttons
        self.btn_frame.grid_remove()
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.current_file = file_path
        self.load_metadata()
        
    def load_metadata(self):
        """Load metadata from the PDF."""
        if not self.current_file:
            self.info_frame.grid_remove()
            self.edit_scroll.grid_remove()
            self.btn_frame.grid_remove()
            return
        
        try:
            from src.core.pdf_metadata import get_metadata, get_pdf_info
            
            # Get metadata
            metadata = get_metadata(self.current_file)
            info = get_pdf_info(self.current_file)
            
            # Update info labels
            self.info_pages.configure(text=str(info['pages']))
            self.info_size.configure(text=info['size_formatted'])
            self.info_encrypted.configure(text="Evet" if info['encrypted'] else "Hayır")
            
            # Update metadata fields
            self.title_input.delete(0, "end")
            self.title_input.insert(0, metadata.get('Title', ''))
            
            self.author_input.delete(0, "end")
            self.author_input.insert(0, metadata.get('Author', ''))
            
            self.subject_input.delete(0, "end")
            self.subject_input.insert(0, metadata.get('Subject', ''))
            
            self.keywords_input.delete(0, "end")
            self.keywords_input.insert(0, metadata.get('Keywords', ''))
            
            self.creator_input.delete(0, "end")
            self.creator_input.insert(0, metadata.get('Creator', ''))
            
            self.producer_label.configure(text=metadata.get('Producer', '-'))
            self.creation_date_label.configure(text=metadata.get('CreationDate', '-'))
            self.mod_date_label.configure(text=metadata.get('ModDate', '-'))
            
            # Show frames
            self.info_frame.grid()
            self.edit_scroll.grid()
            self.btn_frame.grid()
            
        except Exception as e:
            messagebox.showerror("Hata", f"Metadata yükleme hatası:\n{str(e)}")
            
    def refresh_metadata(self):
        """Refresh metadata display."""
        if self.current_file:
            self.load_metadata()
            messagebox.showinfo("Bilgi", "Metadata yenilendi!")
            
    def save_metadata(self):
        """Save metadata changes."""
        if not self.current_file:
            return
        
        try:
            import tempfile
            import shutil
            from src.core.pdf_metadata import update_metadata
            
            new_metadata = {
                'Title': self.title_input.get(),
                'Author': self.author_input.get(),
                'Subject': self.subject_input.get(),
                'Keywords': self.keywords_input.get(),
                'Creator': self.creator_input.get()
            }
            
            # Create temp file for output
            temp_fd, temp_path = tempfile.mkstemp(suffix='.pdf')
            os.close(temp_fd)
            
            try:
                update_metadata(self.current_file, temp_path, new_metadata)
                # Replace original with updated file
                shutil.move(temp_path, self.current_file)
            except:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                raise
            
            messagebox.showinfo("Başarılı", "Metadata başarıyla güncellendi!")
            self.load_metadata()
            
        except Exception as e:
            messagebox.showerror("Hata", f"Metadata kaydetme hatası:\n{str(e)}")
            
    def clear_metadata_confirm(self):
        """Confirm and clear all metadata."""
        if not self.current_file:
            return
        
        result = messagebox.askyesno(
            "Onay",
            "Tüm metadata'yı silmek istediğinizden emin misiniz?"
        )
        
        if result:
            try:
                import tempfile
                import shutil
                from src.core.pdf_metadata import clear_metadata
                
                # Create temp file for output
                temp_fd, temp_path = tempfile.mkstemp(suffix='.pdf')
                os.close(temp_fd)
                
                try:
                    clear_metadata(self.current_file, temp_path)
                    # Replace original with cleared file
                    shutil.move(temp_path, self.current_file)
                except:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    raise
                    
                messagebox.showinfo("Başarılı", "Metadata temizlendi!")
                self.load_metadata()
            except Exception as e:
                messagebox.showerror("Hata", f"Metadata temizleme hatası:\n{str(e)}")
