"""Laden und Speichern der Einstellungen (settings.json neben dem Programm)."""
import json
import os
import sys

import sprache

# Als .exe (PyInstaller) liegt __file__ in einem Temp-Ordner -> Ordner der .exe nehmen
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")

DEFAULT_FILE_TYPE_MAP = {
    # Bilder
    "jpg": "Bilder", "jpeg": "Bilder", "png": "Bilder", "gif": "Bilder", "bmp": "Bilder",
    "webp": "Bilder", "svg": "Bilder", "heic": "Bilder", "ico": "Bilder",
    # Dokumente
    "pdf": "Dokumente", "doc": "Dokumente", "docx": "Dokumente", "odt": "Dokumente",
    "rtf": "Dokumente", "txt": "Dokumente", "md": "Dokumente",
    # Tabellen
    "xls": "Tabellen", "xlsx": "Tabellen", "ods": "Tabellen", "csv": "Tabellen",
    # Präsentationen
    "ppt": "Praesentationen", "pptx": "Praesentationen", "odp": "Praesentationen",
    # Audio
    "mp3": "Audio", "wav": "Audio", "flac": "Audio", "ogg": "Audio", "m4a": "Audio",
    # Archive
    "zip": "Archive", "rar": "Archive", "7z": "Archive", "tar": "Archive", "gz": "Archive",
    # Programme / Installer
    "exe": "Programme", "msi": "Programme", "dmg": "Programme", "deb": "Programme", "apk": "Programme",
    # Code
    "py": "Code", "js": "Code", "ts": "Code", "html": "Code", "css": "Code", "json": "Code",
    "java": "Code", "c": "Code", "cpp": "Code", "rs": "Code",
}

DEFAULT_VIDEO_EXTENSIONS = ["mp4", "mkv", "avi", "mov", "wmv", "webm", "m4v", "flv"]

# Ordnernamen für die Ersteinrichtung mit englischer Oberfläche
_ENGLISH_FOLDERS = {
    "Bilder": "Images", "Dokumente": "Documents", "Tabellen": "Spreadsheets",
    "Praesentationen": "Presentations", "Archive": "Archives", "Programme": "Programs",
}

DEFAULTS = {
    # Sprache der Oberfläche: "auto" (Systemsprache), "de" oder "en"
    "language": "auto",
    # Ordner, der überwacht wird
    "watch_folder": os.path.join(os.path.expanduser("~"), "Downloads"),
    # Zielordner für normale Dateien (Bilder, Dokumente, ...)
    "target_folder": os.path.join(os.path.expanduser("~"), "Downloads", "Sortiert"),
    # Zielordner für Filme und Serien
    "movies_folder": os.path.join(os.path.expanduser("~"), "Videos", "Filme"),
    "series_folder": os.path.join(os.path.expanduser("~"), "Videos", "Serien"),
    # Ordner für Dateien ohne bekannte Endung
    "other_name": "Sonstiges",
    # "move" = verschieben (Downloads wird leer), "copy" = kopieren (Original bleibt)
    "mode": "move",
    # Alle wie viele Sekunden der Ordner geprüft wird
    "interval_seconds": 10,
    # Datei erst anfassen, wenn sie so lange nicht mehr verändert wurde (Download fertig)
    "min_age_seconds": 15,
    # Höchstens so viele Dateien am Stück verschieben, dann Pause
    "batch_size": 3,
    "batch_pause_seconds": 5,
    # Videos umbenennen und in Film-/Serienordner einsortieren
    "rename_videos": True,
    # Serien zusätzlich in "Staffel 01"-Unterordner legen
    "season_subfolders": True,
    # Name der Staffel-Ordner als Beispiel für Staffel 1, z. B. "Staffel 01", "Staffel01", "S01", "Season 1"
    "season_folder_format": "Staffel 01",
    # Überwachung beim Programmstart sofort starten
    "autostart_watch": False,
    # Beim Start auf GitHub nach einer neuen Version suchen
    "check_updates": True,
    # Tray-Icon: minimiert starten, X/Minimieren schickt in den Tray, mit Windows starten
    "start_minimized": False,
    "close_to_tray": True,
    "windows_autostart": False,
    "video_extensions": DEFAULT_VIDEO_EXTENSIONS,
    "file_type_map": DEFAULT_FILE_TYPE_MAP,
}


def _english_defaults():
    """Englische Ordnernamen. Gilt nur, solange es noch keine settings.json gibt;
    bestehende Einstellungen und Ordner werden bei einem Sprachwechsel nie umbenannt."""
    home = os.path.expanduser("~")
    return {
        "target_folder": os.path.join(home, "Downloads", "Sorted"),
        "movies_folder": os.path.join(home, "Videos", "Films"),
        "series_folder": os.path.join(home, "Videos", "Series"),
        "other_name": "Other",
        "season_folder_format": "Season 01",
        "file_type_map": {k: _ENGLISH_FOLDERS.get(v, v) for k, v in DEFAULT_FILE_TYPE_MAP.items()},
    }


def load():
    data = dict(DEFAULTS)
    if os.path.isfile(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data.update(json.load(f))
        except (OSError, ValueError) as e:
            print(f"settings.json konnte nicht gelesen werden ({e}), nutze Standardwerte / "
                  "settings.json could not be read, using defaults")
    elif sprache.is_english():
        data.update(_english_defaults())
    sprache.set_language(data["language"])
    return data


def save(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
