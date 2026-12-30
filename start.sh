#!/usr/bin/env bash
# Startet die Video-Schere. Liegt der Video-Zauberer daneben, nutzt sie dessen Python-Umgebung,
# sonst werden die nötigen Pakete beim ersten Mal in .venv geladen.
set -e
HIER="$(dirname "$(readlink -f "$0")")"
PRUEFUNG="import imageio_ffmpeg, PySide6.QtMultimedia"
for PY in "$HIER/../Video-Zauberer/.venv/bin/python" "$HIER/.venv/bin/python"; do
    "$PY" -c "$PRUEFUNG" 2>/dev/null && exec "$PY" "$HIER/schere.py" "$@"
done
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in
    de*) echo "Erster Start: Die nötigen Dateien werden geladen, bitte warten ..." ;;
    ru*) echo "Первый запуск: загружаю нужные файлы, подождите ..." ;;
    *) echo "First start: loading the required files, please wait ..." ;;
esac
python3 -m venv "$HIER/.venv"
"$PY" -m pip install --quiet imageio-ffmpeg PySide6-Essentials PySide6-Addons
exec "$PY" "$HIER/schere.py" "$@"
