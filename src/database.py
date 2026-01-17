# Database manager - tracks downloaded files

import os
import csv
import json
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
        """Add download record to history with file size."""
        try:
            with open(self.history_path, "a", encoding="utf-8") as f:
                timestamp = datetime.now().isoformat()
                f.write(f"{timestamp}|{filename}|{source_url}|{file_url}|{status}|{file_size}\n")
        except Exception as e:
            print(f"Error saving to history: {e}")
    
    def get_history(self, limit=100):
        """Get download history with file size."""
        if not os.path.exists(self.history_path):
            return []
        
        try:
            with open(self.history_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            history = []
            for line in reversed(lines[-limit:]):
                parts = line.strip().split("|")
                if len(parts) >= 4:
                    # Handle both old format (4 parts) and new format (6 parts)
                    timestamp = parts[0]
                    filename = parts[1]
                    source_url = parts[2]
                    if len(parts) >= 5:
                        file_url = parts[3]
                        status = parts[4]
                        file_size = int(parts[5]) if len(parts) >= 6 and parts[5].isdigit() else 0
                    else:
                        # Old format compatibility
                        file_url = ""
                        status = parts[3]
                        file_size = 0
                    history.append((timestamp, filename, source_url, file_url, status, file_size))
            return history
        except Exception as e:
            print(f"Error reading history: {e}")
            return []
    
    def export_history_csv(self, output_path):
        """
        Export download history to CSV file.
        
        CSV format: Timestamp, Filename, Source URL, File URL, Status, File Size (bytes)
        
        Args:
            output_path: Path where CSV file will be saved
            
        Returns:
            True if export succeeded, False otherwise
        """
        try:
            history = self.get_history(limit=10000)  # Export all
            
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Filename", "Source URL", "File URL", "Status", "File Size (bytes)"])
                for record in reversed(history):  # Reverse to chronological order
                    writer.writerow(record)
            
            return True
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return False
    
    def export_history_json(self, output_path):
        """
        Export download history to JSON file.
        
        JSON format: Array of objects with timestamp, filename, urls, status, and file size.
        
        Args:
            output_path: Path where JSON file will be saved
            
        Returns:
            True if export succeeded, False otherwise
        """
        try:
            history = self.get_history(limit=10000)  # Export all
            
            records = []
            for timestamp, filename, source_url, file_url, status, file_size in reversed(history):
                records.append({
                    "timestamp": timestamp,
                    "filename": filename,
                    "source_url": source_url,
                    "file_url": file_url,
                    "status": status,
                    "file_size": file_size
                })
            
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Error exporting to JSON: {e}")
            return False
    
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
