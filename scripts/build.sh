#!/bin/bash

cd "$(dirname "$0")/.."

echo "Activating the virtual environment..."
source venv/bin/activate

echo "Building the GUI app..."
pyinstaller --onefile --windowed --icon=assets/icon.ico --name "VK Downloader" main.py

echo "Building the CLI version..."
pyinstaller --onefile --console --icon=assets/icon.ico vk_downloader.py

echo "Build completed! Check the dist folder."
