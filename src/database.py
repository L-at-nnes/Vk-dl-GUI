# Database manager - tracks downloaded files

import os
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


class DatabaseManager:
    """Simple text file database for downloaded URLs and history."""
    
    def __init__(self, db_path=None, history_path=None):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.db_path = db_path or os.path.join(DATA_DIR, "downloaded_urls")
        self.history_path = history_path or os.path.join(DATA_DIR, "download_history")
        self.downloaded_urls = set()
        self.load_database()
    
    def load_database(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    self.downloaded_urls = set(line.strip() for line in f if line.strip())
            except Exception:
                self.downloaded_urls = set()
    
    def is_file_downloaded(self, file_url):
        return file_url in self.downloaded_urls
    
    def add_downloaded_file(self, file_url, filename=""):
        if file_url not in self.downloaded_urls:
            self.downloaded_urls.add(file_url)
            try:
                with open(self.db_path, "a", encoding="utf-8") as f:
                    f.write(f"{file_url}\n")
            except Exception as e:
                print(f"Error saving to database: {e}")
    
    def add_to_history(self, filename, source_url, file_url, status, file_size=0):
        try:
            with open(self.history_path, "a", encoding="utf-8") as f:
                timestamp = datetime.now().isoformat()
                f.write(f"{timestamp}|{filename}|{source_url}|{status}\n")
        except Exception as e:
            print(f"Error saving to history: {e}")
    
    def get_history(self, limit=100):
        if not os.path.exists(self.history_path):
            return []
        
        try:
            with open(self.history_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            history = []
            for line in reversed(lines[-limit:]):
                parts = line.strip().split("|")
                if len(parts) >= 4:
                    history.append((parts[0], parts[1], parts[2], parts[3]))
            return history
        except Exception:
            return []
    
    def clear_cache(self):
        self.downloaded_urls = set()
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception as e:
            print(f"Error clearing database: {e}")
    
    def clear_history(self):
        try:
            if os.path.exists(self.history_path):
                os.remove(self.history_path)
        except Exception as e:
            print(f"Error clearing history: {e}")
