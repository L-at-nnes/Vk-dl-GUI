# VK Downloader

Download files from VK document pages. Modern GUI with multi-threaded downloads.

**[Version Francaise](README_FR.md)**

---

## Features

- Modern GUI built with CustomTkinter
- Multi-language support (English, French, Russian)
- Dark and light themes
- Up to 32 parallel downloads
- Database to skip already downloaded files
- Real-time progress tracking
- Download history

### Supported Formats

PDF, CBZ, CBR, JPG, PNG, GIF, MP3, MP4, MKV, FLAC, WAV, AVI, WEBM, DOC, DOCX, EPUB, ZIP, RAR

---

## Requirements

- Python 3.8+

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/vk-downloader.git
cd vk-downloader
pip install -r requirements.txt
python main.py
```

Or use the install scripts:

```bash
# Windows
scripts\install.bat

# Linux / macOS
chmod +x scripts/install.sh && ./scripts/install.sh
```

---

## Usage

### GUI

```bash
python main.py
```

The app has four sections:
- **Simple Download** - Single URL
- **Bulk Download** - Multiple URLs or text file
- **History** - Past downloads
- **Settings** - Theme, language, defaults

### CLI

```bash
python vk_downloader.py <URL> [OPTIONS]

Options:
  --output_dir    Output directory (default: ./dl)
  --file_type     File extension (default: pdf)
  --threads       Parallel downloads (default: 1)
```

Example:
```bash
python vk_downloader.py https://vk.com/topic-xxx_xxx --file_type mp3 --threads 8
```

---

## Build

Create standalone executables:

```bash
# Windows
scripts\build.bat

# Linux / macOS
chmod +x scripts/build.sh && ./scripts/build.sh
```

---

## Project Structure

```
vk-downloader/
├── main.py              # GUI application
├── vk_downloader.py     # CLI application
├── requirements.txt
├── src/
│   ├── translations.py  # Language strings
│   ├── database.py      # Download tracking
│   ├── downloader.py    # Core engine
│   └── settings.py      # Configuration
├── scripts/             # Build and install scripts
├── assets/              # Icons
└── data/                # User data (auto-generated)
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Credits

Based on [VkDownloader](https://github.com/Zephyris-Pro/VkDownloader) by Zephyris-Pro.

---

## License

MIT

---

*For personal use only. Respect VK's terms of service.*
