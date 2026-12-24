"""Zweisprachigkeit (Deutsch/Englisch): t("deutscher Text", "English text")."""
import locale
import os
import sys

# Reihenfolge der Einträge in der Auswahlliste
CODES = ["auto", "de", "en"]

_english = False


def _system_is_german():
    if sys.platform == "win32":
        import ctypes
        # untere 10 Bit der LANGID = Hauptsprache, 0x07 = Deutsch
        return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07
    name = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") \
        or locale.getlocale()[0] or ""
    return name.lower().startswith("de")


def set_language(code):
    """Aktive Sprache setzen: "de", "en" oder "auto" (Systemsprache)."""
    global _english
    _english = code == "en" or (code != "de" and not _system_is_german())


def is_english():
    return _english


def t(de, en):
    """Text in der aktiven Sprache."""
    return en if _english else de


def names():
    """Bezeichnungen passend zu CODES. Deutsch/English bleiben immer in der eigenen Sprache."""
    return [t("Automatisch", "Automatic"), "Deutsch", "English"]


set_language("auto")
