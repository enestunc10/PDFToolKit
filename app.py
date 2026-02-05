"""
PDF Toolkit - Main Application Entry Point
Uses CustomTkinter (MIT License) for GUI
With TkinterDnD2 for drag-and-drop support
"""

import customtkinter as ctk
from src.ui.main_window import MainWindow


def main():
    # Set appearance mode and default color theme
    ctk.set_appearance_mode("dark")  # "dark", "light", "system"
    ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"
    
    # Create and run the application
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
