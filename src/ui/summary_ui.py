"""
AI Summary UI - CustomTkinter
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from src.ui.drop_zone_widget import DropZoneWidget
from src.utils.translations import _, get_translator


class SummaryUI(ctk.CTkFrame):
    """UI for AI-powered PDF summarization."""
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.worker = None
        self.summary_text = ""
        self.setup_ui()
        get_translator().subscribe(self.update_texts)
        
    def setup_ui(self):
        """Setup the summary UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)
        
        # Header
        self.header = ctk.CTkLabel(
            self,
            text=_("summary_title"),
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
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        
        # Length selection
        self.length_label = ctk.CTkLabel(
            self.options_frame,
            text=_("summary_length"),
            font=ctk.CTkFont(size=14)
        )
        self.length_label.grid(row=0, column=0, padx=(20, 10), pady=15)

        self.length_combo = ctk.CTkComboBox(
            self.options_frame,
            values=["Short", "Medium", "Detailed"],
            width=150
        )
        self.length_combo.set("Medium")
        self.length_combo.grid(row=0, column=1, padx=(0, 10), pady=15)

        # Language selector
        self._lang_map = {
            "Türkçe":    "turkish",
            "English":   "english",
            "Deutsch":   "german",
            "Français":  "french",
        }
        self.lang_label = ctk.CTkLabel(
            self.options_frame,
            text=_("summary_language", "Dil:"),
            font=ctk.CTkFont(size=14)
        )
        self.lang_label.grid(row=0, column=2, padx=(10, 5), pady=15)

        self.lang_combo = ctk.CTkComboBox(
            self.options_frame,
            values=list(self._lang_map.keys()),
            width=120
        )
        self.lang_combo.set("Türkçe")
        self.lang_combo.grid(row=0, column=3, padx=(0, 20), pady=15)
        
        # Buttons
        self.btn_summarize = ctk.CTkButton(
            self.options_frame,
            text=_("summary_generate"),
            width=150,
            height=35,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_summary
        )
        self.btn_summarize.grid(row=0, column=4, padx=(0, 10), pady=15)

        self.btn_save = ctk.CTkButton(
            self.options_frame,
            text=_("summary_save"),
            width=100,
            height=35,
            state="disabled",
            command=self.save_summary
        )
        self.btn_save.grid(row=0, column=5, padx=(0, 20), pady=15)
        
        # Output label
        self.output_label = ctk.CTkLabel(
            self,
            text=_("summary_output"),
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.output_label.grid(row=3, column=0, pady=(10, 5), sticky="w")
        
        # Output text area
        self.output_text = ctk.CTkTextbox(
            self,
            font=ctk.CTkFont(size=13),
            wrap="word"
        )
        self.output_text.grid(row=4, column=0, sticky="nsew", pady=(0, 10))

    def update_texts(self):
        """Update texts when language changes."""
        self.header.configure(text=_("summary_title"))
        self.length_label.configure(text=_("summary_length"))
        self.lang_label.configure(text=_("summary_language", "Dil:"))
        self.btn_summarize.configure(text=_("summary_generate"))
        self.btn_save.configure(text=_("summary_save"))
        self.output_label.configure(text=_("summary_output"))
        
    def on_file_selected(self, file_path):
        """Handle file selection."""
        self.output_text.delete("0.0", "end")
        self.btn_save.configure(state="disabled")
        
    def start_summary(self):
        """Start the summarization process."""
        input_path = self.drop_zone.get_selected_file()
        
        if not input_path:
            messagebox.showwarning(_("warning"), _("select_file_first"))
            return
        
        length_mode = self.length_combo.get().lower()
        language = self._lang_map.get(self.lang_combo.get(), "english")
        
        # Update UI
        self.btn_summarize.configure(state="disabled", text=_("processing"))
        self.output_text.delete("0.0", "end")
        self.output_text.insert("0.0", _("summary_generating"))
        self.update()
        
        # Run in background
        from src.core.summarize import summarize_pdf
        from src.core.worker import Worker
        
        self.worker = Worker(
            summarize_pdf,
            input_path, length_mode, language,
            on_finished=lambda result: self.after(0, lambda: self.handle_success(result)),
            on_error=lambda err: self.after(0, lambda: self.handle_error(err))
        )
        self.worker.start()
        
    def handle_success(self, summary):
        """Handle successful summarization."""
        self.btn_summarize.configure(state="normal", text=_("summary_generate"))
        self.output_text.delete("0.0", "end")
        
        if isinstance(summary, list):
            # Format as bullet points
            formatted = "\n\n".join([f"• {sentence}" for sentence in summary])
            self.output_text.insert("0.0", formatted)
            self.summary_text = formatted
        else:
            self.output_text.insert("0.0", str(summary))
            self.summary_text = str(summary)
        
        self.btn_save.configure(state="normal")
            
    def handle_error(self, error_msg):
        """Handle summarization error."""
        self.btn_summarize.configure(state="normal", text=_("summary_generate"))
        self.output_text.delete("0.0", "end")
        messagebox.showerror(_("error"), _("error_occurred").format(error_msg))
        
    def save_summary(self):
        """Save the summary to a file."""
        if not self.summary_text:
            return
        
        file_path = filedialog.asksaveasfilename(
            title=_("summary_save_title"),
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.summary_text)
                messagebox.showinfo(_("success"), _("summary_saved").format(file_path))
            except Exception as e:
                messagebox.showerror(_("error"), _("summary_save_error").format(str(e)))
