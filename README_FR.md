# VK Downloader

Telechargez des fichiers depuis les pages de documents VK. Interface moderne avec telechargements multi-thread.

**[English Version](README.md)**

---

## Fonctionnalites

- Interface moderne avec CustomTkinter
- Multi-langue (Francais, Anglais, Russe)
- Themes sombre et clair
- Jusqu'a 32 telechargements simultanes
- **Reprise automatique des telechargements interrompus** - Reprend la ou vous vous etes arrete
- **Glisser-deposer** - Deposez des URLs ou fichiers texte directement dans l'app
- Base de donnees pour eviter les doublons
- Progression en temps reel
- **Historique avec export** - Suivez tous vos telechargements et exportez en CSV/JSON
- Suivi de la taille des fichiers dans l'historique

### Formats supportes

PDF, CBZ, CBR, JPG, PNG, GIF, MP3, MP4, MKV, FLAC, WAV, AVI, WEBM, DOC, DOCX, EPUB, ZIP, RAR

---

## Prerequis

- Python 3.8+

## Installation

```bash
git clone https://github.com/L-at-nnes/Vk-dl-GUI.git
cd Vk-dl-GUI
pip install -r requirements.txt
python main.py
```

### Installation rapide (Recommandé)

Pour une installation automatique incluant les fonctionnalités optionnelles :

```bash
python setup.py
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
- **Telechargement Simple** - URL unique avec glisser-deposer
- **Telechargement Multiple** - Plusieurs URLs ou fichiers texte par glisser-deposer
- **Historique** - Telechargements passes avec export CSV/JSON
- **Parametres** - Theme, langue, valeurs par defaut

### Fonctionnalites cles

#### Reprise automatique
Si un telechargement est interrompu, l'application reprendra automatiquement la ou elle s'etait arretee. Les fichiers partiels sont sauvegardes avec l'extension `.part` et seront completes lors de la prochaine tentative.

#### Glisser-deposer
- **Telechargement Simple** : Glissez une URL ou un fichier texte contenant des URLs directement sur le champ URL
- **Telechargement Multiple** : Glissez plusieurs fichiers texte ou URLs sur la zone de texte
- Fonctionne avec le glisser-deposer natif de Windows (aucune configuration supplementaire requise)

#### Historique des telechargements
- Visualisez tous les telechargements passes avec horodatage, tailles de fichiers et statut
- Exportez l'historique en CSV pour analyse dans un tableur
- Exportez l'historique en JSON pour traitement programmatique
- Filtrez par statut (succes, ignore, echec)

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
