# NOVA Desktop v0.1

A futuristic desktop environment prototype for macOS, built with Python and PySide6.

## Features
- Dark sci-fi interface with cyan accents
- Desktop overview and app navigation
- File explorer for browsing folders and opening files with macOS
- Local notes stored in SQLite
- Safe built-in command console (read-only commands only)
- System information page

## Requirements
- macOS on Intel or Apple Silicon
- Python 3.10 or newer (Python 3.11 or 3.12 recommended)
- Internet access during the one-time PySide6 installation

## Install and run

Open Terminal and move into the folder where you extracted this project. Example if it is in Downloads:

```bash
cd ~/Downloads/NOVA_Desktop
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If your project folder is somewhere else, change the `cd` path to that location.

## Run it again later

```bash
cd ~/Downloads/NOVA_Desktop
source .venv/bin/activate
python main.py
```

## Data and safety
- NOVA's database is stored in `~/Library/Application Support/NOVA/nova.sqlite3`.
- The file explorer can browse your files and open them using macOS.
- NOVA does not move or delete files.
- The terminal page accepts only its built-in commands. It does not execute arbitrary shell commands.
- The application runs on top of macOS; it is not a bootable OS.

## Troubleshooting
- `python3: command not found`: install Python 3 from https://www.python.org/downloads/macos/ or use an existing Python 3 installation.
- PySide6 install fails: check internet access and run `python -m pip install --upgrade pip`, then retry `python -m pip install -r requirements.txt`.
- macOS permission warning in File Explorer: choose a folder your account can access. macOS may ask for Files and Folders permission.
- To quit: press `Command+Q` or close the window.
