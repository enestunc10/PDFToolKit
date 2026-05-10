"""
Unlock PDF UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import messagebox
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class UnlockUI(ctk.CTkFrame):
    """UI for removing password from PDF files."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.worker = None
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the unlock UI."""
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("unlock_title"),
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Drop Zone
        self.drop_zone = DropZoneWidget(
            self,
            accepted_extensions=['.pdf'],
            allow_multiple=False,
            file_type_label=_("unlock_file_type"),
            on_file_selected=self.on_file_selected
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        
        # Password frame
        self.pass_frame = ctk.CTkFrame(self)
        self.pass_frame.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        self.pass_frame.grid_columnconfigure(1, weight=1)
        
        # Password label
        self.pass_label = ctk.CTkLabel(
            self.pass_frame,
            text=_("unlock_current_password"),
            font=ctk.CTkFont(size=14)
        )
        self.pass_label.grid(row=0, column=0, padx=(20, 10), pady=20)
        
        # Password entry
        self.pass_input = ctk.CTkEntry(
            self.pass_frame,
            placeholder_text=_("unlock_password_placeholder"),
            show="●",
            width=300
        )
        self.pass_input.grid(row=0, column=1, padx=(0, 20), pady=20, sticky="w")
        
        # Show password checkbox
        self.show_pass_var = ctk.BooleanVar(value=False)
        self.show_pass_cb = ctk.CTkCheckBox(
            self.pass_frame,
            text=_("unlock_show_password"),
            variable=self.show_pass_var,
            command=self.toggle_password_visibility
        )
        self.show_pass_cb.grid(row=1, column=1, padx=(0, 20), pady=(0, 20), sticky="w")
        
        # Unlock button
        self.btn_unlock = ctk.CTkButton(
            self,
            text=_("unlock_btn"),
            width=200,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_unlock
        )
        self.btn_unlock.grid(row=3, column=0, pady=20)

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("unlock_title"))
        self.pass_label.configure(text=_("unlock_current_password"))
        self.pass_input.configure(placeholder_text=_("unlock_password_placeholder"))
        self.show_pass_cb.configure(text=_("unlock_show_password"))
        self.btn_unlock.configure(text=_("unlock_btn"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        pass
        
    def toggle_password_visibility(self):
        """Toggle password visibility."""
        if self.show_pass_var.get():
            self.pass_input.configure(show="")
        else:
            self.pass_input.configure(show="●")
            
    def start_unlock(self):
        """Start the unlock process."""
        input_path = self.drop_zone.get_selected_file()
        password = self.pass_input.get()
        
        if not input_path:
            messagebox.showwarning(_("warning"), _("select_file_first"))
            return
        
        if not password:
            messagebox.showwarning(_("warning"), _("unlock_enter_password"))
            return
        
        # Update UI
        self.btn_unlock.configure(state="disabled", text=_("processing"))
        self.update()
        
        # Run in background
        from src.core.pdf_unlock import unlock_pdf
        from src.core.worker import Worker
        
        self.worker = Worker(
            unlock_pdf,
            input_path, password,
            on_finished=lambda result: self.after(0, lambda: self.handle_success(result)),
            on_error=lambda err: self.after(0, lambda: self.handle_error(err))
        )
        self.worker.start()
        
    def handle_success(self, output_path):
        """Handle successful unlock."""
        self.btn_unlock.configure(state="normal", text=_("unlock_btn"))
        self.pass_input.delete(0, "end")
        messagebox.showinfo(_("success"), _("unlock_success").format(output_path))
        
    def handle_error(self, error_msg):
        """Handle unlock error."""
        self.btn_unlock.configure(state="normal", text=_("unlock_btn"))
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
