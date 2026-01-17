"""
VK Downloader GUI
Based on VkDownloader by Zephyris-Pro
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import os
import sys
import queue
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.translations import TRANSLATIONS, FILE_TYPES
from src.database import DatabaseManager
from src.downloader import VKDownloaderEngine
from src.settings import SettingsManager
from src.drag_drop import setup_drag_drop, parse_dropped_files, read_urls_from_file, is_valid_url


class SpinboxFrame(ctk.CTkFrame):
    """Custom spinbox widget (CTk doesn't have one)."""
    
    def __init__(self, master, from_=0, to=100, initial=0, width=80, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.from_ = from_
        self.to = to
        self.value = initial
        
        self.entry = ctk.CTkEntry(self, width=width-40, height=30, justify="center")
        self.entry.insert(0, str(initial))
        self.entry.pack(side="left", padx=(0, 2))
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent", width=35)
        btn_frame.pack(side="left")
        
        self.up_btn = ctk.CTkButton(
            btn_frame, text="▲", width=30, height=14,
            command=self.increment, font=ctk.CTkFont(size=8)
        )
        self.up_btn.pack(pady=(0, 1))
        
        self.down_btn = ctk.CTkButton(
            btn_frame, text="▼", width=30, height=14,
            command=self.decrement, font=ctk.CTkFont(size=8)
        )
        self.down_btn.pack()
    
    def increment(self):
        try:
            current = int(self.entry.get())
            if current < self.to:
                self.entry.delete(0, tk.END)
                self.entry.insert(0, str(current + 1))
        except ValueError:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, str(self.from_))
    
    def decrement(self):
        try:
            current = int(self.entry.get())
            if current > self.from_:
                self.entry.delete(0, tk.END)
                self.entry.insert(0, str(current - 1))
        except ValueError:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, str(self.from_))
    
    def get(self):
        try:
            return int(self.entry.get())
        except ValueError:
            return self.from_
    
    def set(self, value):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, str(value))


class VKDownloaderApp(ctk.CTk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        # PyInstaller compatibility
        if getattr(sys, 'frozen', False):
            self.base_path = sys._MEIPASS
        else:
            self.base_path = os.path.dirname(__file__)
        
        # Initialize managers
        self.settings = SettingsManager()
        self.db = DatabaseManager()
        self.engine = None
        self.download_thread = None
        
        # Window config
        self.title("VK Downloader")
        self.minsize(900, 600)
        
        icon_path = os.path.join(self.base_path, "assets", "icon.ico")
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
        
        # Theme and language
        ctk.set_appearance_mode(self.settings.get("theme"))
        ctk.set_default_color_theme("blue")
        self.lang = self.settings.get("language")
        self.log_level = self.settings.get("log_level")
        
        # Thread-safe queue for GUI updates
        self.update_queue = queue.Queue()
        
        # Build UI
        self.create_ui()
        self.check_updates()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(10, lambda: self.state("zoomed"))  # Start maximized
    
    def tr(self, key):
        """Get translated string."""
        return TRANSLATIONS.get(self.lang, TRANSLATIONS["en"]).get(key, key)
    
    def create_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.create_sidebar()
        
        self.content_frame = ctk.CTkFrame(self, corner_radius=0)
        self.content_frame.grid(row=0, column=1, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        
        # Create all pages upfront
        self.pages = {}
        self.create_simple_download_page()
        self.create_bulk_download_page()
        self.create_history_page()
        self.create_settings_page()
        
        self.show_page("simple_download")
    
    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)
        
        title_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=20, pady=(20, 30))
        
        self.logo_label = ctk.CTkLabel(
            title_frame, 
            text="VK Downloader", 
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=("#1a73e8", "#4a9eff")
        )
        self.logo_label.pack()
        
        # Navigation buttons
        self.nav_buttons = {}
        nav_items = [
            ("simple_download", 1),
            ("bulk_download", 2),
            ("history", 3),
            ("settings", 4),
        ]
        
        for name, row in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, 
                text=self.tr(name),
                font=ctk.CTkFont(size=14),
                height=40,
                anchor="w",
                command=lambda n=name: self.show_page(n)
            )
            btn.grid(row=row, column=0, padx=20, pady=5, sticky="ew")
            self.nav_buttons[name] = btn
    
    def show_page(self, page_name):
        for page in self.pages.values():
            page.grid_forget()
        
        if page_name in self.pages:
            self.pages[page_name].grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        
        # Highlight active button
        for name, btn in self.nav_buttons.items():
            if name == page_name:
                btn.configure(fg_color=("gray70", "gray30"))
            else:
                btn.configure(fg_color=("gray75", "gray25"))
        
        if page_name == "history":
            self.refresh_history()
    
    def create_simple_download_page(self):
        page = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.pages["simple_download"] = page
        page.grid_columnconfigure(0, weight=1)
        
        # URL input with drag & drop support
        url_frame = ctk.CTkFrame(page, fg_color="transparent")
        url_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        url_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(
            url_frame, text=self.tr("url_label"), font=ctk.CTkFont(size=14)
        ).grid(row=0, column=0, sticky="w", padx=(0, 10))
        
        self.url_entry = ctk.CTkEntry(
            url_frame, placeholder_text=self.tr("url_placeholder"), height=35
        )
        self.url_entry.grid(row=0, column=1, sticky="ew")
        
        # Setup drag & drop for URL entry
        self.drag_drop_enabled = setup_drag_drop(self.url_entry, self.handle_drop_simple)
        
        # Info label for drag & drop
        if self.drag_drop_enabled:
            info_label = ctk.CTkLabel(
                url_frame, 
                text="💡 " + self.tr("drag_drop_hint"),
                font=ctk.CTkFont(size=10),
                text_color="gray"
            )
            info_label.grid(row=1, column=1, sticky="w", pady=(2, 0))
        
        # Options
        options_frame = ctk.CTkFrame(page)
        options_frame.grid(row=1, column=0, sticky="ew", pady=10)
        options_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Output folder
        ctk.CTkLabel(options_frame, text=self.tr("output_folder")).grid(
            row=0, column=0, sticky="w", padx=10, pady=5
        )
        output_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        output_frame.grid(row=0, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        output_frame.grid_columnconfigure(0, weight=1)
        
        self.output_entry = ctk.CTkEntry(output_frame, height=30)
        self.output_entry.insert(0, self.settings.get("default_output"))
        self.output_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        ctk.CTkButton(
            output_frame, text=self.tr("browse"), width=80, command=self.browse_output
        ).grid(row=0, column=1)
        
        # File type
        ctk.CTkLabel(options_frame, text=self.tr("file_type")).grid(
            row=1, column=0, sticky="w", padx=10, pady=5
        )
        self.file_type_combo = ctk.CTkComboBox(
            options_frame, values=FILE_TYPES, width=100, height=30
        )
        self.file_type_combo.set(self.settings.get("default_file_type"))
        self.file_type_combo.grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        # Threads
        ctk.CTkLabel(options_frame, text=self.tr("threads")).grid(
            row=1, column=2, sticky="w", padx=10, pady=5
        )
        self.threads_spinbox = SpinboxFrame(
            options_frame, from_=1, to=32, initial=self.settings.get("default_threads")
        )
        self.threads_spinbox.grid(row=1, column=3, sticky="w", padx=10, pady=5)
        
        # Retry
        ctk.CTkLabel(options_frame, text=self.tr("retry_count")).grid(
            row=2, column=0, sticky="w", padx=10, pady=5
        )
        self.retry_spinbox = SpinboxFrame(
            options_frame, from_=0, to=10, initial=self.settings.get("default_retry")
        )
        self.retry_spinbox.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        # Timeout
        ctk.CTkLabel(options_frame, text=self.tr("timeout")).grid(
            row=2, column=2, sticky="w", padx=10, pady=5
        )
        self.timeout_spinbox = SpinboxFrame(
            options_frame, from_=5, to=120, initial=self.settings.get("default_timeout")
        )
        self.timeout_spinbox.grid(row=2, column=3, sticky="w", padx=10, pady=5)
        
        # Database checkbox
        self.use_db_var = ctk.BooleanVar(value=self.settings.get("use_database"))
        self.use_db_checkbox = ctk.CTkCheckBox(
            options_frame, text=self.tr("use_database"), variable=self.use_db_var
        )
        self.use_db_checkbox.grid(row=3, column=0, columnspan=4, sticky="w", padx=10, pady=10)
        
        # Buttons
        btn_frame = ctk.CTkFrame(page, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", pady=10)
        
        self.start_btn = ctk.CTkButton(
            btn_frame, 
            text=self.tr("start_download"),
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40, width=150,
            command=self.start_simple_download
        )
        self.start_btn.pack(side="left", padx=(0, 10))
        
        self.stop_btn = ctk.CTkButton(
            btn_frame, 
            text=self.tr("stop_download"),
            font=ctk.CTkFont(size=14),
            height=40, width=100,
            fg_color="darkred", hover_color="red",
            command=self.stop_download, state="disabled"
        )
        self.stop_btn.pack(side="left")
        
        # Progress
        progress_frame = ctk.CTkFrame(page)
        progress_frame.grid(row=3, column=0, sticky="ew", pady=10)
        progress_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(progress_frame, text=self.tr("current_file")).grid(
            row=0, column=0, sticky="w", padx=10, pady=5
        )
        self.current_file_label = ctk.CTkLabel(progress_frame, text="-", anchor="w")
        self.current_file_label.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        
        self.file_progress = ctk.CTkProgressBar(progress_frame)
        self.file_progress.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        self.file_progress.set(0)
        
        ctk.CTkLabel(progress_frame, text=self.tr("overall_progress")).grid(
            row=2, column=0, sticky="w", padx=10, pady=5
        )
        self.overall_progress_label = ctk.CTkLabel(progress_frame, text="0%", anchor="w")
        self.overall_progress_label.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        self.overall_progress = ctk.CTkProgressBar(progress_frame)
        self.overall_progress.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        self.overall_progress.set(0)
        
        # Logs
        log_frame = ctk.CTkFrame(page)
        log_frame.grid(row=4, column=0, sticky="nsew", pady=10)
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(1, weight=1)
        page.grid_rowconfigure(4, weight=1)
        
        log_header = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_header.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        
        ctk.CTkLabel(
            log_header, text=self.tr("logs"), font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left")
        
        ctk.CTkButton(
            log_header, text=self.tr("clear_logs"), width=100, command=self.clear_logs
        ).pack(side="right")
        
        ctk.CTkLabel(log_header, text=self.tr("log_level")).pack(side="right", padx=(0, 10))
        
        self.log_level_combo = ctk.CTkComboBox(
            log_header, 
            values=[self.tr("minimal"), self.tr("normal"), self.tr("detailed")],
            width=100, command=self.change_log_level
        )
        self.log_level_combo.set(self.tr(self.log_level))
        self.log_level_combo.pack(side="right", padx=(0, 10))
        
        self.log_text = ctk.CTkTextbox(log_frame, height=150)
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
    
    def create_bulk_download_page(self):
        page = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.pages["bulk_download"] = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        
        # Header
        header_frame = ctk.CTkFrame(page, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header_frame, text=self.tr("bulk_urls_label"), font=ctk.CTkFont(size=14)
        ).grid(row=0, column=0, sticky="w")
        
        btn_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        btn_frame.grid(row=0, column=1, sticky="e")
        
        ctk.CTkButton(
            btn_frame, text=self.tr("load_file"), width=120, command=self.load_urls_file
        ).pack(side="left", padx=5)
        ctk.CTkButton(
            btn_frame, text=self.tr("clear_urls"), width=80, command=self.clear_urls
        ).pack(side="left")
        
        # URL text area with drag & drop support
        self.bulk_urls_text = ctk.CTkTextbox(page, height=200)
        self.bulk_urls_text.grid(row=1, column=0, sticky="nsew", pady=10)
        
        # Setup drag & drop for bulk text area
        self.bulk_drag_drop_enabled = setup_drag_drop(self.bulk_urls_text, self.handle_drop_bulk)
        
        # Info label for drag & drop
        if self.bulk_drag_drop_enabled:
            info_label = ctk.CTkLabel(
                page, 
                text="💡 " + self.tr("drag_drop_hint_bulk"),
                font=ctk.CTkFont(size=10),
                text_color="gray"
            )
            info_label.grid(row=1, column=0, sticky="ne", padx=10, pady=10)
        
        # Options
        options_frame = ctk.CTkFrame(page)
        options_frame.grid(row=2, column=0, sticky="ew", pady=10)
        options_frame.grid_columnconfigure((1, 3, 5), weight=1)
        
        ctk.CTkLabel(options_frame, text=self.tr("output_folder")).grid(
            row=0, column=0, sticky="w", padx=10, pady=5
        )
        self.bulk_output_entry = ctk.CTkEntry(options_frame, height=30)
        self.bulk_output_entry.insert(0, self.settings.get("default_output"))
        self.bulk_output_entry.grid(row=0, column=1, columnspan=4, sticky="ew", padx=5, pady=5)
        ctk.CTkButton(
            options_frame, text=self.tr("browse"), width=80, command=self.browse_bulk_output
        ).grid(row=0, column=5, padx=10, pady=5)
        
        ctk.CTkLabel(options_frame, text=self.tr("file_type")).grid(
            row=1, column=0, sticky="w", padx=10, pady=5
        )
        self.bulk_file_type = ctk.CTkComboBox(options_frame, values=FILE_TYPES, width=100)
        self.bulk_file_type.set(self.settings.get("default_file_type"))
        self.bulk_file_type.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        ctk.CTkLabel(options_frame, text=self.tr("threads")).grid(
            row=1, column=2, sticky="w", padx=10, pady=5
        )
        self.bulk_threads = SpinboxFrame(
            options_frame, from_=1, to=32, initial=self.settings.get("default_threads")
        )
        self.bulk_threads.grid(row=1, column=3, sticky="w", padx=5, pady=5)
        
        self.bulk_use_db_var = ctk.BooleanVar(value=self.settings.get("use_database"))
        ctk.CTkCheckBox(
            options_frame, text=self.tr("use_database"), variable=self.bulk_use_db_var
        ).grid(row=1, column=4, columnspan=2, sticky="w", padx=10, pady=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(page, fg_color="transparent")
        btn_frame.grid(row=3, column=0, sticky="ew", pady=10)
        
        self.bulk_start_btn = ctk.CTkButton(
            btn_frame, 
            text=self.tr("start_download"),
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40, width=150,
            command=self.start_bulk_download
        )
        self.bulk_start_btn.pack(side="left", padx=(0, 10))
        
        self.bulk_stop_btn = ctk.CTkButton(
            btn_frame, 
            text=self.tr("stop_download"),
            font=ctk.CTkFont(size=14),
            height=40, width=100,
            fg_color="darkred", hover_color="red",
            command=self.stop_download, state="disabled"
        )
        self.bulk_stop_btn.pack(side="left")
        
        # Progress
        progress_frame = ctk.CTkFrame(page)
        progress_frame.grid(row=4, column=0, sticky="ew", pady=10)
        progress_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(progress_frame, text=self.tr("current_file")).grid(
            row=0, column=0, sticky="w", padx=10, pady=5
        )
        self.bulk_current_file = ctk.CTkLabel(progress_frame, text="-", anchor="w")
        self.bulk_current_file.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        
        self.bulk_file_progress = ctk.CTkProgressBar(progress_frame)
        self.bulk_file_progress.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        self.bulk_file_progress.set(0)
        
        ctk.CTkLabel(progress_frame, text=self.tr("overall_progress")).grid(
            row=2, column=0, sticky="w", padx=10, pady=5
        )
        self.bulk_overall_label = ctk.CTkLabel(progress_frame, text="0%", anchor="w")
        self.bulk_overall_label.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        self.bulk_overall_progress = ctk.CTkProgressBar(progress_frame)
        self.bulk_overall_progress.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        self.bulk_overall_progress.set(0)
    
    def create_history_page(self):
        page = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.pages["history"] = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        
        header_frame = ctk.CTkFrame(page, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ctk.CTkLabel(
            header_frame, text=self.tr("history_title"), 
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(side="left")
        
        # Export buttons
        ctk.CTkButton(
            header_frame, text=self.tr("export_json"), width=100, 
            command=self.export_history_json
        ).pack(side="right", padx=5)
        ctk.CTkButton(
            header_frame, text=self.tr("export_csv"), width=100, 
            command=self.export_history_csv
        ).pack(side="right")
        ctk.CTkButton(
            header_frame, text=self.tr("clear_history"), width=120, 
            command=self.clear_history
        ).pack(side="right", padx=10)
        ctk.CTkButton(
            header_frame, text=self.tr("refresh"), width=100, 
            command=self.refresh_history
        ).pack(side="right", padx=10)
        
        self.history_frame = ctk.CTkScrollableFrame(page)
        self.history_frame.grid(row=1, column=0, sticky="nsew")
        self.history_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        
        # Table headers
        headers = [self.tr("date"), self.tr("filename"), self.tr("url"), self.tr("status"), self.tr("file_size")]
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                self.history_frame, text=header, 
                font=ctk.CTkFont(weight="bold"), anchor="w"
            ).grid(row=0, column=i, sticky="ew", padx=5, pady=5)
    
    def refresh_history(self):
        for widget in self.history_frame.winfo_children():
            if widget.grid_info().get("row", 0) > 0:
                widget.destroy()
        
        history = self.db.get_history(100)
        
        for i, record in enumerate(history, start=1):
            # Handle both old and new format
            if len(record) >= 6:
                date, filename, url, file_url, status, file_size = record
            else:
                # Old format compatibility
                date, filename, url, status = record[:4]
                file_size = 0
            
            try:
                dt = datetime.fromisoformat(date)
                date_str = dt.strftime("%Y-%m-%d %H:%M")
            except:
                date_str = date[:16] if len(date) > 16 else date
            
            filename_display = filename[:40] + "..." if len(filename) > 40 else filename
            url_display = url[:30] + "..." if len(url) > 30 else url
            status_color = {"success": "green", "skipped": "orange", "failed": "red"}.get(status, "gray")
            
            # Format file size
            if file_size > 0:
                if file_size < 1024:
                    size_str = f"{file_size} B"
                elif file_size < 1024 * 1024:
                    size_str = f"{file_size / 1024:.1f} KB"
                elif file_size < 1024 * 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024):.1f} MB"
                else:
                    size_str = f"{file_size / (1024 * 1024 * 1024):.2f} GB"
            else:
                size_str = "-"
            
            ctk.CTkLabel(self.history_frame, text=date_str, anchor="w").grid(
                row=i, column=0, sticky="ew", padx=5, pady=2
            )
            ctk.CTkLabel(self.history_frame, text=filename_display, anchor="w").grid(
                row=i, column=1, sticky="ew", padx=5, pady=2
            )
            ctk.CTkLabel(self.history_frame, text=url_display, anchor="w").grid(
                row=i, column=2, sticky="ew", padx=5, pady=2
            )
            ctk.CTkLabel(
                self.history_frame, text=status, text_color=status_color, anchor="w"
            ).grid(row=i, column=3, sticky="ew", padx=5, pady=2)
            ctk.CTkLabel(self.history_frame, text=size_str, anchor="w").grid(
                row=i, column=4, sticky="ew", padx=5, pady=2
            )
    
    def create_settings_page(self):
        page = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.pages["settings"] = page
        page.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(
            page, text=self.tr("settings_title"), 
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 20))
        
        # Theme
        ctk.CTkLabel(page, text=self.tr("theme"), font=ctk.CTkFont(size=14)).grid(
            row=1, column=0, sticky="w", pady=10
        )
        self.theme_combo = ctk.CTkComboBox(
            page, values=[self.tr("dark"), self.tr("light")], width=150
        )
        self.theme_combo.set(self.tr(self.settings.get("theme")))
        self.theme_combo.grid(row=1, column=1, sticky="w", pady=10)
        
        # Language
        ctk.CTkLabel(page, text=self.tr("language"), font=ctk.CTkFont(size=14)).grid(
            row=2, column=0, sticky="w", pady=10
        )
        self.lang_combo = ctk.CTkComboBox(
            page, values=["English", "Français", "Русский"], width=150
        )
        lang_display = {"en": "English", "fr": "Français", "ru": "Русский"}
        self.lang_combo.set(lang_display.get(self.settings.get("language"), "English"))
        self.lang_combo.grid(row=2, column=1, sticky="w", pady=10)
        
        # Default output
        ctk.CTkLabel(page, text=self.tr("default_output"), font=ctk.CTkFont(size=14)).grid(
            row=3, column=0, sticky="w", pady=10
        )
        output_frame = ctk.CTkFrame(page, fg_color="transparent")
        output_frame.grid(row=3, column=1, sticky="ew", pady=10)
        output_frame.grid_columnconfigure(0, weight=1)
        
        self.settings_output = ctk.CTkEntry(output_frame, height=30)
        self.settings_output.insert(0, self.settings.get("default_output"))
        self.settings_output.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        ctk.CTkButton(
            output_frame, text=self.tr("browse"), width=80, 
            command=self.browse_settings_output
        ).grid(row=0, column=1)
        
        # Default file type
        ctk.CTkLabel(page, text=self.tr("default_file_type"), font=ctk.CTkFont(size=14)).grid(
            row=4, column=0, sticky="w", pady=10
        )
        self.settings_file_type = ctk.CTkComboBox(page, values=FILE_TYPES, width=100)
        self.settings_file_type.set(self.settings.get("default_file_type"))
        self.settings_file_type.grid(row=4, column=1, sticky="w", pady=10)
        
        # Default threads
        ctk.CTkLabel(page, text=self.tr("default_threads"), font=ctk.CTkFont(size=14)).grid(
            row=5, column=0, sticky="w", pady=10
        )
        self.settings_threads = SpinboxFrame(
            page, from_=1, to=32, initial=self.settings.get("default_threads")
        )
        self.settings_threads.grid(row=5, column=1, sticky="w", pady=10)
        
        # Default retry
        ctk.CTkLabel(page, text=self.tr("default_retry"), font=ctk.CTkFont(size=14)).grid(
            row=6, column=0, sticky="w", pady=10
        )
        self.settings_retry = SpinboxFrame(
            page, from_=0, to=10, initial=self.settings.get("default_retry")
        )
        self.settings_retry.grid(row=6, column=1, sticky="w", pady=10)
        
        # Default timeout
        ctk.CTkLabel(page, text=self.tr("default_timeout"), font=ctk.CTkFont(size=14)).grid(
            row=7, column=0, sticky="w", pady=10
        )
        self.settings_timeout = SpinboxFrame(
            page, from_=5, to=120, initial=self.settings.get("default_timeout")
        )
        self.settings_timeout.grid(row=7, column=1, sticky="w", pady=10)
        
        # Buttons
        btn_frame = ctk.CTkFrame(page, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, sticky="w", pady=20)
        
        ctk.CTkButton(
            btn_frame, text=self.tr("save_settings"),
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40, width=150, command=self.save_settings
        ).pack(side="left", padx=(0, 10))
        
        ctk.CTkButton(
            btn_frame, text=self.tr("clear_database"),
            height=40, width=180,
            fg_color="darkred", hover_color="red",
            command=self.clear_database
        ).pack(side="left")
    
    # ==================== Actions ====================
    
    def browse_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, folder)
    
    def browse_bulk_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.bulk_output_entry.delete(0, tk.END)
            self.bulk_output_entry.insert(0, folder)
    
    def browse_settings_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.settings_output.delete(0, tk.END)
            self.settings_output.insert(0, folder)
    
    def load_urls_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    urls = f.read()
                self.bulk_urls_text.delete("1.0", tk.END)
                self.bulk_urls_text.insert("1.0", urls)
            except Exception as e:
                messagebox.showerror(self.tr("error"), str(e))
    
    def clear_urls(self):
        self.bulk_urls_text.delete("1.0", tk.END)
    
    def clear_logs(self):
        self.log_text.delete("1.0", tk.END)
    
    def change_log_level(self, value):
        level_map = {
            self.tr("minimal"): "minimal",
            self.tr("normal"): "normal",
            self.tr("detailed"): "detailed"
        }
        self.log_level = level_map.get(value, "normal")
    
    def handle_drop_simple(self, event):
        """Handle drag & drop for simple download URL entry."""
        try:
            # Get dropped data
            if hasattr(event, 'data'):
                data = event.data
            else:
                data = event
            
            # Parse file paths
            files = parse_dropped_files(data)
            
            if not files:
                return
            
            first_file = files[0]
            
            # Check if it's a file or direct URL
            if os.path.exists(first_file) and os.path.isfile(first_file):
                # Read URLs from file
                urls = read_urls_from_file(first_file)
                if urls:
                    self.url_entry.delete(0, tk.END)
                    self.url_entry.insert(0, urls[0])
                    self.add_log(f"Loaded URL from file: {os.path.basename(first_file)}", "normal")
                else:
                    self.add_log("No valid URLs found in file", "normal")
            elif is_valid_url(first_file):
                # Direct URL drop
                self.url_entry.delete(0, tk.END)
                self.url_entry.insert(0, first_file)
                self.add_log("URL loaded from drag & drop", "normal")
        except Exception as e:
            self.add_log(f"Error handling drop: {e}", "normal")
    
    def handle_drop_bulk(self, event):
        """Handle drag & drop for bulk download text area."""
        try:
            # Get dropped data
            if hasattr(event, 'data'):
                data = event.data
            else:
                data = event
            
            # Parse file paths
            files = parse_dropped_files(data)
            
            if not files:
                return
            
            all_urls = []
            
            # Process all dropped files/URLs
            for item in files:
                if os.path.exists(item) and os.path.isfile(item):
                    # Read URLs from file
                    urls = read_urls_from_file(item)
                    all_urls.extend(urls)
                    if urls:
                        self.add_log(f"Loaded {len(urls)} URLs from: {os.path.basename(item)}", "normal")
                elif is_valid_url(item):
                    # Direct URL
                    all_urls.append(item)
            
            # Add URLs to text area
            if all_urls:
                current_text = self.bulk_urls_text.get("1.0", tk.END).strip()
                if current_text:
                    self.bulk_urls_text.insert(tk.END, "\n")
                self.bulk_urls_text.insert(tk.END, "\n".join(all_urls))
                self.add_log(f"Added {len(all_urls)} URLs from drag & drop", "normal")
        except Exception as e:
            self.add_log(f"Error handling drop: {e}", "normal")
    
    def export_history_csv(self):
        """Export download history to CSV file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=f"vk_download_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        if file_path:
            if self.db.export_history_csv(file_path):
                messagebox.showinfo(self.tr("export"), self.tr("export_success"))
                self.add_log(f"History exported to CSV: {file_path}", "minimal")
            else:
                messagebox.showerror(self.tr("error"), self.tr("export_failed"))
    
    def export_history_json(self):
        """Export download history to JSON file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"vk_download_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if file_path:
            if self.db.export_history_json(file_path):
                messagebox.showinfo(self.tr("export"), self.tr("export_success"))
                self.add_log(f"History exported to JSON: {file_path}", "minimal")
            else:
                messagebox.showerror(self.tr("error"), self.tr("export_failed"))
    
    def add_log(self, message, level="normal"):
        level_priority = {"minimal": 1, "normal": 2, "detailed": 3}
        current_priority = level_priority.get(self.log_level, 2)
        message_priority = level_priority.get(level, 2)
        
        if message_priority <= current_priority:
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
            self.log_text.see(tk.END)
    
    # ==================== Downloads ====================
    
    def start_simple_download(self):
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning(self.tr("error"), self.tr("no_url"))
            return
        
        output_dir = self.output_entry.get()
        file_type = self.file_type_combo.get()
        threads = self.threads_spinbox.get()
        retry_count = self.retry_spinbox.get()
        timeout = self.timeout_spinbox.get()
        use_database = self.use_db_var.get()
        
        self.engine = VKDownloaderEngine(
            file_type=file_type, threads=threads, retry_count=retry_count,
            timeout=timeout, use_database=use_database, db_manager=self.db
        )
        
        # Callbacks for GUI updates
        self.engine.on_log = lambda msg, lvl: self.update_queue.put(("log", msg, lvl))
        self.engine.on_file_progress = lambda p: self.update_queue.put(("file_progress", p))
        self.engine.on_overall_progress = lambda p: self.update_queue.put(("overall_progress", p))
        self.engine.on_current_file = lambda f: self.update_queue.put(("current_file", f))
        self.engine.on_complete = lambda d, s: self.update_queue.put(("complete", d, s))
        
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.file_progress.set(0)
        self.overall_progress.set(0)
        
        self.download_thread = threading.Thread(
            target=self.engine.download_from_url, args=(url, output_dir), daemon=True
        )
        self.download_thread.start()
        self.add_log(self.tr("download_started"), "minimal")
    
    def start_bulk_download(self):
        urls_text = self.bulk_urls_text.get("1.0", tk.END).strip()
        
        if not urls_text:
            messagebox.showwarning(self.tr("error"), self.tr("no_urls"))
            return
        
        urls = [u.strip() for u in urls_text.split("\n") if u.strip()]
        
        if not urls:
            messagebox.showwarning(self.tr("error"), self.tr("no_urls"))
            return
        
        output_dir = self.bulk_output_entry.get()
        file_type = self.bulk_file_type.get()
        threads = self.bulk_threads.get()
        use_database = self.bulk_use_db_var.get()
        
        self.bulk_start_btn.configure(state="disabled")
        self.bulk_stop_btn.configure(state="normal")
        self.bulk_file_progress.set(0)
        self.bulk_overall_progress.set(0)
        
        self.download_thread = threading.Thread(
            target=self.run_bulk_download,
            args=(urls, output_dir, file_type, threads, use_database),
            daemon=True
        )
        self.download_thread.start()
    
    def run_bulk_download(self, urls, output_dir, file_type, threads, use_database):
        total_urls = len(urls)
        
        for i, url in enumerate(urls):
            if self.engine and self.engine.stop_flag:
                break
            
            self.engine = VKDownloaderEngine(
                file_type=file_type, threads=threads,
                use_database=use_database, db_manager=self.db
            )
            
            self.engine.on_log = lambda msg, lvl: self.update_queue.put(("bulk_log", msg))
            self.engine.on_file_progress = lambda p: self.update_queue.put(("bulk_file_progress", p))
            self.engine.on_current_file = lambda f: self.update_queue.put(("bulk_current_file", f))
            
            self.engine.download_from_url(url, output_dir)
            self.update_queue.put(("bulk_overall_progress", (i + 1) / total_urls))
        
        self.update_queue.put(("bulk_complete",))
    
    def stop_download(self):
        if self.engine:
            self.engine.stop()
        
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.bulk_start_btn.configure(state="normal")
        self.bulk_stop_btn.configure(state="disabled")
    
    def check_updates(self):
        """Poll the queue for updates from download thread."""
        try:
            while True:
                update = self.update_queue.get_nowait()
                
                if update[0] == "log":
                    self.add_log(update[1], update[2])
                elif update[0] == "file_progress":
                    self.file_progress.set(update[1])
                elif update[0] == "overall_progress":
                    self.overall_progress.set(update[1])
                    self.overall_progress_label.configure(text=f"{int(update[1] * 100)}%")
                elif update[0] == "current_file":
                    self.current_file_label.configure(text=update[1])
                elif update[0] == "complete":
                    self.add_log(
                        f"{self.tr('download_complete')} ({update[1]} downloaded, {update[2]} skipped)", 
                        "minimal"
                    )
                    self.start_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                elif update[0] == "bulk_log":
                    self.add_log(update[1])
                elif update[0] == "bulk_file_progress":
                    self.bulk_file_progress.set(update[1])
                elif update[0] == "bulk_overall_progress":
                    self.bulk_overall_progress.set(update[1])
                    self.bulk_overall_label.configure(text=f"{int(update[1] * 100)}%")
                elif update[0] == "bulk_current_file":
                    self.bulk_current_file.configure(text=update[1])
                elif update[0] == "bulk_complete":
                    self.bulk_start_btn.configure(state="normal")
                    self.bulk_stop_btn.configure(state="disabled")
                    self.add_log(self.tr("download_complete"), "minimal")
                    
        except queue.Empty:
            pass
        
        self.after(100, self.check_updates)
    
    # ==================== Settings ====================
    
    def save_settings(self):
        theme_map = {self.tr("dark"): "dark", self.tr("light"): "light"}
        theme = theme_map.get(self.theme_combo.get(), "dark")
        self.settings.set("theme", theme)
        ctk.set_appearance_mode(theme)
        
        lang_map = {"English": "en", "Français": "fr", "Русский": "ru"}
        new_lang = lang_map.get(self.lang_combo.get(), "en")
        language_changed = new_lang != self.settings.get("language")
        self.settings.set("language", new_lang)
        
        self.settings.set("default_output", self.settings_output.get())
        self.settings.set("default_file_type", self.settings_file_type.get())
        self.settings.set("default_threads", self.settings_threads.get())
        self.settings.set("default_retry", self.settings_retry.get())
        self.settings.set("default_timeout", self.settings_timeout.get())
        
        self.settings.save()
        messagebox.showinfo(self.tr("settings"), self.tr("settings_saved"))
        
        if language_changed:
            messagebox.showinfo(self.tr("restart_required"), self.tr("restart_message"))
    
    def clear_database(self):
        if messagebox.askyesno(self.tr("confirm"), self.tr("confirm_clear_db")):
            self.db.clear_cache()
            messagebox.showinfo(self.tr("settings"), self.tr("database_cleared"))
    
    def clear_history(self):
        if messagebox.askyesno(self.tr("confirm"), self.tr("confirm_clear_history")):
            self.db.clear_history()
            self.refresh_history()
            messagebox.showinfo(self.tr("history"), self.tr("history_cleared"))
    
    def on_close(self):
        self.settings.set("window_width", self.winfo_width())
        self.settings.set("window_height", self.winfo_height())
        self.settings.save()
        
        if self.engine:
            self.engine.stop()
        
        self.destroy()


if __name__ == "__main__":
    if sys.platform == "win32":  # Hide console
        import ctypes
        ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
    
    app = VKDownloaderApp()
    app.mainloop()
