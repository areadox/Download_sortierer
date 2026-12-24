# Download-Sortierer

[🇩🇪 Deutsch](README.md) · 🇬🇧 English

A small Python program with a graphical interface that watches the download folder and tidies it up automatically (“Download-Sortierer” means “download sorter”).

- **Normal files** (images, documents, spreadsheets, archives, …) go into subfolders of the target folder by file extension.
- **Videos** are detected, renamed and sorted:
  - series → `Series/Dark/Season 01/Dark S01E03.mp4`
  - films → `Films/Inception (2010)/Inception (2010).mkv`
- Unfinished downloads (`.crdownload`, `.part`, …) and files that are still being written are left alone.
- Only a few files are moved at a time (default: 3); each one is first copied completely
  and verified, followed by a short pause (default: 5 sec.). Both can be configured.
- If a file already exists, ` (2)` is appended – nothing is ever overwritten.

The interface is available in German and English (see [Language](#language)).

## Recognised video names

| File name | Result |
|---|---|
| `Episode 3 Staffel 1 von Dark.mp4` | `Dark S01E03.mp4` |
| `Folge 12 Staffel 2 von How I Met Your Mother.mkv` | `How I Met Your Mother S02E12.mkv` |
| `Breaking.Bad.S05E14.German.1080p.WEB.x264.mkv` | `Breaking Bad S05E14.mkv` |
| `the_office_2x05_hdtv.avi` | `The Office S02E05.avi` |
| `Inception.2010.1080p.BluRay.x264.mkv` | film `Inception (2010)` |

Everything else with a video extension is filed as a film under its cleaned-up name.
The program has a **preview** where you can type a file name to see its destination.

## Season folders

You choose the names of the season subfolders under “Season folders” or type your own.
The pattern is an example for season 1 – the number is replaced by the season number, and its length
determines the number of digits:

| Pattern | Season 3 |
|---|---|
| `Staffel 01` (default in German) | `Staffel 03` |
| `Staffel01` | `Staffel03` |
| `S01` | `S03` |
| `Season 01` (default in English) | `Season 03` |
| `Season 1` | `Season 3` |
| `No subfolder` | episodes are placed directly in the series folder |

## Language

By default the interface follows the system language; change it under “Sprache / Language” and save.
Existing folders and settings stay as they are. Only on the very first start without a `settings.json`
are English folder names (`Images`, `Films`, `Season 01`, …) suggested on a non-German system.

## Tray icon

The program can run as an icon in the notification area (next to the clock):
- **Start minimised in the tray** – no window appears at start, only the icon
- **Close (X) and minimise** sends the program to the tray instead of quitting it
- **Start with Windows** – adds the program to the Windows autostart (starts in the tray)

Double-clicking the icon opens the window, right-clicking shows the menu (start/stop watching,
tidy up now, check for updates, quit). The dot in the icon is green while watching is active.
With `--tray` the program always starts in the tray, e.g. `Download-Sortierer.exe --tray`.

## Starting

The easiest way is the ready-made .exe (see below). From source: Python 3.8+ and
`pip install -r requirements.txt` (pystray + Pillow for the tray icon; without them the program runs without a tray).

```
python app.py          # with window
python app.py --tray   # minimised in the tray
python app.py --once   # tidy up once, without a window (e.g. for the Task Scheduler)
```

On Windows, `pythonw app.py` starts without a black console window. For autostart, tick
“Start with Windows” and “Start watching automatically at program start” in the program.

## As an .exe

**Download the ready-made .exe:** get `Download-Sortierer.exe` from the
[Releases](https://github.com/areadox/Download_sortierer/releases/latest). It runs without Python; `settings.json` is saved next to the .exe.

The .exe is built automatically by GitHub Actions (`.github/workflows/build.yml`):
- every push to `main` builds the .exe (test build under *Actions* → run → *Artifacts*)
- if there is no release yet for the number in `version.py`, one is created automatically (e.g. `v1.1.0`)

**Publishing a new version:** increase the number in `version.py` (e.g. `"1.1.0"`), commit, push – done.
All installed programs then offer the update at their next start.

You can still build it yourself with `build_exe.bat`.

## Updates

The program looks for a newer release on GitHub at start (can be turned off) and via the button “Check for updates”.
As an .exe it downloads the new version on request, replaces itself and restarts.
Your settings are kept.

## Settings

Everything is configured in the window and saved in `settings.json`:
watched folder, target folders for files / films / series, move or copy,
check interval, files at a time + pause, season folders and the mapping of file extension → folder (tab “File types”).

## Files

- `app.py` – interface and background watching
- `sorter.py` – detection and sorting logic
- `settings.py` – defaults, loading/saving
- `tray.py` – tray icon, menu and Windows autostart
- `sprache.py` – language selection (German/English)
- `make_icon.py` – creates `icon.ico` for the .exe
- `updater.py` – update check and self-replacement of the .exe
- `version.py` – version number (increase = new release)

## Support

If the program helps you, I'd appreciate a coffee: [ko-fi.com/areadox](https://ko-fi.com/areadox) – voluntary, no strings attached.

## Licence

Copyright (C) 2026 areadox

Download-Sortierer is free software: you may redistribute and modify it under the terms of the **GNU General Public License, version 3** or (at your option) any later version – also commercially. Anyone who distributes a modified version must also publish its source code under the GPL. Download-Sortierer is provided without any warranty. You can find the full text in [LICENSE](LICENSE).
