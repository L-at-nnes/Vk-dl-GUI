# VK Downloader

Telechargez des fichiers depuis les pages de documents VK. Interface moderne avec telechargements multi-thread.

**[English Version](README.md)**

---

## Fonctionnalites

- Interface moderne avec CustomTkinter
- Multi-langue (Francais, Anglais, Russe)
- Themes sombre et clair
- Jusqu'a 32 telechargements simultanes
- Base de donnees pour eviter les doublons
- Progression en temps reel
- Historique des telechargements

### Formats supportes

PDF, CBZ, CBR, JPG, PNG, GIF, MP3, MP4, MKV, FLAC, WAV, AVI, WEBM, DOC, DOCX, EPUB, ZIP, RAR

---

## Prerequis

- Python 3.8+

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/vk-downloader.git
cd vk-downloader
pip install -r requirements.txt
python main.py
```

Ou utilisez les scripts :

```bash
# Windows
scripts\install.bat

# Linux / macOS
chmod +x scripts/install.sh && ./scripts/install.sh
```

---

## Utilisation

### Interface graphique

```bash
python main.py
```

L'application a quatre sections :
- **Telechargement Simple** - URL unique
- **Telechargement Multiple** - Plusieurs URLs ou fichier texte
- **Historique** - Telechargements passes
- **Parametres** - Theme, langue, valeurs par defaut

### Ligne de commande

```bash
python vk_downloader.py <URL> [OPTIONS]

Options:
  --output_dir    Dossier de sortie (defaut: ./dl)
  --file_type     Extension de fichier (defaut: pdf)
  --threads       Telechargements paralleles (defaut: 1)
```

Exemple :
```bash
python vk_downloader.py https://vk.com/topic-xxx_xxx --file_type mp3 --threads 8
```

---

## Compilation

Creer des executables autonomes :

```bash
# Windows
scripts\build.bat

# Linux / macOS
chmod +x scripts/build.sh && ./scripts/build.sh
```

---

## Structure du projet

```
vk-downloader/
├── main.py              # Application GUI
├── vk_downloader.py     # Application CLI
├── requirements.txt
├── src/
│   ├── translations.py  # Traductions
│   ├── database.py      # Suivi des telechargements
│   ├── downloader.py    # Moteur de telechargement
│   └── settings.py      # Configuration
├── scripts/             # Scripts de build et install
├── assets/              # Icones
└── data/                # Donnees utilisateur (auto-genere)
```

---

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Credits

Base sur [VkDownloader](https://github.com/Zephyris-Pro/VkDownloader) par Zephyris-Pro.

---

## Licence

MIT

---

*Usage personnel uniquement. Respectez les conditions d'utilisation de VK.*
