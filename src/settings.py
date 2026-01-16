# Settings manager - stores user preferences

import os
import json

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


class SettingsManager:
    """JSON-based settings storage."""
    
    def __init__(self, settings_file=None):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.settings_file = settings_file or os.path.join(DATA_DIR, "settings.json")
        self.defaults = {
            "theme": "dark",
            "language": "en",
            "default_output": "./downloads",
            "default_file_type": "pdf",
            "default_threads": 4,
            "default_retry": 3,
            "default_timeout": 30,
            "use_database": True,
            "log_level": "normal",
            "window_width": 1200,
            "window_height": 800,
        }
        self.settings = self.load()
    
    def load(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    return {**self.defaults, **loaded}
            except Exception:
                return self.defaults.copy()
        return self.defaults.copy()
    
    def save(self):
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def get(self, key):
        return self.settings.get(key, self.defaults.get(key))
    
    def set(self, key, value):
        self.settings[key] = value
