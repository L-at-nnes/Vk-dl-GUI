# Drag & Drop handler for VK Downloader

import os
import tkinter as tk


def setup_drag_drop(widget, callback):
    """
    Setup drag and drop for a widget using native tkinter events.
    This works on Windows without additional libraries.
    
    Args:
        widget: The tkinter widget to enable drag & drop on
        callback: Function to call with the dropped data
    """
    # Windows native drag & drop support
    if os.name == 'nt':
        try:
            # Try using tkinterdnd2 if available (optional)
            from tkinterdnd2 import DND_FILES, TkinterDnD  # type: ignore
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind('<<Drop>>', callback)
            return True
        except ImportError:
            # Fallback: use native Windows drag & drop via windnd (optional but recommended)
            try:
                import windnd  # type: ignore
                windnd.hook_dropfiles(widget, func=callback)
                return True
            except ImportError:
                # Neither library available, skip drag & drop
                return False
    
    # For other OS, require tkinterdnd2
    else:
        try:
            from tkinterdnd2 import DND_FILES, TkinterDnD  # type: ignore
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind('<<Drop>>', callback)
            return True
        except ImportError:
            return False


def parse_dropped_files(data):
    """
    Parse dropped file paths from drag & drop data.
    Handles both single and multiple files.
    
    Args:
        data: The data from the drop event
        
    Returns:
        List of file paths
    """
    if isinstance(data, (list, tuple)):
        return list(data)
    
    # Handle string format
    files = []
    data = str(data)
    
    # Remove curly braces if present
    if data.startswith('{') and data.endswith('}'):
        data = data[1:-1]
    
    # Split by spaces but respect quoted paths
    if '"' in data or "'" in data:
        # Has quoted paths
        import re
        files = re.findall(r'["\']([^"\']+)["\']|(\S+)', data)
        files = [f[0] or f[1] for f in files]
    else:
        # Simple space-separated
        files = data.split()
    
    return [f.strip() for f in files if f.strip()]


def read_urls_from_file(filepath):
    """
    Read URLs from a text file.
    
    Args:
        filepath: Path to the text file
        
    Returns:
        List of valid URLs found in the file
    """
    urls = []
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and (line.startswith('http://') or line.startswith('https://')):
                    urls.append(line)
    except Exception as e:
        print(f"Error reading file {filepath}: {e}")
    
    return urls


def is_valid_url(text):
    """
    Check if text is a valid HTTP/HTTPS URL.
    
    Args:
        text: The text to check
        
    Returns:
        Boolean indicating if valid URL
    """
    text = text.strip()
    return text.startswith('http://') or text.startswith('https://')
