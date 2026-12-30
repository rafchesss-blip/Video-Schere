"""Startpunkt der Windows-Version. Fehler erscheinen als Meldung statt lautlos zu enden."""
import sys
import traceback

try:
    from sprache import T
except Exception:
    T = str
try:
    import schere
    app, fenster = schere.starte(sys.argv[1:])
    fenster.showMaximized()
    ergebnis = app.exec()
except Exception:
    import ctypes
    ctypes.windll.user32.MessageBoxW(
        None, T("Программа не запустилась.\n\n") + traceback.format_exc()[-900:],
        T("Волшебные ножницы"), 0x10)
    ergebnis = 1
sys.exit(ergebnis)
