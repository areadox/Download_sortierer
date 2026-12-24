"""Download-Sortierer: überwacht einen Ordner und räumt ihn automatisch auf.

Start mit Oberfläche:   python app.py
Minimiert im Tray:      python app.py --tray
Einmal ohne Fenster:    python app.py --once
"""
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import settings
import sorter
import sprache
import tray
import updater
from sprache import t
from version import __version__


class Watcher(threading.Thread):
    """Prüft den Ordner im Hintergrund alle X Sekunden."""

    def __init__(self, get_cfg, log):
        super().__init__(daemon=True)
        self.get_cfg = get_cfg
        self.log = log
        self.stop_event = threading.Event()
        self.processed = set()

    def run(self):
        while not self.stop_event.is_set():
            cfg = self.get_cfg()
            try:
                sorter.run_once(cfg, self.log, self.processed, self.stop_event.is_set)
            except Exception as e:  # Watcher soll nie abstürzen
                self.log(t(f"Unerwarteter Fehler: {e}", f"Unexpected error: {e}"))
            self.stop_event.wait(max(2, int(cfg.get("interval_seconds", 10))))

    def stop(self):
        self.stop_event.set()


class App(tk.Tk):
    # Auswahl "ohne Staffel-Ordner"; beide Sprachen werden erkannt, auch nach einem Sprachwechsel
    NO_SEASON_FOLDER = ("Kein Unterordner", "No subfolder")

    def __init__(self, start_in_tray=False):
        super().__init__()
        self.title(f"Download-Sortierer {__version__}")
        self.geometry("820x640")
        self.minsize(640, 480)
        self.cfg = settings.load()
        self.watcher = None
        self.log_queue = queue.Queue()
        self.cfg_lock = threading.Lock()

        self.tray = None

        self._build_ui()
        self._build_log()
        self.after(200, self._drain_log)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Unmap>", self._on_minimize)

        if tray.AVAILABLE:
            try:
                self.tray = tray.Tray(self)
            except Exception as e:
                self.log(t(f"Tray-Icon nicht verfügbar: {e}", f"Tray icon not available: {e}"))
        if self.tray and (start_in_tray or self.cfg.get("start_minimized")):
            self.withdraw()
        if self.cfg.get("autostart_watch"):
            self.toggle_watch()
        if self.cfg.get("check_updates", True):
            self.after(2000, lambda: self.check_updates(silent=True))

    # ---------- Oberfläche ----------
    def _build_ui(self):
        pad = {"padx": 6, "pady": 3}
        self.ui = ttk.Frame(self)
        self.ui.pack(fill="both", expand=True)
        nb = ttk.Notebook(self.ui)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        # --- Tab: Ordner ---
        tab = ttk.Frame(nb)
        nb.add(tab, text=t("Ordner & Optionen", "Folders & options"))
        tab.columnconfigure(1, weight=1)

        self.vars = {}
        rows = [
            ("watch_folder", t("Überwachter Ordner (Downloads):", "Watched folder (downloads):")),
            ("target_folder", t("Ziel für normale Dateien:", "Target for normal files:")),
            ("movies_folder", t("Ziel für Filme:", "Target for films:")),
            ("series_folder", t("Ziel für Serien:", "Target for series:")),
        ]
        for r, (key, label) in enumerate(rows):
            ttk.Label(tab, text=label).grid(row=r, column=0, sticky="w", **pad)
            var = tk.StringVar(value=self.cfg[key])
            self.vars[key] = var
            ttk.Entry(tab, textvariable=var).grid(row=r, column=1, sticky="ew", **pad)
            ttk.Button(tab, text="…", width=3,
                       command=lambda v=var: self._pick_folder(v)).grid(row=r, column=2, **pad)

        r = len(rows)
        ttk.Label(tab, text=t("Modus:", "Mode:")).grid(row=r, column=0, sticky="w", **pad)
        self.vars["mode"] = tk.StringVar(value=self.cfg["mode"])
        mf = ttk.Frame(tab)
        mf.grid(row=r, column=1, sticky="w")
        ttk.Radiobutton(mf, text=t("Verschieben (Downloads wird leer)", "Move (empties the downloads folder)"), value="move",
                        variable=self.vars["mode"]).pack(side="left")
        ttk.Radiobutton(mf, text=t("Kopieren (Original bleibt)", "Copy (keeps the original)"), value="copy",
                        variable=self.vars["mode"]).pack(side="left", padx=10)

        r += 1
        ttk.Label(tab, text=t("Prüfen alle (Sekunden):", "Check every (seconds):")).grid(row=r, column=0, sticky="w", **pad)
        self.vars["interval_seconds"] = tk.IntVar(value=self.cfg["interval_seconds"])
        ttk.Spinbox(tab, from_=2, to=3600, width=8,
                    textvariable=self.vars["interval_seconds"]).grid(row=r, column=1, sticky="w", **pad)

        r += 1
        ttk.Label(tab, text=t("Datei unverändert seit (Sek.):", "File unchanged for (sec.):")).grid(row=r, column=0, sticky="w", **pad)
        self.vars["min_age_seconds"] = tk.IntVar(value=self.cfg["min_age_seconds"])
        ttk.Spinbox(tab, from_=0, to=3600, width=8,
                    textvariable=self.vars["min_age_seconds"]).grid(row=r, column=1, sticky="w", **pad)

        r += 1
        ttk.Label(tab, text=t("Dateien am Stück:", "Files at a time:")).grid(row=r, column=0, sticky="w", **pad)
        bf0 = ttk.Frame(tab)
        bf0.grid(row=r, column=1, sticky="w", **pad)
        self.vars["batch_size"] = tk.IntVar(value=self.cfg["batch_size"])
        ttk.Spinbox(bf0, from_=1, to=1000, width=6, textvariable=self.vars["batch_size"]).pack(side="left")
        ttk.Label(bf0, text=t("  danach Pause (Sek.):", "  then pause (sec.):")).pack(side="left")
        self.vars["batch_pause_seconds"] = tk.IntVar(value=self.cfg["batch_pause_seconds"])
        ttk.Spinbox(bf0, from_=0, to=3600, width=6, textvariable=self.vars["batch_pause_seconds"]).pack(side="left")

        r += 1
        ttk.Label(tab, text=t("Staffel-Ordner:", "Season folders:")).grid(row=r, column=0, sticky="w", **pad)
        sf = ttk.Frame(tab)
        sf.grid(row=r, column=1, columnspan=2, sticky="w", **pad)
        current = self.cfg.get("season_folder_format", "Staffel 01") if self.cfg.get("season_subfolders", True) \
            else t(*self.NO_SEASON_FOLDER)
        self.season_var = tk.StringVar(value=current)
        ttk.Combobox(sf, textvariable=self.season_var, width=18, values=[
            "Staffel 01", "Staffel01", "Staffel 1", "S01", "S1", "Season 01", "Season01", "Season 1",
            t(*self.NO_SEASON_FOLDER)]).pack(side="left")
        self.season_example = ttk.Label(sf, foreground="#666")
        self.season_example.pack(side="left", padx=8)
        self.season_var.trace_add("write", lambda *_: self._update_season_example())
        self._update_season_example()

        for key, text in [
            ("rename_videos", t("Videos umbenennen und nach Film / Serie einsortieren", "Rename videos and sort them into films / series")),
            ("autostart_watch", t("Überwachung beim Programmstart automatisch starten", "Start watching automatically at program start")),
            ("check_updates", t("Beim Start nach Updates suchen", "Check for updates at start")),
            ("start_minimized", t("Minimiert im Tray starten (Icon neben der Uhr)", "Start minimised in the tray (icon next to the clock)")),
            ("close_to_tray", t("Schließen (X) und Minimieren schickt das Programm in den Tray", "Close (X) and minimise send the program to the tray")),
            ("windows_autostart", t("Mit Windows starten (minimiert im Tray)", "Start with Windows (minimised in the tray)")),
        ]:
            r += 1
            self.vars[key] = tk.BooleanVar(value=self.cfg[key])
            ttk.Checkbutton(tab, text=text, variable=self.vars[key]).grid(
                row=r, column=0, columnspan=3, sticky="w", **pad)

        r += 1
        # Beschriftung bewusst in beiden Sprachen, damit man immer zurückfindet
        ttk.Label(tab, text="Sprache / Language:").grid(row=r, column=0, sticky="w", **pad)
        self.language_box = ttk.Combobox(tab, width=18, state="readonly", values=sprache.names())
        code = self.cfg.get("language", "auto")
        self.language_box.current(sprache.CODES.index(code) if code in sprache.CODES else 0)
        self.language_box.grid(row=r, column=1, sticky="w", **pad)

        r += 1
        bf = ttk.Frame(tab)
        bf.grid(row=r, column=0, columnspan=3, sticky="w", pady=10)
        ttk.Button(bf, text=t("Einstellungen speichern", "Save settings"), command=self.save).pack(side="left", padx=6)
        ttk.Button(bf, text=t("Vorschau (Test-Dateiname)", "Preview (test file name)"), command=self._preview).pack(side="left", padx=6)

        # --- Tab: Dateitypen ---
        tab2 = ttk.Frame(nb)
        nb.add(tab2, text=t("Dateitypen", "File types"))
        ttk.Label(tab2, text=t("Eine Zeile pro Endung:  endung = Ordnername   (Videos: video = …)", "One line per extension:  extension = folder name   (videos: extension = video)")).pack(
            anchor="w", padx=6, pady=4)
        self.types_text = tk.Text(tab2, height=20, font=("Consolas", 10))
        self.types_text.pack(fill="both", expand=True, padx=6, pady=4)
        lines = [f"{k} = {v}" for k, v in sorted(self.cfg["file_type_map"].items(), key=lambda kv: (kv[1], kv[0]))]
        lines += [f"{e} = video" for e in self.cfg["video_extensions"]]
        self.types_text.insert("1.0", "\n".join(lines))
        ttk.Button(tab2, text=t("Speichern", "Save"), command=self.save).pack(anchor="w", padx=6, pady=6)

        # --- unten: Steuerung ---
        ctrl = ttk.Frame(self.ui)
        ctrl.pack(fill="x", padx=8)
        self.watch_btn = ttk.Button(ctrl, command=self.toggle_watch)
        self.watch_btn.pack(side="left")
        ttk.Button(ctrl, text=t("Jetzt einmal aufräumen", "Tidy up once now"), command=self.run_now).pack(side="left", padx=6)
        ttk.Button(ctrl, text=t("Nach Updates suchen", "Check for updates"),
                   command=lambda: self.check_updates(silent=False)).pack(side="left", padx=6)
        self.status = ttk.Label(ctrl)
        self.status.pack(side="right")
        self._show_watch_state()

    def _build_log(self):
        self.log_box = tk.Text(self, height=10, state="disabled", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=False, padx=8, pady=8)

    def _show_watch_state(self):
        """Knopf und Statuszeile passend zur Überwachung beschriften."""
        if self.watcher:
            self.watch_btn.config(text=t("■ Überwachung stoppen", "■ Stop watching"))
            self.status.config(text=t(f"Überwacht: {self.cfg['watch_folder']}", f"Watching: {self.cfg['watch_folder']}"))
        else:
            self.watch_btn.config(text=t("▶ Überwachung starten", "▶ Start watching"))
            self.status.config(text=t("Gestoppt", "Stopped"))

    def _show_tray_state(self):
        if not self.tray:
            return
        if self.watcher:
            self.tray.set_active(True, t(f"Download-Sortierer – überwacht {self.cfg['watch_folder']}",
                                         f"Download-Sortierer – watching {self.cfg['watch_folder']}"))
        else:
            self.tray.set_active(False, t("Download-Sortierer – gestoppt", "Download-Sortierer – stopped"))

    def _change_language(self):
        """Oberfläche in der neu gewählten Sprache neu aufbauen. Das Protokoll bleibt stehen."""
        sprache.set_language(self.cfg["language"])
        self.ui.destroy()
        self._build_ui()
        self.ui.pack_configure(before=self.log_box)
        self._show_tray_state()

    def _update_season_example(self):
        fmt = self.season_var.get().strip()
        if not fmt or fmt in self.NO_SEASON_FOLDER:
            text = t("→ Serie/Serie S03E05.mkv", "→ Series/Series S03E05.mkv")
        else:
            folder = sorter.season_folder_name(fmt, 3)
            text = t(f"→ Serie/{folder}/Serie S03E05.mkv   (eigenes Muster möglich)",
                     f"→ Series/{folder}/Series S03E05.mkv   (custom pattern possible)")
        self.season_example.config(text=text)

    def _pick_folder(self, var):
        path = filedialog.askdirectory(initialdir=var.get() or None)
        if path:
            var.set(path)

    # ---------- Einstellungen ----------
    def _read_ui(self):
        cfg = dict(self.cfg)
        for key, var in self.vars.items():
            cfg[key] = var.get()
        types, videos = {}, []
        for line in self.types_text.get("1.0", "end").splitlines():
            if "=" not in line:
                continue
            ext, folder = (s.strip() for s in line.split("=", 1))
            ext = ext.lower().lstrip(".")
            if not ext or not folder:
                continue
            if folder.lower() == "video":
                videos.append(ext)
            else:
                types[ext] = folder
        cfg["file_type_map"], cfg["video_extensions"] = types, videos
        season = self.season_var.get().strip()
        if not season or season in self.NO_SEASON_FOLDER:
            cfg["season_subfolders"] = False
        else:
            cfg["season_subfolders"] = True
            cfg["season_folder_format"] = season
        cfg["language"] = sprache.CODES[self.language_box.current()]
        return cfg

    def save(self):
        try:
            cfg = self._read_ui()
        except tk.TclError:
            messagebox.showerror(t("Fehler", "Error"), t("Bitte bei den Sekunden nur Zahlen eintragen.", "Please enter only numbers for the seconds."))
            return
        language_changed = cfg["language"] != self.cfg.get("language", "auto")
        with self.cfg_lock:
            self.cfg = cfg
        settings.save(cfg)
        if language_changed:
            self._change_language()
        try:
            tray.set_windows_autostart(cfg.get("windows_autostart", False))
        except OSError as e:
            self.log(t(f"Autostart konnte nicht gesetzt werden: {e}", f"Autostart could not be set: {e}"))
        self.log(t("Einstellungen gespeichert.", "Settings saved."))

    def _get_cfg(self):
        with self.cfg_lock:
            return dict(self.cfg)

    def _preview(self):
        win = tk.Toplevel(self)
        win.title(t("Vorschau", "Preview"))
        win.geometry("700x140")
        ttk.Label(win, text=t("Dateiname eingeben, z. B.  Episode 3 Staffel 1 von Dark.mp4", "Enter a file name, e.g.  Dark Season 1 Episode 3.mp4")).pack(anchor="w", padx=8, pady=4)
        var = tk.StringVar()
        entry = ttk.Entry(win, textvariable=var)
        entry.pack(fill="x", padx=8)
        out = ttk.Label(win, text="", wraplength=680, foreground="#0a5")
        out.pack(anchor="w", padx=8, pady=8)

        def update(*_):
            if var.get().strip():
                out.config(text="→ " + sorter.plan(var.get().strip(), self._read_ui()))
        var.trace_add("write", update)
        entry.focus()

    # ---------- Steuerung ----------
    def toggle_watch(self):
        if self.watcher:
            self.watcher.stop()
            self.watcher = None
            self.log(t("Überwachung gestoppt.", "Watching stopped."))
        else:
            self.save()
            self.watcher = Watcher(self._get_cfg, self.log)
            self.watcher.start()
            self.log(t("Überwachung gestartet.", "Watching started."))
        self._show_watch_state()
        self._show_tray_state()

    def run_now(self):
        self.save()
        cfg = self._get_cfg()
        cfg["min_age_seconds"] = min(cfg.get("min_age_seconds", 15), 5)

        def work():
            n = sorter.run_once(cfg, self.log)
            self.log(t(f"Fertig, {n} Datei(en) verarbeitet.", f"Done, {n} file(s) processed."))
        threading.Thread(target=work, daemon=True).start()

    # ---------- Protokoll ----------
    def log(self, msg):
        self.log_queue.put(msg)

    def _drain_log(self):
        while not self.log_queue.empty():
            msg = self.log_queue.get_nowait()
            self.log_box.config(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.after(200, self._drain_log)

    # ---------- Updates ----------
    def check_updates(self, silent):
        """Sucht im Hintergrund nach einem neuen Release auf GitHub."""
        def work():
            try:
                info = updater.check()
            except Exception as e:
                if not silent:
                    self.after(0, lambda: messagebox.showerror(
                        "Update", t(f"Konnte nicht nach Updates suchen:\n{e}", f"Could not check for updates:\n{e}")))
                return
            if info:
                self.after(0, lambda: self._update_found(info, silent))
            elif not silent:
                self.after(0, lambda: messagebox.showinfo(
                    "Update", t(f"Du hast die neueste Version ({__version__}).", f"You have the latest version ({__version__}).")))
        threading.Thread(target=work, daemon=True).start()

    def _update_found(self, info, silent):
        if silent and self.tray and not self.winfo_viewable():
            # Im Tray nicht mit einem Fenster stören, nur Hinweis anzeigen
            self.tray.notify(t(
                f"Version {info['version']} ist verfügbar. Rechtsklick auf das Icon → „Nach Updates suchen“.",
                f"Version {info['version']} is available. Right-click the icon → “Check for updates”."))
            return
        self._offer_update(info)

    def _offer_update(self, info):
        self.show_window()
        notes = info["notes"].strip()
        text = t(f"Version {info['version']} ist verfügbar (du hast {__version__}).", f"Version {info['version']} is available (you have {__version__}).")
        if notes:
            text += t("\n\nNeu:\n", "\n\nNew:\n") + notes[:800]
        if not updater.is_frozen() or not info["download_url"]:
            messagebox.showinfo(t("Update verfügbar", "Update available"), text + "\n\nDownload: " + updater.RELEASES_PAGE)
            return
        if not messagebox.askyesno(t("Update verfügbar", "Update available"), text + t(
                "\n\nJetzt herunterladen und installieren?", "\n\nDownload and install now?")):
            return
        self.log(t(f"Lade Version {info['version']} herunter …", f"Downloading version {info['version']} …"))

        def work():
            try:
                last = [-10]

                def progress(p):
                    if p >= last[0] + 10:
                        last[0] = p
                        self.log(f"  {p} %")
                path = updater.download(info["download_url"], progress)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Update", t(f"Download fehlgeschlagen:\n{e}", f"Download failed:\n{e}")))
                return
            self.after(0, lambda: self._install(path))
        threading.Thread(target=work, daemon=True).start()

    def _install(self, path):
        self.log(t("Installiere Update, Programm startet neu …", "Installing the update, the program will restart …"))
        updater.install_and_restart(path)
        self.quit_app()

    # ---------- Fenster / Tray ----------
    def show_window(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()

    def _hide_to_tray(self):
        self.withdraw()
        if not getattr(self, "_tray_hint_shown", False):
            self._tray_hint_shown = True
            self.tray.notify(t("Läuft im Hintergrund weiter. Doppelklick auf das Icon öffnet das Fenster.", "Still running in the background. Double-click the icon to open the window."))

    def _on_minimize(self, event):
        if event.widget is self and self.tray and self.cfg.get("close_to_tray", True) \
                and self.state() == "iconic":
            self.after(10, self._hide_to_tray)

    def _on_close(self):
        if self.tray and self.cfg.get("close_to_tray", True):
            self._hide_to_tray()
        else:
            self.quit_app()

    def quit_app(self):
        if self.watcher:
            self.watcher.stop()
        if self.tray:
            self.tray.stop()
        self.destroy()


if __name__ == "__main__":
    if "--once" in sys.argv:
        sorter.run_once(settings.load())
    else:
        App(start_in_tray="--tray" in sys.argv).mainloop()
