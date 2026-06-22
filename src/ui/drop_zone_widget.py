"""
Drop Zone Widget for CustomTkinter
Provides a drag-and-drop area for file selection
"""

import customtkinter as ctk
from tkinter import filedialog
import os
import logging
from src.utils.translations import _, get_translator

logger = logging.getLogger(__name__)


class DropZoneWidget(ctk.CTkFrame):
    """
    A drop zone widget for file selection.
    Supports browse button and drag-and-drop.
    """
    
    def __init__(self, parent, accepted_extensions=None, allow_multiple=False, 
                 file_type_label="PDF dosyaları", on_file_selected=None, on_files_selected=None, on_clear_selection=None):
        super().__init__(parent, corner_radius=15)
        
        self.accepted_extensions = accepted_extensions or ['.pdf']
        self.allow_multiple = allow_multiple
        self.file_type_label = file_type_label
        self.on_file_selected = on_file_selected
        self.on_files_selected = on_files_selected
        self.on_clear_selection_callback = on_clear_selection
        self.selected_file_path = ""
        self.selected_files = []
        self._is_drag_over = False
        
        self.setup_ui()
        
        # Setup drag-drop after UI is ready
        self.after(100, self.setup_drag_drop)
        
        # Subscribe to language changes
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the drop zone UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        
        # Icon
        self.icon_label = ctk.CTkLabel(
            self,
            text="📁",
            font=ctk.CTkFont(size=48)
        )
        self.icon_label.grid(row=0, column=0, pady=(30, 10))
        
        # Main text
        self.main_text = ctk.CTkLabel(
            self,
            text=_("dz_drag_drop"),
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.main_text.grid(row=1, column=0, pady=(0, 5))
        
        # Or text
        self.or_label = ctk.CTkLabel(
            self,
            text=_("dz_or_click"),
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.or_label.grid(row=2, column=0, pady=5)
        
        # Browse button
        self.browse_btn = ctk.CTkButton(
            self,
            text=_("dz_browse"),
            font=ctk.CTkFont(size=14, weight="bold"),
            width=150,
            height=40,
            command=self.browse_files
        )
        self.browse_btn.grid(row=3, column=0, pady=10)
        
        # Hint text
        self.hint_label = ctk.CTkLabel(
            self,
            text=_("dz_accepted").format(self.file_type_label),
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.hint_label.grid(row=4, column=0, pady=(5, 10))
        
        # Selected file label (initially empty)
        self.file_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=("green", "#00ff00"),
            wraplength=400
        )
        self.file_label.grid(row=5, column=0, pady=(5, 20))
        
        # Make the whole frame clickable
        self.bind("<Button-1>", lambda e: self.browse_files())
        self.icon_label.bind("<Button-1>", lambda e: self.browse_files())
        self.main_text.bind("<Button-1>", lambda e: self.browse_files())
        
        # --- Compact Mode UI ---
        self.compact_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.compact_frame.grid_columnconfigure(0, weight=1)
        
        self.compact_label = ctk.CTkLabel(
            self.compact_frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("green", "#00ff00"),
            anchor="w"
        )
        self.compact_label.grid(row=0, column=0, padx=15, pady=5, sticky="w")
        
        self.btn_clear = ctk.CTkButton(
            self.compact_frame,
            text=_("dz_close_file"),
            width=120,
            fg_color=("red", "#cc0000"),
            hover_color=("darkred", "#990000"),
            command=self.clear_selection
        )
        self.btn_clear.grid(row=0, column=1, padx=15, pady=5)
        
    def update_texts(self):
        """Update texts when language changes."""
        # Only update if in normal (non-compact) mode
        if not self.selected_file_path and not self.selected_files:
            self.main_text.configure(text=_("dz_drag_drop"))
        self.or_label.configure(text=_("dz_or_click"))
        self.browse_btn.configure(text=_("dz_browse"))
        self.hint_label.configure(text=_("dz_accepted").format(self.file_type_label))
        self.btn_clear.configure(text=_("dz_close_file"))
        
    def _hide_normal_ui(self):
        """Hide the large drag-drop UI."""
        self.icon_label.grid_remove()
        self.main_text.grid_remove()
        self.or_label.grid_remove()
        self.browse_btn.grid_remove()
        self.hint_label.grid_remove()
        self.file_label.grid_remove()
        
    def _show_normal_ui(self):
        """Show the large drag-drop UI."""
        self.compact_frame.grid_remove()
        self.icon_label.grid()
        self.main_text.grid()
        self.or_label.grid()
        self.browse_btn.grid()
        self.hint_label.grid()
        self.file_label.grid()
        
    def browse_files(self):
        """Open file dialog to browse for files."""
        # Create file type filter
        ext_list = " ".join([f"*{ext}" for ext in self.accepted_extensions])
        filetypes = [(self.file_type_label, ext_list), ("All Files", "*.*")]
        
        if self.allow_multiple:
            files = filedialog.askopenfilenames(
                title=_("dz_select_file"),
                filetypes=filetypes
            )
            if files:
                self.selected_files = list(files)
                self.show_selected_files(self.selected_files)
                if self.on_files_selected:
                    self.on_files_selected(self.selected_files)
        else:
            file_path = filedialog.askopenfilename(
                title=_("dz_select_file"),
                filetypes=filetypes
            )
            if file_path:
                self.selected_file_path = file_path
                self.show_selected_file(file_path)
                if self.on_file_selected:
                    self.on_file_selected(file_path)
    
    def show_selected_file(self, file_path):
        """Display the selected file name."""
        filename = os.path.basename(file_path)
        if not self.allow_multiple:
            self._hide_normal_ui()
            self.compact_label.configure(text=f"📄 {filename}")
            self.compact_frame.grid(row=0, column=0, sticky="ew")
        else:
            self.file_label.configure(text=f"✅ {filename}")
            self.icon_label.configure(text="📄")
        
    def show_selected_files(self, file_paths):
        """Display multiple selected files."""
        if len(file_paths) == 1:
            self.show_selected_file(file_paths[0])
        else:
            self.file_label.configure(text=f"✅ " + _("dz_files_selected").format(len(file_paths)))
            self.icon_label.configure(text="📄")
    
    def get_selected_file(self):
        """Return the selected file path."""
        return self.selected_file_path
    
    def get_selected_files(self):
        """Return list of selected files."""
        return self.selected_files
    
    def clear_selection(self):
        """Clear the current selection."""
        self.selected_file_path = ""
        self.selected_files = []
        self.file_label.configure(text="")
        self.icon_label.configure(text="📁")
        
        if not self.allow_multiple:
            self._show_normal_ui()
            # Try to inform the parent that selection is cleared
            if self.on_file_selected:
                try:
                    self.on_file_selected("")
                except Exception as e:
                    logger.warning(f"Error clearing selection in parent: {e}")
            
        if self.on_clear_selection_callback:
            self.on_clear_selection_callback()
    
    def setup_drag_drop(self):
        """Setup drag and drop functionality using TkinterDnD2."""
        try:
            # Register for file drops using tkdnd
            self.drop_target_register('DND_Files')
            self.dnd_bind('<<DropEnter>>', self._on_drag_enter)
            self.dnd_bind('<<DropLeave>>', self._on_drag_leave)
            self.dnd_bind('<<Drop>>', self._on_drop)
            logger.debug("Drag-drop setup successful")
        except Exception as e:
            logger.warning(f"Drag-drop setup warning: {e}")
    
    def _on_drag_enter(self, event):
        """Handle drag enter event - show visual feedback."""
        self._is_drag_over = True
        self.configure(border_width=3, border_color=("#00aaff", "#00aaff"))
        self.icon_label.configure(text="📥")
        self.main_text.configure(text=_("dz_drop_here"))
        return event.action
    
    def _on_drag_leave(self, event):
        """Handle drag leave event - reset visual feedback."""
        self._is_drag_over = False
        self.configure(border_width=0)
        self.icon_label.configure(text="📁")
        self.main_text.configure(text=_("dz_drag_drop"))
        return event.action
    
    def _on_drop(self, event):
        """Handle file drop event."""
        self._is_drag_over = False
        self.configure(border_width=0)
        self.icon_label.configure(text="📁")
        self.main_text.configure(text=_("dz_drag_drop"))
        
        # Parse dropped files
        dropped_data = event.data
        file_paths = self._parse_dropped_files(dropped_data)
        
        # Filter by accepted extensions
        valid_files = [
            f for f in file_paths 
            if os.path.splitext(f)[1].lower() in self.accepted_extensions
        ]
        
        if not valid_files:
            self.file_label.configure(
                text=_("dz_invalid_type"),
                text_color=("red", "#ff6666")
            )
            self.after(2000, lambda: self.file_label.configure(
                text="", text_color=("green", "#00ff00")
            ))
            return event.action
        
        # Handle the files
        if self.allow_multiple:
            self.selected_files.extend(valid_files)
            self.show_selected_files(valid_files)
            if self.on_files_selected:
                self.on_files_selected(valid_files)
        else:
            # Single file mode - take only the first valid file
            self.selected_file_path = valid_files[0]
            self.show_selected_file(valid_files[0])
            if self.on_file_selected:
                self.on_file_selected(valid_files[0])
        
        return event.action
    
    def _parse_dropped_files(self, data):
        """Parse the dropped file data from TkinterDnD."""
        files = []
        
        # TkinterDnD can return files in different formats
        # On Windows, files with spaces are wrapped in {}
        if '{' in data:
            # Parse files with possible spaces (wrapped in braces)
            import re
            # Match files in braces or standalone paths
            pattern = r'\{([^}]+)\}|([^\s]+)'
            matches = re.findall(pattern, data)
            for match in matches:
                file_path = match[0] if match[0] else match[1]
                if file_path and os.path.exists(file_path):
                    files.append(file_path)
        else:
            # Simple space-separated list
            for path in data.split():
                if os.path.exists(path):
                    files.append(path)
        
        return files
