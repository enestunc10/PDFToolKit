"""
Page Editor UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
# removed
from PIL import Image
import threading
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator

class PageCardWidget(ctk.CTkFrame):
    """Card widget representing a single page with thumbnail."""
    
    def __init__(self, parent, page_num, thumbnail_img=None, original_pil_img=None, page_info=None, on_rotate=None, on_delete=None, on_select=None):
        super().__init__(parent, fg_color="gray25", corner_radius=8)
        self.page_num = page_num
        self.rotation = 0
        self.is_deleted = False
        self.is_selected = False
        self.original_pil_img = original_pil_img
        self.current_thumbnail = thumbnail_img
        
        self.on_rotate_callback = on_rotate
        self.on_delete_callback = on_delete
        self.on_select_callback = on_select
        
        # Checkbox & Info row (Top)
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(fill="x", padx=5, pady=5)
        
        self.checkbox_var = ctk.BooleanVar(value=False)
        self.checkbox = ctk.CTkCheckBox(top_frame, text=_("pe_page").format(page_num + 1), variable=self.checkbox_var, width=20, font=ctk.CTkFont(size=12, weight="bold"), command=self._on_check)
        self.checkbox.pack(side="left")
        
        self.rotation_label = ctk.CTkLabel(top_frame, text="", font=ctk.CTkFont(size=12, weight="bold"), text_color="#00a0ff")
        self.rotation_label.pack(side="right")
        
        # Thumbnail Image
        self.img_label = ctk.CTkLabel(self, image=thumbnail_img, text="")
        self.img_label.pack(padx=10, pady=5)
        
        # Action buttons (Bottom)
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        self.btn_rotate_left = ctk.CTkButton(btn_frame, text="↺", width=30, height=30, command=lambda: self._rotate(-90))
        self.btn_rotate_left.pack(side="left", padx=2)
        
        self.btn_rotate_right = ctk.CTkButton(btn_frame, text="↻", width=30, height=30, command=lambda: self._rotate(90))
        self.btn_rotate_right.pack(side="left", padx=2)
        
        self.btn_delete = ctk.CTkButton(btn_frame, text="🗑️", width=30, height=30, fg_color=("gray70", "gray30"), hover_color="#ff4444", command=self._toggle_delete)
        self.btn_delete.pack(side="right", padx=2)
        
        self._update_style()
        
        # Click on image toggles selection
        self.img_label.bind("<Button-1>", lambda e: self._toggle_selection_from_img())

    def _toggle_selection_from_img(self):
        new_state = not self.checkbox_var.get()
        self.checkbox_var.set(new_state)
        self._on_check()

        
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
        
        # Rotate the actual thumbnail visually
        if self.original_pil_img:
            # We negate the rotation angle here because PIL rotates counter-clockwise
            # while our angle is clockwise. So +90 means rotate image -90 in PIL.
            rotated_img = self.original_pil_img.rotate(-self.rotation, expand=True)
            new_ctk_img = ctk.CTkImage(light_image=rotated_img, dark_image=rotated_img, size=rotated_img.size)
            self.current_thumbnail = new_ctk_img
            self.img_label.configure(image=new_ctk_img)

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
            self.configure(fg_color=("#442222"), border_width=2, border_color="red")
            self.img_label.configure(self, fg_color="red") # visual hint
        elif self.is_selected:
            self.configure(fg_color=("#1f6aa5"), border_width=2, border_color="#0088ff")
        else:
            self.configure(fg_color=("gray25"), border_width=0)


class PageEditorUI(ctk.CTkFrame):
    """UI for editing PDF pages."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.current_file = ""
        self.page_widgets = []
        self.rotations = {}
        self.deletions = set()
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the page editor UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._current_cols = 0

        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("pe_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Delete old layout setup that used list format, now we use Grid visually
        # Change drop_zone structure to match SplitUI
        self.drop_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.drop_frame.grid(row=1, column=0, sticky="nsew")
        self.drop_frame.grid_columnconfigure(0, weight=1)
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self.drop_frame,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label=_("pdf_files"),
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        # Workspace Area
        self.workspace_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace_frame.grid_columnconfigure(0, weight=1)
        self.workspace_frame.grid_rowconfigure(1, weight=1)
        
        # 1. Top bar: File info & Close
        self.top_bar = ctk.CTkFrame(self.workspace_frame, height=50)
        self.top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.top_bar.grid_columnconfigure(1, weight=1)
        
        self.lbl_filename = ctk.CTkLabel(self.top_bar, text="filename.pdf", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4ade80")
        self.lbl_filename.grid(row=0, column=0, padx=20, pady=10, sticky="w")
        
        self.btn_close_file = ctk.CTkButton(self.top_bar, text=_("pe_close_file"), fg_color="#ef4444", hover_color="#dc2626", width=120, command=self.close_file)
        self.btn_close_file.grid(row=0, column=2, padx=20, pady=10, sticky="e")
        
        # Page list (scrollable) -> Now with Grid
        self.page_list = ctk.CTkScrollableFrame(self.workspace_frame, label_text=_("pe_all_pages"))
        self.page_list.grid(row=1, column=0, sticky="nsew", pady=(0, 15))
        
        # Pages grid anchor
        self.pages_grid = ctk.CTkFrame(self.page_list, fg_color="transparent")
        self.pages_grid.pack(fill="both", expand=True)
        self.page_list.bind("<Configure>", self._on_resize)

        # Bottom action bar
        self.bottom_bar = ctk.CTkFrame(self.workspace_frame, fg_color="transparent")
        self.bottom_bar.grid(row=2, column=0, sticky="ew")

        
        self.status_label = ctk.CTkLabel(
            self.bottom_bar,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.pack(side="left")
        
        self.btn_save = ctk.CTkButton(
            self.bottom_bar,
            text=_("pe_save"),
            width=120,
            font=ctk.CTkFont(weight="bold"),
            command=self.save_changes
        )
        self.btn_save.pack(side="right")
        
        self.btn_reset = ctk.CTkButton(
            self.bottom_bar,
            text=_("pe_reset"),
            width=100,
            fg_color="gray40",
            hover_color="gray30",
            command=self.reset_all
        )
        self.btn_reset.pack(side="right", padx=(0, 10))
        
        self.btn_extract = ctk.CTkButton(
            self.bottom_bar,
            text=_("pe_extract"),
            width=140,
            command=self.extract_selected
        )
        self.btn_extract.pack(side="right", padx=(0, 10))
        
        # Initially hide bottom bar
        self.bottom_bar.grid_remove()

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("pe_title"))
        self.btn_close_file.configure(text=_("pe_close_file"))
        self.page_list.configure(label_text=_("pe_all_pages"))
        self.btn_save.configure(text=_("pe_save"))
        self.btn_reset.configure(text=_("pe_reset"))
        self.btn_extract.configure(text=_("pe_extract"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        # file_path might be a list from the generic DropZoneWidget
        if isinstance(file_path, list):
            file_path = file_path[0]
        if not file_path:
            return
            
        self.current_file = file_path
        filename = os.path.basename(file_path)
        self.lbl_filename.configure(text=f"📄 {filename}")
        
        # Switch views
        self.drop_frame.grid_forget()
        self.workspace_frame.grid(row=1, column=0, sticky="nsew")
        
        self.load_pdf()

    def close_file(self):
        self.current_file = ""
        self.workspace_frame.grid_forget()
        self.bottom_bar.grid_remove()
        self.drop_frame.grid(row=1, column=0, sticky="nsew")
        self.drop_zone.clear_selection()
        
    def load_pdf(self):
        """Load and display PDF pages with thumbnails in background."""
        # Clean up existing widgets / state first
        for widget in self.pages_grid.winfo_children():
            widget.destroy()
        self.page_widgets.clear()
        self.rotations.clear()
        self.deletions.clear()
        
        if not self.current_file:
            return
            
        self.status_label.configure(text=_("pe_loading"))
        self.btn_save.configure(state="disabled")
        self.btn_extract.configure(state="disabled")
        
        threading.Thread(target=self._load_pdf_task, args=(self.current_file,), daemon=True).start()
        
    def _load_pdf_task(self, file_path):
        try:
            doc = None(file_path)
            images_data = [] # List of tuples: (ctk_img, pil_img)
            for i in range(len(doc)):
                page = doc.load_page(i)
                # Lower resolution for thumbnail
                pix = page.get_pixmap(matrix=None(0.2, 0.2)) 
                mode = "RGBA" if pix.alpha else "RGB"
                img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
                
                # Resize proportionally to fit nicely
                w, h = img.size
                target_w = 110
                target_h = int(target_w * (h / w))
                
                # We need to keep a copy of the resized PIL image so we can rotate it freely without losing quality
                pil_resized = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
                
                ctk_img = ctk.CTkImage(light_image=pil_resized, dark_image=pil_resized, size=(target_w, target_h))
                images_data.append((ctk_img, pil_resized))
            doc.close()
            # Update UI on main thread
            self.after(0, self._render_pages, images_data)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror(_("error"), _("pe_load_error").format(e)))

    def _render_pages(self, images_data):
        if not self.current_file:
            return
            
        for i, (img, pil_img) in enumerate(images_data):
            card = PageCardWidget(
                self.pages_grid,
                page_num=i,
                thumbnail_img=img,
                original_pil_img=pil_img,
                on_rotate=self.on_page_rotate,
                on_delete=self.on_page_delete,
                on_select=self.on_page_select
            )
            self.page_widgets.append(card)
            
        self._current_cols = 0 # Force reflow
        self._on_resize(None)
            
        self.status_label.configure(text=_("pe_loaded").format(len(images_data)))
        self.bottom_bar.grid(row=2, column=0, sticky="ew", pady=(10, 0), padx=10)
        self.btn_save.configure(state="normal")
        self.btn_extract.configure(state="normal")
        self.update_status()
            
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
        
    def _on_resize(self, event):
        """Responsive grid reflow based on window width."""
        if not self.page_widgets:
            return
            
        # Optional: We use the scrollable frame's actual width via event
        width = event.width if event else self.page_list.winfo_width()
        
        # Determine the number of columns.
        item_width = 175 # Approximate card width + padding
        
        # Calculate possible columns, at least 1
        cols = max(1, width // item_width)
        
        if getattr(self, '_current_cols', 0) == cols:
            return
            
        self._current_cols = cols
        
        # Re-grid the widgets
        for i, widget in enumerate(self.page_widgets):
            row = i // cols
            col = i % cols
            widget.grid(row=row, column=col, padx=12, pady=15, sticky="n")

    def update_status(self):
        """Update status display."""
        rotated = len([r for r in self.rotations.values() if r != 0])
        deleted = len(self.deletions)
        
        status_parts = []
        if rotated > 0:
            status_parts.append(_("pe_rotated").format(rotated))
        if deleted > 0:
            status_parts.append(_("pe_to_delete").format(deleted))
        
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
            messagebox.showinfo(_("info"), _("pe_no_changes"))
            return
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_edited.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title=_("pe_save_title"),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            try:
                self.btn_save.configure(state="disabled", text=_("pe_saving"))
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
                
                messagebox.showinfo(_("success"), _("pe_success").format(output_path))
                
            except Exception as e:
                messagebox.showerror(_("error"), _("error_occurred").format(str(e)))
            finally:
                self.btn_save.configure(state="normal", text=_("pe_save"))
                
    def extract_selected(self):
        """Extract selected pages to a new PDF."""
        if not self.current_file:
            return
        
        # Get selected pages
        selected = [i for i, widget in enumerate(self.page_widgets) if widget.is_selected]
        
        if not selected:
            messagebox.showwarning(_("warning"), _("pe_select_pages"))
            return
        
        # Get output path
        default_name = os.path.splitext(os.path.basename(self.current_file))[0] + "_extracted.pdf"
        
        output_path = filedialog.asksaveasfilename(
            title=_("pe_extract_title"),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        
        if output_path:
            try:
                from src.core.pdf_page_editor import extract_pages
                extract_pages(self.current_file, output_path, selected)
                messagebox.showinfo(_("success"), _("pe_extracted").format(len(selected), output_path))
            except Exception as e:
                messagebox.showerror(_("error"), _("error_occurred").format(str(e)))
